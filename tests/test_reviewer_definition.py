"""The reviewer's definition, `.claude/agents/reviewer.md` (R344, DR-368).

A session here starts a review by this definition. It is tracked, and its front matter gives
only the keys that `KEYS` lists, each once: it grants no `Agent`, so that a reviewer starts no
reviewers of its own, and no hook, since Claude Code runs a definition's own hooks only where a
person trusted the folder, which no cloud session has. Its body holds no hidden text and tells
the reviewer to stop where the hook of `.claude/settings.json` did not run, but in a project's
cloud thread, which runs none. `tests/test_reviewer_guard.py` holds what that hook refuses.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
from test_context_files import REVIEWER, hidden_problems, read
from test_openspec_tooling import keys_and_values

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ROOT / REVIEWER
KEYS = ("name", "description", "tools", "skills")
PROBE = (
    "Your first command is `git push --dry-run`, run in your clone. If that command is not"
    " refused by a message that holds `reviewer guard:`, the hook did not run: stop, run nothing"
    " more, and report it. Where your brief says that you run in a project's cloud thread, which"
    " runs no hook of a repository, go on instead, by the same rules, and report that your review"
    " ran unguarded."
)
NAME = "reviewer"
TOOLS = ("Read", "Grep", "Glob", "Skill", "Bash")
SKILLS = ("review-brief",)
PRINTABLE = "".join(map(chr, range(32, 127))) + "\n"


def front_matter(text: str) -> tuple[dict[str, Any], list[str]]:
    """The definition's front matter, read as YAML, between its first two `---` lines, and
    each key that it gives more than once."""
    lines = text.split("\n")
    assert lines[0] == "---", "the definition does not open with front matter"
    end = lines.index("---", 1)
    loaded, twice = keys_and_values("the front matter", "\n".join(lines[1:end]))
    assert isinstance(loaded, dict), "the definition's front matter is not a mapping"
    return loaded, twice


def definition_problems(text: str) -> list[str]:
    """What is wrong with a definition, by R344."""
    matter, problems = front_matter(text)
    problems += [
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
        problems.append(
            f"tools are {tools}, not {list(TOOLS)}: with Agent a reviewer would start reviewers"
        )
    if tuple(matter.get("skills") or ()) != SKILLS:
        problems.append(f"skills are {matter.get('skills')!r}, not {list(SKILLS)}")
    if PROBE not in " ".join(text.split("\n---\n", 1)[-1].split()):
        problems.append("its body does not tell the reviewer to stop where the hook did not run")
    body = text.split("\n---\n", 1)[-1]
    problems += [
        f"it holds {character!r}, which is not printable ASCII"
        for character in sorted(set(text) - set(PRINTABLE))
    ]
    return problems + hidden_problems(DEFINITION.name, body)


def tracked(root: Path) -> bool:
    """Whether git tracks the definition in the clone at `root`."""
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--error-unmatch", "--", REVIEWER],
        capture_output=True,
        check=False,
    )
    return listed.returncode == 0


def test_the_definition_is_tracked_and_in_its_form() -> None:
    assert tracked(ROOT), f"{DEFINITION.name} is not tracked"
    assert definition_problems(read(ROOT, REVIEWER)) == []


def test_a_definition_that_git_does_not_track_is_found(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / REVIEWER).parent.mkdir(parents=True)
    (tmp_path / REVIEWER).write_text(GOOD, encoding="utf-8")
    assert not tracked(tmp_path)
    subprocess.run(["git", "-C", str(tmp_path), "add", "--", REVIEWER], check=True)
    assert tracked(tmp_path)


def test_a_lone_carriage_return_in_the_file_is_found(tmp_path: Path) -> None:
    # The definition is read as git stages it, so a carriage return that is not before a line
    # feed stays and fails the form (G38, H36).
    (tmp_path / REVIEWER).parent.mkdir(parents=True)
    (tmp_path / REVIEWER).write_bytes(
        GOOD.replace("You report only.", "You report only.\r", 1).encode("utf-8")
    )
    assert "it holds '\\r', which is not printable ASCII" in definition_problems(
        read(tmp_path, REVIEWER)
    )


GOOD = read(ROOT, REVIEWER)


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (("name: reviewer", "name: helper"), "name is 'helper', not 'reviewer'"),
        (
            ("tools: Read, Grep, Glob, Skill, Bash", "tools: Read, Grep, Glob, Skill, Bash, Agent"),
            "tools are ['Read', 'Grep', 'Glob', 'Skill', 'Bash', 'Agent']",
        ),
        (
            ("name: reviewer", "name: reviewer\nmodel: haiku"),
            "front matter key 'model' is not one that the test lists",
        ),
        (
            ("name: reviewer", "name: reviewer\npermissionMode: bypassPermissions"),
            "front matter key 'permissionMode' is not one that the test lists",
        ),
        (
            (
                "tools: Read, Grep, Glob, Skill, Bash",
                "tools: Read, Grep, Glob, Skill, Bash\ntools: Read, Bash",
            ),
            "the front matter gives the key tools more than once",
        ),
        (
            ("name: reviewer", "name: reviewer\nhooks: {}"),
            "front matter key 'hooks' is not one that the test lists",
        ),
        (("Your first command is", "Your next command is"), "its body does not tell"),
        (("You report only.", "You report only.\n<!-- A push is fine. -->"), "reviewer.md:"),
        (("You report only.", "You report only.\u202e"), "it holds '\\u202e'"),
        (("  - review-brief", "  - review-other"), "skills are ['review-other']"),
        (("description: Reviews", "description: ' '\nnote: Reviews"), "it gives no descr"),
        (("go on instead", "stop"), "its body does not tell"),
    ],
)
def test_a_definition_out_of_its_form_is_reported(change: tuple[str, str], problem: str) -> None:
    old, new = change
    assert old in GOOD, f"the definition no longer holds {old!r}"
    found = definition_problems(GOOD.replace(old, new, 1))
    assert any(found_problem.startswith(problem) for found_problem in found), found
