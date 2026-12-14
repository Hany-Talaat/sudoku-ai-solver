"""Run slow work (a solver run) off the interface thread (Phase 7).

The window must keep redrawing while BFS chews through 20,000 nodes, so every
solve runs in a worker thread and the main loop calls ``poll()`` once per frame.

Latest wins: submitting a task with a name that is already running makes the
older result obsolete, and ``poll()`` silently drops it. That is how pressing
Solve twice, or choosing a new puzzle while a run is in flight, stays safe.
``synchronous=True`` runs the work inline (used by tests and the screenshot
tool), with exactly the same result flow.
"""
from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional


@dataclass
class TaskResult:
    name: str
    value: Any = None
    error: Optional[BaseException] = None


class TaskRunner:
    def __init__(self, synchronous: bool = False) -> None:
        self.synchronous = synchronous
        self._tokens: Dict[str, int] = {}
        self._done: Dict[str, int] = {}
        self._queue: "queue.Queue[tuple[int, TaskResult]]" = queue.Queue()
        self._lock = threading.Lock()

    def submit(self, name: str, fn: Callable[..., Any], *args, **kwargs) -> int:
        with self._lock:
            token = self._tokens.get(name, 0) + 1
            self._tokens[name] = token

        def work() -> None:
            try:
                result = TaskResult(name, value=fn(*args, **kwargs))
            except BaseException as exc:  # reported to the UI, never lost
                result = TaskResult(name, error=exc)
            self._queue.put((token, result))

        if self.synchronous:
            work()
        else:
            threading.Thread(target=work, name=f"task-{name}", daemon=True).start()
        return token

    def cancel(self, name: str) -> None:
        """Make the running task of this name obsolete (its result is dropped)."""
        with self._lock:
            self._tokens[name] = self._tokens.get(name, 0) + 1
            self._done[name] = self._tokens[name]      # nothing current is running

    def busy(self, name: str) -> bool:
        with self._lock:
            return self._done.get(name, 0) < self._tokens.get(name, 0)

    def poll(self) -> List[TaskResult]:
        """Finished, still-current results since the last call."""
        out: List[TaskResult] = []
        while True:
            try:
                token, result = self._queue.get_nowait()
            except queue.Empty:
                break
            with self._lock:
                self._done[result.name] = max(self._done.get(result.name, 0), token)
                if token == self._tokens.get(result.name):
                    out.append(result)
        return out
