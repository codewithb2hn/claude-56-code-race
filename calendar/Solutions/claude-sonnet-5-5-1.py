from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

_DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FMT_LOCAL = "%Y-%m-%dT%H:%M"
_FMT_UTC = "%Y-%m-%dT%H:%MZ"


def _gen_dates(freq, start_d, interval, weekdays, limit):
    """Yield nominal occurrence dates in order, until date exceeds limit."""
    if freq == "DAILY":
        d = start_d
        step = timedelta(days=interval)
        while d <= limit:
            yield d
            d += step
    elif freq == "WEEKLY":
        monday = start_d - timedelta(days=start_d.weekday())
        wds = sorted(weekdays) if weekdays is not None else [start_d.weekday()]
        while monday <= limit:
            for wd in wds:
                d = monday + timedelta(days=wd)
                if d < start_d:
                    continue
                if d > limit:
                    return
                yield d
            monday += timedelta(days=7 * interval)
    else:  # MONTHLY
        m = start_d.year * 12 + start_d.month - 1
        while True:
            y, mo = divmod(m, 12)
            mo += 1
            if date(y, mo, 1) > limit:
                return
            if start_d.day <= calendar.monthrange(y, mo)[1]:
                d = date(y, mo, start_d.day)
                if d > limit:
                    return
                yield d
            m += interval


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    freq = event.get("freq")
    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError(f"unknown freq: {freq!r}")
    interval = event.get("interval")
    if interval is None:
        interval = 1
    if not isinstance(interval, int) or interval < 1:
        raise ValueError("interval must be >= 1")
    count = event.get("count")
    if count is not None and (not isinstance(count, int) or count < 1):
        raise ValueError("count must be >= 1")
    duration = event.get("duration_min")
    if not isinstance(duration, int) or duration < 0:
        raise ValueError("duration_min must be >= 0")
    byday = event.get("byday")
    weekdays = None
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday only valid with WEEKLY")
        if len(byday) == 0:
            raise ValueError("byday must not be empty")
        weekdays = set()
        for c in byday:
            if c not in _DAYS:
                raise ValueError(f"unknown day code: {c!r}")
            weekdays.add(_DAYS[c])

    tz = ZoneInfo(event["tz"])
    start = datetime.strptime(event["start"], _FMT_LOCAL)
    until = event.get("until")
    until_d = datetime.strptime(until, "%Y-%m-%d").date() if until else None
    exdates = {datetime.strptime(x, _FMT_LOCAL) for x in (event.get("exdates") or [])}

    ws = datetime.strptime(window_start, _FMT_UTC).replace(tzinfo=timezone.utc)
    we = datetime.strptime(window_end, _FMT_UTC).replace(tzinfo=timezone.utc)
    if ws >= we:
        return []

    limit = we.date() + timedelta(days=2)
    if until_d is not None and until_d < limit:
        limit = until_d

    dur = timedelta(minutes=duration)
    out = []
    n = 0
    for d in _gen_dates(freq, start.date(), interval, weekdays, limit):
        if count is not None and n >= count:
            break
        n += 1
        nominal = datetime.combine(d, start.time())
        if nominal in exdates:
            continue
        # fold=0: first instance when repeated; for a gap, the pre-transition
        # offset, which shifts the time later by exactly the gap length.
        s = nominal.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)
        e = s + dur
        if duration == 0:
            ok = ws <= s < we
        else:
            ok = s < we and e > ws
        if ok:
            out.append({"start": s.strftime(_FMT_UTC), "end": e.strftime(_FMT_UTC)})
    out.sort(key=lambda r: r["start"])
    return out
