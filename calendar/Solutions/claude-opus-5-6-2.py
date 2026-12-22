"""Expand recurring calendar events into UTC occurrences."""

from collections.abc import Iterator
from datetime import MAXYEAR, UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

_LOCAL_FORMAT = "%Y-%m-%dT%H:%M"
_UTC_FORMAT = "%Y-%m-%dT%H:%MZ"
_WEEKDAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}

# A nominal local date never differs from its UTC date by more than this.
_MAX_SHIFT_DAYS = 2


def _parse_utc(text: str) -> datetime:
    return datetime.strptime(text, _UTC_FORMAT).replace(tzinfo=UTC)


def _format_utc(moment: datetime) -> str:
    return moment.replace(tzinfo=None).isoformat(timespec="minutes") + "Z"


def _nominal_dates(
    first: date, freq: str, interval: int, weekdays: list[int]
) -> Iterator[date]:
    """Yield the series' local dates in order, until dates run out."""
    if freq == "MONTHLY":
        month_index = first.year * 12 + first.month - 1
        while month_index // 12 <= MAXYEAR:
            try:
                day = date(month_index // 12, month_index % 12 + 1, first.day)
            except ValueError:
                pass  # this month has no such day
            else:
                yield day
            month_index += interval
        return

    try:
        if freq == "DAILY":
            day = first
            while True:
                yield day
                day += timedelta(days=interval)
        else:
            monday = first - timedelta(days=first.weekday())
            while True:
                for weekday in weekdays:
                    day = monday + timedelta(days=weekday)
                    if day >= first:
                        yield day
                monday += timedelta(weeks=interval)
    except OverflowError:
        return  # past the last representable date


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """List the occurrences of `event` that overlap the given UTC window."""
    freq = event["freq"]
    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError(f"unknown freq: {freq!r}")

    interval = event.get("interval")
    if interval is None:
        interval = 1
    if interval < 1:
        raise ValueError("interval must be at least 1")

    count = event.get("count")
    if count is not None and count < 1:
        raise ValueError("count must be at least 1")

    if event["duration_min"] < 0:
        raise ValueError("duration_min must not be negative")
    duration = timedelta(minutes=event["duration_min"])

    start = datetime.strptime(event["start"], _LOCAL_FORMAT)
    byday = event.get("byday")
    if byday is None:
        weekdays = [start.weekday()]
    else:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if not byday:
            raise ValueError("byday must not be empty")
        for code in byday:
            if code not in _WEEKDAYS:
                raise ValueError(f"unknown day code: {code!r}")
        weekdays = sorted({_WEEKDAYS[code] for code in byday})

    tz = ZoneInfo(event["tz"])
    until = date.fromisoformat(event["until"]) if event.get("until") else None
    exdates = {
        datetime.strptime(text, _LOCAL_FORMAT) for text in event.get("exdates") or ()
    }

    win_start = _parse_utc(window_start)
    win_end = _parse_utc(window_end)
    if win_start >= win_end:
        return []

    found = []
    dates = _nominal_dates(start.date(), freq, interval, weekdays)
    for number, day in enumerate(dates, 1):
        if count is not None and number > count:
            break
        if until is not None and day > until:
            break
        if (day - win_end.date()).days > _MAX_SHIFT_DAYS:
            break

        nominal = datetime.combine(day, start.time())
        if nominal in exdates:
            continue

        # fold=0 applies the offset in force before a transition. That picks
        # the first of two repeated times, and moves a skipped time later by
        # the length of the gap.
        begin = nominal.replace(tzinfo=tz, fold=0).astimezone(UTC)
        end = begin + duration
        if begin < win_end and (end > win_start or (not duration and begin == win_start)):
            found.append((begin, end))

    found.sort()
    return [{"start": _format_utc(b), "end": _format_utc(e)} for b, e in found]
