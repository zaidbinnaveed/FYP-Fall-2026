"""Stop training at a safe point on Ctrl+C, window close, logoff or shutdown.

* Ctrl+C / Ctrl+Break / SIGTERM / SIGHUP raise :class:`StopRequested` (a ``KeyboardInterrupt``)
  straight away, except inside :func:`critical` (a checkpoint commit): there the request is held
  and raised as soon as the commit has finished, so a checkpoint is never left half-replaced by a
  signal. The partial epoch is discarded; the run continues from the last saved epoch.
* Windows console close / logoff / shutdown cannot be refused: Windows ends the process about
  five seconds after the event. The handler marks the stop, waits (up to the limit) for the
  training loop to reach a safe point and record "interrupted at epoch N", then returns.
* A time limit (``uni-run --stop-at 15:40`` or ``--time-limit 11h15m``) stops the same way:
  between batches once the deadline has passed, and after a saved epoch when the next epoch
  (estimated from the last one) would not finish before it.
* A hard power-off cannot be caught; the atomic checkpoint writes (``checkpoint.py``) make it
  recoverable.
"""

from __future__ import annotations

import contextlib
import logging
import signal
import sys
import threading
import time
from collections.abc import Callable, Iterator
from types import FrameType
from typing import Any

logger = logging.getLogger("oscc_ml.train")

# Windows console control events (wincon.h)
CTRL_C_EVENT, CTRL_BREAK_EVENT, CTRL_CLOSE_EVENT = 0, 1, 2
CTRL_LOGOFF_EVENT, CTRL_SHUTDOWN_EVENT = 5, 6
_CONSOLE_EVENT_NAMES = {
    CTRL_CLOSE_EVENT: "console window closed",
    CTRL_LOGOFF_EVENT: "user logged off",
    CTRL_SHUTDOWN_EVENT: "system shutting down",
}
CLOSE_GRACE_SECONDS = 4.5  # Windows terminates the process 5 s after CTRL_CLOSE_EVENT
TIME_LIMIT = "time limit reached"


class StopRequested(KeyboardInterrupt):
    """A stop request (signal or console event) reached a safe point."""


class _State:
    def __init__(self) -> None:
        self.reason: str | None = None
        self.critical_depth = 0
        self.recorded = threading.Event()
        self.deadline: float | None = None  # time.time() seconds; survives handlers()


_state = _State()


def reason() -> str | None:
    return _state.reason


def _request(why: str) -> None:
    if _state.reason is None:
        _state.reason = why
        logger.warning("stop requested (%s): stopping at the next safe point", why)


def set_deadline(epoch_seconds: float | None) -> None:
    """Stop at this wall-clock time (``time.time()``), or never (None)."""
    _state.deadline = epoch_seconds


def deadline() -> float | None:
    return _state.deadline


def seconds_left() -> float | None:
    return None if _state.deadline is None else _state.deadline - time.time()


def stop_if_no_time_for(seconds: float) -> None:
    """Called after a saved epoch: stop now if ``seconds`` more would pass the deadline."""
    left = seconds_left()
    if left is not None and seconds > left:
        _request(TIME_LIMIT)
        check()


def check_deadline() -> None:
    """Between runs and evaluations: raise only if the deadline has passed (a stop reason left
    over from an earlier run in this process is ignored)."""
    left = seconds_left()
    if left is not None and left <= 0:
        _state.reason = TIME_LIMIT
        raise StopRequested(TIME_LIMIT)


def time_limit_reached() -> bool:
    return _state.reason == TIME_LIMIT


def check() -> None:
    """Raise StopRequested if a stop was requested or the deadline passed (between batches)."""
    left = seconds_left()
    if left is not None and left <= 0:
        _request(TIME_LIMIT)
    if _state.reason is not None and _state.critical_depth == 0:
        raise StopRequested(_state.reason)


@contextlib.contextmanager
def critical() -> Iterator[None]:
    """Hold stop requests while a checkpoint is being committed."""
    _state.critical_depth += 1
    try:
        yield
    finally:
        _state.critical_depth -= 1
    check()


def acknowledge() -> None:
    """The interruption has been recorded; a waiting console handler may return."""
    _state.recorded.set()


def _signal_handler(signum: int, frame: FrameType | None) -> None:
    del frame
    _request(signal.Signals(signum).name)
    check()


def console_event(event: int) -> bool:
    """Windows console handler body (also called directly by tests). True = handled."""
    if event not in _CONSOLE_EVENT_NAMES:
        return False  # Ctrl+C / Ctrl+Break go on to Python's own handler (SIGINT / SIGBREAK)
    _request(_CONSOLE_EVENT_NAMES[event])
    _state.recorded.wait(CLOSE_GRACE_SECONDS)
    return True


def _install_console_handler() -> Callable[[], None]:
    if sys.platform != "win32":  # narrows the platform for mypy on Linux
        raise OSError("console control handlers exist only on Windows")
    import ctypes
    from ctypes import wintypes

    handler_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
    callback = handler_type(lambda event: bool(console_event(int(event))))
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined,unused-ignore]
    kernel32.SetConsoleCtrlHandler(callback, True)

    def remove() -> None:
        kernel32.SetConsoleCtrlHandler(callback, False)
        del callback_ref[:]

    callback_ref = [callback]  # keep the C callback alive while it is registered
    return remove


@contextlib.contextmanager
def handlers() -> Iterator[None]:
    """Install the stop handlers for the duration of a training run (main thread only)."""
    _state.reason = None
    _state.critical_depth = 0
    _state.recorded.clear()
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    names = ["SIGINT", "SIGTERM", "SIGBREAK" if sys.platform == "win32" else "SIGHUP"]
    previous: dict[int, Any] = {}
    for name in names:
        number = getattr(signal, name, None)
        if number is not None:
            previous[number] = signal.signal(number, _signal_handler)
    remove = _install_console_handler() if sys.platform == "win32" else None
    try:
        yield
    finally:
        for number, old in previous.items():
            signal.signal(number, old)
        if remove is not None:
            remove()
        _state.recorded.set()  # never leave a console handler waiting
