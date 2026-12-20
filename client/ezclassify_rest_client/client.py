"""Deployment-level HTTP client for EzClassify Context discovery and health.

Classification operations intentionally do not live here. Bind a published
Context with :meth:`EzClassifyClient.context` and use its scheme, guide, access,
document, and crosswalk groups.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass
from typing import (
    TYPE_CHECKING,
    Callable,
    Any,
    Dict,
    Iterable,
    List,
    Protocol,
    Tuple,
    TypeVar,
    Union,
)
from urllib.parse import quote

import httpx
from pydantic import ValidationError as PydanticValidationError

from .models import (
    ContextList,
    ContextVersions,
    ErrorDetail,
    Health,
)

from ._deadline import deadline_transport, request_deadline, require_timeout
from ._spec_version import CLIENT_SPEC_VERSION

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResponseInfo:
    """Metadata for a single HTTP response. A cache hit produces no callback."""

    request_id: str | None
    status_code: int
    method: str
    path: str


def _notify_response(
    callback: Callable[[ResponseInfo], None] | None, response: httpx.Response
) -> None:
    if callback is not None:
        callback(
            ResponseInfo(
                response.headers.get("X-Request-Id"),
                response.status_code,
                response.request.method,
                response.request.url.path,
            )
        )


class EzClassifyClientError(Exception):
    """An API refusal or client failure.

    Read ``code`` for the open set of machine-readable codes, ``detail`` for
    a structured location or reason and ``request_id`` for the server's
    correlation id. A failure before a response has status zero and no id.
    ``payload`` preserves the parsed error body. A 429 or 503 may supply
    ``retry_after`` in seconds. The caller decides whether to retry.
    """

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        *,
        code: str | None = None,
        detail: ErrorDetail | None = None,
        request_id: str | None = None,
        payload: Dict[str, Any] | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.detail = detail
        self.request_id = request_id
        self.payload = payload
        self.retry_after = retry_after


class MalformedResponseError(EzClassifyClientError):
    """Raised for a success response the wire contract does not allow.

    A 2xx whose body is not JSON, is not the shape the operation answers with,
    or has a member the contract requires missing at any depth, or null where
    the contract does not allow null. The answer is never cached and never
    handed back in part. This is a fault on the server's side of the wire or
    in something between, such as a proxy; the client raises ``ValueError``
    only for its own caller's input.

    Attributes:
        path: Where in the body the contract was broken, as a JSONPath from
            its root: ``$`` for the body itself, or a member such as
            ``$.result.errors[0].code``.
    """

    def __init__(self, message: str, status_code: int, *, path: str) -> None:
        super().__init__(message, status_code)
        self.path = path


class RequestTimeoutError(EzClassifyClientError, TimeoutError):
    """Raised when a request does not finish within the client's ``timeout``.

    The timeout is one deadline for the whole exchange: waiting for a pooled
    connection, connecting, the TLS handshake, sending the request, and
    reading the status, the headers and every byte of the body. A server that
    stalls, or trickles its answer, cannot hold a call past it. No response
    is kept, so ``status_code`` is ``0``. It is also a built-in
    ``TimeoutError``, and so an ``OSError``.

    Host name lookup is bounded by the system resolver, not this deadline.
    """


class InvalidInputError(EzClassifyClientError):
    """Invalid input. An unpaired surrogate in document text is rejected
    locally as INVALID_INPUT with reason invalid-unicode and status zero.
    """


class BodyLimitError(EzClassifyClientError):
    """Raised for a 413 with code ``BODY_LIMIT``.

    The request body is larger than the deployment accepts in one call. The
    deployment sets the limit, separately for marking and document
    operations. Send less, such as a shorter document or fewer entries.
    """


class WorkLimitError(EzClassifyClientError):
    """Work exceeded the deployment ceiling. The reported ceiling is in ``limit``."""

    def __init__(
        self,
        message: str,
        status_code: int = 413,
        *,
        code: str | None = None,
        detail: ErrorDetail | None = None,
        request_id: str | None = None,
        payload: Dict[str, Any] | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(
            message,
            status_code,
            code=code,
            detail=detail,
            request_id=request_id,
            payload=payload,
            retry_after=retry_after,
        )
        self.limit = detail.limit if detail else None


class ServiceUnavailableError(EzClassifyClientError):
    """Raised for a 503.

    The server could not answer right now: it was already handling as many
    requests as the deployment allows and turned this one away before reading
    it, or a source the Context resolves from was unavailable. The same
    request may succeed later. ``retry_after`` carries the ``Retry-After``
    wait when the server sent one, which it always does when busy. The client
    never sleeps or retries on its own.
    """


class GuideNotFoundError(EzClassifyClientError):
    """A NOT_FOUND response names a guide as the missing resource."""


class ServerTimeoutError(EzClassifyClientError):
    """Raised for a 504.

    The request ran past the deployment's own time limit for one request and
    the server stopped waiting for its answer. This is the server's limit,
    not the client's ``timeout``, which raises :class:`RequestTimeoutError`.
    A request that times out every time is too large for the deployment.
    """


def _error_type(
    status: int, code: str | None, detail: ErrorDetail | None
) -> type[EzClassifyClientError]:
    """Retain a typed refusal where the response identifies one."""
    if (
        status == 404
        and code == "NOT_FOUND"
        and detail
        and detail.resource
        and detail.resource.kind == "guide"
    ):
        return GuideNotFoundError
    return {
        (400, "INVALID_INPUT"): InvalidInputError,
        (413, "BODY_LIMIT"): BodyLimitError,
        (413, "WORK_LIMIT"): WorkLimitError,
        (503, "UNAVAILABLE"): ServiceUnavailableError,
        (504, "TIMEOUT"): ServerTimeoutError,
    }.get((status, code or ""), EzClassifyClientError)


def _transport_error(exc: httpx.RequestError, path: str, timeout: float) -> Exception:
    """Turn an httpx transport failure into the client's own error."""
    if isinstance(exc, httpx.TimeoutException):
        return RequestTimeoutError(
            f"Request to {path} did not finish within {timeout:g}s: {exc}"
        )
    return EzClassifyClientError(f"Connection error: {exc}")


_BODY_EXCERPT_LIMIT = 200


def _excerpt(text: str) -> str:
    """Return a short, single-line excerpt of an unstructured response body."""
    flat = " ".join(text.split())
    if len(flat) <= _BODY_EXCERPT_LIMIT:
        return flat
    return flat[:_BODY_EXCERPT_LIMIT] + "..."


def _seconds(value: Any) -> float | None:
    """Read a wait in seconds, or ``None`` when it is not a usable one."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        try:
            value = float(value)
        except ValueError:
            return None
    if isinstance(value, (int, float)) and math.isfinite(value) and value >= 0:
        return float(value)
    return None


def _retry_after(
    response: httpx.Response, payload: Dict[str, Any] | None
) -> float | None:
    """Say how long a 429 or a 503 asks the caller to wait.

    The ``Retry-After`` header and a 429 body's ``retryAfter`` carry the same
    number; the header is preferred because a limiter in front of the server
    can answer without the JSON body. A 503 carries its wait in the header
    alone. Any other status carries no wait.
    """
    if response.status_code not in (429, 503):
        return None
    header = _seconds(response.headers.get("Retry-After"))
    if header is not None or response.status_code == 503:
        return header
    return _seconds(payload.get("retryAfter")) if payload else None


def _api_error(response: httpx.Response) -> EzClassifyClientError:
    """Preserve the stable JSON error contract from a non-success response."""
    try:
        raw = response.json()
    except ValueError:
        raw = None
    payload = raw if isinstance(raw, dict) else None
    code = payload.get("code") if payload else None
    detail = payload.get("detail") if payload else None
    message = payload.get("message") if payload else None
    try:
        parsed_detail = (
            ErrorDetail.model_validate(detail) if isinstance(detail, dict) else None
        )
    except PydanticValidationError:
        parsed_detail = None
    # An unstructured body can be a whole document, and the exception string
    # reaches logs and crash reports, so the message carries a short excerpt.
    # The payload attribute holds the parsed JSON error object when there is
    # one; an unstructured body is not retained past the excerpt.
    summary = message or _excerpt(response.text)
    code_text = code if isinstance(code, str) else None
    error_type = _error_type(response.status_code, code_text, parsed_detail)
    return error_type(
        f"REST API error {response.status_code}: {summary}",
        status_code=response.status_code,
        code=code_text,
        detail=parsed_detail,
        request_id=response.headers.get("X-Request-Id"),
        payload=payload,
        retry_after=_retry_after(response, payload),
    )


def _decode_json(response: httpx.Response, op: str) -> Any:
    """Decode a success response body, or raise the client's own error type.

    Args:
        response: A 2xx response whose body is expected to be JSON.
        op: The request path or operation name, used in the error message.

    Returns:
        The decoded JSON value.

    Raises:
        MalformedResponseError: The body was not valid JSON. An intercepting
            proxy answering 200 with HTML is the common cause.
    """
    try:
        return response.json()
    except ValueError as exc:
        content_type = response.headers.get("content-type", "unknown")
        raise MalformedResponseError(
            f"{op} answered {response.status_code} with a non-JSON body "
            f"(content-type: {content_type}): {_excerpt(response.text)}",
            response.status_code,
            path="$",
        ) from exc


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _json_path(tokens: Iterable[Union[str, int]]) -> str:
    """Spell a location in a body as JSONPath, from ``$`` for the root."""
    path = "$"
    for token in tokens:
        if isinstance(token, int):
            path += f"[{token}]"
        elif _IDENTIFIER.fullmatch(token):
            path += f".{token}"
        else:
            path += "['" + token.replace("\\", "\\\\").replace("'", "\\'") + "']"
    return path


def _located(value: Any, loc: Iterable[Union[str, int]]) -> List[Union[str, int]]:
    """Keep the steps of a validation ``loc`` that are members of ``value``.

    Pydantic names the arm of a union it tried among the member names, such
    as ``str`` or ``literal['a']``. Walking the body itself keeps the path to
    what the body holds; a step the body lacks is kept only when it is the
    last one, the member that is missing.
    """
    steps = list(loc)
    tokens: List[Union[str, int]] = []
    node = value
    for index, step in enumerate(steps):
        if isinstance(node, dict) and isinstance(step, str):
            if step not in node:
                if index == len(steps) - 1:
                    tokens.append(step)
                break
            tokens.append(step)
            node = node[step]
        elif isinstance(node, list) and isinstance(step, int) and step < len(node):
            tokens.append(step)
            node = node[step]
    return tokens


_Model = TypeVar("_Model", bound="_FromDict")


class _FromDict(Protocol):
    @classmethod
    def from_dict(cls: type[_Model], value: Dict[str, Any]) -> _Model: ...


def _decode_model(
    model: type[_Model],
    raw: Any,
    op: str,
    status: int,
    at: Tuple[Union[str, int], ...] = (),
) -> _Model:
    """Decode one success body as ``model``, strictly, or refuse it.

    ``from_dict`` checks every member the contract requires, at any depth,
    before the model validates. Anything it refuses becomes the client's own
    error, located in the body. ``at`` is where ``raw`` sits in the body, for
    an item of an array.

    Raises:
        MalformedResponseError: The body is not a JSON object, or is not the
            model the operation answers with.
    """
    if not isinstance(raw, dict):
        path = _json_path(at)
        raise MalformedResponseError(
            f"{op} answered {status} with {type(raw).__name__} at {path}, "
            "expected a JSON object",
            status,
            path=path,
        )
    try:
        return model.from_dict(raw)
    except PydanticValidationError as exc:
        first = exc.errors()[0]
        path = _json_path(at + tuple(_located(raw, first["loc"])))
        raise MalformedResponseError(
            f"{op} answered {status} with a body the contract does not allow at "
            f"{path}: {first['msg']}",
            status,
            path=path,
        ) from exc


def _decode_models(model: type[_Model], raw: Any, op: str, status: int) -> List[_Model]:
    """Decode a success body that is a JSON array of ``model``, or refuse it."""
    if not isinstance(raw, list):
        raise MalformedResponseError(
            f"{op} answered {status} with {type(raw).__name__}, expected a JSON array",
            status,
            path="$",
        )
    return [
        _decode_model(model, item, op, status, (index,))
        for index, item in enumerate(raw)
    ]


def _major_minor(version: str) -> str:
    """Return the ``major.minor`` prefix of a semantic version."""
    parts = version.split(".")
    return f"{parts[0]}.{parts[1] if len(parts) > 1 else '0'}"


@dataclass
class PingResult:
    """Engine version reported by the REST deployment."""

    engine_version: str


@dataclass(frozen=True)
class RestClientCredentials:
    """Independent caller identity and Context authorization credentials.

    Args:
        access_token: Bearer token identifying the caller, or ``None``.
        context_token: Signed token authorizing Context operations, or ``None``.

    Raises:
        ValueError: If either supplied credential is blank.
    """

    access_token: str | None = None
    context_token: str | None = None

    def __post_init__(self) -> None:
        if self.access_token is not None and not self.access_token.strip():
            raise ValueError("access_token must be None or non-blank")
        if self.context_token is not None and not self.context_token.strip():
            raise ValueError("context_token must be None or non-blank")


APPLICATION_ID_HEADER = "x-ezclassify-application-id"


_APPLICATION_ID_MAX_LENGTH = 128


def validate_application_id(application_id: str) -> str:
    """Check an application id before it is sent as a header value.

    The id is the name the application is registered under in Studio. It is 1
    to 128 characters, each in the printable ASCII range ``!`` to ``~`` (no
    spaces), so it travels in an HTTP header unchanged.
    """
    if (
        not isinstance(application_id, str)
        or not 1 <= len(application_id) <= _APPLICATION_ID_MAX_LENGTH
        or any(not 0x21 <= ord(character) <= 0x7E for character in application_id)
    ):
        raise ValueError(
            "application_id must be 1 to 128 characters, each printable ASCII "
            "from '!' to '~' (no spaces)"
        )
    return application_id


class EzClassifyClient:
    """A deployment client for discovery, health, and Context binding.

    This surface cannot classify against a loose scheme. Remote evaluation is
    always bound to a published Context so the exact scheme, layers, guides,
    access policy, and crosswalk set are resolved together.

    ``timeout`` is the most time, in seconds, any one call may take from start
    to finish, the whole response body included. A call that runs out raises
    :class:`RequestTimeoutError`.

    ``application_id`` names the calling application, the id it is registered
    under in Studio. It is sent as the ``x-ezclassify-application-id`` header
    on Context routes, never health probes, so the deployment can report
    usage per application. It is not a credential and authorizes nothing.

    Raises:
        TypeError: ``timeout`` is not a number.
        ValueError: ``timeout`` is not positive and finite, or
            ``application_id`` is not 1 to 128 characters of printable ASCII
            from ``!`` to ``~``.
    """

    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 30.0,
        headers: Dict[str, str] | None = None,
        credentials: RestClientCredentials | None = None,
        application_id: str | None = None,
        on_response: Callable[[ResponseInfo], None] | None = None,
    ) -> None:
        self._on_response = on_response
        self._timeout = require_timeout(timeout)
        self._base = base_url.rstrip("/")
        self._headers = dict(headers or {})
        self._credentials = credentials or RestClientCredentials()
        self._application_id = (
            None if application_id is None else validate_application_id(application_id)
        )
        self._client = httpx.Client(
            base_url=self._base,
            timeout=self._timeout,
            transport=deadline_transport(self._base),
        )
        self._version_warn_emitted = False

    def _get(self, path: str, model: type[_Model], op: str) -> _Model:
        """Send one discovery or health read and decode it strictly as ``model``."""
        try:
            with request_deadline(self._timeout):
                response = self._client.get(path, headers=self._request_headers(path))
            _notify_response(self._on_response, response)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise _api_error(exc.response) from exc
        except httpx.RequestError as exc:
            raise _transport_error(exc, path, self._timeout) from exc
        return _decode_model(
            model, _decode_json(response, op), op, response.status_code
        )

    def _request_headers(self, path: str) -> Dict[str, str]:
        """Build route-specific headers without leaking Context authorization."""
        headers = dict(self._headers)
        if self._credentials.access_token is not None:
            headers["Authorization"] = f"Bearer {self._credentials.access_token}"
        if path == "/v1/ctx" or path.startswith("/v1/ctx/"):
            if self._credentials.context_token is not None:
                headers["x-ezclassify-context-token"] = self._credentials.context_token
            if self._application_id is not None:
                headers[APPLICATION_ID_HEADER] = self._application_id
        return headers

    def list_contexts(self) -> List[str]:
        """List the Context ids visible to the caller.

        Raises:
            MalformedResponseError: The answer is not the list the contract
                describes.
            EzClassifyClientError: The server refused the request or could not
                be reached. A 429 carries ``retry_after``.
        """
        return self._get("/v1/ctx", ContextList, "context discovery").contexts

    def list_context_versions(self, context_id: str) -> List[str]:
        """List installed versions for one Context, highest version first.

        Raises:
            ValueError: ``context_id`` is blank or a dot segment.
            MalformedResponseError: The answer is not the list the contract
                describes.
            EzClassifyClientError: The server refused the request or could not
                be reached. A 429 carries ``retry_after``.
        """
        if not context_id or not context_id.strip() or context_id in {".", ".."}:
            raise ValueError("context_id must not be blank or a dot segment")
        path = f"/v1/ctx/{quote(context_id, safe='')}"
        body = self._get(path, ContextVersions, "context version discovery")
        return body.versions

    def context(
        self,
        context_id: str,
        context_version: str | None = None,
        *,
        disable_cache: bool = False,
    ) -> "EzClassifyContext":
        """Resolve and return an operation client bound to one Context.

        Omit ``context_version`` to let the server choose: the default version
        of the signed context token in this client's credentials, or the
        newest published version when there is no token. ``"latest"`` asks
        for the same thing by name; a concrete version pins the binding.

        The returned handle owns its own connection pool, and the caller owns
        the handle: close it, or use it as a context manager. Closing this
        deployment client does not close handles it has handed out. Access
        decisions are never cached, so every call leaves a server audit
        record. ``disable_cache=True`` sends every other operation to the
        server too.

        Raises:
            ValueError: A blank or dot-segment ``context_id``, or a
                ``context_version`` that is only whitespace or a dot segment.
            MalformedResponseError: The Context description is not the one
                the contract describes.
            RequestTimeoutError: The description did not arrive within this
                client's ``timeout``.
            EzClassifyClientError: The server refused the request or could not
                be reached. A 429 carries ``retry_after``.
        """
        from .context import connect_context

        return connect_context(
            self._base,
            context_id=context_id,
            context_version=context_version,
            timeout=self._timeout,
            headers=self._headers,
            credentials=self._credentials,
            application_id=self._application_id,
            on_response=self._on_response,
            disable_cache=disable_cache,
        )

    def engine_spec_version(self) -> str:
        """Return the wire-contract version this client was generated against."""
        return CLIENT_SPEC_VERSION

    def ping(self) -> PingResult:
        """Read deployment health and warn once on an engine minor mismatch.

        Returns:
            The deployed engine version.

        Raises:
            MalformedResponseError: The answer is not the health report the
                contract describes.
            EzClassifyClientError: The server refused the request or could not
                be reached. A 429 carries ``retry_after``.
        """
        body = self._get("/v1/health", Health, "health")
        result = PingResult(
            engine_version=body.engine_version,
        )
        if not self._version_warn_emitted and _major_minor(
            CLIENT_SPEC_VERSION
        ) != _major_minor(result.engine_version):
            # Imported here, not at module scope, because the package __init__
            # that computes __version__ imports this module.
            from . import __version__

            self._version_warn_emitted = True
            logger.warning(
                "ezclassify-rest-client v%s is intended for rest-api v%s; connected to v%s",
                __version__,
                CLIENT_SPEC_VERSION,
                result.engine_version,
            )
        return result

    def close(self) -> None:
        """Close this client's connection pool.

        Context handles returned by :meth:`context` own separate pools and are
        closed by their own caller.
        """
        self._client.close()

    def __enter__(self) -> "EzClassifyClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


if TYPE_CHECKING:
    from .context import EzClassifyContext
