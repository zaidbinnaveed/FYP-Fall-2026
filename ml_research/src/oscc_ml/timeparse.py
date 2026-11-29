"""``uni-run --stop-at 15:40`` / ``--time-limit 11h15m`` -> an absolute deadline."""

from __future__ import annotations

import re
import time
from datetime import datetime

_DURATION = re.compile(r"^\s*(?:(\d+(?:\.\d+)?)h)?\s*(?:(\d+(?:\.\d+)?)m)?\s*$")


class TimeSpecError(ValueError):
    pass


def parse_duration(text: str) -> float:
    """``11h15m``, ``11h``, ``90m``, ``1.5h`` -> seconds."""
    match = _DURATION.match(text.lower())
    if not match or not any(match.groups()):
        raise TimeSpecError(f"time limit {text!r}: use a form like 11h15m, 11h or 90m")
    hours, minutes = (float(x) if x else 0.0 for x in match.groups())
    seconds = hours * 3600 + minutes * 60
    if seconds <= 0:
        raise TimeSpecError(f"time limit {text!r} must be positive")
    return seconds


def parse_clock(text: str, now: datetime | None = None) -> float:
    """``HH:MM`` (today, local time) or an ISO date-time -> ``time.time()`` seconds."""
    now = now or datetime.now()
    if re.fullmatch(r"\d{1,2}:\d{2}", text.strip()):
        hour, minute = (int(x) for x in text.strip().split(":"))
        if not (0 <= hour < 24 and 0 <= minute < 60):
            raise TimeSpecError(f"--stop-at {text!r} is not a valid time of day")
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    else:
        try:
            target = datetime.fromisoformat(text.strip())
        except ValueError as exc:
            raise TimeSpecError(f"--stop-at {text!r}: use HH:MM or an ISO date-time") from exc
        if target.tzinfo is not None:
            target = target.astimezone().replace(tzinfo=None)
    if target <= now:
        raise TimeSpecError(
            f"--stop-at {text!r} is already past (now {now:%H:%M}); give a later time"
        )
    return target.timestamp()


def deadline_from(stop_at: str | None, time_limit: str | None) -> float | None:
    """The earlier of the two, or None."""
    candidates = []
    if stop_at:
        candidates.append(parse_clock(stop_at))
    if time_limit:
        candidates.append(time.time() + parse_duration(time_limit))
    return min(candidates) if candidates else None
