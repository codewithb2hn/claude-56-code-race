from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo

_DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
_FMT = "%Y-%m-%dT%H:%MZ"


def _nominal(start, freq, interval, byday):
    """Yield nominal local datetimes in order, unbounded."""
    t = start.time()
    d0 = start.date()
    try:
        if freq == "DAILY":
            k = 0
            while True:
                yield datetime.combine(d0 + timedelta(days=k * interval), t)
                k += 1
        elif freq == "WEEKLY":
            days = sorted({_DAYS[x] for x in byday}) if byday else [d0.weekday()]
            monday = d0 - timedelta(days=d0.weekday())
            w = 0
            while True:
                m = monday + timedelta(days=7 * interval * w)
                for wd in days:
                    d = m + timedelta(days=wd)
                    if d >= d0:
                        yield datetime.combine(d, t)
                w += 1
        else:
            k = 0
            while True:
                total = d0.year * 12 + (d0.month - 1) + k * interval
                y, mo = divmod(total, 12)
                try:
                    d = date(y, mo + 1, d0.day)
                except ValueError:
                    d = None
                if d is not None:
                    yield datetime.combine(d, t)
                k += 1
                if y > 9999:
                    return
    except OverflowError:
        return


def expand(event: dict, window_start: str, window_end: str) -> list[dict]:
    freq = event.get("freq")
    if freq not in ("DAILY", "WEEKLY", "MONTHLY"):
        raise ValueError("unknown freq")
    interval = event.get("interval")
    if interval is None:
        interval = 1
    if interval < 1:
        raise ValueError("interval must be >= 1")
    count = event.get("count")
    if count is not None and count < 1:
        raise ValueError("count must be >= 1")
    dur = event["duration_min"]
    if dur < 0:
        raise ValueError("negative duration")
    byday = event.get("byday")
    if byday is not None:
        if freq != "WEEKLY":
            raise ValueError("byday requires WEEKLY")
        if len(byday) == 0:
            raise ValueError("empty byday")
        for x in byday:
            if x not in _DAYS:
                raise ValueError("unknown day code")

    ws = datetime.strptime(window_start, _FMT).replace(tzinfo=timezone.utc)
    we = datetime.strptime(window_end, _FMT).replace(tzinfo=timezone.utc)
    if ws >= we:
        return []

    tz = ZoneInfo(event["tz"])
    start = datetime.strptime(event["start"], "%Y-%m-%dT%H:%M")
    until = event.get("until")
    until_d = datetime.strptime(until, "%Y-%m-%d").date() if until else None
    ex = {datetime.strptime(x, "%Y-%m-%dT%H:%M") for x in (event.get("exdates") or [])}
    stop_date = (we + timedelta(days=2)).date()

    out = []
    n = 0
    for nom in _nominal(start, freq, interval, byday):
        if until_d is not None and nom.date() > until_d:
            break
        if nom.date() > stop_date:
            break
        n += 1
        if count is not None and n > count:
            break
        if nom in ex:
            continue
        # fold=0: gap -> pre-transition offset (shifts later by gap); overlap -> first
        s = nom.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)
        e = s + timedelta(minutes=dur)
        if dur == 0:
            ok = ws <= s < we
        else:
            ok = s < we and e > ws
        if ok:
            out.append({"start": s.strftime(_FMT), "end": e.strftime(_FMT)})
    out.sort(key=lambda r: r["start"])
    return out
