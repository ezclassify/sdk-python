"""Response-cache lifetime, concurrency, generations and failure behavior."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event, Timer

import pytest

from ezclassify_rest_client import RequestTimeoutError, _response_cache

JOIN = 2.0


def test_pending_call_stays_shared_even_after_ttl_elapses(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(_response_cache, "monotonic", lambda: clock[0])
    cache = _response_cache.ResponseCache()
    started = Event()
    release = Event()
    calls = [0]

    def load(_ticket):
        calls[0] += 1
        started.set()
        assert release.wait(2)
        return "answer"

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(cache.get, "same", 0.1, load, JOIN)
        assert started.wait(2)
        clock[0] += 1.0
        second = executor.submit(cache.get, "same", 0.1, load, JOIN)
        timer = Timer(0.05, release.set)
        timer.start()
        assert first.result(timeout=2) == "answer"
        assert second.result(timeout=2) == "answer"
        timer.join()
    assert calls[0] == 1
    clock[0] += 0.05
    assert cache.get("same", 0.1, load, JOIN) == "answer"
    assert calls[0] == 1


def test_expiry_starts_after_success(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(_response_cache, "monotonic", lambda: clock[0])
    cache = _response_cache.ResponseCache()
    calls = [0]

    def load(_ticket):
        calls[0] += 1
        clock[0] += 20.0
        return calls[0]

    assert cache.get("same", 10.0, load, JOIN) == 1
    clock[0] += 9.0
    assert cache.get("same", 10.0, load, JOIN) == 1
    clock[0] += 2.0
    assert cache.get("same", 10.0, load, JOIN) == 2
    assert calls[0] == 2


def test_failure_is_not_cached():
    cache = _response_cache.ResponseCache()
    calls = [0]

    def load(_ticket):
        calls[0] += 1
        if calls[0] == 1:
            raise ValueError("bad response")
        return "recovered"

    with pytest.raises(ValueError, match="bad response"):
        cache.get("same", 60.0, load, JOIN)
    assert cache.get("same", 60.0, load, JOIN) == "recovered"
    assert calls[0] == 2


def test_lru_bounds_distinct_typeahead_keys():
    cache = _response_cache.ResponseCache(max_entries=2)
    calls = [0]

    def load(_ticket):
        calls[0] += 1
        return calls[0]

    assert cache.get("a", float("inf"), load, JOIN) == 1
    assert cache.get("b", float("inf"), load, JOIN) == 2
    assert cache.get("a", float("inf"), load, JOIN) == 1
    assert cache.get("c", float("inf"), load, JOIN) == 3
    assert cache.get("b", float("inf"), load, JOIN) == 4


def test_waiting_counts_callers_joined_to_a_pending_entry():
    cache = _response_cache.ResponseCache()
    started = Event()
    release = Event()

    def load(_ticket):
        started.set()
        assert release.wait(2)
        return "answer"

    with ThreadPoolExecutor(max_workers=3) as executor:
        owner = executor.submit(cache.get, "same", 60.0, load, JOIN)
        assert started.wait(2)
        assert cache.waiting() == 0
        joined = [
            executor.submit(cache.get, "same", 60.0, load, JOIN) for _ in range(2)
        ]
        deadline = Timer(2, release.set)
        deadline.start()
        while cache.waiting() < 2 and not release.is_set():
            pass
        assert cache.waiting() == 2
        release.set()
        deadline.cancel()
        assert [f.result(timeout=2) for f in [owner, *joined]] == ["answer"] * 3
    assert cache.waiting() == 0
    # A hit on a settled entry never waits, so it is not counted either.
    assert cache.get("same", 60.0, load, JOIN) == "answer"
    assert cache.waiting() == 0


def test_a_cached_read_in_flight_across_a_clear_answers_but_is_not_kept():
    cache = _response_cache.ResponseCache()
    started = Event()
    release = Event()

    def slow(_ticket):
        started.set()
        assert release.wait(2)
        return "old"

    with ThreadPoolExecutor(max_workers=1) as executor:
        pending = executor.submit(cache.get, "k", 60.0, slow, JOIN)
        assert started.wait(2)
        cache.clear()
        release.set()
        assert pending.result(timeout=2) == "old"
    assert cache.get("k", 60.0, lambda _t: "new", JOIN) == "new"


def test_a_clear_adopts_the_read_that_reported_it_and_only_that_read():
    # The reporter was sent before an earlier clear, and a newer read for the
    # same key is pending when the reporter's answer arrives. The reporter is
    # adopted by identity; the newer read was sent in the generation the
    # reporter ended, so it is not kept.
    cache = _response_cache.ResponseCache()
    reporter_started, newer_started = Event(), Event()
    release_reporter, release_newer = Event(), Event()
    tickets = {}

    def reporter(ticket):
        tickets["reporter"] = ticket
        reporter_started.set()
        assert release_reporter.wait(2)
        cache.clear(adopt=ticket)
        return "reporter"

    def newer(_ticket):
        newer_started.set()
        assert release_newer.wait(2)
        return "newer"

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(cache.get, "k", 60.0, reporter, JOIN)
        assert reporter_started.wait(2)
        cache.clear()
        second = executor.submit(cache.get, "k", 60.0, newer, JOIN)
        assert newer_started.wait(2)
        release_reporter.set()
        assert first.result(timeout=2) == "reporter"
        release_newer.set()
        assert second.result(timeout=2) == "newer"
    assert cache.get("k", 60.0, lambda _t: "fresh", JOIN) == "reporter"


def test_a_caller_joining_a_cached_read_waits_no_longer_than_its_bound():
    cache = _response_cache.ResponseCache()
    started = Event()
    release = Event()

    def stuck(_ticket):
        started.set()
        assert release.wait(5)
        return "late"

    with ThreadPoolExecutor(max_workers=1) as executor:
        owner = executor.submit(cache.get, "k", 60.0, stuck, JOIN)
        assert started.wait(2)
        with pytest.raises(RequestTimeoutError):
            cache.get("k", 60.0, stuck, 0.05)
        release.set()
        assert owner.result(timeout=2) == "late"


def test_a_held_read_is_shared_and_kept_until_dropped():
    held = _response_cache.HeldReads()
    calls = [0]

    def load(_ticket):
        calls[0] += 1
        return calls[0]

    assert held.get("k", load, JOIN) == 1
    assert held.get("k", load, JOIN) == 1
    held.drop()
    assert held.get("k", load, JOIN) == 2


def test_a_held_read_in_flight_when_dropped_answers_but_is_not_kept():
    held = _response_cache.HeldReads()
    started = Event()
    release = Event()
    calls = [0]

    def slow(_ticket):
        calls[0] += 1
        started.set()
        assert release.wait(2)
        return "old"

    with ThreadPoolExecutor(max_workers=1) as executor:
        pending = executor.submit(held.get, "k", slow, JOIN)
        assert started.wait(2)
        held.drop()
        release.set()
        assert pending.result(timeout=2) == "old"
    assert held.get("k", lambda _t: "new", JOIN) == "new"
    assert calls[0] == 1


def test_a_held_read_that_reports_the_drop_is_held_in_the_new_generation():
    held = _response_cache.HeldReads()

    def reporter(ticket):
        held.drop(adopt=ticket)
        return "reporter"

    assert held.get("k", reporter, JOIN) == "reporter"
    assert held.get("k", lambda _t: "again", JOIN) == "reporter"


def test_concurrent_first_held_reads_share_one_load():
    held = _response_cache.HeldReads()
    started = Event()
    release = Event()
    calls = [0]

    def load(_ticket):
        calls[0] += 1
        started.set()
        assert release.wait(2)
        return "answer"

    with ThreadPoolExecutor(max_workers=3) as executor:
        owner = executor.submit(held.get, "k", load, JOIN)
        assert started.wait(2)
        joined = [executor.submit(held.get, "k", load, JOIN) for _ in range(2)]
        deadline = Timer(2, release.set)
        deadline.start()
        while held.waiting() < 2 and not release.is_set():
            pass
        assert held.waiting() == 2
        release.set()
        deadline.cancel()
        assert [f.result(timeout=2) for f in [owner, *joined]] == ["answer"] * 3
    assert calls[0] == 1
    assert held.waiting() == 0


def test_a_caller_joining_a_held_read_waits_no_longer_than_its_bound():
    held = _response_cache.HeldReads()
    started = Event()
    release = Event()

    def stuck(_ticket):
        started.set()
        assert release.wait(5)
        return "late"

    with ThreadPoolExecutor(max_workers=1) as executor:
        owner = executor.submit(held.get, "k", stuck, JOIN)
        assert started.wait(2)
        with pytest.raises(RequestTimeoutError):
            held.get("k", stuck, 0.05)
        release.set()
        assert owner.result(timeout=2) == "late"


def test_a_failed_held_read_is_not_kept():
    held = _response_cache.HeldReads()

    def fail(_ticket):
        raise RuntimeError("refused")

    with pytest.raises(RuntimeError):
        held.get("k", fail, JOIN)
    assert held.get("k", lambda _t: "answer", JOIN) == "answer"
