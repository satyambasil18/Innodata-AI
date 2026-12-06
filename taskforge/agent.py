"""Optional AI stage: draft a new task (spec + patch + tests) with the Claude API.

Needs `pip install taskforge[agent]` and ANTHROPIC_API_KEY in the environment.
No key is ever stored in this repository. Two separate calls are made on purpose:
the *implementer* sees only the spec, the *test author* sees only the spec, so
tests are not fitted to one particular solution. Output goes to a task-source
directory and must still pass every gate before it is packaged.
"""
from __future__ import annotations
import json
import os
from pathlib import Path

MODEL = os.environ.get("TASKFORGE_MODEL", "claude-sonnet-4-5")

IMPLEMENTER = ("You implement a feature in pallets/click at a pinned commit. Return a unified diff "
               "only (git apply compatible). No bug fixes; do not touch existing tests.")
TEST_AUTHOR = ("You write pytest tests for a click feature from the specification ONLY. Tests must "
               "not use the network, must fail on the base commit and pass on a correct solution.")


def _ask(system: str, user: str) -> str:
    import anthropic  # imported lazily so the base install has no API dependency
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    msg = client.messages.create(model=MODEL, max_tokens=8000, system=system,
                                 messages=[{"role": "user", "content": user}])
    return msg.content[0].text


def draft(idea: dict, out: Path) -> Path:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("ANTHROPIC_API_KEY is not set; the agent stage is optional "
                         "(the bundled tasks_src/ tasks need no key).")
    out.mkdir(parents=True, exist_ok=True)
    spec = _ask("Write a precise, testable feature specification (JSON with slug,title,module,"
                "difficulty,tags,instruction).", json.dumps(idea))
    (out / "spec.json").write_text(spec)
    (out / "solution.patch").write_text(_ask(IMPLEMENTER, spec))
    (out / "test_feature.py").write_text(_ask(TEST_AUTHOR, spec))
    return out
