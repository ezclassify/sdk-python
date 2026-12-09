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
window that the base lockfile already holds is not entering in this change and
is admitted without an advisory query. The base lockfile is the same file at
the merge base of HEAD and the base ref (``--base-ref``; the ref's own tip
when a shallow history has no merge base). With no base ref given, a GitHub
Actions run finds its own: ``GITHUB_BASE_REF`` for a pull request, the ``before``
commit of ``GITHUB_EVENT_PATH`` for a push, fetched alone at depth 1 when the
checkout does not hold it and compared as its tip. The entry is the same when the version matches and the
recorded hashes match; a lockfile that records no hashes identifies a version
by its pin alone, and a file that gains or loses hashes is not the same entry.

A version inside the window is otherwise admitted when it is a security fix for
the version it replaces. The replaced versions are the ones the base locks for
that distribution and this lockfile no longer does. OSV is asked about the
replaced versions and the new one; the new version is admitted when the old
ones carry at least one advisory and the new one carries none. Withdrawn
advisories are ignored, and OSV is asked only about versions inside the window.
Each admitted fix is printed with the old and new versions and the advisory ids.

The gate fails closed. A registry that cannot be read, a version with no
upload time, a requirement that is not pinned with ``==`` and a run that
exceeds its overall time bound each fail it, and every offender is listed with
the time it clears the window. A new distribution, an unreadable base lockfile,
a missing base ref and an advisory source that cannot answer leave a young
version refused.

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

    Found from the GitHub Actions environment. A pull request run names its
    target branch in ``GITHUB_BASE_REF``; a push run carries the previous tip as
    ``before`` in the event file, which is all zeros for a new branch. The
    default shallow checkout holds neither commit, so it is fetched alone, at
    depth 1.
    """
    try:
        branch = os.environ.get("GITHUB_BASE_REF")
        if branch:
            _git(directory, "fetch", "--no-tags", "--depth=1", "origin", branch)
            return _git(directory, "rev-parse", "FETCH_HEAD^{commit}").strip()
        event_path = os.environ.get("GITHUB_EVENT_PATH")
        if not event_path:
            return None
        event = json.loads(Path(event_path).read_text(encoding="utf-8"))
        before = event.get("before") if isinstance(event, dict) else None
        if not isinstance(before, str) or not re.fullmatch(r"[0-9a-f]{40,64}", before):
            return None
        if set(before) == {"0"}:
            return None
        try:
            _git(directory, "cat-file", "-e", f"{before}^{{commit}}")
        except subprocess.CalledProcessError:
            _git(directory, "fetch", "--no-tags", "--depth=1", "origin", before)
        return before
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def resolve_base_commit(directory: Path, base_ref: str | None) -> str | None:
    """The commit whose lockfile is the base, or None.

    For a given ref, the merge base with HEAD, or the ref's own tip when a
    shallow history has no merge base. With no ref, whatever
    ``discover_base_commit`` finds, compared as its tip because a shallow clone
    cannot compute a merge base.
    """
    try:
        if not base_ref:
            return discover_base_commit(directory)
        try:
            return _git(directory, "merge-base", "HEAD", base_ref).strip()
        except subprocess.CalledProcessError:
            return _git(directory, "rev-parse", f"{base_ref}^{{commit}}").strip()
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


def fetch_advisory_ids(
    advisory_api: str, name: str, version: str, deadline: float
) -> set[str]:
    """Ids of the advisories OSV records against one exact version, withdrawn ones
    left out. An answer that is not the documented shape raises, so a broken
    source can never read as "no advisories"."""
    what = f"advisories for {name}=={version}"
    url = f"{advisory_api}/v1/query"
    if urllib.parse.urlparse(url).scheme not in {"http", "https"}:
        raise GateError(f"Advisory source {advisory_api} is not an http(s) URL.")
    ids: set[str] = set()
    page_token: str | None = None
    for _ in range(MAX_ADVISORY_PAGES):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise GateError(f"ran out of time reading {what}")
        query: dict[str, object] = {
            "version": version,
            "package": {"name": normalize(name), "ecosystem": OSV_ECOSYSTEM},
        }
        if page_token is not None:
            query["page_token"] = page_token
        request = urllib.request.Request(  # noqa: S310  # scheme checked above
            url,
            data=json.dumps(query).encode(),
            headers={"content-type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(  # noqa: S310
                request, timeout=min(REQUEST_TIMEOUT_SECONDS, remaining)
            ) as response:
                document = json.load(response)
        except (OSError, ValueError) as cause:
            raise GateError(f"could not read {what}: {cause}") from cause
        vulns = document.get("vulns", []) if isinstance(document, dict) else None
        if not isinstance(vulns, list):
            raise GateError(f"{advisory_api} sent a malformed answer for {what}")
        for vuln in vulns:
            vuln_id = vuln.get("id") if isinstance(vuln, dict) else None
            if not isinstance(vuln_id, str):
                raise GateError(
                    f"{advisory_api} sent an advisory without an id for {what}"
                )
            if "withdrawn" not in vuln:
                ids.add(vuln_id)
        page_token = document.get("next_page_token")
        if not isinstance(page_token, str) or page_token == "":
            return ids
    raise GateError(
        f"{advisory_api} sent more than {MAX_ADVISORY_PAGES} pages for {what}"
    )


def admit_young(
    young: list[tuple[Requirement, datetime]],
    current: dict[str, set[str]],
    base_ref: str | None,
    advisory_api: str,
    deadline: float,
    days: float,
) -> tuple[list[str], list[str], list[str], int]:
    """Judge each young version against the base lockfile.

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
        key = normalize(requirement.name)
        offender = (
            f"  {label} uploaded {uploaded.isoformat()}, "
            f"clears {(uploaded + timedelta(days=days)).isoformat()}"
        )
        # Every lockfile that holds this pin must have a readable base.
        base_entries: list[Requirement] | None = []
        for source in requirement.sources:
            if source not in bases:
                bases[source] = read_base_lockfile(source, base_ref)
            if bases[source] is None:
                if not warned:
                    warned = True
                    print(
                        "Dependency quarantine: the base lockfile could not be read, "
                        "so no security fix or unchanged version is admitted.",
                        file=sys.stderr,
                    )
                base_entries = None
                break
            base_entries += [
                entry for entry in bases[source] or [] if normalize(entry.name) == key
            ]
        if base_entries is None:
            offenders.append(offender)
            continue
        if any(
            entry.version == requirement.version and entry.hashes == requirement.hashes
            for entry in base_entries
        ):
            already_locked += 1
            continue
        replaced = sorted({e.version for e in base_entries} - current.get(key, set()))
        if not replaced:
            offenders.append(offender)
            continue
        try:
            cleared: set[str] = set()
            for version in replaced:
                cleared |= fetch_advisory_ids(
                    advisory_api, requirement.name, version, deadline
                )
            if not cleared or fetch_advisory_ids(
                advisory_api, requirement.name, requirement.version, deadline
            ):
                offenders.append(offender)
                continue
        except GateError as error:
            unconfirmed.append(
                f"{label}: the advisory source could not confirm a security fix: {error}"
            )
            continue
        fixes.append(
            f"Dependency quarantine security fix: {label} replaces "
            f"{', '.join(replaced)} and clears {', '.join(sorted(cleared))}."
        )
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
        current: dict[str, set[str]] = {}
        for requirement in requirements:
            current.setdefault(normalize(requirement.name), set()).add(
                requirement.version
            )
        offenders, unconfirmed_fixes, fixes, already_locked = admit_young(
            young, current, base_ref, advisory_api, deadline, days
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
