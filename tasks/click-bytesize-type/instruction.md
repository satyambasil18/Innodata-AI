# ByteSize parameter type and format_bytes

Repository: `/app` (pallets/click, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). Implement the feature below. Do not modify existing tests; existing behaviour must keep working.

Add a byte-size parameter type and a formatter.

- `click.ByteSize(min=None, max=None)` (`name = "bytesize"`) and instance `click.BYTESIZE`, both exported. `convert` returns an `int` number of bytes. Accepts a number (decimal allowed) followed by an optional unit, case-insensitive, optional spaces: bare or `b` = bytes; `k m g t` and `KiB MiB GiB TiB` = powers of 1024; `KB MB GB TB` = powers of 1000. Fractions round down. An `int` is passed through (limits still apply).
- Invalid text fails with `'<value>' is not a valid size.`; limits fail with `'<value>' is smaller than the minimum of <min> bytes.` / `'<value>' is larger than the maximum of <max> bytes.`
- `to_info_dict()` adds `min`, `max`; `repr(BYTESIZE)` is `BYTESIZE`.
- Add `click.format_bytes(size, binary=True) -> str` (in `click.utils`, exported): below one unit `"<n> B"`; otherwise one decimal with a trailing `.0` removed and units `KiB MiB GiB TiB` (binary) or `KB MB GB TB` (decimal). Negative sizes raise `ValueError`.
