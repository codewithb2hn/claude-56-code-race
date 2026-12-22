"""Expand recurring calendar events into UTC occurrences within a window."""

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

_DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FREQS = ("DAILY", "WEEKLY", "MONTHLY")
_SLACK = timedelta(days=3)  # covers any UTC offset difference


def _parse_utc(s: str) -> datetime:
    if not isinstance(s, str) or not s.endswith("Z"):
        raise ValueError(f"bad UTC time: {s!r}")
    return datetime.strptime(s[:-1], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)


def _fmt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%MZ")


def _to_utc(local: datetime, tz: ZoneInfo) -> datetime:
    # fold=0: for ambiguous times picks the first instance; for nonexistent
    # times uses the pre-transition offset, which shifts forward by the gap.
    return local.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)


def _validate(event: dict):
    freq = event.get("freq")
    if freq not in _FREQS:
        raise ValueError(f"unknown freq: {freq!r}")
    interval = event.get("interval", 1)
    if interval is None:
        interval = 1
    if not isinstance(interval, int) or interval < 1:
        raise ValueError("interval must be an integer >= 1")
    count = event.get("count")
    if count is not None and (not isinstance(count, int) or count < 1):
        raise ValueError("count must be an integer >= 1")
    duration = event.get("duration_min")
    if not isinstance(duration, int) or duration < 0:
        raise ValueError("duration_min must be an integer >= 0")
    byday = event.get("byday")
    days = None
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday is only allowed with WEEKLY")
        if len(byday) == 0:
            raise ValueError("byday must not be empty")
        for d in byday:
            if d not in _DAYS:
                raise ValueError(f"unknown day code: {d!r}")
        days = sorted({_DAYS[d] for d in byday})
    return freq, interval, count, duration, days


def _nominal_starts(freq, interval, days, start: datetime, k0: int):
    """Yield nominal local starts in order, beginning at period index k0."""
    t = start.time()
    sd = start.date()
    k = k0
    try:
        if freq == "DAILY":
            while True:
                yield datetime.combine(sd + timedelta(days=k * interval), t)
                k += 1
        elif freq == "WEEKLY":
            if days is None:
                days = [sd.weekday()]
            monday = sd - timedelta(days=sd.weekday())
            while True:
                wk = monday + timedelta(weeks=k * interval)
                for d in days:
                    day = wk + timedelta(days=d)
                    if day < sd:
                        continue
                    yield datetime.combine(day, t)
                k += 1
        else:  # MONTHLY
            base = sd.year * 12 + (sd.month - 1)
            while True:
                m = base + k * interval
                y, mo = divmod(m, 12)
                if y > 9999:
                    return
                try:
                    day = date(y, mo + 1, sd.day)
                except ValueError:
                    k += 1
                    continue
                yield datetime.combine(day, t)
                k += 1
    except (OverflowError, ValueError):
        return


def _skip_periods(freq, interval, start: datetime, lower: datetime) -> int:
    """Period index safely at or before the first one that can reach `lower`."""
    if lower <= start:
        return 0
    if freq == "DAILY":
        k = (lower.date() - start.date()).days // interval
    elif freq == "WEEKLY":
        k = (lower.date() - start.date()).days // (7 * interval)
    else:
        months = (lower.year - start.year) * 12 + (lower.month - start.month)
        k = months // interval
    return max(0, k - 1)


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    freq, interval, count, duration, days = _validate(event)
    ws = _parse_utc(window_start)
    we = _parse_utc(window_end)
    if ws >= we:
        return []

    tz = ZoneInfo(event["tz"])
    start = datetime.strptime(event["start"], "%Y-%m-%dT%H:%M")
    until = event.get("until")
    until_d = date.fromisoformat(until) if until is not None else None
    exdates = {
        datetime.strptime(x, "%Y-%m-%dT%H:%M") for x in (event.get("exdates") or [])
    }
    dur = timedelta(minutes=duration)

    # Nominal local bounds (naive) beyond which nothing can overlap.
    ws_naive = ws.replace(tzinfo=None)
    we_naive = we.replace(tzinfo=None)
    upper = we_naive + _SLACK
    try:
        lower = ws_naive - dur - _SLACK
    except OverflowError:
        lower = datetime.min

    k0 = 0
    if count is None:
        k0 = _skip_periods(freq, interval, start, lower)

    result = []
    n = 0
    for nominal in _nominal_starts(freq, interval, days, start, k0):
        if until_d is not None and nominal.date() > until_d:
            break
        if count is not None and n >= count:
            break
        if nominal > upper:
            break
        n += 1
        if nominal in exdates:
            continue
        s = _to_utc(nominal, tz)
        e = s + dur
        if duration == 0:
            ok = ws <= s < we
        else:
            ok = s < we and e > ws
        if ok:
            result.append((s, e))

    result.sort()
    return [{"start": _fmt(s), "end": _fmt(e)} for s, e in result]
