"""The cloud session hook installs the tools inside the project, or not at all.

The hook runs each install step even when an earlier one failed, so it cannot
use `set -e`, and a failed `cd` would otherwise leave every step running in
whatever folder the hook started in. ShellCheck is installed after the lock, by
its script alone (R327, DR-331). Claude Code gives the agent a start hook's
output only where the hook exits 0, so the hook always exits 0, and its output
holds nothing but its message, which where a step failed names each step that
did and tells the agent to stop and tell the owner (DR-330). Claude Code stops
the hook at the limit that its settings give it, and a hook stopped there prints
nothing, so every step runs within a budget of the hook's own, under that limit,
and one that runs out of it is stopped, with every process of its session, and
named like one that failed. The hook stops it itself, whatever the system's
`timeout` does, and leaves nothing running that holds its output open. These
tests run the real hook, or a copy of it with another budget, with stand-in
commands that record where they ran, and each that runs it fails where the
hook's output stays open.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from collections.abc import Sequence
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".claude" / "hooks" / "session-start.sh"

STAND_IN = """#!/bin/sh
printf '%s %s\\n' "$(basename "$0") $*" "$PWD" >> "$STAND_IN_LOG"
echo "$(basename "$0") printed this"
case "|${STAND_IN_SLEEPS:-}|" in
  *"|$(basename "$0") $*|"*) sleep 60 ;;
esac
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
INSTALLS = [
    "the vendored Superpowers plugin",
    "the npm packages of package-lock.json",
    "the Python development tools of requirements-dev.txt",
    "ShellCheck by scripts/install_shellcheck.py",
]
BUDGET = re.compile(r"^BUDGET=(?P<seconds>\d+)$", re.MULTILINE)
# What the hook needs of Claude Code's limit after its budget: the time to stop the step
# that runs and to print its message.
MARGIN = 10
# How long a test lets the hook's output stay open, which Claude Code waits for: far more
# than a run of the hook with stand-ins takes, and far less than the stand-in's sleep.
ENDS_WITHIN = 30
# A `timeout` that stops nothing: it runs its command, after its options and its duration.
# On GitHub's runner of Ubuntu 26.04, the system's own left a process of a step that overran
# the hook's budget running to its end.
STOPS_NOTHING = """#!/bin/sh
while [ "$#" -gt 0 ]; do
  case "$1" in
    -s | -k) shift 2 ;;
    -*) shift ;;
    *) break ;;
  esac
done
shift
exec "$@"
"""


def run_hook(
    tmp_path: Path,
    project: Path,
    fails: Sequence[str] = (),
    *,
    hook: Path = HOOK,
    sleeps: Sequence[str] = (),
    env_file: Path | None = None,
    system_timeout: str | None = None,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_ins = dict.fromkeys(("claude", "npm", "python3"), STAND_IN)
    if system_timeout is not None:
        stand_ins["timeout"] = system_timeout
    for name, text in stand_ins.items():
        (bin_dir / name).write_text(text)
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
        "STAND_IN_SLEEPS": "|".join(sleeps),
        "HOME": os.environ.get("HOME", str(tmp_path)),
        **({"CLAUDE_ENV_FILE": str(env_file)} if env_file else {}),
    }
    started = time.monotonic()
    done = subprocess.run(
        ["bash", str(hook)], cwd=started_in, env=env, capture_output=True, text=True
    )
    took = time.monotonic() - started
    assert took < ENDS_WITHIN, f"the hook's output stayed open for {took:.0f} seconds"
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


def with_budget(tmp_path: Path, seconds: int) -> Path:
    """A copy of the hook whose budget is `seconds`."""
    text = HOOK.read_text(encoding="utf-8")
    assert len(BUDGET.findall(text)) == 1, "the hook does not set its budget once"
    copy = tmp_path / "session-start.sh"
    copy.write_text(BUDGET.sub(f"BUDGET={seconds}", text), encoding="utf-8")
    return copy


def test_the_hook_s_budget_ends_before_claude_code_s_limit() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    limits = [
        each.get("timeout")
        for group in settings["hooks"]["SessionStart"]
        for each in group["hooks"]
        if each.get("command", "").endswith("/.claude/hooks/session-start.sh")
    ]
    found = BUDGET.search(HOOK.read_text(encoding="utf-8"))
    assert found is not None, "the hook sets no budget"
    assert limits and all(isinstance(limit, int) for limit in limits), limits
    assert all(int(found["seconds"]) + MARGIN <= limit for limit in limits), limits


@pytest.mark.parametrize(
    "system_timeout", [None, STOPS_NOTHING], ids=["the system's own", "one that stops nothing"]
)
def test_a_step_that_overruns_the_budget_is_stopped_and_named_with_those_left(
    tmp_path: Path, system_timeout: str | None
) -> None:
    """The stand-in's sleep, a process that the step started, holds the hook's output open
    until it is stopped, so `run_hook` fails where the hook leaves it running."""
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(
        tmp_path,
        project,
        hook=with_budget(tmp_path, 2),
        sleeps=["npm ci --ignore-scripts --no-audit --no-fund"],
        system_timeout=system_timeout,
    )
    assert done.returncode == 0, done.stderr
    assert message(done) == TOLD.format(", nor ".join(INSTALLS[1:]))
    assert [line.split()[0] for line in ran] == ["claude", "claude", "npm"]


def test_every_step_runs_within_the_budget(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(tmp_path, project, hook=with_budget(tmp_path, 0))
    assert done.returncode == 0, done.stderr
    assert ran == []
    assert message(done) == TOLD.format(", nor ".join(INSTALLS))


def test_the_hook_puts_the_tools_on_the_session_s_path_once(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    env_file = tmp_path / "env"
    for run in ("first", "second"):
        (tmp_path / run).mkdir()
        done, _ = run_hook(tmp_path / run, project, env_file=env_file)
        assert done.returncode == 0, done.stderr
        assert done.stdout == ""
    assert env_file.read_text(encoding="utf-8") == (
        f'export PATH="{project}/.venv/bin:{project}/node_modules/.bin:$PATH"\n'
    )


def test_a_path_that_the_hook_cannot_give_the_session_is_named(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, _ = run_hook(tmp_path, project, env_file=tmp_path / "missing" / "env")
    assert done.returncode == 0, done.stderr
    assert message(done) == TOLD.format(
        "the tools on the session's PATH, since it could not write CLAUDE_ENV_FILE"
    )
