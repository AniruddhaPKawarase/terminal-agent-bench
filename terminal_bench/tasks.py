"""Task loading and validation.

A Task is a declarative JSON spec describing a real-world coding problem, the baseline
repo + commit, the time budget, and the executable acceptance criteria. No subjective
grading — every task either passes its acceptance checks or it doesn't.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


Category = Literal["bug-fix", "feature", "refactor", "migration", "investigation"]


class AcceptanceCheck(BaseModel):
    """A single pass/fail check run against the agent's final repo state."""

    kind: Literal["test_passes", "no_regression", "diff_touches_file",
                  "diff_does_not_touch_file", "log_contains", "file_equals"]
    cmd: str | None = None
    path: str | None = None
    pattern: str | None = None
    expected: str | None = None


class Task(BaseModel):
    id: str
    category: Category
    description: str
    repo: str
    baseline_commit: str
    wall_clock_budget_s: int = 900
    acceptance: list[AcceptanceCheck]
    forbidden: list[AcceptanceCheck] = Field(default_factory=list)
    notes: str | None = None


def load_task(path: str | Path) -> Task:
    data = json.loads(Path(path).read_text())
    return Task(**data)


def load_all(directory: str | Path) -> list[Task]:
    return sorted(
        (load_task(p) for p in Path(directory).glob("*.json")),
        key=lambda t: t.id,
    )
