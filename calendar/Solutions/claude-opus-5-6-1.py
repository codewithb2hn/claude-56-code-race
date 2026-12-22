"""Expand recurring calendar events into UTC occurrences."""

from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from itertools import count as count_from
from zoneinfo import ZoneInfo

_LOCAL_FORMAT = "%Y-%m-%dT%H:%M"
_UTC_FORMAT = "%Y-%m-%dT%H:%MZ"
_DAY_CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_FREQUENCIES = ("DAILY", "WEEKLY", "MONTHLY")


def _parse_utc(text: str) -> datetime:
    return datetime.strptime(text, _UTC_FORMAT).replace(tzinfo=UTC)


def _format_utc(moment: datetime) -> str:
    return moment.replace(tzinfo=None).isoformat(timespec="minutes") + "Z"


def _validate(event: dict) -> None:
    freq = event["freq"]
    if freq not in _FREQUENCIES:
        raise ValueError(f"unknown freq: {freq!r}")
    if event.get("interval", 1) < 1:
        raise ValueError("interval must be at least 1")
    if event.get("count") is not None and event["count"] < 1:
        raise ValueError("count must be at least 1")
    if event["duration_min"] < 0:
        raise ValueError("duration_min must not be negative")
    byday = event.get("byday")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if not byday:
            raise ValueError("byday must not be empty")
        for code in byday:
            if code not in _DAY_CODES:
                raise ValueError(f"unknown day code: {code!r}")


def _nominal_dates(
    first: date, freq: str, interval: int, byday: list[str] | None
) -> Iterator[date]:
    """Yield the local dates of the series in order, up to the last valid date."""
    if freq == "MONTHLY":
        first_month = first.year * 12 + first.month - 1
        for month_index in count_from(first_month, interval):
            year, month = divmod(month_index, 12)
            if year > date.max.year:
                return
            try:
                day = date(year, month + 1, first.day)
            except ValueError:
                continue  # This month does not have that day.
            yield day

    # Ordinals are plain integers, so stepping past date.max cannot overflow.
    start = first.toordinal()
    if freq == "DAILY":
        base, offsets = start, [0]
    else:
        base = start - first.weekday()
        if byday is None:
            offsets = [first.weekday()]
        else:
            offsets = sorted({_DAY_CODES.index(code) for code in byday})
    step = interval if freq == "DAILY" else 7 * interval
    for period in count_from(base, step):
        for offset in offsets:
            ordinal = period + offset
            if ordinal > date.max.toordinal():
                return
            if ordinal >= start:
                yield date.fromordinal(ordinal)


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return the occurrences of `event` that overlap the UTC window."""
    _validate(event)

    start = datetime.strptime(event["start"], _LOCAL_FORMAT)
    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=event["duration_min"])
    limit = event.get("count")
    until = date.fromisoformat(event["until"]) if event.get("until") else None
    exdates = {
        datetime.strptime(text, _LOCAL_FORMAT) for text in event.get("exdates") or ()
    }
    lower = _parse_utc(window_start)
    upper = _parse_utc(window_end)
    if lower >= upper:
        return []

    found = []
    days = _nominal_dates(
        start.date(), event["freq"], event.get("interval", 1), event.get("byday")
    )
    for number, day in enumerate(days, 1):
        if limit is not None and number > limit:
            break
        if until is not None and day > until:
            break
        nominal = datetime.combine(day, start.time())
        # fold=0 (the default) takes the first of two repeated times. For a time
        # inside a gap it applies the offset from before the change, which moves
        # the time later by the length of the gap.
        try:
            begin = nominal.replace(tzinfo=zone).astimezone(UTC)
        except OverflowError:
            if day.year == date.min.year:
                continue  # Before the earliest representable UTC time.
            break
        if begin >= upper:
            break  # UTC starts never decrease along the series.
        if nominal in exdates:
            continue
        end = begin + duration
        if end > lower or (not duration and begin == lower):
            found.append((begin, end))

    found.sort()
    return [{"start": _format_utc(b), "end": _format_utc(e)} for b, e in found]
