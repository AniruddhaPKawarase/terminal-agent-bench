"""terminal-bench CLI: run, run-all, report, validate."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import click

from terminal_bench.harness import run_task
from terminal_bench.runners import REGISTRY, make_runner
from terminal_bench.tasks import load_all, load_task


@click.group()
def main() -> None:
    """Terminal AI coding agent benchmark harness."""


@main.command()
@click.option("--task", "task_path", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--tool", required=True, type=click.Choice(list(REGISTRY)))
@click.option("--out", "out_dir", type=click.Path(path_type=Path), default=Path("runs"))
def run(task_path: Path, tool: str, out_dir: Path) -> None:
    """Run one task with one tool. Produces runs/<task-id>-<tool>/result.json"""
    task = load_task(task_path)
    runner = make_runner(tool)
    runner.install_check()
    click.echo(f"Running {task.id} with {tool} (budget {task.wall_clock_budget_s}s)")
    result = run_task(task, runner, out_dir)
    click.echo(f"{'PASS' if result.passed else 'FAIL'} — {result.wall_time_s:.1f}s")


@main.command("run-all")
@click.option("--tasks-dir", type=click.Path(exists=True, path_type=Path), default=Path("tasks"))
@click.option("--tool", required=True, type=click.Choice(list(REGISTRY)))
@click.option("--out", "out_dir", type=click.Path(path_type=Path), default=Path("runs"))
@click.option("--parallel", type=int, default=1, help="(future) parallel execution")
def run_all(tasks_dir: Path, tool: str, out_dir: Path, parallel: int) -> None:
    """Run every task in a directory against one tool."""
    tasks = load_all(tasks_dir)
    runner = make_runner(tool)
    runner.install_check()
    results = [run_task(t, runner, out_dir) for t in tasks]
    passed = sum(1 for r in results if r.passed)
    click.echo(f"{tool}: {passed} / {len(results)}   median {statistics.median(r.wall_time_s for r in results):.1f}s")


@main.command()
@click.argument("runs_root", type=click.Path(exists=True, path_type=Path))
def report(runs_root: Path) -> None:
    """Collate runs/ into a markdown comparison report."""
    by_tool: dict[str, list[dict]] = {}
    for result_file in runs_root.rglob("result.json"):
        data = json.loads(result_file.read_text())
        by_tool.setdefault(data["tool"], []).append(data)

    click.echo("# Benchmark Report\n")
    click.echo("| Tool | Tasks | Passed | Median wall time |")
    click.echo("|------|-------|--------|-----------------|")
    for tool, rows in sorted(by_tool.items()):
        passed = sum(1 for r in rows if r["passed"])
        median = statistics.median(r["wall_time_s"] for r in rows) if rows else 0
        click.echo(f"| {tool} | {len(rows)} | {passed} | {median:.1f}s |")


@main.command()
@click.argument("task_path", type=click.Path(exists=True, path_type=Path))
def validate(task_path: Path) -> None:
    """Validate a task spec. Confirms it parses and has well-formed checks."""
    task = load_task(task_path)
    click.echo(f"OK: {task.id}  ({task.category})  "
               f"{len(task.acceptance)} accept / {len(task.forbidden)} forbid")


if __name__ == "__main__":
    sys.exit(main() or 0)
