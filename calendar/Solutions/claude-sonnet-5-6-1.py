"""Expand recurring calendar events into UTC occurrences."""

from collections.abc import Iterator
from datetime import date, datetime, timedelta, timezone
from itertools import count as counter
from zoneinfo import ZoneInfo

_DAY_CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return the occurrences of ``event`` overlapping the UTC window."""
    freq = event["freq"]
    interval = event.get("interval")
    interval = 1 if interval is None else interval
    byday = event.get("byday")
    max_count = event.get("count")
    duration_min = event["duration_min"]

    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError(f"unknown freq: {freq!r}")
    if interval < 1:
        raise ValueError("interval must be at least 1")
    if max_count is not None and max_count < 1:
        raise ValueError("count must be at least 1")
    if duration_min < 0:
        raise ValueError("duration_min must not be negative")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only valid with WEEKLY")
        if not byday:
            raise ValueError("byday must not be empty")
        if any(code not in _DAY_CODES for code in byday):
            raise ValueError(f"unknown day code in byday: {byday!r}")

    start = datetime.fromisoformat(event["start"])
    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=duration_min)
    until = event.get("until")
    until = None if until is None else date.fromisoformat(until)
    exdates = {datetime.fromisoformat(x) for x in event.get("exdates") or ()}
    lower = datetime.fromisoformat(window_start)
    upper = datetime.fromisoformat(window_end)
    if lower >= upper:
        return []

    # No occurrence on a local date after this can start before the window ends:
    # UTC offsets and clock gaps are each at most about a day.
    last_date = upper.date()
    last_date += min(timedelta(days=3), date.max - last_date)
    if until is not None:
        last_date = min(last_date, until)

    found = []
    used = 0
    for day in _dates(start.date(), freq, interval, byday):
        if day > last_date or (max_count is not None and used >= max_count):
            break
        used += 1
        local = datetime.combine(day, start.time())
        if local in exdates:
            continue
        try:
            # The default fold=0 gives the first of a repeated time, and moves
            # a skipped time later by the length of the gap (PEP 495).
            begin = local.replace(tzinfo=zone).astimezone(timezone.utc)
        except OverflowError:
            continue  # The UTC time falls outside years 1-9999.

        if begin >= upper:
            continue
        # Subtracting, rather than adding to begin, cannot overflow.
        if duration:
            overlaps = duration > lower - begin
        else:
            overlaps = begin >= lower
        if overlaps:
            found.append((begin, begin + duration))

    found.sort()
    return [{"start": _format(b), "end": _format(e)} for b, e in found]


def _dates(
    first: date, freq: str, interval: int, byday: list[str] | None
) -> Iterator[date]:
    """Yield the nominal local dates of the series in order, from ``first``."""
    try:
        if freq == "DAILY":
            for n in counter():
                yield first + timedelta(days=n * interval)
        elif freq == "WEEKLY":
            if byday is None:
                weekdays = [first.weekday()]
            else:
                weekdays = sorted({_DAY_CODES.index(code) for code in byday})
            monday = first - timedelta(days=first.weekday())
            for n in counter():
                week = monday + timedelta(weeks=n * interval)
                for weekday in weekdays:
                    day = week + timedelta(days=weekday)
                    if day >= first:
                        yield day
        else:
            for n in counter():
                year, month = divmod(first.month - 1 + n * interval, 12)
                year += first.year
                if year > date.max.year:
                    return
                try:
                    yield date(year, month + 1, first.day)
                except ValueError:
                    pass  # This month has no such day.
    except OverflowError:
        return  # The series has run past the last representable date.


def _format(moment: datetime) -> str:
    return moment.replace(tzinfo=None).isoformat(timespec="minutes") + "Z"
