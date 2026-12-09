"""The dependency quarantine gate, driven against a local stand-in registry.

scripts/check_dependency_age.py refuses third-party distributions uploaded to
PyPI inside the quarantine window. These tests run the real script as a
subprocess against an in-process HTTP server that mimics
``/pypi/<name>/<version>/json`` and OSV's ``/v1/query``, so no network is
touched. The base lockfile comes from a throwaway git repository.
"""

import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_dependency_age.py"


def _stamp(days_ago: float) -> str:
    return (datetime.now(UTC) - timedelta(days=days_ago)).isoformat()


class _Registry:
    """Serves canned PyPI JSON documents keyed by ``name/version``."""

    def __init__(self) -> None:
        self.documents: dict[str, dict] = {}
        self.statuses: dict[str, int] = {}
        self.hang: set[str] = set()
        # OSV answers keyed by ``name/version``: a list of pages, each a list of
        # advisory documents. ``advisory_raw`` overrides the body outright.
        self.advisories: dict[str, list[list[dict]]] = {}
        self.details: dict[str, object] = {}
        self.advisory_raw: bytes | None = None
        self.advisory_status = 200
        self.advisory_queries = 0
        registry = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # http.server hook name
                if self.path.startswith("/v1/vulns/"):
                    identifier = self.path.rsplit("/", 1)[1]
                    if identifier not in registry.details:
                        self.send_response(404)
                        self.end_headers()
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps(registry.details[identifier]).encode())
                    return
                parts = self.path.strip("/").split("/")
                key = f"{parts[1]}/{parts[2]}" if len(parts) == 4 else self.path
                if key in registry.hang:
                    time.sleep(5)
                status = registry.statuses.get(key)
                if status is None and key not in registry.documents:
                    status = 404
                if status is not None:
                    self.send_response(status)
                    self.end_headers()
                    return
                body = json.dumps(registry.documents[key]).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self) -> None:  # http.server hook name
                registry.advisory_queries += 1
                length = int(self.headers.get("Content-Length", "0"))
                query = json.loads(self.rfile.read(length))
                if registry.advisory_status != 200:
                    self.send_response(registry.advisory_status)
                    self.end_headers()
                    return
                key = f"{query['package']['name']}/{query['version']}"
                pages = registry.advisories.get(key, [])
                token = query.get("page_token")
                index = int(token) if token else 0
                answer: dict = {}
                if index < len(pages):
                    answer["vulns"] = pages[index]
                    if index + 1 < len(pages):
                        answer["next_page_token"] = str(index + 1)
                body = (
                    registry.advisory_raw
                    if registry.advisory_raw is not None
                    else json.dumps(answer).encode()
                )
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: object) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def publish(self, name: str, version: str, *days_ago: float) -> None:
        self.documents[f"{name}/{version}"] = {
            "urls": [{"upload_time_iso_8601": _stamp(d)} for d in days_ago]
        }


@pytest.fixture
def registry():
    stand_in = _Registry()
    yield stand_in
    stand_in.server.shutdown()
    stand_in.server.server_close()


def _run(
    registry: _Registry,
    tmp_path: Path,
    lock: str,
    *args: str,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    lockfile = tmp_path / "requirements.txt"
    lockfile.write_text(lock, encoding="utf-8")
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            f"--lockfile={lockfile}",
            f"--registry={registry.url}",
            *args,
        ],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": "/usr/bin:/bin", **(env or {})},
        timeout=60,
    )


def test_a_version_uploaded_inside_the_window_is_refused_with_its_clear_time(
    registry, tmp_path
):
    registry.publish("fresh-lib", "2.0.0", 2)
    result = _run(registry, tmp_path, "fresh-lib==2.0.0\n")
    assert result.returncode == 1
    assert "fresh-lib==2.0.0 uploaded" in result.stderr
    assert "clears" in result.stderr


def test_a_version_older_than_the_window_passes(registry, tmp_path):
    registry.publish("old-lib", "1.0.0", 30)
    result = _run(registry, tmp_path, "old-lib==1.0.0  # pinned\n")
    assert result.returncode == 0, result.stderr
    assert "passed: 1 third-party" in result.stdout


def test_the_newest_file_of_a_version_decides_its_age(registry, tmp_path):
    registry.publish("late-wheel", "1.0.0", 90, 1)
    result = _run(registry, tmp_path, "late-wheel==1.0.0\n")
    assert result.returncode == 1


def test_the_window_is_configurable(registry, tmp_path):
    registry.publish("mid-lib", "1.0.0", 10)
    assert _run(registry, tmp_path, "mid-lib==1.0.0\n").returncode == 0
    assert _run(registry, tmp_path, "mid-lib==1.0.0\n", "--days=14").returncode == 1


def test_first_party_distributions_are_exempt_without_a_registry_lookup(
    registry, tmp_path
):
    # Nothing is published to the stand-in, so any lookup would answer 404.
    # The names are the projects this repository builds, in any PEP 503 spelling.
    result = _run(
        registry,
        tmp_path,
        "ezclassify-rest-client==1.0.0\nEzClassify_Rest.Client==1.0.0\nezclassify==1.0.0\n",
    )
    assert result.returncode == 0, result.stderr
    assert "passed: 0 third-party" in result.stdout


def test_a_distribution_sharing_our_prefix_that_this_repository_does_not_build_is_checked(
    registry, tmp_path
):
    # PyPI has no namespaces: anyone can upload ezclassify-anything.
    registry.publish("ezclassify-contract", "1.0.0", 1)
    result = _run(registry, tmp_path, "ezclassify-contract==1.0.0\n")
    assert result.returncode == 1
    assert "ezclassify-contract==1.0.0 uploaded" in result.stderr


def test_the_gate_fails_closed_when_it_cannot_read_the_projects_it_builds(tmp_path):
    # A copy of the script outside this repository has no pyproject.toml beside
    # it, so it cannot tell first-party apart and must not guess.
    (tmp_path / "scripts").mkdir()
    copy = tmp_path / "scripts" / SCRIPT.name
    copy.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    lockfile = tmp_path / "requirements.txt"
    lockfile.write_text("ezclassify==1.0.0\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(copy), f"--lockfile={lockfile}"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 1
    assert "first-party project" in result.stderr


def test_a_third_party_name_that_only_starts_like_ours_is_not_exempt(
    registry, tmp_path
):
    registry.publish("ezclassifyish", "1.0.0", 1)
    assert _run(registry, tmp_path, "ezclassifyish==1.0.0\n").returncode == 1


def test_a_registry_error_fails_closed(registry, tmp_path):
    registry.statuses["broken-lib/1.0.0"] = 503
    result = _run(registry, tmp_path, "broken-lib==1.0.0\n")
    assert result.returncode == 1
    assert "broken-lib==1.0.0" in result.stderr


def test_an_unreachable_registry_fails_closed(tmp_path):
    lockfile = tmp_path / "requirements.txt"
    lockfile.write_text("any-lib==1.0.0\n", encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            f"--lockfile={lockfile}",
            "--registry=http://127.0.0.1:9",
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 1


def test_a_version_with_no_upload_time_fails_closed(registry, tmp_path):
    registry.documents["bare-lib/1.0.0"] = {"urls": []}
    result = _run(registry, tmp_path, "bare-lib==1.0.0\n")
    assert result.returncode == 1
    assert "no upload time" in result.stderr


def test_a_registry_that_never_answers_is_cut_off_by_the_overall_bound(
    registry, tmp_path
):
    registry.hang.add("slow-lib/1.0.0")
    started = time.monotonic()
    result = _run(
        registry,
        tmp_path,
        "slow-lib==1.0.0\n",
        env={"EZCLASSIFY_DEPENDENCY_AGE_OVERALL_TIMEOUT_MS": "800"},
    )
    assert result.returncode == 1
    assert time.monotonic() - started < 4


def test_a_requirement_that_is_not_pinned_fails_closed(registry, tmp_path):
    result = _run(registry, tmp_path, "loose-lib>=1.0\n")
    assert result.returncode == 1
    assert "pin it with name==version" in result.stderr


def test_every_offender_is_listed_even_when_another_package_is_unconfirmed(
    registry, tmp_path
):
    registry.publish("fresh-a", "1.0.0", 1)
    registry.statuses["broken-lib/1.0.0"] = 500
    registry.publish("fresh-b", "1.0.0", 3)
    result = _run(
        registry, tmp_path, "fresh-a==1.0.0\nbroken-lib==1.0.0\nfresh-b==1.0.0\n"
    )
    assert result.returncode == 1
    assert "fresh-a==1.0.0 uploaded" in result.stderr
    assert "fresh-b==1.0.0 uploaded" in result.stderr
    assert "broken-lib==1.0.0" in result.stderr


# --- Admission inside the window: unchanged entries and security fixes ---

_IDENTITY = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *_IDENTITY, *args],  # noqa: S607  # git from PATH
        check=True,
        capture_output=True,
    )


def _run_against_base(
    registry: _Registry,
    tmp_path: Path,
    base_lock: str | None,
    lock: str,
    *args: str,
    base_ref: str | None = "base",
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Commit ``base_lock`` to a throwaway repo, branch, commit ``lock``, run the gate."""
    repo = tmp_path / "repo"
    repo.mkdir()
    lockfile = repo / "requirements.txt"
    _git(repo, "init", "-q", "-b", "main")
    if base_lock is None:
        (repo / "other.txt").write_text("x", encoding="utf-8")
    else:
        lockfile.write_text(base_lock, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "branch", "base")
    _git(repo, "checkout", "-q", "-b", "change")
    lockfile.write_text(lock, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "change")
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            f"--lockfile={lockfile}",
            f"--registry={registry.url}",
            f"--advisory-api={registry.url}",
            *([f"--base-ref={base_ref}"] if base_ref else []),
            *args,
        ],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "GITHUB_BASE_REF": "",
            "GITHUB_EVENT_PATH": "",
            **(env or {}),
        },
        timeout=60,
    )


def _osv(
    identifier: str,
    name: str = "fixed-lib",
    *intervals: tuple[str, str | None],
    versions: list[str] | None = None,
    extra_events: list[dict] | None = None,
    **fields: object,
) -> dict:
    """An OSV record naming ``name`` on PyPI. Each interval is (introduced, fixed)."""
    events: list[dict] = []
    for introduced, fixed in intervals:
        events.append({"introduced": introduced})
        if fixed is not None:
            events.append({"fixed": fixed})
    events += extra_events or []
    entry: dict = {"package": {"name": name, "ecosystem": "PyPI"}}
    if events:
        entry["ranges"] = [{"type": "ECOSYSTEM", "events": events}]
    if versions is not None:
        entry["versions"] = versions
    return {"id": identifier, "affected": [entry], **fields}


def _fixable(registry: _Registry, name: str = "fixed-lib") -> None:
    """1.0.1 is young; 1.0.0 is affected by one advisory fixed in 1.0.1."""
    registry.publish(name, "1.0.1", 1)
    registry.advisories[f"{name}/1.0.0"] = [[_osv("GHSA-aaaa", name, ("0", "1.0.1"))]]


def _fix(registry, tmp_path, name="fixed-lib", base=None, head=None):
    return _run_against_base(
        registry,
        tmp_path,
        base or f"{name}==1.0.0\n",
        head or f"{name}==1.0.1\n",
    )


def test_a_young_version_that_closes_the_replaced_versions_interval_is_admitted(
    registry, tmp_path
):
    _fixable(registry)
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert (
        "security fix: fixed-lib==1.0.1 replaces 1.0.0; GHSA-aaaa fixed in 1.0.1"
        in result.stdout
    )
    assert "Admitted 1 security fix(es) and 0 package(s)" in result.stdout


def test_advisories_are_read_across_pages(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [],
        [_osv("GHSA-late", "fixed-lib", ("0", "1.0.1"))],
    ]
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "GHSA-late fixed in 1.0.1" in result.stdout


def test_a_replacement_for_a_version_with_no_advisory_is_refused(registry, tmp_path):
    registry.publish("fixed-lib", "1.0.1", 1)
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_the_fix_closing_the_interval_that_holds_the_replaced_version_is_credited(
    registry, tmp_path
):
    # Two intervals: 1.0.0 sits in the second one, closed by 1.0.1. The fix of
    # the first interval (0.5) is not the evidence for this transition.
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-two", "fixed-lib", ("0", "0.5"), ("0.9", "1.0.1"))]
    ]
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "GHSA-two fixed in 1.0.1" in result.stdout


def test_a_fix_that_closes_a_different_interval_is_not_credited(registry, tmp_path):
    # The candidate 1.2.0 clears 1.0.0's interval (closed at 1.1.0) but is
    # inside the later interval 1.2.0 opens.
    registry.publish("fixed-lib", "1.2.0", 1)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-gap", "fixed-lib", ("0", "1.1.0"), ("1.2.0", "1.3.0"))]
    ]
    result = _fix(registry, tmp_path, head="fixed-lib==1.2.0\n")
    assert result.returncode == 1
    assert "fixed-lib==1.2.0 uploaded" in result.stderr


def test_a_candidate_inside_another_entry_of_the_advisory_is_refused(
    registry, tmp_path
):
    _fixable(registry)
    record = _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"))
    record["affected"].append(
        {
            "package": {"name": "fixed-lib", "ecosystem": "PyPI"},
            "ranges": [
                {
                    "type": "ECOSYSTEM",
                    "events": [{"introduced": "1.0.1"}, {"fixed": "2.0.0"}],
                }
            ],
        }
    )
    registry.advisories["fixed-lib/1.0.0"] = [[record]]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_candidate_on_a_versions_list_is_refused(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"), versions=["1.0.1"])]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_an_entry_the_gate_cannot_evaluate_leaves_the_advisory_unresolved(
    registry, tmp_path
):
    _fixable(registry)
    record = _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"))
    record["affected"].append(
        {
            "package": {"name": "fixed-lib", "ecosystem": "PyPI"},
            "ranges": [{"type": "SEMVER", "events": [{"introduced": "0"}]}],
        }
    )
    registry.advisories["fixed-lib/1.0.0"] = [[record]]
    assert _fix(registry, tmp_path).returncode == 1


@pytest.mark.parametrize("range_type", ["GIT", "UNKNOWN"])
def test_a_range_that_names_no_versions_beside_a_supported_range_is_skipped(
    registry, tmp_path, range_type
):
    # The commit range sits in the same entry as the ECOSYSTEM range, which
    # alone shows the fix.
    _fixable(registry)
    record = _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"))
    record["affected"][0]["ranges"].append(
        {
            "type": range_type,
            "repo": "https://example.test/r",
            "events": [{"introduced": "0"}],
        }
    )
    registry.advisories["fixed-lib/1.0.0"] = [[record]]
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "GHSA-aaaa fixed in 1.0.1" in result.stdout


def test_an_advisory_with_only_a_commit_range_gives_no_fix_evidence(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            {
                "id": "GHSA-git",
                "affected": [
                    {
                        "package": {"name": "fixed-lib", "ecosystem": "PyPI"},
                        "ranges": [{"type": "GIT", "events": [{"introduced": "0"}]}],
                    }
                ],
            }
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def _git_only_entry(name: str = "fixed-lib", **fields: object) -> dict:
    return {
        "package": {"name": name, "ecosystem": "PyPI"},
        "ranges": [{"type": "GIT", "events": [{"introduced": "0"}]}],
        **fields,
    }


def test_a_git_only_entry_beside_another_proven_advisory_keeps_the_window(
    registry, tmp_path
):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1")),
            {"id": "GHSA-git", "affected": [_git_only_entry()]},
        ]
    ]
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_a_git_only_entry_whose_versions_omit_the_replaced_version_does_not_apply(
    registry, tmp_path
):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1")),
            {"id": "GHSA-git", "affected": [_git_only_entry(versions=["0.5"])]},
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 0


def test_a_git_only_entry_listing_the_replaced_version_gives_no_fix_evidence(
    registry, tmp_path
):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1")),
            {"id": "GHSA-git", "affected": [_git_only_entry(versions=["1.0.0"])]},
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 1


@pytest.mark.parametrize(
    "supplement", ["no-package", "other-package", "other-ecosystem"]
)
def test_a_supplemental_git_entry_for_something_else_does_not_block_a_fix(
    registry, tmp_path, supplement
):
    _fixable(registry)
    record = _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"))
    extra = _git_only_entry("someone-else")
    if supplement == "no-package":
        del extra["package"]
    elif supplement == "other-ecosystem":
        extra["package"] = {"name": "fixed-lib", "ecosystem": "npm"}
    record["affected"].append(extra)
    registry.advisories["fixed-lib/1.0.0"] = [[record]]
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "GHSA-aaaa fixed in 1.0.1" in result.stdout


def test_versions_list_membership_uses_pep_440_equality(registry, tmp_path):
    # "1.0.1.0" is the candidate 1.0.1 under PEP 440, so the entry affects it.
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"), versions=["1.0.1.0"])]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_versions_value_that_does_not_parse_is_unresolved(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1"), versions=["1.0.0", "weird"])]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_listed_replaced_version_spelled_differently_still_matches(
    registry, tmp_path
):
    # "1.0" lists the replaced 1.0.0; a list alone is no fix, so the record
    # is unresolved rather than skipped as unrelated.
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1")),
            _osv("GHSA-list", "fixed-lib", versions=["1.0"]),
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 1


@pytest.mark.parametrize(
    "line",
    [
        "--extra-index-url https://example.test/simple",
        "-i https://example.test/simple",
        "fixed-lib @ https://example.test/fixed_lib-1.0.1.whl",
    ],
)
def test_a_requirement_naming_another_index_or_url_fails_the_gate(
    registry, tmp_path, line
):
    result = _run(registry, tmp_path, f"{line}\n")
    assert result.returncode == 1


def test_a_range_with_an_unparseable_event_is_unresolved(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-aaaa", "fixed-lib", ("0", "not-a-version"))]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_an_open_interval_gives_no_fix_evidence(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-open", "fixed-lib", ("0", None))]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_last_affected_alone_gives_no_fix_evidence(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv(
                "GHSA-last",
                "fixed-lib",
                ("0", None),
                extra_events=[{"last_affected": "1.0.0"}],
            )
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_versions_list_alone_gives_no_fix_evidence(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-list", "fixed-lib", versions=["1.0.0"])]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_fix_later_than_the_candidate_is_refused(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_osv("GHSA-late", "fixed-lib", ("0", "1.0.2"))]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_an_advisory_for_another_package_or_ecosystem_does_not_count(
    registry, tmp_path
):
    _fixable(registry)
    other = _osv("GHSA-other", "someone-else", ("0", "1.0.1"))
    foreign = _osv("GHSA-npm", "fixed-lib", ("0", "1.0.1"))
    foreign["affected"][0]["package"]["ecosystem"] = "npm"
    registry.advisories["fixed-lib/1.0.0"] = [[other, foreign]]
    assert _fix(registry, tmp_path).returncode == 1


def test_an_unrelated_advisory_does_not_block_a_proven_fix(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1")),
            _osv("GHSA-old", "fixed-lib", ("0", "0.4")),
        ]
    ]
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "GHSA-aaaa fixed in 1.0.1" in result.stdout
    assert "GHSA-old" not in result.stdout


def test_every_related_advisory_needs_its_own_fix_evidence(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv("GHSA-aaaa", "fixed-lib", ("0", "1.0.1")),
            _osv("GHSA-open", "fixed-lib", ("0", None)),
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_new_version_that_still_has_an_advisory_is_refused(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.1"] = [
        [_osv("GHSA-new", "fixed-lib", ("1.0.1", "1.0.2"))]
    ]
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_a_distribution_new_to_the_lockfile_is_refused_without_an_advisory_query(
    registry, tmp_path
):
    registry.publish("newcomer", "1.0.0", 1)
    registry.publish("kept-lib", "1.0.0", 30)
    result = _run_against_base(
        registry, tmp_path, "kept-lib==1.0.0\n", "kept-lib==1.0.0\nnewcomer==1.0.0\n"
    )
    assert result.returncode == 1
    assert "newcomer==1.0.0 uploaded" in result.stderr
    assert registry.advisory_queries == 0


def test_an_unreadable_base_lockfile_refuses_a_young_version(registry, tmp_path):
    _fixable(registry)
    result = _run_against_base(registry, tmp_path, None, "fixed-lib==1.0.1\n")
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr
    assert "base lockfile could not be read" in result.stderr


def test_a_missing_base_ref_refuses_a_young_version(registry, tmp_path):
    _fixable(registry)
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n", base_ref=None
    )
    assert result.returncode == 1


def test_a_base_ref_that_does_not_exist_refuses_a_young_version(registry, tmp_path):
    _fixable(registry)
    result = _run_against_base(
        registry,
        tmp_path,
        "fixed-lib==1.0.0\n",
        "fixed-lib==1.0.1\n",
        base_ref="no-such-ref",
    )
    assert result.returncode == 1


def test_a_base_ref_with_no_merge_base_refuses_a_young_version(registry, tmp_path):
    # An unrelated history holding the old pin is not this change's base.
    _fixable(registry)
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "requirements.txt").write_text("fixed-lib==1.0.1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "head")
    _git(repo, "checkout", "-q", "--orphan", "base")
    (repo / "requirements.txt").write_text("fixed-lib==1.0.0\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "unrelated")
    _git(repo, "checkout", "-q", "main")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            f"--lockfile={repo / 'requirements.txt'}",
            f"--registry={registry.url}",
            f"--advisory-api={registry.url}",
            "--base-ref=base",
        ],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        timeout=60,
    )
    assert result.returncode == 1
    assert "base lockfile could not be read" in result.stderr
    assert "security fix:" not in result.stdout


def test_only_the_same_lockfiles_base_supplies_replaced_versions(registry, tmp_path):
    # The base holds 1.0.0 in other.txt, not in requirements.txt: not comparable.
    _fixable(registry)
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "other.txt").write_text("fixed-lib==1.0.0\n", encoding="utf-8")
    (repo / "requirements.txt").write_text("unrelated==1.0.0\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(repo, "branch", "base")
    (repo / "requirements.txt").write_text("fixed-lib==1.0.1\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "change")
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            f"--lockfile={repo / 'requirements.txt'}",
            f"--registry={registry.url}",
            f"--advisory-api={registry.url}",
            "--base-ref=base",
        ],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        timeout=60,
    )
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_a_withdrawn_advisory_does_not_make_a_fix(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [
        [
            _osv(
                "GHSA-gone",
                "fixed-lib",
                ("0", "1.0.1"),
                withdrawn="2026-01-01T00:00:00Z",
            )
        ]
    ]
    assert _fix(registry, tmp_path).returncode == 1


def test_a_withdrawn_advisory_on_the_new_version_does_not_block_a_fix(
    registry, tmp_path
):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.1"] = [
        [_osv("GHSA-gone", "fixed-lib", ("0", "2"), withdrawn="2026-01-01T00:00:00Z")]
    ]
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr


def test_a_record_without_affected_is_completed_from_its_detail(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [[{"id": "GHSA-detail"}]]
    registry.details["GHSA-detail"] = _osv("GHSA-detail", "fixed-lib", ("0", "1.0.1"))
    result = _fix(registry, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "GHSA-detail fixed in 1.0.1" in result.stdout


def test_a_withdrawn_detail_is_dropped(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [[{"id": "GHSA-detail"}]]
    registry.details["GHSA-detail"] = _osv(
        "GHSA-detail", "fixed-lib", ("0", "1.0.1"), withdrawn="2026-01-01T00:00:00Z"
    )
    assert _fix(registry, tmp_path).returncode == 1


def test_a_detail_for_another_id_fails_closed(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [[{"id": "GHSA-detail"}]]
    registry.details["GHSA-detail"] = _osv("GHSA-other", "fixed-lib", ("0", "1.0.1"))
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "could not confirm a security fix" in result.stderr


def test_a_detail_with_a_malformed_affected_list_fails_closed(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [[{"id": "GHSA-detail"}]]
    registry.details["GHSA-detail"] = {"id": "GHSA-detail", "affected": "all"}
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "could not confirm a security fix" in result.stderr


def test_a_detail_that_is_missing_fails_closed(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [[{"id": "GHSA-gone"}]]
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "could not confirm a security fix" in result.stderr


def test_an_advisory_source_that_is_down_fails_closed_naming_the_package(
    registry, tmp_path
):
    _fixable(registry)
    registry.advisory_status = 503
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "fixed-lib==1.0.1" in result.stderr
    assert "the advisory source could not confirm a security fix" in result.stderr


@pytest.mark.parametrize(
    "body",
    [
        b'"a string"',
        b'{"vulns": "none"}',
        b'{"vulns": [{"summary": "no id"}]}',
        b'{"vulns": [{"id": "X", "affected": "all"}]}',
        b'{"vulns": [{"id": "X", "withdrawn": 5}]}',
        b'{"vulns": [], "next_page_token": ""}',
        b'{"vulns": [], "next_page_token": 7}',
        b'{"vulns": null}',
        b'{"vulns": [{"id": "X", "affected": null}]}',
        b'{"vulns": [], "next_page_token": null}',
    ],
)
def test_a_malformed_advisory_answer_fails_closed(registry, tmp_path, body):
    _fixable(registry)
    registry.advisory_raw = body
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "the advisory source could not confirm a security fix" in result.stderr


def test_reaching_the_page_limit_fails_closed(registry, tmp_path):
    _fixable(registry)
    registry.advisories["fixed-lib/1.0.0"] = [[] for _ in range(11)]
    result = _fix(registry, tmp_path)
    assert result.returncode == 1
    assert "could not confirm a security fix" in result.stderr


def test_an_unchanged_young_entry_is_admitted_without_an_advisory_query(
    registry, tmp_path
):
    registry.publish("held-lib", "1.0.0", 1)
    result = _run_against_base(
        registry, tmp_path, "held-lib==1.0.0\n", "held-lib==1.0.0\n"
    )
    assert result.returncode == 0, result.stderr
    assert "0 security fix(es) and 1 package(s) already locked" in result.stdout
    assert registry.advisory_queries == 0


def test_the_same_version_with_different_hashes_is_not_the_same_entry(
    registry, tmp_path
):
    registry.publish("held-lib", "1.0.0", 1)
    result = _run_against_base(
        registry,
        tmp_path,
        "held-lib==1.0.0 --hash=sha256:aaaa\n",
        "held-lib==1.0.0 --hash=sha256:bbbb\n",
    )
    assert result.returncode == 1
    assert "held-lib==1.0.0 uploaded" in result.stderr


def test_the_same_version_with_the_same_hashes_is_admitted(registry, tmp_path):
    registry.publish("held-lib", "1.0.0", 1)
    lock = "held-lib==1.0.0 \\\n    --hash=sha256:aaaa \\\n    --hash=sha256:bbbb\n"
    result = _run_against_base(registry, tmp_path, lock, lock)
    assert result.returncode == 0, result.stderr
    assert "1 package(s) already locked" in result.stdout


def test_a_version_old_enough_never_asks_the_advisory_source(registry, tmp_path):
    registry.publish("old-lib", "1.0.1", 30)
    registry.advisory_status = 500
    result = _run_against_base(
        registry, tmp_path, "old-lib==1.0.0\n", "old-lib==1.0.1\n"
    )
    assert result.returncode == 0, result.stderr
    assert registry.advisory_queries == 0


def test_a_version_that_is_not_pep_440_is_refused_even_with_an_advisory(
    registry, tmp_path
):
    registry.publish("odd-lib", "1.0.1+local", 1)
    registry.advisories["odd-lib/1.0.0"] = [
        [_osv("GHSA-odd", "odd-lib", ("0", "1.0.1"))]
    ]
    result = _run_against_base(
        registry, tmp_path, "odd-lib==1.0.0\n", "odd-lib==1.0.1+local\n"
    )
    assert result.returncode == 1


# --- Version ordering (PEP 440 subset) ---


def _gate():
    """The gate script imported once under its own name, registered in
    ``sys.modules`` before it runs, as the import system does (dataclasses looks
    its defining module up there)."""
    name = "check_dependency_age"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        del sys.modules[name]
        raise
    return module


@pytest.mark.parametrize(
    "ordered",
    [
        ["1.0.dev1", "1.0a1", "1.0a2", "1.0b1", "1.0rc1", "1.0", "1.0.post1", "1.0.1"],
        ["0.9", "1!0.1"],
        ["1.0.dev1", "1.0.post1.dev1", "1.0.post1"],
        ["1.9", "1.10"],
    ],
)
def test_versions_sort_in_pep_440_order(ordered):
    parse = _gate().parse_version
    keys = [parse(v) for v in ordered]
    assert keys == sorted(keys)
    assert len(set(keys)) == len(keys)


def test_equivalent_spellings_of_a_version_compare_equal():
    parse = _gate().parse_version
    assert parse("1.0") == parse("1.0.0") == parse("v1.0")
    assert parse("1.0-alpha.1") == parse("1.0a1")
    assert parse("1.0-1") == parse("1.0.post1")


@pytest.mark.parametrize("text", ["1.0+local", "latest", "", "1..0", "1.0.beta-x"])
def test_text_that_is_not_a_pep_440_version_does_not_parse(text):
    assert _gate().parse_version(text) is None


# --- Base discovery from the CI event file, with no base ref given ---


def _git_out(directory: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(directory), *_IDENTITY, *args],  # noqa: S607  # git from PATH
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _shallow_clone(tmp_path: Path, base: str, head: str) -> tuple[Path, str]:
    """A depth-1 clone, as actions/checkout leaves one, whose origin has since
    gained a base commit the clone does not hold. The clone's own head commit
    locks ``head``. Returns the clone's lockfile and the base commit's sha."""
    origin = tmp_path / "origin"
    origin.mkdir()
    _git_out(origin, "init", "-q", "-b", "main")
    _git_out(origin, "commit", "-q", "--allow-empty", "-m", "initial")
    clone = tmp_path / "clone"
    subprocess.run(
        ["git", "clone", "-q", "--depth=1", f"file://{origin}", str(clone)],  # noqa: S607
        check=True,
        capture_output=True,
    )
    (origin / "requirements.txt").write_text(base, encoding="utf-8")
    _git_out(origin, "add", "-A")
    _git_out(origin, "commit", "-q", "-m", "base")
    (clone / "requirements.txt").write_text(head, encoding="utf-8")
    _git_out(clone, "add", "-A")
    _git_out(clone, "commit", "-q", "-m", "head")
    return clone / "requirements.txt", _git_out(origin, "rev-parse", "HEAD")


def _run_in_clone(
    registry: _Registry, lockfile: Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            f"--lockfile={lockfile}",
            f"--registry={registry.url}",
            f"--advisory-api={registry.url}",
        ],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "GITHUB_BASE_REF": "",
            "GITHUB_EVENT_PATH": "",
            **env,
        },
        timeout=60,
    )


def _ci_fixture(registry: _Registry, tmp_path: Path) -> tuple[Path, str]:
    _fixable(registry, "ci-lib")
    return _shallow_clone(tmp_path, "ci-lib==1.0.0\n", "ci-lib==1.0.1\n")


def _event(tmp_path: Path, **event: object) -> str:
    file = tmp_path / "event.json"
    file.write_text(json.dumps(event), encoding="utf-8")
    return str(file)


def test_a_pull_request_run_compares_the_event_base_sha(registry, tmp_path):
    lockfile, base_sha = _ci_fixture(registry, tmp_path)
    event = _event(tmp_path, pull_request={"base": {"sha": base_sha}})
    result = _run_in_clone(registry, lockfile, {"GITHUB_EVENT_PATH": event})
    assert result.returncode == 0, result.stderr
    assert "security fix: ci-lib==1.0.1" in result.stdout


def test_a_push_run_compares_the_before_commit_of_its_event_file(registry, tmp_path):
    lockfile, base_sha = _ci_fixture(registry, tmp_path)
    result = _run_in_clone(
        registry, lockfile, {"GITHUB_EVENT_PATH": _event(tmp_path, before=base_sha)}
    )
    assert result.returncode == 0, result.stderr
    assert "security fix: ci-lib==1.0.1" in result.stdout


def test_the_event_sha_is_compared_even_after_the_base_branch_advances(
    registry, tmp_path
):
    lockfile, base_sha = _ci_fixture(registry, tmp_path)
    origin = tmp_path / "origin"
    (origin / "requirements.txt").write_text("ci-lib==1.0.0.post9\n", encoding="utf-8")
    _git_out(origin, "add", "-A")
    _git_out(origin, "commit", "-q", "-m", "advance")
    event = _event(tmp_path, pull_request={"base": {"sha": base_sha}})
    result = _run_in_clone(
        registry,
        lockfile,
        {"GITHUB_EVENT_PATH": event, "GITHUB_BASE_REF": "main"},
    )
    assert result.returncode == 0, result.stderr
    assert "ci-lib==1.0.1 replaces 1.0.0;" in result.stdout


def test_an_all_zero_before_is_ignored_and_the_base_is_reported_unreadable(
    registry, tmp_path
):
    lockfile, _ = _ci_fixture(registry, tmp_path)
    result = _run_in_clone(
        registry, lockfile, {"GITHUB_EVENT_PATH": _event(tmp_path, before="0" * 40)}
    )
    assert result.returncode == 1
    assert "ci-lib==1.0.1" in result.stderr
    assert "base lockfile could not be read" in result.stderr


def test_a_malformed_event_sha_is_ignored(registry, tmp_path):
    lockfile, _ = _ci_fixture(registry, tmp_path)
    result = _run_in_clone(
        registry, lockfile, {"GITHUB_EVENT_PATH": _event(tmp_path, before="main")}
    )
    assert result.returncode == 1
    assert "base lockfile could not be read" in result.stderr


def test_a_pull_request_event_never_falls_back_to_before(registry, tmp_path):
    # A synchronize event's ``before`` is the old head of the pull request,
    # not its base.
    lockfile, base_sha = _ci_fixture(registry, tmp_path)
    event = _event(tmp_path, pull_request={"base": None}, before=base_sha)
    result = _run_in_clone(registry, lockfile, {"GITHUB_EVENT_PATH": event})
    assert result.returncode == 1
    assert "base lockfile could not be read" in result.stderr


def test_a_base_sha_that_cannot_be_fetched_refuses_and_admits_nothing(
    registry, tmp_path
):
    lockfile, _ = _ci_fixture(registry, tmp_path)
    event = _event(tmp_path, pull_request={"base": {"sha": "1" * 40}})
    result = _run_in_clone(registry, lockfile, {"GITHUB_EVENT_PATH": event})
    assert result.returncode == 1
    assert "ci-lib==1.0.1" in result.stderr
    assert "base lockfile could not be read" in result.stderr
    assert "security fix:" not in result.stdout
