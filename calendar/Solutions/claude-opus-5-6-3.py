"""Expansion of recurring calendar events into UTC occurrences."""

from calendar import monthrange
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

_DAY_CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_FREQS = ("DAILY", "WEEKLY", "MONTHLY")
_LOCAL_FORMAT = "%Y-%m-%dT%H:%M"
_UTC_FORMAT = "%Y-%m-%dT%H:%MZ"


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return the occurrences of `event` that overlap the UTC window."""
    freq = event.get("freq")
    interval = event.get("interval")
    if interval is None:
        interval = 1
    byday = event.get("byday")
    count = event.get("count")
    until = event.get("until")
    _validate(freq, interval, byday, count, event["duration_min"])

    first = datetime.strptime(event["start"], _LOCAL_FORMAT)
    tz = ZoneInfo(event["tz"])
    duration = timedelta(minutes=event["duration_min"])
    last_date = date.fromisoformat(until) if until is not None else date.max
    exdates = {
        datetime.strptime(text, _LOCAL_FORMAT) for text in event.get("exdates") or ()
    }
    lower = datetime.strptime(window_start, _UTC_FORMAT).replace(tzinfo=UTC)
    upper = datetime.strptime(window_end, _UTC_FORMAT).replace(tzinfo=UTC)
    if lower >= upper:
        return []

    result = []
    for index, day in enumerate(_dates(first.date(), freq, interval, byday)):
        if day > last_date or (count is not None and index >= count):
            break
        nominal = datetime.combine(day, first.time())
        # fold=0 gives the first of two repeated times, and applies the offset
        # from before the gap to a missing time, which moves it later by the gap.
        start = nominal.replace(tzinfo=tz, fold=0).astimezone(UTC)
        if start >= upper:
            break
        if nominal in exdates:
            continue
        end = start + duration
        if end > lower or start == end == lower:
            result.append({"start": _format(start), "end": _format(end)})
    return sorted(result, key=lambda occurrence: occurrence["start"])


def _validate(freq, interval, byday, count, duration_min) -> None:
    if freq not in _FREQS:
        raise ValueError(f"unknown freq: {freq!r}")
    if interval < 1:
        raise ValueError("interval must be at least 1")
    if count is not None and count < 1:
        raise ValueError("count must be at least 1")
    if duration_min < 0:
        raise ValueError("duration_min must not be negative")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if not byday:
            raise ValueError("byday must not be empty")
        for code in byday:
            if code not in _DAY_CODES:
                raise ValueError(f"unknown day code: {code!r}")


def _dates(
    first: date, freq: str, interval: int, byday: list[str] | None
) -> Iterator[date]:
    """Yield nominal local dates in order, up to the last supported year."""
    if freq == "MONTHLY":
        month_index = first.year * 12 + first.month - 1
        while month_index < (date.max.year + 1) * 12:
            year, month = month_index // 12, month_index % 12 + 1
            if first.day <= monthrange(year, month)[1]:
                yield date(year, month, first.day)
            month_index += interval
        return

    # DAILY and WEEKLY: fixed-length periods with day offsets inside each one.
    base = first.toordinal()
    if freq == "DAILY":
        step, offsets = interval, [0]
    else:
        step = 7 * interval
        base -= first.weekday()
        if byday is None:
            offsets = [first.weekday()]
        else:
            offsets = sorted({_DAY_CODES.index(code) for code in byday})
    for period in range(base, date.max.toordinal() + 1, step):
        for offset in offsets:
            ordinal = period + offset
            if first.toordinal() <= ordinal <= date.max.toordinal():
                yield date.fromordinal(ordinal)


def _format(moment: datetime) -> str:
    return moment.replace(tzinfo=None).isoformat(timespec="minutes") + "Z"
