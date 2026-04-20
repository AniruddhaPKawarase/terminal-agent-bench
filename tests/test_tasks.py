"""Task spec validation tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from terminal_bench.tasks import load_all, load_task


TASK_DIR = Path(__file__).parent.parent / "tasks"


def test_tasks_dir_exists():
    assert TASK_DIR.is_dir(), "tasks/ directory missing"


def test_all_tasks_parse():
    tasks = load_all(TASK_DIR)
    assert len(tasks) > 0, "no task JSON files found"
    for t in tasks:
        assert t.id
        assert t.category in ("bug-fix", "feature", "refactor", "migration", "investigation")
        assert t.acceptance, f"{t.id}: no acceptance checks"
        assert t.wall_clock_budget_s > 0


def test_ids_are_unique():
    tasks = load_all(TASK_DIR)
    ids = [t.id for t in tasks]
    assert len(ids) == len(set(ids)), "duplicate task ids"


def test_acceptance_checks_wellformed():
    for t in load_all(TASK_DIR):
        for c in t.acceptance:
            if c.kind in ("test_passes", "no_regression", "log_contains"):
                assert c.cmd, f"{t.id}: {c.kind} missing cmd"
            if c.kind in ("diff_touches_file", "diff_does_not_touch_file", "file_equals"):
                assert c.path, f"{t.id}: {c.kind} missing path"
