"""Expand wall-clock calendar recurrences into UTC intervals."""

from calendar import monthrange
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

_DAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def _dates(first: date, last: date, freq: str, interval: int,
           weekdays: list[int]) -> Iterator[date]:
    """Yield nominal dates in series order, including dates later excluded."""
    start = first.toordinal()
    stop = last.toordinal() + 1
    if freq == "DAILY":
        for ordinal in range(start, stop, interval):
            yield date.fromordinal(ordinal)
    elif freq == "WEEKLY":
        monday = start - first.weekday()
        for week in range(monday, stop, 7 * interval):
            for weekday in weekdays:
                ordinal = week + weekday
                if start <= ordinal < stop:
                    yield date.fromordinal(ordinal)
    else:
        months = (last.year - first.year) * 12 + last.month - first.month
        for offset in range(0, months + 1, interval):
            years, month_index = divmod(first.month - 1 + offset, 12)
            year, month = first.year + years, month_index + 1
            if first.day <= monthrange(year, month)[1]:
                candidate = date(year, month, first.day)
                if candidate <= last:
                    yield candidate


def _utc_string(value: datetime) -> str:
    return value.isoformat(timespec="minutes").removesuffix("+00:00") + "Z"


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return occurrences overlapping the half-open UTC window."""
    freq = event["freq"]
    interval = event.get("interval", 1)
    count = event.get("count")
    minutes = event["duration_min"]
    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("unknown frequency")
    if interval < 1:
        raise ValueError("interval must be positive")
    if count is not None and count < 1:
        raise ValueError("count must be positive")
    if minutes < 0:
        raise ValueError("duration_min cannot be negative")

    first = datetime.fromisoformat(event["start"])
    weekdays = [first.weekday()]
    if "byday" in event:
        if freq != "WEEKLY" or not event["byday"]:
            raise ValueError("byday requires WEEKLY and at least one day")
        # tuple.index raises ValueError for an unknown code.
        weekdays = sorted({_DAYS.index(code) for code in event["byday"]})

    lower = datetime.fromisoformat(window_start)
    upper = datetime.fromisoformat(window_end)
    if lower >= upper:
        return []

    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=minutes)
    excluded = {datetime.fromisoformat(s) for s in event.get("exdates", [])}
    # UTC offsets are strictly less than a day in magnitude. Include a
    # margin on both sides, plus time for events already in progress.
    last = date.fromordinal(min(date.max.toordinal(), upper.toordinal() + 1))
    if "until" in event:
        last = min(last, date.fromisoformat(event["until"]))
    earliest = lower.toordinal() - duration.days - 2

    result = []
    dates = _dates(first.date(), last, freq, interval, weekdays)
    for number, day in enumerate(dates, 1):
        if count is not None and number > count:
            break
        if day.toordinal() < earliest:
            continue
        nominal = datetime.combine(day, first.time())
        if nominal in excluded:
            continue
        # fold=0 uses the pre-transition offset. In a fold this selects
        # the first instant. In a gap it advances the wall time by the gap.
        start = nominal.replace(tzinfo=zone, fold=0).astimezone(UTC)
        if start >= upper:
            continue
        end = start + duration
        if end > lower or (minutes == 0 and start == lower):
            result.append({"start": _utc_string(start), "end": _utc_string(end)})

    return sorted(result, key=lambda occurrence: occurrence["start"])
