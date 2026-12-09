#!/usr/bin/env python3
"""Dependency quarantine gate.

Refuses third-party distributions that were uploaded to PyPI inside a
quarantine window, so a freshly compromised release has to sit on the registry
for a while before it can enter this repository's dependency tree.

Reads pinned requirement files (``name==version`` lines, the ``pip freeze``
shape) because they name the exact versions that would be installed, including
transitive ones. The age comes from the registry's own record: the upload time
of each distribution file of that version at
``<registry>/pypi/<name>/<version>/json``. The newest upload counts, so a file
added to an old version later is held to the window too.

First-party distributions are exempt: a package published minutes ago by this
project must stay installable in the ordinary publish-then-refresh loop. The
window belongs on third-party intake. First-party means a distribution this
repository builds, named by the ``[project] name`` of its own pyproject.toml
files (``ezclassify`` and ``ezclassify-rest-client``). PyPI has no namespaces,
so a shared prefix proves nothing: any other ``ezclassify-*`` name is checked
like every third-party distribution.

The gate judges what a change brings into the tree. A version inside the
window that the lockfile's own base already holds is not entering in this
change and is admitted without an advisory query. The base is the same file at
the merge base of HEAD and the base ref (``--base-ref``); a ref with no merge
base gives no base. With no base ref given, a GitHub Actions run reads its base
from the event file at ``GITHUB_EVENT_PATH`` alone: ``pull_request.base.sha``
for a pull request event, ``before`` for a push event. That exact
commit is used, fetched alone at depth 1 when the checkout does not hold it, so
the base branch moving on cannot change what is compared. A lockfile outside
any repository, such as a generated freeze file, has no base. The entry is the
same when the version and the recorded ``--hash=`` values match. Requirement
files that record no hashes identify a version by its pin alone; a file that
gains or loses hashes is not the same entry.

A version inside the window is otherwise admitted only on affirmative evidence
that it is a security fix. The replaced versions are the ones the same lockfile
held on the base and no longer holds. For each, OSV records are read (a record
without ``affected`` is completed from ``/v1/vulns/{id}`` and validated like a
query record) and withdrawn ones are dropped. An advisory counts when an
``affected`` entry names this distribution and PyPI and contains the replaced
version, by the gate's own evaluation of ``versions`` and of ECOSYSTEM ranges
under PEP 440 ordering. Entries with no ``package``, or for another distribution
or ecosystem, are ignored. ``versions`` values are compared as PEP 440 versions
(``1.0`` equals ``1.0.0``), the same equality the ranges use. GIT ranges, and
ranges of any type OSV does not define, name no versions and are skipped as no
evidence; a SEMVER range does not follow PEP 440, so this gate cannot evaluate it
and the advisory is unresolved. An entry for this distribution with no ECOSYSTEM
range and no ``versions`` list (a GIT-only entry) is unresolved; with a
``versions`` list it applies only if the list names the replaced version, and
then gives no fix evidence. A ``versions`` value that does not parse is
unresolved. There must be at least one advisory, and for every one the proof
is the ``fixed`` event that closes the interval containing the replaced version,
at or below the new version. An open interval, a ``last_affected`` or ``limit``
event, a range the gate cannot evaluate, or a new version that falls inside any
range or ``versions`` list of any entry for the distribution leaves the version
refused. The new version must itself have no active advisory. Each admitted fix
is printed with the replaced versions and each advisory id with the fixed
version that covers the new version.

Every requirement is dated against the one configured PyPI registry
(``--registry``, default https://pypi.org) and OSV is asked about the PyPI
ecosystem, so a candidate and its replaced version both come from the public
registry OSV covers. Requirement lines that name another index (``--index-url``,
``--extra-index-url``) or a direct URL are not ``name==version`` pins and fail
the gate. An artifact is identified by distribution name, version and recorded
hashes.

PEP 440 is implemented here as a subset: epoch, release, pre, post and dev
segments. A version with a local segment or any other form does not parse, and a
version that does not parse can prove nothing.

The gate fails closed. A registry that cannot be read, a version with no
upload time, a requirement that is not pinned with ``==`` and a run that
exceeds its overall time bound each fail it, and every offender is listed with
the time it clears the window. A new distribution, an unreadable base lockfile,
a missing base and an advisory source that cannot answer or answers in a shape
other than the documented one leave a young version refused.

Usage::

    python3 scripts/check_dependency_age.py [--days=N] [--lockfile=PATH ...]
    [--registry=URL] [--base-ref=REF] [--advisory-api=URL]

Each option has an environment form: ``EZCLASSIFY_DEPENDENCY_AGE_DAYS``,
``EZCLASSIFY_DEPENDENCY_AGE_REGISTRY``, ``EZCLASSIFY_DEPENDENCY_AGE_BASE_REF``
(``BASE_SHA`` is used when it is absent), ``EZCLASSIFY_DEPENDENCY_AGE_ADVISORY_API``
and, to shorten the whole-run bound, ``EZCLASSIFY_DEPENDENCY_AGE_OVERALL_TIMEOUT_MS``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

DEFAULT_QUARANTINE_DAYS = 7
DEFAULT_REGISTRY = "https://pypi.org"
# OSV answers which advisories affect one exact version of a PyPI distribution.
DEFAULT_ADVISORY_API = "https://api.osv.dev"
OSV_ECOSYSTEM = "PyPI"
# Pages of advisories read for one version before the answer is called malformed.
MAX_ADVISORY_PAGES = 10
# One request may not outlast this; a required check must fail on a registry
# that accepts the connection and never answers, not hang the job.
REQUEST_TIMEOUT_SECONDS = 20.0
DEFAULT_OVERALL_TIMEOUT_MS = 5 * 60_000
REPOSITORY = Path(__file__).resolve().parents[1]
DEFAULT_LOCKFILE = REPOSITORY / "tools" / "requirements-regen.txt"
# The projects this repository builds; their names are the first-party set.
FIRST_PARTY_PROJECTS = ("pyproject.toml", "client/pyproject.toml")
_PINNED = re.compile(
    r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(\[[^\]]*\])?\s*==\s*(?P<version>[A-Za-z0-9][A-Za-z0-9._+!-]*)$"
)


class GateError(Exception):
    """A condition that fails the gate without naming one offending package."""


@dataclass(frozen=True)
class Requirement:
    name: str
    version: str
    # The ``--hash=`` values the lockfile records for this pin, if any.
    hashes: frozenset[str] = frozenset()
    # Every lockfile this pin was read from.
    sources: tuple[Path, ...] = ()


def normalize(name: str) -> str:
    """PEP 503 normalization, the form the registry and the exemption compare."""
    return re.sub(r"[-_.]+", "-", name).lower()


def first_party_names() -> frozenset[str]:
    """Normalized ``[project] name`` of each project this repository builds."""
    names: set[str] = set()
    for relative in FIRST_PARTY_PROJECTS:
        path = REPOSITORY / relative
        try:
            project = tomllib.loads(path.read_text(encoding="utf-8")).get("project")
        except (OSError, tomllib.TOMLDecodeError) as cause:
            raise GateError(
                f"Cannot read the first-party project {path}: {cause}"
            ) from cause
        name = project.get("name") if isinstance(project, dict) else None
        if not isinstance(name, str) or not name:
            raise GateError(
                f"{path} names no [project] name; cannot tell first-party apart."
            )
        names.add(normalize(name))
    return frozenset(names)


def read_requirements(path: Path) -> list[Requirement]:
    """Pinned requirements from one file; anything not pinned with ``==`` is an error."""
    return parse_requirements(path.read_text(encoding="utf-8"), path)


def parse_requirements(text: str, path: Path) -> list[Requirement]:
    """Pinned requirements from lockfile text; anything not pinned with ``==`` is an error."""
    requirements: list[Requirement] = []
    logical = ""
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].strip() if not raw.lstrip().startswith("#") else ""
        if line.endswith("\\"):
            logical += line[:-1] + " "
            continue
        logical += line
        statement, logical = logical.strip(), ""
        if not statement:
            continue
        # Drop environment markers and options; the pin is what matters, and
        # the hash options are kept as the entry's checksums.
        hashes = frozenset(re.findall(r"--hash[= ]\s*(\S+)", statement))
        statement = statement.split(";", 1)[0]
        statement = re.split(r"\s+--", statement, maxsplit=1)[0].strip()
        match = _PINNED.match(statement)
        if match is None:
            raise GateError(
                f"{path}: cannot confirm the age of '{statement}'; pin it with name==version."
            )
        requirements.append(
            Requirement(match["name"], match["version"], hashes, (path,))
        )
    return requirements


def third_party(
    requirements: list[Requirement], first_party: frozenset[str]
) -> list[Requirement]:
    """Distinct third-party ``name==version`` pairs, in first-seen order."""
    seen: dict[tuple[str, str], Requirement] = {}
    for requirement in requirements:
        if normalize(requirement.name) in first_party:
            continue
        key = (normalize(requirement.name), requirement.version)
        known = seen.get(key)
        if known is None:
            seen[key] = requirement
        else:
            seen[key] = replace(known, sources=(*known.sources, *requirement.sources))
    return list(seen.values())


def fetch_upload_time(
    registry: str, requirement: Requirement, deadline: float
) -> datetime:
    """Newest upload time among the version's distribution files."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise GateError(
            f"Ran out of time before checking {requirement.name}=={requirement.version}."
        )
    url = (
        f"{registry}/pypi/{urllib.parse.quote(normalize(requirement.name))}"
        f"/{urllib.parse.quote(requirement.version)}/json"
    )
    if urllib.parse.urlparse(url).scheme not in {"http", "https"}:
        raise GateError(f"Registry {registry} is not an http(s) URL.")
    try:
        with urllib.request.urlopen(  # noqa: S310  # scheme checked above
            url, timeout=min(REQUEST_TIMEOUT_SECONDS, remaining)
        ) as response:
            document = json.load(response)
    except (OSError, ValueError) as cause:
        # URLError, HTTPError, timeouts and socket errors are OSError;
        # json.JSONDecodeError is ValueError.
        raise GateError(
            f"Could not read the publish date of {requirement.name}=={requirement.version} "
            f"from {registry}: {cause}"
        ) from cause
    files = document.get("urls") if isinstance(document, dict) else None
    times: list[datetime] = []
    for entry in files if isinstance(files, list) else []:
        stamp = entry.get("upload_time_iso_8601") if isinstance(entry, dict) else None
        if not isinstance(stamp, str):
            continue
        try:
            parsed = datetime.fromisoformat(stamp)
        except ValueError:
            continue
        times.append(parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC))
    if not times:
        raise GateError(
            f"{registry} reports no upload time for {requirement.name}=={requirement.version}."
        )
    return max(times)


def overall_timeout_seconds() -> float:
    raw = os.environ.get("EZCLASSIFY_DEPENDENCY_AGE_OVERALL_TIMEOUT_MS")
    if raw is None:
        return DEFAULT_OVERALL_TIMEOUT_MS / 1000
    if not raw.isdecimal() or int(raw) <= 0:
        raise GateError(
            f'EZCLASSIFY_DEPENDENCY_AGE_OVERALL_TIMEOUT_MS must be a positive integer, got "{raw}".'
        )
    return int(raw) / 1000


def check(
    requirements: list[Requirement], registry: str, days: float, deadline: float
) -> tuple[list[tuple[Requirement, datetime]], list[str]]:
    """Return (young requirements with their upload time, unconfirmed lines)."""
    cutoff = datetime.now(UTC) - timedelta(days=days)
    young: list[tuple[Requirement, datetime]] = []
    unconfirmed: list[str] = []
    for requirement in requirements:
        label = f"{requirement.name}=={requirement.version}"
        try:
            uploaded = fetch_upload_time(registry, requirement, deadline)
        except GateError as error:
            unconfirmed.append(f"{label}: {error}")
            continue
        if uploaded > cutoff:
            young.append((requirement, uploaded))
    return young, unconfirmed


def _git(directory: Path, *args: str) -> str:
    """One git command in ``directory``; raises ``OSError`` or ``CalledProcessError``."""
    return subprocess.run(  # noqa: S603  # fixed git binary, no shell
        ["git", "-C", str(directory), *args],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
        timeout=REQUEST_TIMEOUT_SECONDS,
    ).stdout


def discover_base_commit(directory: Path) -> str | None:
    """The commit this run is compared against when no base was given, or None.

    Read from the GitHub Actions event file only: ``pull_request.base.sha`` for
    a pull request, ``before`` for a push (all zeros for a new branch). That
    exact commit is the base, not the moving tip of the target branch. The
    default shallow checkout does not hold it, so it is fetched alone at depth
    1, and it must be readable afterwards.
    """
    try:
        event_path = os.environ.get("GITHUB_EVENT_PATH")
        if not event_path:
            return None
        event = json.loads(Path(event_path).read_text(encoding="utf-8"))
        if not isinstance(event, dict):
            return None
        if "pull_request" in event:
            pull_request = event["pull_request"]
            base = pull_request.get("base") if isinstance(pull_request, dict) else None
            sha = base.get("sha") if isinstance(base, dict) else None
        else:
            sha = event.get("before")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            return None
        if set(sha) == {"0"}:
            return None
        try:
            _git(directory, "cat-file", "-e", f"{sha}^{{commit}}")
        except subprocess.CalledProcessError:
            _git(directory, "fetch", "--no-tags", "--depth=1", "origin", sha)
            _git(directory, "cat-file", "-e", f"{sha}^{{commit}}")
        return sha
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def resolve_base_commit(directory: Path, base_ref: str | None) -> str | None:
    """The commit whose lockfile is the base, or None.

    For a given ref, the merge base with HEAD; a ref with no merge base gives
    none. With no ref, the exact commit ``discover_base_commit`` finds, compared
    as itself because a shallow clone cannot compute a merge base.
    """
    try:
        if not base_ref:
            return discover_base_commit(directory)
        return _git(directory, "merge-base", "HEAD", base_ref).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def read_base_lockfile(
    lockfile: Path, base_ref: str | None
) -> list[Requirement] | None:
    """The lockfile as it stood on the base commit, or None.

    A lockfile outside any repository, such as a generated freeze file, has no
    base entry.
    """
    try:
        directory = lockfile.resolve().parent
        commit = resolve_base_commit(directory, base_ref)
        if not commit:
            return None
        text = _git(directory, "show", f"{commit}:./{lockfile.name}")
        return parse_requirements(text, lockfile)
    except (OSError, subprocess.SubprocessError, GateError):
        return None


# --- PEP 440 ordering, the subset the gate needs ---

_PEP440 = re.compile(
    r"""
    v?
    (?:(?P<epoch>[0-9]+)!)?
    (?P<release>[0-9]+(?:\.[0-9]+)*)
    (?P<pre>[-_.]?(?P<pre_l>alpha|a|beta|b|preview|pre|c|rc)[-_.]?(?P<pre_n>[0-9]+)?)?
    (?P<post>-(?P<post_n1>[0-9]+)|[-_.]?(?P<post_l>post|rev|r)[-_.]?(?P<post_n2>[0-9]+)?)?
    (?P<dev>[-_.]?dev[-_.]?(?P<dev_n>[0-9]+)?)?
    """,
    re.VERBOSE | re.IGNORECASE,
)
_PRE_RANK = {"a": 0, "alpha": 0, "b": 1, "beta": 1}
# introduced: "0" sorts below every version.
ZERO_KEY: tuple = (-1,)


def parse_version(text: object) -> tuple | None:
    """A sortable key for a PEP 440 version, or None when it does not parse.

    Local segments (``+local``) and anything outside the subset do not parse.
    """
    if not isinstance(text, str):
        return None
    match = _PEP440.fullmatch(text.strip())
    if match is None:
        return None
    release = [int(part) for part in match["release"].split(".")]
    while len(release) > 1 and release[-1] == 0:
        release.pop()
    pre = None
    if match["pre"] is not None:
        letter = match["pre_l"].lower()
        pre = (_PRE_RANK.get(letter, 2), int(match["pre_n"] or 0))
    post = None
    if match["post"] is not None:
        post = int(match["post_n1"] or match["post_n2"] or 0)
    dev = int(match["dev_n"] or 0) if match["dev"] is not None else None
    if pre is None and post is None and dev is not None:
        pre_key: tuple = (-1, 0)
    elif pre is None:
        pre_key = (3, 0)
    else:
        pre_key = pre
    return (
        int(match["epoch"] or 0),
        tuple(release),
        pre_key,
        (0, 0) if post is None else (1, post),
        (1, 0) if dev is None else (0, dev),
    )


# --- OSV advisories ---


def _post_or_get_json(
    url: str, what: str, deadline: float, body: dict[str, object] | None = None
) -> object:
    """One JSON request with the per-request timeout and the run's overall bound."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise GateError(f"ran out of time reading {what}")
    if urllib.parse.urlparse(url).scheme not in {"http", "https"}:
        raise GateError(f"{url} is not an http(s) URL.")
    request = urllib.request.Request(  # noqa: S310  # scheme checked above
        url,
        data=None if body is None else json.dumps(body).encode(),
        headers={} if body is None else {"content-type": "application/json"},
        method="GET" if body is None else "POST",
    )
    try:
        with urllib.request.urlopen(  # noqa: S310
            request, timeout=min(REQUEST_TIMEOUT_SECONDS, remaining)
        ) as response:
            return json.load(response)
    except (OSError, ValueError) as cause:
        raise GateError(f"could not read {what}: {cause}") from cause


def _is_object(value: object) -> bool:
    return isinstance(value, dict)


def _check_record(record: dict, malformed: str) -> bool:
    """Validate a record's ``affected`` and ``withdrawn``; True when withdrawn."""
    affected = record.get("affected")
    if "affected" in record and (
        not isinstance(affected, list) or not all(_is_object(a) for a in affected)
    ):
        raise GateError(f"{malformed}: {record['id']} has a malformed affected list")
    if "withdrawn" in record:
        if not isinstance(record["withdrawn"], str):
            raise GateError(
                f"{malformed}: {record['id']} has a malformed withdrawn time"
            )
        return True
    return False


def fetch_advisories(
    advisory_api: str, name: str, version: str, deadline: float, complete: bool
) -> list[dict]:
    """Active OSV records against one exact version, withdrawn ones left out.

    The answer is validated as the documented envelope; any other shape, a bad
    continuation token or more pages than ``MAX_ADVISORY_PAGES`` raises, so a
    broken or partial source can never read as "no advisories". With
    ``complete``, a record without ``affected`` is replaced by its
    ``/v1/vulns/{id}`` record, which is validated the same way and whose own
    withdrawal status decides.
    """
    what = f"advisories for {name}=={version}"
    malformed = f"{advisory_api} sent a malformed answer for {what}"
    records: list[dict] = []
    page_token: str | None = None
    for _ in range(MAX_ADVISORY_PAGES):
        query: dict[str, object] = {
            "version": version,
            "package": {"name": normalize(name), "ecosystem": OSV_ECOSYSTEM},
        }
        if page_token is not None:
            query["page_token"] = page_token
        document = _post_or_get_json(f"{advisory_api}/v1/query", what, deadline, query)
        if not isinstance(document, dict):
            raise GateError(f"{malformed}: the body is not an object")
        vulns = document.get("vulns")
        if "vulns" in document and not isinstance(vulns, list):
            raise GateError(f"{malformed}: vulns is not an array")
        for vuln in vulns or []:
            if (
                not isinstance(vuln, dict)
                or not isinstance(vuln.get("id"), str)
                or not vuln["id"]
            ):
                raise GateError(f"{malformed}: an advisory has no string id")
            records.append(vuln)
        if "next_page_token" not in document:
            active: list[dict] = []
            for record in records:
                if _check_record(record, malformed):
                    continue
                if "affected" in record or not complete:
                    active.append(record)
                    continue
                detail = _post_or_get_json(
                    f"{advisory_api}/v1/vulns/{urllib.parse.quote(record['id'], safe='')}",
                    f"advisory {record['id']}",
                    deadline,
                )
                if not isinstance(detail, dict) or detail.get("id") != record["id"]:
                    raise GateError(
                        f"{advisory_api} sent a malformed record for advisory {record['id']}"
                    )
                if "affected" not in detail:
                    raise GateError(f"{malformed}: {record['id']} has no affected list")
                if not _check_record(detail, malformed):
                    active.append(detail)
            return active
        page_token = document["next_page_token"]
        if not isinstance(page_token, str) or page_token == "":
            raise GateError(f"{malformed}: next_page_token is not a non-empty string")
    raise GateError(
        f"{advisory_api} sent more than {MAX_ADVISORY_PAGES} pages for {what}, "
        "so the list is incomplete"
    )


def _parse_events(events: object) -> list[tuple[str, tuple, str]] | None:
    """Range events as ``(kind, key, text)`` in OSV order, or None when the range
    gives no usable evidence (``last_affected``, ``limit``, an unparseable
    version, a shape other than single-key events, or no ``introduced``)."""
    if not isinstance(events, list):
        return None
    parsed: list[tuple[str, tuple, str]] = []
    for event in events:
        if not isinstance(event, dict) or len(event) != 1:
            return None
        kind, text = next(iter(event.items()))
        if kind not in {"introduced", "fixed"} or not isinstance(text, str):
            return None
        if kind == "introduced" and text == "0":
            parsed.append((kind, ZERO_KEY, text))
            continue
        key = parse_version(text)
        if key is None:
            return None
        parsed.append((kind, key, text))
    if not any(kind == "introduced" for kind, _, _ in parsed):
        return None
    return sorted(parsed, key=lambda e: (e[1], e[0] == "fixed"))


def _affected_by(events: list[tuple[str, tuple, str]], version: tuple) -> bool:
    """OSV's range evaluation: affected from an ``introduced``, clear from a ``fixed``."""
    affected = False
    for kind, key, _ in events:
        if key > version:
            break
        affected = kind == "introduced"
    return affected


def judge_advisory(
    record: dict, name: str, replaced_text: str, candidate_text: str
) -> tuple[str, str | None]:
    """What one complete record says about a replaced version and its candidate.

    Returns ``("unproven", None)`` when the record cannot settle the question,
    ``("unrelated", None)`` when every entry for this package evaluates and none
    contains the replaced version, and ``("fixed", text)`` otherwise, ``text``
    being the greatest ``fixed`` version that closes an interval containing the
    replaced version and sits at or below the candidate. A fix that closes a
    different interval proves a different transition and is not credited.
    """
    replaced = parse_version(replaced_text)
    candidate = parse_version(candidate_text)
    if replaced is None or candidate is None:
        return "unproven", None
    related = False
    closing: tuple[tuple, str] | None = None
    for affected in record.get("affected") or []:
        package = affected.get("package")
        if (
            not isinstance(package, dict)
            or not isinstance(package.get("name"), str)
            or normalize(package["name"]) != normalize(name)
            or package.get("ecosystem") != OSV_ECOSYSTEM
        ):
            continue
        listed = affected.get("versions", [])
        ranges = affected.get("ranges", [])
        if not isinstance(listed, list) or not isinstance(ranges, list):
            return "unproven", None
        # ``versions`` values compare as PEP 440 versions, the same equality
        # the ranges use; a value that does not parse cannot be compared.
        listed_keys = [parse_version(v) for v in listed]
        if any(key is None for key in listed_keys):
            return "unproven", None
        if candidate in listed_keys:
            return "unproven", None
        contains = replaced in listed_keys
        fixed_by_range = True
        intervals = False
        evaluated = False
        for range_ in ranges:
            if not isinstance(range_, dict) or range_.get("type") == "SEMVER":
                # SEMVER ordering is not PEP 440, so such a range cannot be
                # evaluated here.
                return "unproven", None
            if range_.get("type") != "ECOSYSTEM":
                # GIT carries commit hashes and names no versions; it is no evidence.
                continue
            evaluated = True
            events = _parse_events(range_.get("events"))
            if events is None:
                return "unproven", None
            if _affected_by(events, candidate):
                return "unproven", None
            if not _affected_by(events, replaced):
                continue
            contains = True
            intervals = True
            end = next((e for e in events if e[1] > replaced), None)
            if end is None or end[0] != "fixed" or end[1] > candidate:
                fixed_by_range = False
            elif closing is None or end[1] > closing[0]:
                closing = (end[1], end[2])
        # An entry for this package with no range of a supported type is settled
        # by its ``versions`` list, or is unresolved without one.
        if not evaluated and "versions" not in affected:
            return "unproven", None
        if not contains:
            continue
        related = True
        if not intervals or not fixed_by_range:
            return "unproven", None
    if not related:
        return "unrelated", None
    if closing is None:
        return "unproven", None
    return "fixed", closing[1]


# --- Admission inside the window ---

_ARTIFACT = tuple[str, frozenset[str]]


def _artifact(requirement: Requirement) -> _ARTIFACT:
    return (requirement.version, requirement.hashes)


def judge_young(
    requirement: Requirement,
    base: list[Requirement] | None,
    current: list[Requirement],
    advisory_api: str,
    deadline: float,
) -> tuple[str, object]:
    """Judge one young pin inside one lockfile against that lockfile's own base.

    Returns ``("unchanged", None)``, ``("fix", (replaced, fixes))`` with
    ``fixes`` mapping advisory id to its covering fixed version,
    ``("refuse", None)``, or ``("unconfirmed", reason)`` when the advisory source
    could not say.
    """
    key = normalize(requirement.name)
    if base is None:
        return "refuse", None
    held = [entry for entry in base if normalize(entry.name) == key]
    if any(_artifact(entry) == _artifact(requirement) for entry in held):
        return "unchanged", None
    if parse_version(requirement.version) is None:
        return "refuse", None
    still = {_artifact(e) for e in current if normalize(e.name) == key}
    replaced = sorted(
        {e.version for e in held if _artifact(e) not in still} - {requirement.version}
    )
    if not replaced or any(parse_version(v) is None for v in replaced):
        return "refuse", None
    try:
        fixes: dict[str, str] = {}
        for version in replaced:
            for record in fetch_advisories(
                advisory_api, requirement.name, version, deadline, True
            ):
                verdict, fixed = judge_advisory(
                    record, requirement.name, version, requirement.version
                )
                if verdict == "unrelated":
                    continue
                if verdict == "unproven" or fixed is None:
                    return "refuse", None
                fixes[record["id"]] = fixed
        if not fixes:
            return "refuse", None
        if fetch_advisories(
            advisory_api, requirement.name, requirement.version, deadline, False
        ):
            return "refuse", None
        return "fix", (replaced, fixes)
    except GateError as error:
        return (
            "unconfirmed",
            f"the advisory source could not confirm a security fix: {error}",
        )


def admit_young(
    young: list[tuple[Requirement, datetime]],
    by_source: dict[Path, list[Requirement]],
    base_ref: str | None,
    advisory_api: str,
    deadline: float,
    days: float,
) -> tuple[list[str], list[str], list[str], int]:
    """Judge each young version, in each lockfile that holds it, against that
    lockfile's own base. It is admitted only when every one of them admits it.

    Returns (offender lines, unconfirmed lines, fix lines, count already on the base).
    """
    offenders: list[str] = []
    unconfirmed: list[str] = []
    fixes: list[str] = []
    already_locked = 0
    bases: dict[Path, list[Requirement] | None] = {}
    warned = False
    for requirement, uploaded in young:
        label = f"{requirement.name}=={requirement.version}"
        offender = (
            f"  {label} uploaded {uploaded.isoformat()}, "
            f"clears {(uploaded + timedelta(days=days)).isoformat()}"
        )
        verdicts: list[tuple[str, object]] = []
        for source in dict.fromkeys(requirement.sources):
            if source not in bases:
                bases[source] = read_base_lockfile(source, base_ref)
                if bases[source] is None and not warned:
                    warned = True
                    print(
                        "Dependency quarantine: the base lockfile could not be read, "
                        "so no security fix or unchanged version is admitted.",
                        file=sys.stderr,
                    )
            # Each lockfile is judged on its own record of this pin.
            own = next(
                e
                for e in by_source[source]
                if normalize(e.name) == normalize(requirement.name)
                and e.version == requirement.version
            )
            verdict = judge_young(
                own, bases[source], by_source[source], advisory_api, deadline
            )
            verdicts.append(verdict)
            if verdict[0] in {"refuse", "unconfirmed"}:
                break
        refused = next((v for v in verdicts if v[0] == "refuse"), None)
        pending = next((v for v in verdicts if v[0] == "unconfirmed"), None)
        if refused is not None:
            offenders.append(offender)
        elif pending is not None:
            unconfirmed.append(f"{label}: {pending[1]}")
        elif all(v[0] == "unchanged" for v in verdicts):
            already_locked += 1
        else:
            for kind, detail in verdicts:
                if kind != "fix":
                    continue
                replaced, covering = detail  # type: ignore[misc]
                line = (
                    f"Dependency quarantine security fix: {label} replaces "
                    f"{', '.join(replaced)}; "
                    + ", ".join(
                        f"{i} fixed in {v}" for i, v in sorted(covering.items())
                    )
                    + "."
                )
                if line not in fixes:
                    fixes.append(line)
    return offenders, unconfirmed, fixes, already_locked


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--days", default=None)
    parser.add_argument("--lockfile", action="append", type=Path, default=None)
    parser.add_argument("--registry", default=None)
    parser.add_argument("--base-ref", default=None)
    parser.add_argument("--advisory-api", default=None)
    options = parser.parse_args(argv)
    try:
        raw_days = options.days or os.environ.get(
            "EZCLASSIFY_DEPENDENCY_AGE_DAYS", str(DEFAULT_QUARANTINE_DAYS)
        )
        try:
            days = float(raw_days)
        except ValueError:
            days = -1.0
        if days < 0 or days != days:
            raise GateError(
                f'Quarantine window must be a non-negative number of days, got "{raw_days}".'
            )
        registry = (
            options.registry
            or os.environ.get("EZCLASSIFY_DEPENDENCY_AGE_REGISTRY")
            or DEFAULT_REGISTRY
        ).rstrip("/")
        advisory_api = (
            options.advisory_api
            or os.environ.get("EZCLASSIFY_DEPENDENCY_AGE_ADVISORY_API")
            or DEFAULT_ADVISORY_API
        ).rstrip("/")
        base_ref = (
            options.base_ref
            or os.environ.get("EZCLASSIFY_DEPENDENCY_AGE_BASE_REF")
            or os.environ.get("BASE_SHA")
        )
        deadline = time.monotonic() + overall_timeout_seconds()
        requirements: list[Requirement] = []
        for lockfile in options.lockfile or [DEFAULT_LOCKFILE]:
            requirements += read_requirements(lockfile)
        packages = third_party(requirements, first_party_names())
        if days == 0:
            print("Dependency quarantine window is 0 days; nothing to check.")
            return 0
        young, unconfirmed = check(packages, registry, days, deadline)
        by_source: dict[Path, list[Requirement]] = {}
        for requirement in requirements:
            for source in requirement.sources:
                by_source.setdefault(source, []).append(requirement)
        offenders, unconfirmed_fixes, fixes, already_locked = admit_young(
            young, by_source, base_ref, advisory_api, deadline, days
        )
        unconfirmed += unconfirmed_fixes
    except GateError as error:
        print(error, file=sys.stderr)
        return 1
    for line in fixes:
        print(line)
    for line in unconfirmed:
        print(f"Dependency quarantine: {line}", file=sys.stderr)
    if offenders:
        print(
            f"Dependency quarantine: {len(offenders)} third-party package(s) were "
            f"uploaded less than {days:g} day(s) ago.",
            file=sys.stderr,
        )
        print("\n".join(offenders), file=sys.stderr)
        print(
            "Wait out the window, or pin an older version, before taking these in.",
            file=sys.stderr,
        )
    if offenders or unconfirmed:
        return 1
    if fixes or already_locked:
        print(
            f"Dependency quarantine passed: {len(packages)} third-party package(s). "
            f"Admitted {len(fixes)} security fix(es) and {already_locked} package(s) "
            f"already locked unchanged on the base; every other package is older "
            f"than {days:g} day(s)."
        )
    else:
        print(
            f"Dependency quarantine passed: {len(packages)} third-party package(s) "
            f"are all older than {days:g} day(s)."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
