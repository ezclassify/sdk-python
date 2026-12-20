"""The refusals the contract declares: 400 and 429 everywhere, 413, 503 and 504.

``vendor/spec/openapi.yaml`` declares a 400 and a 429 on every operation. The
429 comes from a rate limiter that answers ahead of every route, so any call
can hit it. It carries a ``Retry-After`` header and a ``ErrorResponse`` body
that name the same wait. The client reports the wait on the exception and
leaves the decision to the caller: it never sleeps and never retries.

The stubs here are built from the contract's own example for the 429, so a
change to the declared header or body fails these tests instead of leaving the
client reading a shape the server no longer sends.
"""

from __future__ import annotations

from typing import Any, Callable, Dict

import httpx
import pytest
import respx
import yaml

from ezclassify_rest_client import (
    BodyLimitError,
    EzClassifyClient,
    EzClassifyClientError,
    GuideNotFoundError,
    InvalidInputError,
    ServerTimeoutError,
    ServiceUnavailableError,
    WorkLimitError,
    connect_context,
)

from .test_request_schema_conformance import SPEC_PATH, OpenApiRequestSchemas

_BASE = "http://localhost:8080"
_CTX = f"{_BASE}/v1/ctx/acme/1.0.0"
_HTTP_METHODS = ("get", "post")


@pytest.fixture(scope="module")
def document() -> Dict[str, Any]:
    """The vendored contract, parsed once."""
    loaded: Dict[str, Any] = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
    return loaded


def _rate_limited(
    document: Dict[str, Any],
    *,
    header: str | None = "declared",
    body: Dict[str, Any] | None = None,
) -> httpx.Response:
    """A 429 built from the contract's declared headers and example body.

    ``header`` is the ``Retry-After`` value: the declared example's wait by
    default, a given string, or ``None`` for no header. ``body`` replaces the
    example body.
    """
    declared = document["components"]["responses"]["TooManyRequests"]
    example = dict(declared["content"]["application/json"]["example"])
    assert (
        OpenApiRequestSchemas(document).validate_closed("ErrorResponse", example) == []
    )
    assert "Retry-After" in declared["headers"]
    headers: Dict[str, str] = {}
    if header == "declared":
        headers["Retry-After"] = str(example["retryAfter"])
    elif header is not None:
        headers["Retry-After"] = header
    return httpx.Response(
        429, json=body if body is not None else example, headers=headers
    )


def _example_wait(document: Dict[str, Any]) -> float:
    declared = document["components"]["responses"]["TooManyRequests"]
    return float(declared["content"]["application/json"]["example"]["retryAfter"])


def _deployment_call() -> None:
    with EzClassifyClient(_BASE) as client:
        client.list_contexts()


def _context_read() -> None:
    with connect_context(_BASE, context_id="acme", context_version="1.0.0") as ctx:
        ctx.scheme.label_presets()


def _context_operation() -> None:
    with connect_context(_BASE, context_id="acme", context_version="1.0.0") as ctx:
        ctx.scheme.validate("H")


# One call per transport path: a deployment GET, a Context GET, a Context POST.
_ROUTES: Dict[str, tuple[str, str, Callable[[], None]]] = {
    "deployment-get": ("GET", f"{_BASE}/v1/ctx", _deployment_call),
    "context-get": ("GET", f"{_CTX}/scheme/label-presets", _context_read),
    "context-post": ("POST", f"{_CTX}/scheme/validate", _context_operation),
}


def _refused(route: str, response: httpx.Response) -> tuple[EzClassifyClientError, int]:
    """Make one call that the stub answers with ``response``.

    Returns the error the call raised and how many times the stub was asked.
    """
    method, url, call = _ROUTES[route]
    with respx.mock(assert_all_called=False) as router:
        # Connecting to a Context describes it first; that answer is not the
        # one under test.
        router.get(_CTX).mock(
            return_value=httpx.Response(
                200,
                json={
                    "id": "acme",
                    "version": "1.0.0",
                    "scheme": {
                        "id": "s",
                        "version": "1.0.0",
                        "resolvedVersion": "1.0.0",
                    },
                    "schemes": [
                        {"selector": "s", "id": "s", "version": "1.0.0", "roles": []}
                    ],
                },
                headers={"X-EzClassify-Resolved-Version": "1.0.0"},
            )
        )
        refusal = router.route(method=method, url=url).mock(return_value=response)
        with pytest.raises(EzClassifyClientError) as raised:
            call()
    return raised.value, refusal.call_count


def test_the_contract_declares_400_and_429_on_every_operation(
    document: Dict[str, Any],
) -> None:
    missing = []
    for path, item in document["paths"].items():
        for method in _HTTP_METHODS:
            operation = item.get(method)
            if operation is None:
                continue
            for status, name in (("400", "BadRequest"), ("429", "TooManyRequests")):
                declared = operation["responses"].get(status, {}).get("$ref")
                if declared != f"#/components/responses/{name}":
                    missing.append(f"{method.upper()} {path} {status}")
    assert not missing, "operations without their declared refusal: " + ", ".join(
        missing
    )


@pytest.mark.parametrize("route", sorted(_ROUTES))
def test_a_429_reports_the_wait_on_every_transport_path(
    document: Dict[str, Any], route: str
) -> None:
    error, _ = _refused(route, _rate_limited(document))
    assert error.status_code == 429
    assert error.retry_after == _example_wait(document)
    assert error.payload == {
        "code": "RATE_LIMITED",
        "message": "Too Many Requests",
        "retryAfter": 42,
    }


@pytest.mark.parametrize("route", sorted(_ROUTES))
def test_the_client_neither_retries_nor_waits_on_a_429(
    document: Dict[str, Any], route: str
) -> None:
    _, calls = _refused(route, _rate_limited(document))
    # Waiting and retrying are the caller's decision, so the stub is asked once.
    assert calls == 1


def test_the_header_is_preferred_over_the_body(document: Dict[str, Any]) -> None:
    error, _ = _refused("deployment-get", _rate_limited(document, header="7"))
    assert error.retry_after == 7.0


def test_the_body_answers_when_the_header_is_absent(document: Dict[str, Any]) -> None:
    error, _ = _refused("deployment-get", _rate_limited(document, header=None))
    assert error.retry_after == _example_wait(document)


@pytest.mark.parametrize("header", ["soon", "-3", "nan", "inf", ""])
def test_an_unusable_header_falls_back_to_the_body(
    document: Dict[str, Any], header: str
) -> None:
    error, _ = _refused("deployment-get", _rate_limited(document, header=header))
    assert error.retry_after == _example_wait(document)


def test_a_429_that_names_no_wait_has_none(document: Dict[str, Any]) -> None:
    bare = _rate_limited(document, header=None, body={"message": "Too Many Requests"})
    error, _ = _refused("deployment-get", bare)
    assert error.status_code == 429
    assert error.retry_after is None


def test_a_400_carries_its_code_and_detail_but_no_wait(
    document: Dict[str, Any],
) -> None:
    refusal = httpx.Response(
        400,
        json={
            "message": "invalid_input",
            "code": "INVALID_INPUT",
            "detail": {"parameter": "scheme", "reason": "undeclared-field"},
        },
        headers={"Retry-After": "9"},
    )
    error, _ = _refused("context-get", refusal)
    assert isinstance(error, InvalidInputError)
    assert (error.status_code, error.code, error.detail.parameter) == (
        400,
        "INVALID_INPUT",
        "scheme",
    )
    assert error.retry_after is None


def test_a_400_without_the_input_code_stays_the_base_error() -> None:
    error, _ = _refused("context-post", httpx.Response(400, json={"message": "bad"}))
    assert type(error) is EzClassifyClientError


@pytest.mark.parametrize("route", sorted(_ROUTES))
@pytest.mark.parametrize(
    "limit", ["input-length", "transitions", "lookups", "live-states", "sweep"]
)
def test_a_work_limit_names_the_limit_it_reached(route: str, limit: str) -> None:
    refusal = httpx.Response(
        413,
        json={
            "message": "too much",
            "code": "WORK_LIMIT",
            "detail": {"limit": limit},
        },
    )
    error, calls = _refused(route, refusal)
    assert isinstance(error, WorkLimitError)
    assert (error.status_code, error.code, error.limit) == (413, "WORK_LIMIT", limit)
    assert calls == 1


def test_a_work_limit_without_a_detail_names_no_limit() -> None:
    refusal = httpx.Response(413, json={"message": "too much", "code": "WORK_LIMIT"})
    error, _ = _refused("context-post", refusal)
    assert isinstance(error, WorkLimitError)
    assert error.limit is None


def test_a_body_limit_is_its_own_error() -> None:
    refusal = httpx.Response(413, json={"message": "too big", "code": "BODY_LIMIT"})
    error, _ = _refused("context-post", refusal)
    assert isinstance(error, BodyLimitError)
    assert not isinstance(error, WorkLimitError)
    assert error.code == "BODY_LIMIT"


def test_a_busy_server_reports_its_wait_and_is_not_retried(
    document: Dict[str, Any],
) -> None:
    declared = document["components"]["responses"]["ServiceUnavailable"]
    example = declared["content"]["application/json"]["example"]
    refusal = httpx.Response(503, json=example, headers={"Retry-After": "3"})
    error, calls = _refused("context-post", refusal)
    assert isinstance(error, ServiceUnavailableError)
    assert error.retry_after == 3.0
    assert calls == 1


def test_a_503_reads_its_wait_from_the_header_alone() -> None:
    refusal = httpx.Response(
        503, json={"message": "down", "code": "UNAVAILABLE", "retryAfter": 5}
    )
    error, _ = _refused("context-get", refusal)
    assert isinstance(error, ServiceUnavailableError)
    assert error.retry_after is None


@pytest.mark.parametrize("status", [400, 404, 413, 500, 504])
def test_no_other_status_carries_a_wait(status: int) -> None:
    refusal = httpx.Response(
        status, json={"message": "no", "retryAfter": 5}, headers={"Retry-After": "5"}
    )
    error, _ = _refused("context-get", refusal)
    assert error.retry_after is None


def test_an_unknown_guide_is_its_own_error() -> None:
    refusal = httpx.Response(
        404,
        json={
            "message": "Guide not found in context: g9",
            "code": "NOT_FOUND",
            "detail": {"resource": {"kind": "guide", "id": "g9"}},
        },
    )
    error, _ = _refused("context-get", refusal)
    assert isinstance(error, GuideNotFoundError)
    assert (error.status_code, error.code) == (404, "NOT_FOUND")


@pytest.mark.parametrize(
    "body",
    [
        {
            "message": "Scheme not found",
            "code": "NOT_FOUND",
            "detail": {"resource": {"kind": "scheme", "id": "a"}},
        },
        {
            "message": "Context not found",
            "code": "NOT_FOUND",
            "detail": {"resource": {"kind": "context", "id": "b"}},
        },
        {"message": "Not found.", "code": "NOT_FOUND"},
    ],
    ids=["scheme", "context", "denial"],
)
def test_other_not_founds_are_not_the_guide_error(body: Dict[str, Any]) -> None:
    error, _ = _refused("context-get", httpx.Response(404, json=body))
    assert type(error) is EzClassifyClientError


def test_an_unavailable_source_may_name_no_wait() -> None:
    error, _ = _refused(
        "context-get",
        httpx.Response(503, json={"message": "down", "code": "UNAVAILABLE"}),
    )
    assert isinstance(error, ServiceUnavailableError)
    assert error.retry_after is None


def test_the_server_deadline_is_not_the_client_timeout(
    document: Dict[str, Any],
) -> None:
    declared = document["components"]["responses"]["GatewayTimeout"]
    example = declared["content"]["application/json"]["example"]
    error, calls = _refused("context-post", httpx.Response(504, json=example))
    assert isinstance(error, ServerTimeoutError)
    assert not isinstance(error, TimeoutError)
    assert calls == 1
