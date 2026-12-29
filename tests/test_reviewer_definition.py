"""The reviewer's definition, `.claude/agents/reviewer.md` (R344, DR-368).

A session here starts a review by this definition. Its front matter gives only the keys that
`KEYS` lists, grants no `Agent`, so that a reviewer starts no reviewers of its own, and gives
one `PreToolUse` hook on Bash. The hook's program is written in the hook's command itself,
since a project's cloud thread starts in a folder above the clone, where no path to a script
of the clone would hold. These tests run that command as the definition gives it, under
`sh -c` as Claude Code runs a hook's command, so that what they hold is what runs: it refuses,
by exit status 2, a command that pushes, writes through `gh` or reaches the network by another
program, refuses what it cannot read, and refuses where it cannot run, and it passes a
reviewer's reads. It reads a command's words, so a write hidden in another program, as
`python3 -c` can hide one, passes it (T390's residual).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ROOT / ".claude" / "agents" / "reviewer.md"
KEYS = ("name", "description", "tools", "skills", "hooks")
NAME = "reviewer"
TOOLS = ("Read", "Grep", "Glob", "Bash")
SKILLS = ("review-brief",)
SH = shutil.which("sh") or "/bin/sh"


def front_matter(text: str) -> dict[str, Any]:
    """The definition's front matter, read as YAML, between its first two `---` lines."""
    lines = text.split("\n")
    assert lines[0] == "---", "the definition does not open with front matter"
    end = lines.index("---", 1)
    loaded = yaml.safe_load("\n".join(lines[1:end]))
    assert isinstance(loaded, dict), "the definition's front matter is not a mapping"
    return loaded


def definition_problems(text: str) -> list[str]:
    """What is wrong with a definition's front matter, by R344."""
    matter = front_matter(text)
    problems = [
        f"front matter key {key!r} is not one that the test lists"
        for key in matter
        if key not in KEYS
    ]
    if matter.get("name") != NAME:
        problems.append(f"name is {matter.get('name')!r}, not {NAME!r}")
    if not isinstance(matter.get("description"), str) or not matter["description"].strip():
        problems.append("it gives no description")
    tools = [tool.strip() for tool in str(matter.get("tools", "")).split(",")]
    if tuple(tools) != TOOLS:
        problems.append(f"tools are {tools}, not {list(TOOLS)}")
    if "Agent" in tools or "Task" in tools:
        problems.append("it grants Agent, with which a reviewer would start reviewers")
    if tuple(matter.get("skills") or ()) != SKILLS:
        problems.append(f"skills are {matter.get('skills')!r}, not {list(SKILLS)}")
    try:
        hook_command(matter)
    except (KeyError, IndexError, TypeError, AssertionError) as error:
        problems.append(f"it lacks its one PreToolUse hook on Bash: {error}")
    return problems


def hook_command(matter: dict[str, Any]) -> str:
    """The command of the definition's one `PreToolUse` hook, whose matcher is `Bash`."""
    hooks = matter["hooks"]
    assert list(hooks) == ["PreToolUse"], f"hooks name {list(hooks)}"
    (entry,) = hooks["PreToolUse"]
    assert entry["matcher"] == "Bash", f"the matcher is {entry['matcher']!r}"
    (hook,) = entry["hooks"]
    assert hook["type"] == "command", f"the hook's type is {hook['type']!r}"
    command = hook["command"]
    assert isinstance(command, str) and command.strip(), "the hook gives no command"
    return command


def the_command() -> str:
    return hook_command(front_matter(DEFINITION.read_text(encoding="utf-8")))


def run_hook(stdin: str, environ: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run the hook's command as Claude Code does, with a call's input on its standard input."""
    return subprocess.run(
        [SH, "-c", the_command()],
        input=stdin,
        capture_output=True,
        text=True,
        env=environ if environ is not None else dict(os.environ),
        timeout=60,
        check=False,
    )


def call(command: Any) -> str:
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})


def test_the_definition_is_in_its_form() -> None:
    assert definition_problems(DEFINITION.read_text(encoding="utf-8")) == []


GOOD = DEFINITION.read_text(encoding="utf-8") if DEFINITION.exists() else ""


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (("name: reviewer", "name: helper"), "name is 'helper', not 'reviewer'"),
        (
            ("tools: Read, Grep, Glob, Bash", "tools: Read, Grep, Glob, Bash, Agent"),
            "it grants Agent, with which a reviewer would start reviewers",
        ),
        (
            ("name: reviewer", "name: reviewer\nmodel: haiku"),
            "front matter key 'model' is not one that the test lists",
        ),
        (
            ("name: reviewer", "name: reviewer\npermissionMode: bypassPermissions"),
            "front matter key 'permissionMode' is not one that the test lists",
        ),
        (('    - matcher: "Bash"', '    - matcher: "Read"'), "it lacks its one PreToolUse hook"),
    ],
)
def test_a_definition_out_of_its_form_is_reported(change: tuple[str, str], problem: str) -> None:
    old, new = change
    assert old in GOOD, f"the definition no longer holds {old!r}"
    found = definition_problems(GOOD.replace(old, new, 1))
    assert any(found_problem.startswith(problem) for found_problem in found), found


REFUSED = [
    "git push",
    "git push origin HEAD",
    "git -C /tmp/clone push --force",
    "GIT_TRACE=1 git push",
    "cd /tmp/x && git push",
    "true; git push",
    "echo a | git push",
    "git status\ngit push",
    "/usr/bin/git push",
    "echo $(git push)",
    "bash -c 'git push origin x'",
    'sh -c "cd x; git push"',
    "eval 'git push'",
    "gh pr merge 1",
    "gh pr comment 1 --body x",
    "gh issue create --title x",
    "gh api -X POST repos/o/r/issues/1/comments",
    "gh api --method PATCH repos/o/r/pulls/1",
    "gh api --method=DELETE repos/o/r/git/refs/heads/x",
    "gh api -XPUT repos/o/r/pulls/1/merge",
    "gh api repos/o/r/issues/1/comments -f body=x",
    "gh api repos/o/r/issues/1/comments -fbody=x",
    "gh api repos/o/r/issues/1/comments --raw-field body=x",
    "gh api repos/o/r/issues/1/comments -F body=@file",
    "gh api repos/o/r/issues/1/comments --field=body=x",
    "gh api repos/o/r/issues/1/comments --input body.json",
    "gh api graphql -f query=x",
    "gh",
    "curl https://example.com",
    "wget https://example.com",
    "nc example.com 80",
    "ssh host",
    "scp a host:b",
]


@pytest.mark.parametrize("command", REFUSED)
def test_a_command_that_pushes_or_writes_to_github_is_refused(command: str) -> None:
    ran = run_hook(call(command))
    assert ran.returncode == 2, (command, ran.stderr)
    assert "reviewer guard" in ran.stderr


@pytest.mark.parametrize(
    "stdin",
    ["not json", "{}", json.dumps({"tool_input": {}}), call(3), call("echo 'unclosed")],
)
def test_a_command_that_the_program_cannot_read_is_refused(stdin: str) -> None:
    ran = run_hook(stdin)
    assert ran.returncode == 2, ran.stderr
    assert "reviewer guard" in ran.stderr


def test_a_hook_that_cannot_run_refuses(tmp_path: Path) -> None:
    empty = tmp_path / "bin"
    empty.mkdir()
    ran = run_hook(call("git log"), {"PATH": str(empty)})
    assert ran.returncode == 2, ran.stderr


@pytest.mark.parametrize(
    "command",
    [
        "git log --oneline -5",
        "git diff origin/main...HEAD",
        "git show origin/main:CLAUDE.md",
        "git -C /tmp/clone status",
        "gh api repos/o/r/pulls/1",
        "gh api -X GET repos/o/r/pulls/1/files",
        "gh api --method get repos/o/r/issues",
        "pytest -q",
        ".venv/bin/ruff check . && .venv/bin/mypy",
        "grep -rn pushd scripts",
    ],
)
def test_a_reviewers_reads_pass(command: str) -> None:
    ran = run_hook(call(command))
    assert ran.returncode == 0, (command, ran.stderr)
