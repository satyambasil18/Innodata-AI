from __future__ import annotations
import json
from pathlib import Path
from pydantic import BaseModel, Field


class TaskSpec(BaseModel):
    slug: str
    title: str
    module: str
    difficulty: str = "medium"
    tags: list[str] = Field(default_factory=list)
    instruction: str


class GateResult(BaseModel):
    gate: str
    passed: bool
    detail: str = ""


class TaskReport(BaseModel):
    task: str
    gates: list[GateResult] = Field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(g.passed for g in self.gates)


def load_spec(src: Path) -> TaskSpec:
    return TaskSpec(**json.loads((src / "spec.json").read_text()))
