# Aligned plain-text table helper

Repository: `/app` (pallets/click, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). Implement the feature below. Do not modify existing tests; existing behaviour must keep working.

Add `click.format_table(rows, headers=None, align=None, padding=2) -> str` (defined in `click.formatting`, exported from `click`).

- Cells are converted with `str`. Column widths use `click._compat.term_len`, so ANSI styling does not shift columns.
- Rows shorter than the widest row are padded with empty cells.
- Columns are separated by `padding` spaces; trailing whitespace is stripped from every line; lines are joined with `\n` (no trailing newline).
- `align` is a per-column sequence of `"l"` or `"r"`; missing entries default to left.
- If `headers` is given, it is the first line followed by a rule line made of `-` repeated to each column width.
- No rows and no headers returns `""`; headers with no rows returns header and rule lines.
