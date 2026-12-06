# prompt() retry limit

Repository: `/app` (pallets/click, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). Implement the feature below. Do not modify existing tests; existing behaviour must keep working.

Add an optional `max_attempts: int | None = None` keyword to `click.prompt` (all overloads).

- `None` keeps today's behaviour (ask forever).
- Each time the entered value is rejected by conversion (a `UsageError` from the type), the usual `Error: ...` line is shown and the attempt counts as failed. Empty input that is simply re-asked is not an attempt.
- When the number of failed attempts reaches `max_attempts`, print `Error: Too many invalid attempts (<n>).` (to stderr if `err=True`) and raise `click.Abort`.
- A valid value within the budget returns normally.
