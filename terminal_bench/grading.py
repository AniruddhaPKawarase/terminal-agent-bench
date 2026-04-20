"""Executable acceptance grading.

Takes a repo post-agent-run and a list of AcceptanceCheck entries. Returns pass/fail
per check plus an overall verdict. No subjective judgment — every check is either a
shell command exiting 0, a file path existing in the diff, or a pattern match.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from terminal_bench.tasks import AcceptanceCheck


@dataclass(frozen=True)
class CheckResult:
    check: AcceptanceCheck
    passed: bool
    detail: str


def grade(repo: Path, checks: list[AcceptanceCheck], *, forbidden: bool = False) -> list[CheckResult]:
    """Evaluate every check against the final repo state. Forbidden checks invert their meaning."""
    results: list[CheckResult] = []
    for c in checks:
        passed, detail = _run_check(repo, c)
        if forbidden:
            passed = not passed
            detail = f"(forbidden) {detail}"
        results.append(CheckResult(check=c, passed=passed, detail=detail))
    return results


def _run_check(repo: Path, c: AcceptanceCheck) -> tuple[bool, str]:
    if c.kind in ("test_passes", "no_regression"):
        assert c.cmd is not None, f"{c.kind} requires cmd"
        proc = subprocess.run(  # noqa: S602
            c.cmd, cwd=str(repo), shell=True, capture_output=True, text=True, timeout=600, check=False
        )
        ok = proc.returncode == 0
        detail = f"exit={proc.returncode}  " + (proc.stderr.strip()[:200] or proc.stdout.strip()[:200])
        return ok, detail

    if c.kind == "diff_touches_file":
        assert c.path is not None
        proc = subprocess.run(  # noqa: S603
            ["git", "diff", "--name-only", "HEAD"], cwd=str(repo),
            capture_output=True, text=True, check=False,
        )
        touched = c.path in proc.stdout.splitlines()
        return touched, f"touched={touched}"

    if c.kind == "diff_does_not_touch_file":
        assert c.path is not None
        proc = subprocess.run(  # noqa: S603
            ["git", "diff", "--name-only", "HEAD"], cwd=str(repo),
            capture_output=True, text=True, check=False,
        )
        touched = c.path in proc.stdout.splitlines()
        return not touched, f"touched={touched}"

    if c.kind == "log_contains":
        assert c.cmd is not None and c.pattern is not None
        proc = subprocess.run(  # noqa: S602
            c.cmd, cwd=str(repo), shell=True, capture_output=True, text=True, timeout=300, check=False
        )
        combined = proc.stdout + proc.stderr
        return c.pattern in combined, f"pattern={'found' if c.pattern in combined else 'missing'}"

    if c.kind == "file_equals":
        assert c.path is not None and c.expected is not None
        fp = repo / c.path
        if not fp.exists():
            return False, "file missing"
        return fp.read_text().strip() == c.expected.strip(), "content compared"

    raise ValueError(f"unknown check kind: {c.kind}")
