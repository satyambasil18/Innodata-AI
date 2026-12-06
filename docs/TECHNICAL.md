# TaskForge - technical explanation (team NexusAI)

## Goal
Produce feature-development tasks for a pinned repository that are *valid* (fail before, pass after, no regressions),
*repeatable* (one command, runs in Docker) and *distinct*.

## Design decisions
* **Pinned commit, language-native tests.** Tasks use pallets/click 8.5.1 (`cf19179e...`) and pytest, as the track requires.
  The pipeline itself is Python (Typer CLI, Pydantic models, Jinja2 templates).
* **Spec first.** `spec.json` holds a precise behavioural specification. Tests are written from the spec only; gate G2
  rejects tasks whose instruction omits a public symbol the tests rely on, or whose tests copy solution lines.
* **Computed, not hand-written, test lists.** `pass_to_pass.json` = tests passing at the base commit (G0);
  `fail_to_pass.json` = feature tests that pass with the solution *and fail at base* (tests that already pass at base
  are excluded, otherwise a no-op agent would score above 0).
* **Reward.** Implemented in `taskforge/grade.py`: regression -> 0.0, else fraction of fail_to_pass passing.
* **Mutation testing (G6).** A small AST mutator flips comparison/boolean operators, `+`/`-`, and bool/int constants on
  exactly the lines the solution adds, then runs the feature tests. Surviving mutants are logged, not hidden.
  Current survivors are equivalent mutants (e.g. padding a list longer than needed; a default constant that cannot be
  observed) - see `evidence/mutants.json`.
* **Variation strategy.** Tasks target different modules (`types`, `core`, `formatting`, `termui`, `utils`) and different
  kinds of change (new type, new option semantics, new helper, new keyword argument). G7 enforces no shared symbols.

## Assumptions
* Network is allowed only while building the environment image (git fetch of the pinned commit); tests need none.
* Tasks are Python-3.12 images (`python:3.12-slim`); click requires >= 3.10.

## Reused components
pallets/click (BSD-3, task subject), pytest, Harbor 0.25.x (task format and runner), Typer, Pydantic, Jinja2.

## Models and tools used (declared)
* Claude (Anthropic) was used interactively during development to write the sample tasks' solutions, tests and the
  pipeline code; all outputs were checked by the gates above.
* The optional agent stage (`taskforge/agent.py`) calls the Claude API (model set by `TASKFORGE_MODEL`).

## Bugs the gates caught in our own tooling (kept for transparency)
1. Test ids containing `[...]` with `::` broke reward matching -> oracle scored 0.0 (G4). Fixed in `grade.key`.
2. Mutants of identical byte size reused stale `.pyc` bytecode and falsely survived (G6). Fixed with `-B` and cache removal.
3. Novelty/spec gates initially treated overridden methods (`convert`, `__init__`) as new symbols. Fixed to look at
   module-level names, then new attributes, then new keyword parameters.

## Limitations / next steps
* Official Harbor nop/oracle logs still to be produced on a Docker host (`scripts/run_harbor_validation.sh`).
* Separate verifier container (Harbor lint `shared-verifier` advisory).
* Only the pytest/Python path is implemented; zod (TypeScript) and jsoncpp (C++) would need new packagers.
* Mutation testing covers a limited operator set.
