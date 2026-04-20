"""End-to-end task runner: clone → run agent → grade → record."""
from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass, asdict
from pathlib import Path

from terminal_bench.grading import CheckResult, grade
from terminal_bench.runners import ToolRunner
from terminal_bench.tasks import Task


@dataclass
class TaskResult:
    task_id: str
    tool: str
    passed: bool
    wall_time_s: float
    tokens_used: int | None
    acceptance_results: list[dict]
    forbidden_results: list[dict]
    exit_code: int
    stdout_tail: str
    stderr_tail: str


def run_task(task: Task, runner: ToolRunner, out_dir: Path) -> TaskResult:
    """Clone the baseline repo, run the agent, grade the result, persist the run."""
    out_dir.mkdir(parents=True, exist_ok=True)
    workdir = out_dir / f"{task.id}-{runner.name}"
    if workdir.exists():
        subprocess.run(["rm", "-rf", str(workdir)], check=True)  # noqa: S603,S607
    workdir.mkdir()

    # 1. clone baseline
    subprocess.run(
        ["git", "clone", "--depth", "50", task.repo, str(workdir / "repo")],
        check=True, capture_output=True,  # noqa: S603,S607
    )
    repo = workdir / "repo"
    subprocess.run(  # noqa: S603,S607
        ["git", "checkout", task.baseline_commit], cwd=str(repo), check=True, capture_output=True
    )

    # 2. run the agent
    run_out = runner.run(repo, task.description, task.wall_clock_budget_s)

    # 3. grade
    acc = grade(repo, task.acceptance, forbidden=False)
    forb = grade(repo, task.forbidden, forbidden=True)
    passed = all(r.passed for r in acc) and all(r.passed for r in forb)

    result = TaskResult(
        task_id=task.id,
        tool=runner.name,
        passed=passed,
        wall_time_s=run_out.wall_time_s,
        tokens_used=run_out.tokens_used,
        acceptance_results=[_serialize(r) for r in acc],
        forbidden_results=[_serialize(r) for r in forb],
        exit_code=run_out.exit_code,
        stdout_tail=run_out.stdout[-2000:],
        stderr_tail=run_out.stderr[-2000:],
    )

    (workdir / "result.json").write_text(json.dumps(asdict(result), indent=2))
    return result


def _serialize(r: CheckResult) -> dict:
    return {"kind": r.check.kind, "passed": r.passed, "detail": r.detail}
