"""Tool adapters — uniform interface for spawning each terminal agent against a task.

Each Runner knows:
  - how to install / invoke its tool
  - how to pass the task prompt
  - how to enforce the wall-clock budget
  - how to capture stdout / stderr / token usage

The harness drives them all through one interface so adding a new tool (Gemini CLI,
Cursor Agent, Aider, etc.) is a ~30-line diff.
"""
from __future__ import annotations

import os
import shlex
import subprocess
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunOutput:
    exit_code: int
    stdout: str
    stderr: str
    wall_time_s: float
    tokens_used: int | None = None  # tools that report it fill this; others leave None


class ToolRunner(ABC):
    name: str

    @abstractmethod
    def install_check(self) -> None:
        """Raise if the tool isn't installed / configured."""

    @abstractmethod
    def run(self, workdir: Path, prompt: str, budget_s: int) -> RunOutput: ...


def _run_cmd(cmd: list[str], cwd: Path, timeout: int) -> RunOutput:
    t0 = time.monotonic()
    try:
        proc = subprocess.run(  # noqa: S603 — cmd is internal
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        exit_code = proc.returncode
        out, err = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        exit_code = 124
        out = exc.stdout.decode() if exc.stdout else ""
        err = (exc.stderr.decode() if exc.stderr else "") + "\n<wall-clock budget exceeded>"
    return RunOutput(
        exit_code=exit_code,
        stdout=out,
        stderr=err,
        wall_time_s=time.monotonic() - t0,
    )


class ClaudeCodeRunner(ToolRunner):
    """Invokes Claude Code CLI. Requires ANTHROPIC_API_KEY."""
    name = "claude-code"

    def install_check(self) -> None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY not set")
        which = subprocess.run(["which", "claude"], capture_output=True, text=True)  # noqa: S607
        if which.returncode != 0:
            raise RuntimeError("`claude` CLI not found on PATH. Install from claude.ai/code.")

    def run(self, workdir: Path, prompt: str, budget_s: int) -> RunOutput:
        # Non-interactive execution — headless mode with the prompt as the goal.
        cmd = [
            "claude",
            "--headless",
            "--dangerously-skip-permissions",
            "--timeout", str(budget_s),
            prompt,
        ]
        return _run_cmd(cmd, workdir, budget_s + 30)


class CodexCLIRunner(ToolRunner):
    """OpenAI Codex CLI. Requires OPENAI_API_KEY."""
    name = "codex-cli"

    def install_check(self) -> None:
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY not set")
        which = subprocess.run(["which", "codex"], capture_output=True, text=True)  # noqa: S607
        if which.returncode != 0:
            raise RuntimeError("`codex` CLI not found on PATH.")

    def run(self, workdir: Path, prompt: str, budget_s: int) -> RunOutput:
        cmd = [
            "codex",
            "--headless",
            "--auto",
            "--timeout", str(budget_s),
            "-p", prompt,
        ]
        return _run_cmd(cmd, workdir, budget_s + 30)


class HermesRunner(ToolRunner):
    """NousResearch Hermes Agent. Works with frontier API keys or a local backend."""
    name = "hermes"

    def install_check(self) -> None:
        which = subprocess.run(["which", "hermes"], capture_output=True, text=True)  # noqa: S607
        if which.returncode != 0:
            raise RuntimeError("`hermes` CLI not found on PATH. Install hermes-agent.")

    def run(self, workdir: Path, prompt: str, budget_s: int) -> RunOutput:
        cmd = [
            "hermes",
            "run",
            "--worktree-parallelism", "auto",
            "--budget", str(budget_s),
            "--", prompt,
        ]
        return _run_cmd(cmd, workdir, budget_s + 30)


REGISTRY: dict[str, type[ToolRunner]] = {
    "claude-code": ClaudeCodeRunner,
    "codex-cli": CodexCLIRunner,
    "hermes": HermesRunner,
}


def make_runner(name: str) -> ToolRunner:
    if name not in REGISTRY:
        raise ValueError(f"unknown tool: {name}. Known: {sorted(REGISTRY)}")
    return REGISTRY[name]()
