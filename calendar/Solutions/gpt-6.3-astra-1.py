"""Expand local calendar recurrences into UTC intervals."""

from calendar import monthrange
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo


_WEEKDAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def _dates(first: date, last: date, freq: str, interval: int,
           weekdays: list[int]) -> Iterator[date]:
    """Yield nominal dates in order, including only valid calendar days."""
    start, stop = first.toordinal(), last.toordinal() + 1
    if freq == "DAILY":
        for ordinal in range(start, stop, interval):
            yield date.fromordinal(ordinal)
    elif freq == "WEEKLY":
        monday = start - first.weekday()
        for week in range(monday, stop, 7 * interval):
            for day in weekdays:
                if start <= week + day < stop:
                    yield date.fromordinal(week + day)
    else:
        first_month = first.year * 12 + first.month - 1
        for index in range(first_month, last.year * 12 + last.month, interval):
            year, month_index = divmod(index, 12)
            month = month_index + 1
            if first.day <= monthrange(year, month)[1]:
                candidate = date(year, month, first.day)
                if candidate <= last:
                    yield candidate


def _format_utc(value: datetime) -> str:
    return value.replace(tzinfo=None).isoformat(timespec="minutes") + "Z"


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
        raise ValueError("duration_min must be nonnegative")

    first = datetime.fromisoformat(event["start"])
    weekdays = [first.weekday()]
    if "byday" in event:
        codes = event["byday"]
        if freq != "WEEKLY" or not codes:
            raise ValueError("byday requires WEEKLY and at least one day")
        weekdays = sorted({_WEEKDAYS.index(code) for code in codes})

    lower = datetime.fromisoformat(window_start)
    upper = datetime.fromisoformat(window_end)
    if lower >= upper:
        return []

    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=minutes)
    excluded = set(event.get("exdates", ()))
    # UTC offsets are strictly less than a day, even across date-line changes.
    last = date.fromordinal(min(date.max.toordinal(), upper.toordinal() + 1))
    if "until" in event:
        last = min(last, date.fromisoformat(event["until"]))

    result = []
    dates = _dates(first.date(), last, freq, interval, weekdays)
    for number, day in enumerate(dates, 1):
        if count is not None and number > count:
            break
        nominal = datetime.combine(day, first.time())
        if nominal.isoformat(timespec="minutes") in excluded:
            continue
        # fold=0 selects the first instant in a repeated hour. In a gap it
        # uses the pre-transition offset, shifting the instant by the gap.
        start = nominal.replace(tzinfo=zone, fold=0).astimezone(UTC)
        if start >= upper:
            continue
        end = start + duration
        if end > lower or (minutes == 0 and start == lower):
            result.append({"start": _format_utc(start), "end": _format_utc(end)})

    result.sort(key=lambda item: item["start"])
    return result
