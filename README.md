# TaskForge - Coding Task Factory (team NexusAI)

Innodata AI Hackathon - Track 1 "Coding Task Factory".
TaskForge turns a pinned open-source repository into **validated, Harbor-format feature-development tasks**
and proves each one with automated gates instead of manual review.

* Base repository: [pallets/click](https://github.com/pallets/click), release 8.5.1,
  commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (full hash is in every `task.toml` as `base_commit`).
* Output: 5 distinct feature tasks in [`tasks/`](tasks) (no bug fixes, no network or credentials in tests).
* Harbor: `0.25.x` task layout (`instruction.md`, `task.toml`, `environment/`, `solution/`, `tests/`).

## The 5 sample tasks

| # | Task (`tasks/<slug>`) | Touches | fail_to_pass |
|---|---|---|---|
| 1 | `click-duration-param-type` - `click.Duration` / `DURATION` (`90s`, `2h30m`) | `types.py` | 22 |
| 2 | `click-mutually-exclusive-options` - `Option(mutually_exclusive=[...])` | `core.py` | 10 |
| 3 | `click-format-table` - `click.format_table()` aligned text tables | `formatting.py` | 11 |
| 4 | `click-prompt-max-attempts` - `click.prompt(max_attempts=N)` | `termui.py` | 8 |
| 5 | `click-bytesize-type` - `click.ByteSize` / `BYTESIZE` and `format_bytes()` | `types.py`, `utils.py` | 43 |

Every task has `pass_to_pass.json` = the 2,434 tests that pass on the untouched base commit.

## Pipeline

```
Pin -> Specify -> Build (solution patch + independent spec-only tests) -> Package (Harbor) -> Prove (gates)
```

| Gate | Check | How |
|---|---|---|
| G0 | baseline is green | full click suite at the pinned commit |
| G1 | feature is novel | new symbols are absent from the base source |
| G2 | spec is complete | every public new symbol is named in `instruction.md`; solution lines are not copied into tests |
| G3 | nop = 0.0 | tests added, no solution -> reward 0.0 |
| G4 | oracle = 1.0 | solution applied -> reward 1.0 |
| G5 | stable | oracle repeated 3x, same reward |
| G6 | tests are strong | AST mutation testing on the lines the solution adds, target kill-rate >= 80% |
| G7 | tasks are distinct | no two tasks add the same symbol |

Reward rule (`taskforge/grade.py`, copied into each task's `tests/`): any `pass_to_pass` regression -> `0.0`;
otherwise the share of `fail_to_pass` tests that pass (`1.0` = all).

## Quick start

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e . pytest          # Python >= 3.11, git required
taskforge init                   # pin click at the base commit into ./work/click
taskforge generate               # build Harbor task dirs into ./tasks
taskforge validate               # run gates G0-G7 -> evidence/report.json, evidence/mutants.json
taskforge report                 # Markdown summary
```

Official Harbor check (needs Docker):

```bash
./scripts/run_harbor_validation.sh   # nop must give 0.0, oracle 1.0 for every task
```

Or run everything in a container: `docker build -t taskforge . && docker run --rm taskforge --help`.

### Optional AI stage (new tasks)

`taskforge generate --draft-with-agent idea.json` asks Claude (two separate calls: implementer and test author, so
tests are not fitted to one solution) to draft a new task source. It needs `pip install -e .[agent]` and
`ANTHROPIC_API_KEY` in the environment. **No key is stored in this repo**, and every drafted task still has to pass G0-G7.

## Evidence

[`evidence/`](evidence): `RESULTS.md` (all gate outcomes), `report.json`, `mutants.json` (every mutant incl. survivors),
`environment.txt`, `harbor_lint.txt`. Details and honest limitations: [`docs/TECHNICAL.md`](docs/TECHNICAL.md).

## Status / honesty notes

* G0-G7 above were executed for real with local pytest (Python 3.13, click 8.5.1). The cloud sandbox used to build this
  had **no Docker daemon**, so the official `harbor run -a nop/oracle` runs are scripted
  (`scripts/run_harbor_validation.sh`) but their logs are *not* in `evidence/` yet.
* The 5 sample tasks' solutions and tests were authored interactively with Claude (Anthropic) and then validated by the
  gates; they were not produced by the unattended agent stage. Declared in `docs/TECHNICAL.md`.
* `harbor lint` reports one advisory per task (`shared-verifier`: verifier runs in the agent container). The tests are
  copied in only at verification time; switching to a separate verifier container is listed as future work.

License: MIT.
