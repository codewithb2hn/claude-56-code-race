from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo

_DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FMT = "%Y-%m-%dT%H:%M"


def _to_utc(naive: datetime, tz: ZoneInfo) -> datetime:
    # fold=0: first occurrence when ambiguous; for a gap the pre-transition
    # offset is used, which shifts the time later by exactly the gap length.
    return naive.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)


def _nominals(start: datetime, freq: str, interval: int, byday):
    t = start.time()
    d0 = start.date()
    try:
        if freq == "DAILY":
            k = 0
            while True:
                yield datetime.combine(d0 + timedelta(days=k * interval), t)
                k += 1
        elif freq == "WEEKLY":
            if byday is None:
                k = 0
                while True:
                    yield datetime.combine(d0 + timedelta(weeks=k * interval), t)
                    k += 1
            else:
                days = sorted({_DAYS[b] for b in byday})
                monday = d0 - timedelta(days=d0.weekday())
                k = 0
                while True:
                    wk = monday + timedelta(weeks=k * interval)
                    for wd in days:
                        d = wk + timedelta(days=wd)
                        if d >= d0:
                            yield datetime.combine(d, t)
                    k += 1
        else:
            k = 0
            while True:
                m = d0.year * 12 + (d0.month - 1) + k * interval
                y, mo = divmod(m, 12)
                if y > 9999:
                    return
                try:
                    yield datetime.combine(date(y, mo + 1, d0.day), t)
                except ValueError:
                    pass
                k += 1
    except OverflowError:
        return


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    freq = event.get("freq")
    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("unknown freq")
    interval = event.get("interval")
    if interval is None:
        interval = 1
    if not isinstance(interval, int) or interval < 1:
        raise ValueError("bad interval")
    count = event.get("count")
    if count is not None and (not isinstance(count, int) or count < 1):
        raise ValueError("bad count")
    dur = event.get("duration_min")
    if not isinstance(dur, int) or dur < 0:
        raise ValueError("bad duration_min")
    byday = event.get("byday")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday requires WEEKLY")
        if len(byday) == 0:
            raise ValueError("empty byday")
        for b in byday:
            if b not in _DAYS:
                raise ValueError("unknown day code")

    tz = ZoneInfo(event["tz"])
    start = datetime.strptime(event["start"], _FMT)
    until = event.get("until")
    until_d = datetime.strptime(until, "%Y-%m-%d").date() if until else None
    exdates = {datetime.strptime(x, _FMT) for x in (event.get("exdates") or [])}

    ws = datetime.strptime(window_start, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    we = datetime.strptime(window_end, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    if ws >= we:
        return []

    limit = (we + timedelta(days=2)).date()
    dur_td = timedelta(minutes=dur)
    out = []
    n = 0
    for nom in _nominals(start, freq, interval, byday):
        d = nom.date()
        if until_d is not None and d > until_d:
            break
        if d > limit:
            break
        n += 1
        if count is not None and n > count:
            break
        if nom in exdates:
            continue
        s = _to_utc(nom, tz)
        e = s + dur_td
        if dur == 0:
            ok = ws <= s < we
        else:
            ok = s < we and e > ws
        if ok:
            out.append((s, e))
    out.sort()
    f = "%Y-%m-%dT%H:%MZ"
    return [{"start": s.strftime(f), "end": e.strftime(f)} for s, e in out]
