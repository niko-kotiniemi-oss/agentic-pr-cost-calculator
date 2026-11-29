"""The cloud session hook installs the tools inside the project, or not at all.

The hook runs each install step even when an earlier one failed, so it cannot
use `set -e`, and a failed `cd` would otherwise leave every step running in
whatever folder the hook started in. ShellCheck is installed after the lock, by
its script alone (R327, DR-331). Claude Code gives the agent a start hook's
output only where the hook exits 0, so the hook always exits 0, and its output
holds nothing but its message, which where a step failed names each step that
did and tells the agent to stop and tell the owner (DR-330). These tests run the
real hook with stand-in commands that record where they ran.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".claude" / "hooks" / "session-start.sh"

STAND_IN = """#!/bin/sh
printf '%s %s\\n' "$(basename "$0") $*" "$PWD" >> "$STAND_IN_LOG"
echo "$(basename "$0") printed this"
case "|${STAND_IN_FAILS:-}|" in
  *"|$(basename "$0") $*|"*) exit 1 ;;
esac
if [ "$(basename "$0")" = python3 ] && [ "$*" = "-m venv .venv" ]; then
  mkdir -p .venv/bin
  cp "$0" .venv/bin/pip
fi
"""


INSTALL_SHELLCHECK = "python3 -I scripts/install_shellcheck.py"
INSTALL_LOCK = "pip install -q --require-hashes --only-binary :all: -r requirements-dev.txt"
TOLD = "session-start: this hook did not install {}, so stop and tell the owner rather than"
TOLD += " install another way"


def run_hook(
    tmp_path: Path, project: Path, fails: Sequence[str] = ()
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("claude", "npm", "python3"):
        (bin_dir / name).write_text(STAND_IN)
        (bin_dir / name).chmod(0o755)
    log = tmp_path / "ran.log"
    started_in = tmp_path / "elsewhere"
    started_in.mkdir()
    env = {
        "PATH": f"{bin_dir}:/usr/bin:/bin",
        "CLAUDE_CODE_REMOTE": "true",
        "CLAUDE_PROJECT_DIR": str(project),
        "STAND_IN_LOG": str(log),
        "STAND_IN_FAILS": "|".join(fails),
        "HOME": os.environ.get("HOME", str(tmp_path)),
    }
    done = subprocess.run(
        ["bash", str(HOOK)], cwd=started_in, env=env, capture_output=True, text=True
    )
    ran = log.read_text().splitlines() if log.exists() else []
    return done, ran


def message(done: subprocess.CompletedProcess[str]) -> str:
    """The message of the hook's output, which holds nothing else, given to the agent and
    to the person alike, as Claude Code reads a start hook's JSON."""
    given = json.loads(done.stdout)
    told = given.get("systemMessage")
    assert given == {
        "systemMessage": told,
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": told},
    }
    assert isinstance(told, str)
    return told


def test_the_hook_runs_every_step_inside_the_project(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(tmp_path, project)
    assert done.returncode == 0, done.stderr
    assert [line.split()[0] for line in ran] == [
        "claude",
        "claude",
        "npm",
        "python3",
        "pip",
        "python3",
    ]
    assert ran[-1] == f"{INSTALL_SHELLCHECK} {project}"
    assert all(line.endswith(f" {project}") for line in ran), ran
    assert done.stdout == ""
    assert done.stderr.count(" printed this") == len(ran)


@pytest.mark.parametrize(
    ("fails", "named"),
    [
        ("claude plugin marketplace add ./", "the vendored Superpowers plugin"),
        ("claude plugin install superpowers@vendored", "the vendored Superpowers plugin"),
        ("npm ci --ignore-scripts --no-audit --no-fund", "the npm packages of package-lock.json"),
        ("python3 -m venv .venv", "the Python development tools of requirements-dev.txt"),
        (INSTALL_LOCK, "the Python development tools of requirements-dev.txt"),
        (INSTALL_SHELLCHECK, "ShellCheck by scripts/install_shellcheck.py"),
    ],
)
def test_a_failed_step_is_named_to_the_agent_and_every_other_step_still_runs(
    tmp_path: Path, fails: str, named: str
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(tmp_path, project, [fails])
    assert done.returncode == 0, done.stderr
    assert message(done) == TOLD.format(named)
    assert ran[-1] == f"{INSTALL_SHELLCHECK} {project}"


def test_each_step_that_failed_is_named(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, _ = run_hook(
        tmp_path, project, ["npm ci --ignore-scripts --no-audit --no-fund", INSTALL_SHELLCHECK]
    )
    assert done.returncode == 0, done.stderr
    assert message(done) == TOLD.format(
        "the npm packages of package-lock.json, nor ShellCheck by scripts/install_shellcheck.py"
    )


def test_the_hook_runs_nothing_when_it_cannot_enter_the_project(tmp_path: Path) -> None:
    done, ran = run_hook(tmp_path, tmp_path / "missing")
    assert done.returncode == 0, done.stderr
    assert ran == []
    assert message(done) == TOLD.format("anything, since it could not enter the project's folder")
