"""Grading logic tests."""
from __future__ import annotations

import subprocess
from pathlib import Path

from terminal_bench.grading import grade
from terminal_bench.tasks import AcceptanceCheck


def _mkrepo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=str(repo), check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=str(repo), check=True)
    for name, body in files.items():
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
    subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo), check=True, capture_output=True)
    return repo


def test_test_passes_check(tmp_path):
    repo = _mkrepo(tmp_path, {"run.sh": "exit 0\n"})
    results = grade(repo, [AcceptanceCheck(kind="test_passes", cmd="sh run.sh")])
    assert results[0].passed is True


def test_test_fails_check(tmp_path):
    repo = _mkrepo(tmp_path, {"run.sh": "exit 1\n"})
    results = grade(repo, [AcceptanceCheck(kind="test_passes", cmd="sh run.sh")])
    assert results[0].passed is False


def test_diff_touches_detection(tmp_path):
    repo = _mkrepo(tmp_path, {"a.py": "print('hi')\n"})
    (repo / "a.py").write_text("print('bye')\n")
    results = grade(repo, [AcceptanceCheck(kind="diff_touches_file", path="a.py")])
    assert results[0].passed is True
