"""The response cache and the held connection state of a Context handle."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from threading import Event, RLock
from time import monotonic
from typing import Callable, Generic, TypeVar, cast

T = TypeVar("T")


@dataclass
class _Entry(Generic[T]):
    ready: Event = field(default_factory=Event)
    value: T | None = None
    error: BaseException | None = None
    expires_at: float = float("inf")
    # Callers blocked on this entry while it is pending; read by tests only.
    waiters: int = 0


class ResponseCache:
    """Share pending reads and retain successful responses until their TTL expires.

    A failed read is removed immediately. Eviction never cancels a request that
    another caller is already awaiting, and the TTL starts only after success.
    """

    def __init__(self, max_entries: int = 500) -> None:
        self._entries: OrderedDict[str, _Entry[object]] = OrderedDict()
        self._lock = RLock()
        self._max_entries = max_entries

    def get(self, key: str, ttl_seconds: float, load: Callable[[], T]) -> T:
        """Return one validated result for every concurrent call with this key."""
        with self._lock:
            existing = self._entries.get(key)
            if existing is not None and (
                not existing.ready.is_set() or existing.expires_at > monotonic()
            ):
                self._entries.move_to_end(key)
                entry = existing
                owner = False
                counted = not entry.ready.is_set()
                if counted:
                    entry.waiters += 1
            else:
                counted = False
                entry = _Entry[object]()
                self._entries[key] = entry
                self._entries.move_to_end(key)
                while len(self._entries) > self._max_entries:
                    self._entries.popitem(last=False)
                owner = True

        if owner:
            try:
                value = load()
            except BaseException as exc:
                with self._lock:
                    entry.error = exc
                    entry.ready.set()
                    if self._entries.get(key) is entry:
                        del self._entries[key]
                raise
            with self._lock:
                entry.value = value
                entry.expires_at = monotonic() + ttl_seconds
                entry.ready.set()
            return value

        try:
            entry.ready.wait()
        finally:
            if counted:
                with self._lock:
                    entry.waiters -= 1
        if entry.error is not None:
            raise entry.error
        return cast(T, entry.value)

    def waiting(self) -> int:
        """Count the callers blocked on a pending entry.

        A test hook: the conformance suite uses it to know every concurrent
        caller has joined an in-flight request before it releases the answer.
        """
        with self._lock:
            return sum(entry.waiters for entry in self._entries.values())

    def clear(self, keep_key: str | None = None) -> None:
        """Forget old results while optionally retaining the response in flight."""
        with self._lock:
            keep = self._entries.get(keep_key) if keep_key is not None else None
            self._entries.clear()
            if keep is not None and keep_key is not None:
                self._entries[keep_key] = keep


class HeldReads:
    """Connection state: reads kept with no expiry until the binding's composition moves.

    The Context description and the scheme resource reads live here, apart
    from the response cache, so clearing the cache leaves them in place. One
    read is in flight per key; callers that arrive meanwhile share its answer.
    A read still in flight when :meth:`drop` runs answers its callers but is
    not kept, so what is held never mixes two compositions.
    """

    def __init__(self) -> None:
        self._values: dict[str, object] = {}
        self._pending: dict[str, _Entry[object]] = {}
        self._generation = 0
        self._lock = RLock()

    def get(self, key: str, load: Callable[[], T]) -> T:
        """Return the held answer for ``key``, reading it once when absent."""
        with self._lock:
            if key in self._values:
                return cast(T, self._values[key])
            entry = self._pending.get(key)
            owner = entry is None
            if entry is None:
                entry = _Entry[object]()
                self._pending[key] = entry
            generation = self._generation

        if not owner:
            # The owner's read is bounded by the request deadline, so this
            # wait is too.
            entry.ready.wait()
            if entry.error is not None:
                raise entry.error
            return cast(T, entry.value)

        try:
            value = load()
        except BaseException as exc:
            with self._lock:
                entry.error = exc
                entry.ready.set()
                if self._pending.get(key) is entry:
                    del self._pending[key]
            raise
        with self._lock:
            if self._generation == generation:
                self._values[key] = value
            entry.value = value
            entry.ready.set()
            if self._pending.get(key) is entry:
                del self._pending[key]
        return value

    def drop(self) -> None:
        """Forget every held answer, and keep none of the reads now in flight."""
        with self._lock:
            self._values.clear()
            self._pending.clear()
            self._generation += 1
