"""Expand recurring calendar events into UTC occurrences."""

from collections.abc import Iterator
from datetime import date, datetime, timedelta
from itertools import count as counter
from zoneinfo import ZoneInfo

_DAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
_LOCAL = "%Y-%m-%dT%H:%M"
_UTC = "%Y-%m-%dT%H:%MZ"


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return the occurrences of ``event`` that overlap the UTC window."""
    freq = event["freq"]
    interval = event.get("interval", 1)
    byday = event.get("byday")
    limit = event.get("count")
    duration_min = event["duration_min"]

    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError(f"unknown freq: {freq!r}")
    if interval < 1:
        raise ValueError("interval must be at least 1")
    if limit is not None and limit < 1:
        raise ValueError("count must be at least 1")
    if duration_min < 0:
        raise ValueError("duration_min must not be negative")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if not byday:
            raise ValueError("byday must not be empty")
        if any(day not in _DAYS for day in byday):
            raise ValueError(f"unknown day code in byday: {byday!r}")

    lower = datetime.strptime(window_start, _UTC)
    upper = datetime.strptime(window_end, _UTC)
    if lower >= upper:
        return []

    start = datetime.strptime(event["start"], _LOCAL)
    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=duration_min)
    excluded = {datetime.strptime(x, _LOCAL) for x in event.get("exdates") or ()}
    until = event.get("until")
    last_day = date.fromisoformat(until) if until is not None else date.max
    # A local date is never as much as two days away from the UTC instant it
    # maps to, so nothing later than this can start before the window ends.
    last_day = min(last_day, date.fromordinal(
        min(upper.toordinal() + 2, date.max.toordinal())))

    results = []
    used = 0
    for day in _dates(start.date(), freq, interval, byday):
        if day > last_day or (limit is not None and used >= limit):
            break
        used += 1  # excluded occurrences still use up the count
        nominal = datetime.combine(day, start.time())
        if nominal in excluded:
            continue
        begin = _to_utc(nominal, zone)
        if begin >= upper:
            continue
        end = begin + duration  # elapsed time, since this is UTC
        if end > lower if duration else begin >= lower:
            results.append((begin, end))

    results.sort()
    return [{"start": _format(b), "end": _format(e)} for b, e in results]


def _dates(first: date, freq: str, interval: int,
           byday: list[str] | None) -> Iterator[date]:
    """Yield the nominal local dates of the series in increasing order."""
    if freq == "MONTHLY":
        first_month = first.year * 12 + first.month - 1
        for month_number in counter(first_month, interval):
            year, month = divmod(month_number, 12)
            if year > date.max.year:
                return
            try:
                yield date(year, month + 1, first.day)
            except ValueError:  # this month has no such day
                pass
    else:
        if freq == "DAILY":
            anchor, offsets, step = first.toordinal(), [0], interval
        else:
            anchor = first.toordinal() - first.weekday()  # Monday
            offsets = (sorted({_DAYS.index(d) for d in byday})
                       if byday else [first.weekday()])
            step = 7 * interval
        for base in counter(anchor, step):
            for offset in offsets:
                ordinal = base + offset
                if ordinal > date.max.toordinal():
                    return
                if ordinal >= first.toordinal():
                    yield date.fromordinal(ordinal)


def _to_utc(nominal: datetime, zone: ZoneInfo) -> datetime:
    """Convert local wall-clock time to naive UTC.

    With fold=0 (PEP 495) a repeated time means its first instance, and a
    skipped time is read with the offset from before the gap, which moves it
    later by the length of the gap.
    """
    return nominal - nominal.replace(tzinfo=zone, fold=0).utcoffset()


def _format(moment: datetime) -> str:
    return moment.isoformat(timespec="minutes") + "Z"
