"""Expand recurring calendar events into UTC occurrences."""

from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from itertools import count as counter
from zoneinfo import ZoneInfo

_DAY_CODES = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def _candidate_dates(
    first: date, freq: str, interval: int, byday: list[str] | None
) -> Iterator[date]:
    """Yield the nominal local dates of the series in increasing order."""
    last_ordinal = date.max.toordinal()

    if freq == "DAILY":
        for ordinal in range(first.toordinal(), last_ordinal + 1, interval):
            yield date.fromordinal(ordinal)

    elif freq == "WEEKLY":
        weekdays = (
            [first.weekday()]
            if byday is None
            else sorted({_DAY_CODES.index(code) for code in byday})
        )
        monday = first.toordinal() - first.weekday()
        for week in range(monday, last_ordinal + 1, 7 * interval):
            for weekday in weekdays:
                ordinal = week + weekday
                if first.toordinal() <= ordinal <= last_ordinal:
                    yield date.fromordinal(ordinal)

    else:  # MONTHLY
        first_month = first.year * 12 + first.month - 1
        for month_index in counter(first_month, interval):
            year, month = divmod(month_index, 12)
            if year > date.max.year:
                return
            try:
                yield date(year, month + 1, first.day)
            except ValueError:
                pass  # This month has no such day.


def _parse_utc(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)


def _format_utc(value: datetime) -> str:
    return value.replace(tzinfo=None).isoformat(timespec="minutes") + "Z"


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    """Return the occurrences of `event` that overlap the UTC window."""
    freq = event["freq"]
    interval = event.get("interval", 1)
    byday = event.get("byday")
    limit = event.get("count")
    duration_min = event["duration_min"]

    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError(f"unknown freq: {freq!r}")
    if interval < 1:
        raise ValueError("interval must be 1 or more")
    if limit is not None and limit < 1:
        raise ValueError("count must be 1 or more")
    if duration_min < 0:
        raise ValueError("duration_min must be 0 or more")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if not byday:
            raise ValueError("byday must not be empty")
        unknown = [code for code in byday if code not in _DAY_CODES]
        if unknown:
            raise ValueError(f"unknown day codes: {unknown}")

    lower = _parse_utc(window_start)
    upper = _parse_utc(window_end)
    if lower >= upper:
        return []

    start = datetime.fromisoformat(event["start"])
    zone = ZoneInfo(event["tz"])
    duration = timedelta(minutes=duration_min)
    until = date.fromisoformat(event["until"]) if event.get("until") else None
    excluded = {datetime.fromisoformat(value) for value in event.get("exdates") or ()}

    found = []
    dates = _candidate_dates(start.date(), freq, interval, byday)
    for number, day in enumerate(dates, start=1):
        if limit is not None and number > limit:
            break
        if until is not None and day > until:
            break
        # No time zone is two days from UTC, so nothing later can qualify.
        if (day - upper.date()).days > 2:
            break

        nominal = datetime.combine(day, start.time())
        if nominal in excluded:
            continue

        # fold=0 is what rules 2 and 3 need: a repeated time resolves to its
        # first instance, and a skipped time moves later by the length of the gap.
        try:
            begin = nominal.replace(tzinfo=zone, fold=0).astimezone(UTC)
            end = begin + duration  # Added in UTC, so it is real elapsed time.
        except OverflowError:
            continue  # Outside the years that datetime can represent.

        if begin < upper and (end > lower or (not duration and begin >= lower)):
            found.append((begin, end))

    # A skipped local day can put occurrences out of order, so sort by instant.
    found.sort()
    return [{"start": _format_utc(b), "end": _format_utc(e)} for b, e in found]
