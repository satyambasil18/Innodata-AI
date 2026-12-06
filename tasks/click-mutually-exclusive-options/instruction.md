# Mutually exclusive options

Repository: `/app` (pallets/click, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). Implement the feature below. Do not modify existing tests; existing behaviour must keep working.

Let an option declare that it cannot be combined with other parameters on the command line.

Requirements:
- `click.Option` gets a new keyword `mutually_exclusive`: a sequence of parameter *names* (or a single name string). It is stored as a tuple on `option.mutually_exclusive` (default `()`).
- If the option and any listed parameter are both given explicitly on the command line, parsing fails with a usage error (exit code 2): `Option '<this>' cannot be used together with '<other>'.` using each parameter's usual error hint (e.g. `'--json'`).
- Declaring the rule on only one of the two options is enough, and the order on the command line does not matter.
- Values that come from defaults or environment variables do not count as given.
- Behaviour of options without `mutually_exclusive` must not change.
