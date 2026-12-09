"""The dependency quarantine gate, driven against a local stand-in registry.

scripts/check_dependency_age.py refuses third-party distributions uploaded to
PyPI inside the quarantine window. These tests run the real script as a
subprocess against an in-process HTTP server that mimics
``/pypi/<name>/<version>/json`` and OSV's ``/v1/query``, so no network is
touched. The base lockfile comes from a throwaway git repository.
"""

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
        self.advisory_raw: bytes | None = None
        self.advisory_status = 200
        self.advisory_queries = 0
        registry = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # http.server hook name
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


def _advisory(identifier: str, **extra: str) -> dict:
    return {"id": identifier, **extra}


def test_a_young_version_that_replaces_an_affected_one_is_admitted_as_a_security_fix(
    registry, tmp_path
):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_advisory("GHSA-aaaa"), _advisory("PYSEC-1")]
    ]
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n"
    )
    assert result.returncode == 0, result.stderr
    assert (
        "security fix: fixed-lib==1.0.1 replaces 1.0.0 and clears GHSA-aaaa, PYSEC-1"
        in result.stdout
    )
    assert "Admitted 1 security fix(es) and 0 package(s)" in result.stdout


def test_advisories_are_read_across_pages(registry, tmp_path):
    registry.publish("paged-lib", "1.0.1", 1)
    registry.advisories["paged-lib/1.0.0"] = [[], [_advisory("GHSA-late")]]
    result = _run_against_base(
        registry, tmp_path, "paged-lib==1.0.0\n", "paged-lib==1.0.1\n"
    )
    assert result.returncode == 0, result.stderr
    assert "clears GHSA-late" in result.stdout


def test_a_replacement_for_a_version_with_no_advisory_is_refused(registry, tmp_path):
    registry.publish("plain-lib", "1.0.1", 1)
    result = _run_against_base(
        registry, tmp_path, "plain-lib==1.0.0\n", "plain-lib==1.0.1\n"
    )
    assert result.returncode == 1
    assert "plain-lib==1.0.1 uploaded" in result.stderr


def test_a_new_version_that_is_still_affected_is_refused(registry, tmp_path):
    registry.publish("still-lib", "1.0.1", 1)
    registry.advisories["still-lib/1.0.0"] = [[_advisory("GHSA-old")]]
    registry.advisories["still-lib/1.0.1"] = [[_advisory("GHSA-new")]]
    result = _run_against_base(
        registry, tmp_path, "still-lib==1.0.0\n", "still-lib==1.0.1\n"
    )
    assert result.returncode == 1
    assert "still-lib==1.0.1 uploaded" in result.stderr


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
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisories["fixed-lib/1.0.0"] = [[_advisory("GHSA-aaaa")]]
    # The lockfile does not exist at the base.
    result = _run_against_base(registry, tmp_path, None, "fixed-lib==1.0.1\n")
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_a_missing_base_ref_refuses_a_young_version(registry, tmp_path):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisories["fixed-lib/1.0.0"] = [[_advisory("GHSA-aaaa")]]
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n", base_ref=None
    )
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_a_base_ref_that_does_not_exist_refuses_a_young_version(registry, tmp_path):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisories["fixed-lib/1.0.0"] = [[_advisory("GHSA-aaaa")]]
    result = _run_against_base(
        registry,
        tmp_path,
        "fixed-lib==1.0.0\n",
        "fixed-lib==1.0.1\n",
        base_ref="no-such-ref",
    )
    assert result.returncode == 1


def test_a_withdrawn_advisory_does_not_make_a_fix(registry, tmp_path):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisories["fixed-lib/1.0.0"] = [
        [_advisory("GHSA-gone", withdrawn="2026-01-01T00:00:00Z")]
    ]
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n"
    )
    assert result.returncode == 1
    assert "fixed-lib==1.0.1 uploaded" in result.stderr


def test_a_withdrawn_advisory_on_the_new_version_does_not_block_a_fix(
    registry, tmp_path
):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisories["fixed-lib/1.0.0"] = [[_advisory("GHSA-aaaa")]]
    registry.advisories["fixed-lib/1.0.1"] = [
        [_advisory("GHSA-gone", withdrawn="2026-01-01T00:00:00Z")]
    ]
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n"
    )
    assert result.returncode == 0, result.stderr


def test_an_advisory_source_that_is_down_fails_closed_naming_the_package(
    registry, tmp_path
):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisory_status = 503
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n"
    )
    assert result.returncode == 1
    assert "fixed-lib==1.0.1" in result.stderr
    assert "the advisory source could not confirm a security fix" in result.stderr


def test_a_malformed_advisory_answer_fails_closed(registry, tmp_path):
    registry.publish("fixed-lib", "1.0.1", 1)
    registry.advisory_raw = b'{"vulns": "none"}'
    result = _run_against_base(
        registry, tmp_path, "fixed-lib==1.0.0\n", "fixed-lib==1.0.1\n"
    )
    assert result.returncode == 1
    assert "the advisory source could not confirm a security fix" in result.stderr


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


# --- Base discovery from the CI environment, with no base ref given ---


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


def _fixable(registry: _Registry, tmp_path: Path) -> tuple[Path, str]:
    registry.publish("ci-lib", "1.0.1", 1)
    registry.advisories["ci-lib/1.0.0"] = [[_advisory("GHSA-ci00")]]
    return _shallow_clone(tmp_path, "ci-lib==1.0.0\n", "ci-lib==1.0.1\n")


def _event(tmp_path: Path, before: str) -> str:
    file = tmp_path / "event.json"
    file.write_text(json.dumps({"before": before}), encoding="utf-8")
    return str(file)


def test_a_pull_request_run_fetches_its_target_branch(registry, tmp_path):
    lockfile, _ = _fixable(registry, tmp_path)
    result = _run_in_clone(registry, lockfile, {"GITHUB_BASE_REF": "main"})
    assert result.returncode == 0, result.stderr
    assert "security fix: ci-lib==1.0.1" in result.stdout


def test_a_push_run_fetches_the_before_commit_of_its_event_file(registry, tmp_path):
    lockfile, base_sha = _fixable(registry, tmp_path)
    result = _run_in_clone(
        registry, lockfile, {"GITHUB_EVENT_PATH": _event(tmp_path, base_sha)}
    )
    assert result.returncode == 0, result.stderr
    assert "security fix: ci-lib==1.0.1" in result.stdout


def test_an_all_zero_before_is_ignored_and_the_base_is_reported_unreadable(
    registry, tmp_path
):
    lockfile, _ = _fixable(registry, tmp_path)
    result = _run_in_clone(
        registry, lockfile, {"GITHUB_EVENT_PATH": _event(tmp_path, "0" * 40)}
    )
    assert result.returncode == 1
    assert "ci-lib==1.0.1" in result.stderr
    assert "base lockfile could not be read" in result.stderr


def test_a_base_that_cannot_be_fetched_refuses_and_admits_nothing(registry, tmp_path):
    lockfile, _ = _fixable(registry, tmp_path)
    result = _run_in_clone(registry, lockfile, {"GITHUB_BASE_REF": "no-such-branch"})
    assert result.returncode == 1
    assert "ci-lib==1.0.1" in result.stderr
    assert "base lockfile could not be read" in result.stderr
    assert "security fix:" not in result.stdout
