"""Expand recurring calendar events into UTC occurrences within a window."""

from __future__ import annotations

import calendar
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

_DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FREQS = ("DAILY", "WEEKLY", "MONTHLY")
_FMT = "%Y-%m-%dT%H:%MZ"


def _parse_utc(s: str) -> datetime:
    dt = datetime.fromisoformat(s.strip())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_local(s: str) -> datetime:
    dt = datetime.fromisoformat(s.strip())
    return dt.replace(tzinfo=None, second=0, microsecond=0)


def _to_utc(naive: datetime, tz: ZoneInfo) -> datetime:
    # fold=0 selects the first instant for repeated times, and for times in a
    # gap it applies the pre-transition offset, which shifts the time later
    # by the length of the gap.
    return naive.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    freq = event.get("freq")
    if freq not in _FREQS:
        raise ValueError(f"unknown freq: {freq!r}")

    interval = event.get("interval", 1)
    if interval is None:
        interval = 1
    if not _is_int(interval) or interval < 1:
        raise ValueError("interval must be an integer >= 1")

    count = event.get("count")
    if count is not None and (not _is_int(count) or count < 1):
        raise ValueError("count must be an integer >= 1")

    duration = event.get("duration_min", 0)
    if not _is_int(duration) or duration < 0:
        raise ValueError("duration_min must be a non-negative integer")

    byday = event.get("byday")
    weekdays: list[int] | None = None
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if len(byday) == 0:
            raise ValueError("byday must not be empty")
        idx = set()
        for code in byday:
            if code not in _DAYS:
                raise ValueError(f"unknown day code: {code!r}")
            idx.add(_DAYS[code])
        weekdays = sorted(idx)

    tz = ZoneInfo(event["tz"])
    start = _parse_local(event["start"])
    start_date = start.date()
    start_time = start.time()

    until = event.get("until")
    until_date = date.fromisoformat(until.strip()) if until is not None else None

    exdates = {_parse_local(x) for x in (event.get("exdates") or [])}

    ws = _parse_utc(window_start)
    we = _parse_utc(window_end)
    if ws >= we:
        return []

    dur = timedelta(minutes=duration)
    # Local wall-clock offsets never exceed ~26 hours from UTC; use a margin.
    margin = timedelta(days=3)
    lo_date = (ws.replace(tzinfo=None) - margin).date()
    hi_naive = we.replace(tzinfo=None) + margin

    # Without count we may skip directly to periods near the window.
    first_period = 0
    if count is None and lo_date > start_date:
        if freq == "DAILY":
            first_period = (lo_date - start_date).days // interval
        elif freq == "WEEKLY":
            first_period = (lo_date - start_date).days // (7 * interval)
            first_period = max(0, first_period - 1)
        else:
            months = (lo_date.year - start_date.year) * 12 + (
                lo_date.month - start_date.month
            )
            first_period = max(0, months // interval - 1)

    def periods():
        """Yield lists of nominal local dates for each period, in order."""
        k = first_period
        if freq == "DAILY":
            while True:
                yield [start_date + timedelta(days=k * interval)]
                k += 1
        elif freq == "WEEKLY":
            days = weekdays if weekdays is not None else [start_date.weekday()]
            week0 = start_date - timedelta(days=start_date.weekday())
            while True:
                base = week0 + timedelta(weeks=k * interval)
                yield [base + timedelta(days=d) for d in days]
                k += 1
        else:
            dom = start_date.day
            while True:
                m = start_date.month - 1 + k * interval
                y = start_date.year + m // 12
                m = m % 12 + 1
                if y > 9999:
                    return
                if dom <= calendar.monthrange(y, m)[1]:
                    yield [date(y, m, dom)]
                else:
                    # Yield a sentinel so the loop can still detect passing the window.
                    yield [None, date(y, m, 1)]
                k += 1

    out: list[tuple[datetime, datetime]] = []
    used = 0
    done = False
    for dates in periods():
        if dates and dates[0] is None:
            if datetime.combine(dates[1], time()) > hi_naive:
                break
            if until_date is not None and dates[1] > until_date:
                break
            continue
        for d in dates:
            if d < start_date:
                continue
            nominal = datetime.combine(d, start_time)
            if until_date is not None and d > until_date:
                done = True
                break
            if nominal > hi_naive:
                done = True
                break
            used += 1
            if nominal not in exdates:
                s = _to_utc(nominal, tz)
                e = s + dur
                if duration == 0:
                    if ws <= s < we:
                        out.append((s, e))
                elif s < we and e > ws:
                    out.append((s, e))
            if count is not None and used >= count:
                done = True
                break
        if done:
            break

    out.sort()
    return [{"start": s.strftime(_FMT), "end": e.strftime(_FMT)} for s, e in out]
