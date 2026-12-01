"""The response cache and the held connection state of a Context handle.

Both stores share one rule for a composition move. Every move starts a new
generation, and an answer is installed only into the generation its request
was sent in, so a late answer can never leave an earlier composition's data
behind. The one exception is the answer that reports the move: it belongs to
the new composition, so the move adopts its pending read into the new
generation.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from threading import Event, RLock
from time import monotonic
from typing import Callable, Generic, TypeVar, cast

from .client import RequestTimeoutError

T = TypeVar("T")


@dataclass
class _Entry(Generic[T]):
    key: str
    generation: int
    ready: Event = field(default_factory=Event)
    value: T | None = None
    error: BaseException | None = None
    expires_at: float = float("inf")
    # Callers blocked on this entry while it is pending; read by tests only.
    waiters: int = 0


Ticket = _Entry[object]
"""The pending read a load runs for, handed to it so a move can adopt it."""


def _join(entry: _Entry[object], timeout: float) -> object:
    """Wait for a shared read, no longer than one request may run.

    The owner's request is bounded by the same deadline and was sent before
    this caller joined, so it settles first; the bound only keeps a caller
    from waiting on a read that can never finish.
    """
    if not entry.ready.wait(timeout):
        raise RequestTimeoutError(
            f"A shared read of {entry.key} did not finish within {timeout:g}s"
        )
    if entry.error is not None:
        raise entry.error
    return entry.value


class ResponseCache:
    """Share pending reads and retain successful responses until their TTL expires.

    A failed read is removed immediately. Eviction never cancels a request that
    another caller is already awaiting, and the TTL starts only after success.
    """

    def __init__(self, max_entries: int = 500) -> None:
        self._entries: OrderedDict[str, Ticket] = OrderedDict()
        self._generation = 0
        self._lock = RLock()
        self._max_entries = max_entries

    def get(
        self,
        key: str,
        ttl_seconds: float,
        load: Callable[[Ticket], T],
        join_timeout: float,
    ) -> T:
        """Return one validated result for every concurrent call with this key.

        ``load`` runs once per pending read and receives its ticket. A caller
        that joins a pending read waits at most ``join_timeout`` seconds.
        """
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
                entry = Ticket(key, self._generation)
                self._entries[key] = entry
                self._entries.move_to_end(key)
                while len(self._entries) > self._max_entries:
                    self._entries.popitem(last=False)
                owner = True

        if owner:
            try:
                value = load(entry)
            except BaseException as exc:
                with self._lock:
                    entry.error = exc
                    entry.ready.set()
                    if self._entries.get(key) is entry:
                        del self._entries[key]
                raise
            with self._lock:
                entry.value = value
                if entry.generation == self._generation:
                    entry.expires_at = monotonic() + ttl_seconds
                elif self._entries.get(key) is entry:
                    del self._entries[key]
                entry.ready.set()
            return value

        try:
            return cast(T, _join(entry, join_timeout))
        finally:
            if counted:
                with self._lock:
                    entry.waiters -= 1

    def waiting(self) -> int:
        """Count the callers blocked on a pending entry.

        A test hook: the conformance suite uses it to know every concurrent
        caller has joined an in-flight request before it releases the answer.
        """
        with self._lock:
            return sum(entry.waiters for entry in self._entries.values())

    def clear(self, adopt: Ticket | None = None) -> None:
        """Forget every result and start a new generation.

        ``adopt`` is the pending read whose answer reported a composition
        move; it moves into the new generation and is filed when it settles.
        Every other read still in flight answers its callers and is not kept.
        """
        with self._lock:
            self._entries.clear()
            self._generation += 1
            if adopt is not None and not adopt.ready.is_set():
                adopt.generation = self._generation
                self._entries[adopt.key] = adopt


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
        self._pending: dict[str, Ticket] = {}
        self._generation = 0
        self._lock = RLock()

    def get(self, key: str, load: Callable[[Ticket], T], join_timeout: float) -> T:
        """Return the held answer for ``key``, reading it once when absent.

        A caller that joins a read in flight waits at most ``join_timeout``
        seconds.
        """
        with self._lock:
            if key in self._values:
                return cast(T, self._values[key])
            entry = self._pending.get(key)
            owner = entry is None
            if entry is None:
                entry = Ticket(key, self._generation)
                self._pending[key] = entry
            else:
                entry.waiters += 1

        if not owner:
            try:
                return cast(T, _join(entry, join_timeout))
            finally:
                with self._lock:
                    entry.waiters -= 1

        try:
            value = load(entry)
        except BaseException as exc:
            with self._lock:
                entry.error = exc
                entry.ready.set()
                if self._pending.get(key) is entry:
                    del self._pending[key]
            raise
        with self._lock:
            if entry.generation == self._generation:
                self._values[key] = value
            entry.value = value
            entry.ready.set()
            if self._pending.get(key) is entry:
                del self._pending[key]
        return value

    def waiting(self) -> int:
        """Count the callers blocked on a pending read; a test hook."""
        with self._lock:
            return sum(entry.waiters for entry in self._pending.values())

    def drop(self, adopt: Ticket | None = None) -> None:
        """Forget every held answer and start a new generation.

        ``adopt`` is the pending read whose answer reported a composition
        move; it moves into the new generation and is held when it settles.
        No other read now in flight is kept.
        """
        with self._lock:
            self._values.clear()
            self._pending.clear()
            self._generation += 1
            if adopt is not None and not adopt.ready.is_set():
                adopt.generation = self._generation
                self._pending[adopt.key] = adopt
