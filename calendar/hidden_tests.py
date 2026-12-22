"""Frozen before any model run. Expected values were worked out by hand from TASK.md."""
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("recurrence", sys.argv[1]); mod = importlib.util.module_from_spec(spec)
T = []
def case(name, want, ev, a, b): T.append((name, want, ev, a, b))
def e(start, freq, tz="Europe/London", dur=60, **k): return dict(start=start, freq=freq, tz=tz, duration_min=dur, **k)
Y = ("2026-01-01T00:00Z", "2027-01-01T00:00Z")
# want: list of UTC starts, or list of (start, end), or ValueError
case("daily count", ["2026-01-05T09:00Z","2026-01-06T09:00Z","2026-01-07T09:00Z"], e("2026-01-05T09:00","DAILY",count=3), *Y)
case("daily interval", ["2026-01-05T09:00Z","2026-01-08T09:00Z","2026-01-11T09:00Z"], e("2026-01-05T09:00","DAILY",count=3,interval=3), *Y)
case("wall clock kept, spring", ["2026-03-28T09:00Z","2026-03-29T08:00Z","2026-03-30T08:00Z"], e("2026-03-28T09:00","DAILY",count=3), *Y)
case("wall clock kept, autumn", ["2026-10-24T08:00Z","2026-10-25T09:00Z","2026-10-26T09:00Z"], e("2026-10-24T09:00","DAILY",count=3), *Y)
case("gap London", ["2026-03-28T01:30Z","2026-03-29T01:30Z","2026-03-30T00:30Z"], e("2026-03-28T01:30","DAILY",count=3), *Y)
case("gap New York", ["2026-03-07T07:30Z","2026-03-08T07:30Z","2026-03-09T06:30Z"], e("2026-03-07T02:30","DAILY",tz="America/New_York",count=3), *Y)
case("gap half hour, Lord Howe", ["2026-10-02T15:45Z","2026-10-03T15:45Z","2026-10-04T15:15Z"], e("2026-10-03T02:15","DAILY",tz="Australia/Lord_Howe",count=3), *Y)
case("repeat uses first, London", ["2026-10-24T00:30Z","2026-10-25T00:30Z","2026-10-26T01:30Z"], e("2026-10-24T01:30","DAILY",count=3), *Y)
case("repeat uses first, New York", ["2026-10-31T05:30Z","2026-11-01T05:30Z","2026-11-02T06:30Z"], e("2026-10-31T01:30","DAILY",tz="America/New_York",count=3), *Y)
case("elapsed duration, spring", [("2026-03-29T00:30Z","2026-03-29T02:30Z")], e("2026-03-29T00:30","DAILY",dur=120,count=1), *Y)
case("elapsed duration, autumn", [("2026-10-24T23:30Z","2026-10-25T02:30Z")], e("2026-10-25T00:30","DAILY",dur=180,count=1), *Y)
case("elapsed duration from gap", [("2026-03-29T01:30Z","2026-03-29T02:15Z")], e("2026-03-29T01:30","DAILY",dur=45,count=1), *Y)
case("monthly 31 skips", ["2026-01-31T12:00Z","2026-03-31T11:00Z","2026-05-31T11:00Z","2026-07-31T11:00Z"], e("2026-01-31T12:00","MONTHLY",count=4), *Y)
case("monthly interval 2 on 31", ["2026-01-31T12:00Z","2026-03-31T11:00Z","2026-05-31T11:00Z","2026-07-31T11:00Z","2027-01-31T12:00Z"], e("2026-01-31T12:00","MONTHLY",interval=2,count=5), "2026-01-01T00:00Z","2028-01-01T00:00Z")
case("monthly 29 leap", ["2027-01-29T12:00Z","2027-03-29T11:00Z"], e("2026-12-29T12:00","MONTHLY",count=3), "2027-01-01T00:00Z","2028-01-01T00:00Z")
case("weekly default day", ["2026-01-07T10:00Z","2026-01-14T10:00Z"], e("2026-01-07T10:00","WEEKLY",count=2), *Y)
case("byday order and repeats", ["2026-01-05T10:00Z","2026-01-07T10:00Z","2026-01-09T10:00Z","2026-01-12T10:00Z"], e("2026-01-05T10:00","WEEKLY",byday=["FR","MO","WE","MO"],count=4), *Y)
case("start not in byday", ["2026-01-09T10:00Z","2026-01-13T10:00Z","2026-01-16T10:00Z"], e("2026-01-07T10:00","WEEKLY",byday=["TU","FR"],count=3), *Y)
case("biweekly from start week", ["2026-01-08T10:00Z","2026-01-19T10:00Z","2026-01-22T10:00Z","2026-02-02T10:00Z"], e("2026-01-07T10:00","WEEKLY",byday=["MO","TH"],interval=2,count=4), *Y)
case("biweekly sunday start", ["2026-01-11T10:00Z","2026-01-19T10:00Z","2026-01-25T10:00Z"], e("2026-01-11T10:00","WEEKLY",byday=["SU","MO"],interval=2,count=3), *Y)
case("exdate uses count", ["2026-01-05T09:00Z","2026-01-07T09:00Z"], e("2026-01-05T09:00","DAILY",count=3,exdates=["2026-01-06T09:00"]), *Y)
case("exdate nominal in gap", ["2026-03-28T01:30Z","2026-03-30T00:30Z"], e("2026-03-28T01:30","DAILY",count=3,exdates=["2026-03-29T01:30"]), *Y)
case("exdate adjusted time ignored", ["2026-03-28T01:30Z","2026-03-29T01:30Z"], e("2026-03-28T01:30","DAILY",count=2,exdates=["2026-03-29T02:30"]), *Y)
case("until inclusive, local date", ["2026-01-05T04:30Z","2026-01-06T04:30Z"], e("2026-01-04T23:30","DAILY",tz="America/New_York",until="2026-01-05"), *Y)
case("until before count", ["2026-01-05T09:00Z","2026-01-06T09:00Z"], e("2026-01-05T09:00","DAILY",count=9,until="2026-01-06"), *Y)
case("window edges", ["2026-01-06T09:00Z"], e("2026-01-05T09:00","DAILY"), "2026-01-05T10:00Z","2026-01-07T09:00Z")
case("long event overlaps in", ["2026-01-05T09:00Z","2026-01-06T09:00Z","2026-01-07T09:00Z"], e("2026-01-01T09:00","DAILY",dur=2880), "2026-01-07T08:00Z","2026-01-07T10:00Z")
case("zero length edges", ["2026-01-06T09:00Z"], e("2026-01-05T09:00","DAILY",dur=0), "2026-01-06T09:00Z","2026-01-07T09:00Z")
case("empty window", [], e("2026-01-05T09:00","DAILY"), "2026-01-06T09:00Z","2026-01-06T09:00Z")
case("far window", ["2056-07-03T08:00Z"], e("2026-01-05T09:00","DAILY"), "2056-07-03T00:00Z","2056-07-04T00:00Z")
case("bad interval", ValueError, e("2026-01-05T09:00","DAILY",interval=0), *Y)
case("byday not weekly", ValueError, e("2026-01-05T09:00","DAILY",byday=["MO"]), *Y)
case("empty byday", ValueError, e("2026-01-05T09:00","WEEKLY",byday=[]), *Y)
case("bad day code", ValueError, e("2026-01-05T09:00","WEEKLY",byday=["XX"]), *Y)
case("bad freq", ValueError, e("2026-01-05T09:00","YEARLY"), *Y)
failed = []
try: spec.loader.exec_module(mod)
except BaseException as x: failed = [f"import: {x!r}"] + [t[0] for t in T[1:]]
else:
    for name, want, ev, a, b in T:
        try: got = mod.expand(ev, a, b)
        except Exception as x: got = type(x)
        if want is ValueError: ok = isinstance(got, type) and issubclass(got, ValueError)
        else:
            try: ok = [(o["start"], o["end"]) if want and isinstance(want[0], tuple) else o["start"] for o in got] == want
            except Exception: ok = False
        if not ok: failed.append(name)
print(json.dumps({"passed": len(T)-len(failed), "total": len(T), "failed": failed}))
