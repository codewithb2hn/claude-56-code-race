"""Expand recurring calendar events into UTC occurrences within a window."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

_DAY_CODES = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FREQS = {"DAILY", "WEEKLY", "MONTHLY"}
_OUT_FMT = "%Y-%m-%dT%H:%MZ"
# Generous bound on how far a local wall-clock time can be from UTC,
# including DST gap shifts.
_MARGIN = timedelta(days=3)


def _parse_local(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M")


def _parse_utc(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)


def _to_utc(nominal: datetime, tz: ZoneInfo) -> datetime:
    # fold=0: for a nonexistent time this uses the pre-transition offset,
    # which moves the instant later by the gap length; for an ambiguous
    # time it selects the first occurrence.
    return nominal.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)


def _validate(event: dict) -> tuple[str, int, list[int] | None, int | None]:
    freq = event.get("freq")
    if freq not in _FREQS:
        raise ValueError(f"unknown freq: {freq!r}")

    interval = event.get("interval", 1)
    if interval is None:
        interval = 1
    if not isinstance(interval, int) or isinstance(interval, bool) or interval < 1:
        raise ValueError(f"invalid interval: {interval!r}")

    count = event.get("count")
    if count is not None and (
        not isinstance(count, int) or isinstance(count, bool) or count < 1
    ):
        raise ValueError(f"invalid count: {count!r}")

    duration = event.get("duration_min", 0)
    if not isinstance(duration, int) or isinstance(duration, bool) or duration < 0:
        raise ValueError(f"invalid duration_min: {duration!r}")

    byday = event.get("byday")
    days: list[int] | None = None
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if len(byday) == 0:
            raise ValueError("byday must not be empty")
        for code in byday:
            if code not in _DAY_CODES:
                raise ValueError(f"unknown day code: {code!r}")
        days = sorted({_DAY_CODES[c] for c in byday})

    return freq, interval, days, count


def _months_between(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + (b.month - a.month)


def _nominal_starts(start: datetime, freq: str, interval: int,
                    days: list[int] | None, first_period: int):
    """Yield nominal local starts in order, beginning at period `first_period`."""
    start_date = start.date()
    tod = start.time()
    k = first_period
    try:
        if freq == "DAILY":
            while True:
                yield datetime.combine(start_date + timedelta(days=k * interval), tod)
                k += 1
        elif freq == "WEEKLY":
            if days is None:
                days = [start_date.weekday()]
            monday = start_date - timedelta(days=start_date.weekday())
            while True:
                week = monday + timedelta(weeks=k * interval)
                for d in days:
                    day = week + timedelta(days=d)
                    if day < start_date:
                        continue
                    yield datetime.combine(day, tod)
                k += 1
        else:  # MONTHLY
            base = start_date.year * 12 + (start_date.month - 1)
            while True:
                idx = base + k * interval
                year, month = divmod(idx, 12)
                month += 1
                if year > 9999:
                    return
                try:
                    day = date(year, month, start_date.day)
                except ValueError:
                    k += 1
                    continue  # month lacks this day: skipped
                yield datetime.combine(day, tod)
                k += 1
    except OverflowError:
        return


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    freq, interval, days, count = _validate(event)
    tz = ZoneInfo(event["tz"])
    start = _parse_local(event["start"])
    duration = timedelta(minutes=event.get("duration_min", 0))
    until = event.get("until")
    until_date = date.fromisoformat(until) if until is not None else None
    exdates = {_parse_local(x) for x in (event.get("exdates") or [])}

    ws = _parse_utc(window_start)
    we = _parse_utc(window_end)
    if ws >= we:
        return []

    ws_naive = ws.replace(tzinfo=None)
    we_naive = we.replace(tzinfo=None)

    # Without a count, occurrences before the window need not be enumerated;
    # jump ahead to a period safely before the window.
    first_period = 0
    if count is None:
        earliest = (ws_naive - duration - _MARGIN).date()
        sd = start.date()
        if earliest > sd:
            if freq == "DAILY":
                first_period = (earliest - sd).days // interval
            elif freq == "WEEKLY":
                monday = sd - timedelta(days=sd.weekday())
                first_period = ((earliest - monday).days // 7) // interval
            else:
                first_period = _months_between(sd, earliest) // interval
            first_period = max(0, first_period - 1)

    results: list[tuple[datetime, datetime]] = []
    seen = 0
    for nominal in _nominal_starts(start, freq, interval, days, first_period):
        if until_date is not None and nominal.date() > until_date:
            break
        if count is not None and seen >= count:
            break
        if nominal - _MARGIN > we_naive:
            break
        seen += 1
        if nominal in exdates:
            continue
        s = _to_utc(nominal, tz)
        e = s + duration
        if duration:
            overlaps = s < we and e > ws
        else:
            overlaps = ws <= s < we
        if overlaps:
            results.append((s, e))

    results.sort()
    return [{"start": s.strftime(_OUT_FMT), "end": e.strftime(_OUT_FMT)}
            for s, e in results]
