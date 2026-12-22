"""Expand wall-clock calendar recurrences into UTC intervals."""

from calendar import monthrange
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

_WEEKDAYS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def _dates(first: date, last: date, freq: str, interval: int, weekdays: list[int]):
    """Yield nominal dates in order, including both bounds when applicable."""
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
        first_month = first.year * 12 + first.month - 1
        for index in range(first_month, last.year * 12 + last.month, interval):
            year, month0 = divmod(index, 12)
            month = month0 + 1
            if first.day <= monthrange(year, month)[1]:
                candidate = date(year, month, first.day)
                if candidate <= last:
                    yield candidate


def _utc_string(instant: datetime) -> str:
    return instant.isoformat(timespec="minutes").removesuffix("+00:00") + "Z"


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return UTC occurrences overlapping the half-open window."""
    freq = event["freq"]
    interval = event.get("interval", 1)
    count = event.get("count")
    minutes = event["duration_min"]
    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("Unknown frequency")
    if interval < 1 or (count is not None and count < 1) or minutes < 0:
        raise ValueError("Interval and count must be positive and duration nonnegative")

    first = datetime.fromisoformat(event["start"])
    weekdays = [first.weekday()]
    if "byday" in event:
        if freq != "WEEKLY" or not event["byday"]:
            raise ValueError("byday requires WEEKLY and at least one weekday")
        weekdays = sorted({_WEEKDAYS.index(code) for code in event["byday"]})

    lower = datetime.fromisoformat(window_start)
    upper = datetime.fromisoformat(window_end)
    if lower >= upper:
        return []

    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=minutes)
    excluded = {datetime.fromisoformat(s) for s in event.get("exdates", [])}
    # UTC offsets are strictly less than a day in magnitude.
    last = date.fromordinal(min(date.max.toordinal(), upper.toordinal() + 1))
    if "until" in event:
        last = min(last, date.fromisoformat(event["until"]))

    results = []
    dates = _dates(first.date(), last, freq, interval, weekdays)
    for index, day in enumerate(dates):
        if count is not None and index >= count:
            break
        nominal = datetime.combine(day, first.time())
        if nominal in excluded:
            continue
        # fold=0 selects the earlier instant in a fold and the pre-transition
        # offset in a gap, which advances the wall time by the size of the gap.
        start = nominal.replace(tzinfo=zone, fold=0).astimezone(UTC)
        if start >= upper:
            continue
        end = start + duration
        if end > lower or (minutes == 0 and start == lower):
            results.append({"start": _utc_string(start), "end": _utc_string(end)})

    results.sort(key=lambda occurrence: occurrence["start"])
    return results
