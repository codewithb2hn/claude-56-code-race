Create a file named `recurrence.py` in the current directory. Python 3.12, standard library only.

Implement:

    def expand(event: dict, window_start: str, window_end: str) -> list[dict]

It lists the occurrences of a recurring calendar event that overlap a UTC window.

`event` keys:
- `start`: local wall-clock start of the series, `"YYYY-MM-DDTHH:MM"`.
- `tz`: IANA time zone name.
- `duration_min`: length in minutes, integer, 0 or more.
- `freq`: `"DAILY"`, `"WEEKLY"` or `"MONTHLY"`.
- `interval`: optional integer, default 1.
- `byday`: optional list from `MO TU WE TH FR SA SU`. WEEKLY only.
- `count`: optional integer, 1 or more.
- `until`: optional local date `"YYYY-MM-DD"`, inclusive.
- `exdates`: optional list of local starts, `"YYYY-MM-DDTHH:MM"`, to leave out.

`window_start` and `window_end` are UTC, `"YYYY-MM-DDTHH:MMZ"`.

Rules:
1. Each occurrence keeps the same local wall-clock time, whatever the UTC offset is that day.
2. If that local time does not exist because clocks go forward, move it later by the length of the gap (02:30 becomes 03:30 for a one-hour gap). This changes only that occurrence.
3. If that local time happens twice because clocks go back, use the first one.
4. `duration_min` is real elapsed time.
5. MONTHLY repeats on the day of the month of `start`. Months without that day are skipped.
6. WEEKLY without `byday` repeats on the weekday of `start`. With `byday`, weeks begin on Monday and `interval` counts from the week that contains `start`. Days before `start` are not occurrences. `start` itself is an occurrence only if its weekday is listed. Repeated entries in `byday` have no extra effect.
7. `count` counts real occurrences: skipped months and days before `start` do not use it up. Occurrences removed by `exdates` do use it up.
8. `exdates` match the nominal local time, before any adjustment from rule 2.
9. `until` compares the nominal local date. If both `count` and `until` are given, whichever ends the series first applies.
10. An occurrence overlaps the window if it starts before `window_end` and ends after `window_start`. A zero-length occurrence is included if `window_start <= start < window_end`. If `window_start >= window_end`, return `[]`.
11. Raise `ValueError` for an unknown `freq`, `interval` below 1, `count` below 1, negative `duration_min`, `byday` with a `freq` other than WEEKLY, an empty `byday`, or an unknown day code.

Return dictionaries `{"start": "YYYY-MM-DDTHH:MMZ", "end": "YYYY-MM-DDTHH:MMZ"}` in UTC, sorted by start.

You may write and run your own checks with `python3`. Finish when `recurrence.py` is complete.
