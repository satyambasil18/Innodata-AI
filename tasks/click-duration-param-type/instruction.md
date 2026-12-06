# Duration parameter type

Repository: `/app` (pallets/click, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). Implement the feature below. Do not modify existing tests; existing behaviour must keep working.

Add a new parameter type for human-readable durations to click.

Requirements:
- Add class `click.Duration` (a `click.ParamType`, `name = "duration"`) and a ready-made instance `click.DURATION`; export both from the `click` package.
- `convert` accepts text made of one or more `<number><unit>` parts, optionally separated by whitespace, in any order. Units (case-insensitive): `w` (7 days), `d`, `h`, `m`, `s`, `ms`. Numbers may be decimal (`1.5h`). Each unit may appear at most once. Surrounding whitespace is ignored. Result is a `datetime.timedelta`.
- A `timedelta` passed in is returned unchanged (still subject to limits).
- Anything else (empty, unknown unit, repeated unit, no unit, negative) fails with message `'<value>' is not a valid duration.` (value stripped, shown with repr).
- `Duration(min=..., max=...)` take `timedelta` limits (inclusive). Violations fail with `'<value>' is shorter than the minimum of <min>.` / `'<value>' is longer than the maximum of <max>.` where the limit uses `str(timedelta)`.
- `to_info_dict()` adds `min` and `max` as seconds (float) or `None`; `repr(DURATION)` is `DURATION`.
- Must work as `type=` of options, with string or `timedelta` defaults and env vars.
