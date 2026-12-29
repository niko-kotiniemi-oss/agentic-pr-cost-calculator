"""How a change is reviewed: the root's rules, the reviewer's standing brief and the section of
the contributing page that describes it all (R342, R343, R346, design decision 32).

The root `CLAUDE.md` holds, under Every change, each sentence that `RULES` lists, its spacing
aside (R342). The brief's skill, `.claude/skills/review-brief/SKILL.md`, gives front matter of
its `name` and the `description` that `DESCRIPTION` gives alone, the sections that `SECTIONS`
lists in their order, and keeps to the context files' rules on hidden text, links, addresses
and imports, holds no `!` right before a backtick, with which Claude Code runs a command as a
skill loads, and keeps to 100 characters a line and 150 lines (R343). `CONTRIBUTING.md` has a
section, How a change is reviewed, that holds each sentence and link that `CONTRIBUTING` lists
(R346). A check with nothing to compare fails, so that none passes having examined nothing.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from test_context_files import hidden_problems, read
from test_documentation import section

ROOT = Path(__file__).resolve().parents[1]
BRIEF = ".claude/skills/review-brief/SKILL.md"
EVERY_CHANGE = "Every change"
REVIEWED = "How a change is reviewed"

RULES = (
    "Give each reviewer the skill `review-brief` as the default branch holds it, from a commit"
    " that the index names, and start it as the agent `reviewer`, whose hook refuses a push and"
    " a write to GitHub (DR-366, DR-368).",
    "`/code-review max` runs in full, from a session of its own that can start its reviewers,"
    " on a change that builds a part of the tool, changes a requirement of any capability but"
    " `project-standards`, or changes a file that steers or a workflow; any other change may"
    " have one reader, who also asks whether each new record's decider is what the owner"
    " stated or picked (DR-364).",
    "A change that only adds tests, outside `tests/CLAUDE.md` and `tests/conftest.py`, and"
    " changes no line of a test that the default branch holds, may have one reviewer for all"
    " four (DR-363).",
    "The index says of each review its form and why, its kind of session, the head that it"
    " read, the brief's commit and whether it ran to its end; only comments by the builder's"
    " account or the owner's count as findings, resolutions or the index.",
    "A commit after the reviews gets a narrow review of that commit alone, unless it only"
    " applies a review's proposal in its own words and touches no file that steers and no"
    " test, or merges the default branch; the index names each such review, and each commit"
    " with none and why, and the last review, which finds only wording, reads every commit"
    " since the last one read (DR-362).",
    "A pull request's description says what the change does and why; a figure of one commit"
    " goes in the comments and the index, whose edits start no run of CI (DR-365).",
)

DESCRIPTION = "Use when briefing a reviewer of a change here, or when acting as one."
SECTIONS = (
    "What to read first",
    "What a review never does",
    "Where it works",
    "The rules that the settings enforce",
    "What a public report never holds",
    "The form of a finding",
    "What the index says of a review",
    "The questions that every review asks",
)
BRIEF_WIDTH = 100
BRIEF_LINES = 150

CONTRIBUTING = (
    "[`CLAUDE.md`](CLAUDE.md)",
    "[`review-brief`](.claude/skills/review-brief/SKILL.md)",
    "[`SECURITY.md`](SECURITY.md)",
    "a threat review at design, before the design is approved",
    "a threat review against what was built, before the merge",
    "a review of simplification",
    "a review of security",
    "a review of correctness",
    "a review that runs the change",
    "in full, with several reviewers, a check of each finding and a last look",
    "by one reader",
    "Each commit made after the reviews gets a narrow review of its own",
    "Each review's findings, and then their resolutions, are comments of their own",
    "Only comments by the builder's account or the owner's count as",
    "run the checks above",
    "Code from a pull request by someone outside the project runs only in CI's jobs",
    "A review needs only read access",
    "A comment is public as soon as it is posted",
    "The merge, and every decision, stay with the owner",
)


def spaced(text: str) -> str:
    """Text with list markers dropped and each run of spacing taken as one space."""
    text = re.sub(r"^\s*-\s+", " ", text, flags=re.M)
    return " ".join(text.split())


def rule_problems(root: str, rules: tuple[str, ...] = RULES) -> list[str]:
    """Each rule on reviews that the root's section Every change lacks, its spacing aside."""
    if not rules:
        return ["the test lists no rule on reviews, so it would examine nothing"]
    body = section(root, EVERY_CHANGE)
    if not body.strip():
        return [f"the root has no section {EVERY_CHANGE}"]
    held = spaced(body)
    return [
        f"the root's section {EVERY_CHANGE} lacks the sentence {rule!r}"
        for rule in rules
        if spaced(rule) not in held
    ]


def test_the_root_holds_every_rule_on_reviews() -> None:
    assert rule_problems(read(ROOT, "CLAUDE.md")) == []


def test_a_root_that_lacks_a_rule_on_reviews_is_reported() -> None:
    root = read(ROOT, "CLAUDE.md")
    first = RULES[0].split(" (")[0]
    assert first.split()[0] in root
    cut = root.replace("Give each reviewer the skill", "Give a reviewer the skill", 1)
    assert rule_problems(cut) == [
        f"the root's section {EVERY_CHANGE} lacks the sentence {RULES[0]!r}"
    ]


def test_a_rule_under_another_section_is_reported() -> None:
    root = f"## Rules\n- {RULES[0]}\n## {EVERY_CHANGE}\n- Something else.\n"
    assert rule_problems(root, RULES[:1]) == [
        f"the root's section {EVERY_CHANGE} lacks the sentence {RULES[0]!r}"
    ]


def test_a_rule_wrapped_over_lines_passes() -> None:
    words = RULES[0].split()
    wrapped = "- " + " ".join(words[:8]) + "\n  " + " ".join(words[8:]) + "\n"
    assert rule_problems(f"## {EVERY_CHANGE}\n{wrapped}## After\n", RULES[:1]) == []


def test_a_check_of_the_rules_that_examines_nothing_fails() -> None:
    assert rule_problems("# A root\n## Rules\n- A rule.\n") == [
        f"the root has no section {EVERY_CHANGE}"
    ]
    assert rule_problems(read(ROOT, "CLAUDE.md"), ()) == [
        "the test lists no rule on reviews, so it would examine nothing"
    ]


# R343: the brief's skill.


def brief_problems(text: str, sections: tuple[str, ...] = SECTIONS) -> list[str]:
    """What is wrong with the brief's skill, by R343."""
    if not sections or not DESCRIPTION:
        return ["the test lists no section or no description, so it would examine nothing"]
    problems = []
    lines = text.split("\n")
    if lines[:1] != ["---"] or "---" not in lines[1:]:
        return [f"{BRIEF} opens with no front matter"]
    end = lines.index("---", 1)
    matter = {}
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        if not _ or key != key.strip() or not key:
            problems.append(f"{BRIEF}'s front matter holds a line that is not one key: {line!r}")
            continue
        matter[key] = value.strip()
    for key in matter:
        if key not in ("name", "description"):
            problems.append(f"{BRIEF}'s front matter gives the key {key!r}")
    if matter.get("name") != "review-brief":
        problems.append(f"{BRIEF}'s name is {matter.get('name')!r}, not 'review-brief'")
    if matter.get("description") != DESCRIPTION:
        problems.append(f"{BRIEF}'s description is not the one that the test gives")
    found = [line[3:].strip() for line in lines[end + 1 :] if line.startswith("## ")]
    if found != list(sections):
        problems.append(f"{BRIEF}'s sections are {found}, not {list(sections)}")
    problems += hidden_problems(BRIEF, text)
    for number, line in enumerate(lines, 1):
        if "!`" in line:
            problems.append(f"{BRIEF}:{number} holds ! right before a backtick")
        if len(line) > BRIEF_WIDTH:
            problems.append(f"{BRIEF}:{number} holds {len(line)} characters, over {BRIEF_WIDTH}")
    count = len(lines) - (1 if lines[-1] == "" else 0)
    if count > BRIEF_LINES:
        problems.append(f"{BRIEF} holds {count} lines, over {BRIEF_LINES}")
    return problems


def the_brief() -> str:
    return read(ROOT, BRIEF)


def test_the_brief_is_in_its_form() -> None:
    assert brief_problems(the_brief()) == []


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("name: review-brief", "name: helper", "'s name is 'helper'"),
        (
            "name: review-brief",
            "name: review-brief\nallowed-tools: Bash",
            "gives the key 'allowed-tools'",
        ),
        ("name: review-brief", "name: review-brief\nhooks: x", "gives the key 'hooks'"),
        ("name: review-brief", "name: review-brief\nmodel: x", "gives the key 'model'"),
        ("name: review-brief", "name: review-brief\nagent: x", "gives the key 'agent'"),
        ("name: review-brief", "name: review-brief\ncontext: fork", "gives the key 'context'"),
        ("or when acting as one.", "or for any work.", "'s description is not"),
        ("## Where it works", "## Where it runs", "'s sections are"),
        (
            "## The form of a finding",
            "## The form of a finding\n\n## Where it works",
            "'s sections are",
        ),
        ("## What to read first\n", "", "'s sections are"),
        (
            "## The questions that every review asks",
            "## The questions\n\n## The questions that every review asks",
            "'s sections are",
        ),
        ("This is the part", "This [is](x) the part", "holds a link"),
        ("This is the part", "This is <https://example.com> the part", "holds an address"),
        ("This is the part", "This is @CLAUDE.md the part", "holds @"),
        ("This is the part", "This is !`echo` the part", "holds ! right before a backtick"),
        ("This is the part", "This is\r the part", "holds"),
        ("This is the part", "```\nThis is the part", "opens a code fence"),
        ("This is the part", "This is the part" + " word" * 30, "characters, over 100"),
    ],
)
def test_a_brief_out_of_its_form_is_reported(old: str, new: str, problem: str) -> None:
    good = the_brief()
    assert old in good, f"the brief no longer holds {old!r}"
    found = brief_problems(good.replace(old, new, 1))
    assert any(problem in line for line in found), found


def test_a_brief_over_its_length_is_reported() -> None:
    found = brief_problems(the_brief() + "- A line.\n" * BRIEF_LINES)
    assert any(line.endswith(f"lines, over {BRIEF_LINES}") for line in found), found


def test_a_missing_brief_is_reported() -> None:
    assert brief_problems("") == [f"{BRIEF} opens with no front matter"]


def test_a_check_of_the_brief_that_examines_nothing_fails() -> None:
    assert brief_problems(the_brief(), ()) == [
        "the test lists no section or no description, so it would examine nothing"
    ]


# R346: the contributing page's section.


def contributing_problems(page: str, wanted: tuple[str, ...] = CONTRIBUTING) -> list[str]:
    """Each sentence or link that the section How a change is reviewed lacks."""
    if not wanted:
        return ["the test lists no sentence or link, so it would examine nothing"]
    body = section(page, REVIEWED)
    if not body.strip():
        return [f"CONTRIBUTING.md has no section {REVIEWED}"]
    held = spaced(body)
    return [
        f"CONTRIBUTING.md's section {REVIEWED} lacks {item!r}"
        for item in wanted
        if spaced(item) not in held
    ]


def test_the_contributing_page_says_how_a_change_is_reviewed() -> None:
    assert contributing_problems(read(ROOT, "CONTRIBUTING.md")) == []


def test_a_contributing_page_that_lacks_a_sentence_is_reported() -> None:
    page = read(ROOT, "CONTRIBUTING.md")
    assert "A review needs only read access" in page
    cut = page.replace("A review needs only read access", "A review needs access", 1)
    assert contributing_problems(cut) == [
        f"CONTRIBUTING.md's section {REVIEWED} lacks 'A review needs only read access'"
    ]


def test_a_contributing_page_without_the_section_is_reported() -> None:
    page = read(ROOT, "CONTRIBUTING.md").replace(f"## {REVIEWED}", "## Reviews", 1)
    assert contributing_problems(page) == [f"CONTRIBUTING.md has no section {REVIEWED}"]


def test_a_check_of_the_section_that_examines_nothing_fails() -> None:
    assert contributing_problems(read(ROOT, "CONTRIBUTING.md"), ()) == [
        "the test lists no sentence or link, so it would examine nothing"
    ]
