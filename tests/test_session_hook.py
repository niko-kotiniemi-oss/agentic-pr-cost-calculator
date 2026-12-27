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
and one that runs out of it is stopped and named like one that failed. Once a
step ends, whether it ran out or not, the hook stops every process left in its
session, whatever the system's `timeout` does, since one left running would hold
the hook's output open; a process that starts a session of its own leaves the
step's, and is not stopped. These tests run the real hook, or a copy of it with
another budget, with stand-in commands that record where they ran, and each that
runs it fails where the hook's output stays open.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from test_repository import claude_settings
from test_vendor_sync import read_first

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / ".claude" / "hooks" / "session-start.sh"

STAND_IN = """#!/bin/sh
printf '%s %s\\n' "$(basename "$0") $*" "$PWD" >> "$STAND_IN_LOG"
echo "$(basename "$0") printed this"
case "|${STAND_IN_SLEEPS:-}|" in
  *"|$(basename "$0") $*|"*) eval "$STAND_IN_SLEEP" ;;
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
# What the hook names for each install that failed, in the order in which it runs them.
SUPERPOWERS = "the vendored Superpowers plugin"
NPM_PACKAGES = "the npm packages of package-lock.json"
PYTHON_TOOLS = "the Python development tools of requirements-dev.txt"
SHELLCHECK = "ShellCheck by scripts/install_shellcheck.py"
INSTALLS = [SUPERPOWERS, NPM_PACKAGES, PYTHON_TOOLS, SHELLCHECK]
BUDGET = re.compile(r"^BUDGET=(?P<seconds>\d+)$", re.MULTILINE)
# What the hook needs of Claude Code's limit after its budget: the time to stop the step
# that runs and to print its message.
MARGIN = 10
# How long a test lets the hook's output stay open, which Claude Code may wait for: far more
# than a run of the hook with stand-ins takes, and far less than the stand-in's sleep.
ENDS_WITHIN = 30
# What a step that sleeps runs: a sleep in the step's own process group, or in a group of its
# own that a shell with job control makes in the step's session; or a sleep that the step
# leaves running, in either, when it ends. Each holds the hook's output open while it runs.
SLEEPS = "sleep 60"
SLEEPS_IN_A_GROUP_OF_ITS_OWN = "bash -c 'set -m; sleep 60 & wait'"
LEAVES = "sleep 60 &"
LEAVES_IN_A_GROUP_OF_ITS_OWN = "bash -c 'set -m; sleep 60 &'"
# The folders of the system's own programs that the hook is given, after the stand-ins'.
SYSTEM = "/usr/bin:/bin"
# A `setsid` that is late to give the hook's watch of a step its session, as a busy machine
# can be: the step has ended, and the hook stopped the watch, before the watch has a session
# or a process group of its own. It writes each watch that it makes late to its log.
LATE_FOR_THE_WATCH = """#!/bin/sh
if [ "$1" = sh ]; then
  printf '%s\\n' "$*" >> {log}
  sleep 0.5
fi
exec {setsid} "$@"
"""


def run_hook(
    tmp_path: Path,
    project: Path,
    fails: Sequence[str] = (),
    *,
    hook: Path = HOOK,
    sleeps: Sequence[str] = (),
    sleep: str = SLEEPS,
    env_file: Path | None = None,
    system: Mapping[str, str] | None = None,
    named: bool = True,
    started_in: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run the hook with stand-ins for its steps' commands, which log each run, and for
    `timeout`, which the hook never calls, so that a call to it is logged too; `system` gives
    stand-ins for other commands of the system by their names. `named` says whether
    `CLAUDE_PROJECT_DIR` names the project, `started_in` gives the folder that the hook starts
    in, rather than one outside the project, and `env` more variables."""
    if shutil.which("setsid", path=SYSTEM) is None:
        pytest.skip(
            "the hook starts each step with util-linux's setsid, which this system lacks, as"
            " macOS does, while the hook runs only in Linux cloud sessions (B-027)"
        )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_ins = {
        **dict.fromkeys(("claude", "npm", "python3", "timeout"), STAND_IN),
        **(system or {}),
    }
    for name, text in stand_ins.items():
        (bin_dir / name).write_text(text)
        (bin_dir / name).chmod(0o755)
    log = tmp_path / "ran.log"
    if started_in is None:
        started_in = tmp_path / "elsewhere"
        started_in.mkdir()
    given = {
        "PATH": f"{bin_dir}:{SYSTEM}",
        "CLAUDE_CODE_REMOTE": "true",
        **({"CLAUDE_PROJECT_DIR": str(project)} if named else {}),
        "STAND_IN_LOG": str(log),
        "STAND_IN_FAILS": "|".join(fails),
        "STAND_IN_SLEEPS": "|".join(sleeps),
        "STAND_IN_SLEEP": sleep,
        "HOME": os.environ.get("HOME", str(tmp_path)),
        **({"CLAUDE_ENV_FILE": str(env_file)} if env_file else {}),
        **(env or {}),
    }
    try:
        done = subprocess.run(
            ["bash", str(hook)],
            cwd=started_in,
            env=given,
            capture_output=True,
            text=True,
            timeout=ENDS_WITHIN,
        )
    except subprocess.TimeoutExpired:
        pytest.fail(f"the hook's output stayed open for {ENDS_WITHIN} seconds")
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


def test_a_system_with_no_setsid_skips_each_test_that_runs_the_hook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The hook runs only in Linux cloud sessions, whose util-linux gives `setsid`, while a
    # contributor on macOS, which has none, runs these tests too (B-027).
    monkeypatch.setattr(sys.modules[__name__], "SYSTEM", str(tmp_path / "no-programs"))
    with pytest.raises(pytest.skip.Exception, match="setsid"):
        run_hook(tmp_path, tmp_path)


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
        ("claude plugin marketplace add ./", SUPERPOWERS),
        ("claude plugin install superpowers@vendored", SUPERPOWERS),
        ("npm ci --ignore-scripts --no-audit --no-fund", NPM_PACKAGES),
        ("python3 -m venv .venv", PYTHON_TOOLS),
        (INSTALL_LOCK, PYTHON_TOOLS),
        (INSTALL_SHELLCHECK, SHELLCHECK),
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
    assert message(done) == TOLD.format(f"{NPM_PACKAGES}, nor {SHELLCHECK}")


def test_the_hook_runs_nothing_when_it_cannot_enter_the_project(tmp_path: Path) -> None:
    done, ran = run_hook(tmp_path, tmp_path / "missing")
    assert done.returncode == 0, done.stderr
    assert ran == []
    assert message(done) == TOLD.format("anything, since it could not enter the project's folder")


@pytest.mark.parametrize("path", ["full", "from the project", "from its own folder"])
def test_the_hook_enters_its_own_project_where_no_variable_names_it(
    tmp_path: Path, path: str
) -> None:
    """The hook finds the project from its own path, and hides no command's failure as it
    does: one of `pwd`, which it does not need, changes nothing. `cd` looks for a relative path
    in the folders that `CDPATH` names first."""
    project = tmp_path / "project"
    hook = project / ".claude" / "hooks" / HOOK.name
    hook.parent.mkdir(parents=True)
    shutil.copy(HOOK, hook)
    failing, read = tmp_path / "env", tmp_path / "read"
    failing.write_text(f"pwd() {{ return 1; }}\n: > {shlex.quote(str(read))}\n", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    other = tmp_path / "other"
    (other / ".claude" / "hooks").mkdir(parents=True)
    started_in, given = {
        "full": (outside, hook),
        "from the project": (project, hook.relative_to(project)),
        "from its own folder": (hook.parent, Path(hook.name)),
    }[path]
    done, ran = run_hook(
        tmp_path,
        project,
        hook=given,
        named=False,
        started_in=started_in,
        env={**read_first(failing), "CDPATH": str(other)},
    )
    assert read.exists(), "bash did not read the file whose pwd fails"
    assert done.returncode == 0, done.stderr
    assert done.stdout == ""
    assert len(ran) == 6 and all(line.endswith(f" {project}") for line in ran), ran


def with_budget(tmp_path: Path, seconds: int) -> Path:
    """A copy of the hook whose budget is `seconds`."""
    text = HOOK.read_text(encoding="utf-8")
    assert len(BUDGET.findall(text)) == 1, "the hook does not set its budget once"
    copy = tmp_path / "session-start.sh"
    copy.write_text(BUDGET.sub(f"BUDGET={seconds}", text), encoding="utf-8")
    return copy


def test_the_hook_s_budget_ends_before_claude_code_s_limit() -> None:
    settings = claude_settings()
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
    "sleep",
    [SLEEPS, SLEEPS_IN_A_GROUP_OF_ITS_OWN],
    ids=["in the step's process group", "in a process group of its own"],
)
def test_a_step_that_overruns_the_budget_is_stopped_and_named_with_those_left(
    tmp_path: Path, sleep: str
) -> None:
    """The stand-in's sleep, a process of the step's session, holds the hook's output open
    until it is stopped, so `run_hook` fails where the hook leaves it running."""
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(
        tmp_path,
        project,
        hook=with_budget(tmp_path, 2),
        sleeps=["npm ci --ignore-scripts --no-audit --no-fund"],
        sleep=sleep,
    )
    assert done.returncode == 0, done.stderr
    assert message(done) == TOLD.format(", nor ".join(INSTALLS[1:]))
    assert [line.split()[0] for line in ran] == ["claude", "claude", "npm"]


@pytest.mark.parametrize(
    "left",
    [LEAVES, LEAVES_IN_A_GROUP_OF_ITS_OWN],
    ids=["in the step's process group", "in a process group of its own"],
)
def test_what_a_step_leaves_running_is_stopped_when_it_ends(tmp_path: Path, left: str) -> None:
    """A step that passes within the budget but leaves a process of its session running, as a
    tool's helper in the background can, would hold the hook's output open after it."""
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(
        tmp_path, project, sleeps=["npm ci --ignore-scripts --no-audit --no-fund"], sleep=left
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout == ""
    assert len(ran) == 6, ran


def test_a_watch_that_is_late_to_start_ends_with_its_step(tmp_path: Path) -> None:
    """Where a step ends before its watch has a session of its own, the hook stops the watch
    all the same, rather than wait out the budget and name every later step as failed."""
    project = tmp_path / "project"
    project.mkdir()
    setsid = shutil.which("setsid")
    assert setsid is not None, "the system has no setsid"
    late = tmp_path / "late.log"
    done, ran = run_hook(
        tmp_path,
        project,
        hook=with_budget(tmp_path, 20),
        system={
            "setsid": LATE_FOR_THE_WATCH.format(
                log=shlex.quote(str(late)), setsid=shlex.quote(setsid)
            )
        },
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout == ""
    assert len(ran) == 6, ran
    assert late.exists(), "the stand-in setsid made no watch late"


def test_every_step_runs_within_the_budget(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, ran = run_hook(tmp_path, project, hook=with_budget(tmp_path, 0))
    assert done.returncode == 0, done.stderr
    assert ran == []
    assert message(done) == TOLD.format(", nor ".join(INSTALLS))


def test_the_hook_puts_the_tools_on_the_session_s_path_once(tmp_path: Path) -> None:
    """As a shell reads the file that Claude Code gives each command, whatever the signs of a
    shell's that the project's path holds."""
    project = tmp_path / 'a "`$(echo)` project'
    project.mkdir()
    env_file = tmp_path / "env"
    for run in ("first", "second"):
        (tmp_path / run).mkdir()
        done, _ = run_hook(tmp_path / run, project, env_file=env_file)
        assert done.returncode == 0, done.stderr
        assert done.stdout == ""
    assert env_file.read_text(encoding="utf-8").count("\n") == 1
    done = subprocess.run(
        ["bash", "-c", '. "$1" && printf %s "$PATH"', "bash", str(env_file)],
        env={"PATH": SYSTEM},
        capture_output=True,
        text=True,
    )
    assert (done.stdout, done.stderr) == (
        f"{project}/.venv/bin:{project}/node_modules/.bin:{SYSTEM}",
        "",
    )


def test_a_path_that_the_hook_cannot_give_the_session_is_named(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    done, _ = run_hook(tmp_path, project, env_file=tmp_path / "missing" / "env")
    assert done.returncode == 0, done.stderr
    assert message(done) == TOLD.format(
        "the tools on the session's PATH, since it could not write CLAUDE_ENV_FILE"
    )
