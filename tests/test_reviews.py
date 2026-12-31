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

import json
import subprocess
import sys
from pathlib import Path

import pytest
from test_context_files import REVIEW_BRIEF, WIDTH, hidden_problems, lines_of, read
from test_documentation import section
from test_openspec_tooling import keys_and_values

ROOT = Path(__file__).resolve().parents[1]
BRIEF = REVIEW_BRIEF
EVERY_CHANGE = "Every change"
REVIEWED = "How a change is reviewed"

RULES = (
    "Give each reviewer the skill `review-brief` as the default branch holds it, from a "
    "commit that the index names, and start it as the agent `reviewer`, to which a hook of "
    "`.claude/settings.json` refuses a push and a write to GitHub: the full form's session "
    "starts each of its reviewers, checkers and last look so, and is itself not held. In a "
    "project's cloud thread, which runs no hook of a repository, or where that agent does not "
    "load, the review counts, and the index says that it ran unguarded; in any other session "
    "whose reviewer's first command is not refused by that hook, it does not count: tell the "
    "owner and run it again. A person's review, or one outside Claude Code, counts as the index "
    "describes it (DR-366, DR-368, DR-371).",
    "After each review, before you post its findings or push, check that the branch's head is"
    " your own last commit, and that `git remote -v`, `git status` and the branch's upstream "
    "give what they gave before; where one does not, push nothing and tell the owner "
    "(DR-368).",
    "`/code-review max` runs in full, from a session of its own that can start its reviewers,"
    " on a change that builds a part of the tool, changes a requirement of any capability but"
    " `project-standards`, or changes a file that steers, a workflow,"
    " `scripts/base_checks.py` or `scripts/reviewer_guard.py`; any other change may"
    " have one reader, who also asks whether each new record's decider is what the owner"
    " stated or picked (DR-364).",
    "A change that only adds tests, outside `tests/CLAUDE.md` and `tests/conftest.py`, and"
    " changes no line of a test that the default branch holds, may have one reviewer for all"
    " four (DR-363).",
    "The index says of each review its form and why, its kind of session, the head that it"
    " read, the brief's commit and whether it ran to its end; only comments by the builder's"
    " account or the owner's count as findings, resolutions or the index (DR-362, DR-364).",
    "A commit after the reviews gets a narrow review of that commit alone, unless it only"
    " applies a review's proposal in its own words and touches no file that steers, no test and"
    " not `scripts/reviewer_guard.py`, or merges the default branch; the index names each such"
    " review, and each commit with none and why, and the last review, which finds only wording,"
    " reads every commit since the last one read (DR-362).",
    "A pull request's description says what the change does and why; a figure of one commit"
    " goes in the comments and the index, whose edits start no run of CI (DR-365).",
    "Before the owner merges it, a context apart from the builder's reviews it with Claude Code's"
    " own `/simplify`, `/security-review` and `/code-review`, and by the review that runs the"
    " change, in place of `/verify`, which only a person can start (DR-373), posting each lane's"
    " findings and then their resolutions as comments of their own under one index comment that"
    " lists every open point. Fix each finding or answer it with the reason, and give one that"
    " you defer an issue.",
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
BRIEF_LINES = 150
WHERE = "Where it works"
SETTINGS_ENFORCE = "The rules that the settings enforce"
# What the brief says under its section Where it works, so that a report has no private path
# to echo (T389).
BRIEF_HOLDS = (
    "A brief names no path but the clone's and the temporary folder's, so that a report has no"
    " private path to echo",
    # The root's rule that no branch by someone outside the project is checked out (F11).
    "A pull request by someone outside the project is never checked out",
    # The owner's session of 2026-12-30: the command failed as it loaded, in a cloud session's
    # clone, which has no such ref (A73).
    "`/security-review` compares the clone in which its session started with `origin/HEAD`",
    "`git remote set-head origin main`",
    # Who runs the change, since Claude Code keeps its own command for a person (DR-373).
    "The review that runs the change stands in place of `/verify`, which Claude Code lets only a"
    " person start: it drives what was built, at its command line or in CI's logs, and checks that"
    " it does what its scenarios say",
    # Where that clone stands elsewhere, the command reads nothing and finds nothing (N01).
    "One that lists no commit, or others than the brief names, has read nothing",
)

# What the brief says under its section on what the settings enforce, beside their variables: a
# reviewer that no hook holds keeps to what the hook passes (N07).
ENFORCED_HOLDS = ("Keep to the calls that `.claude/agents/reviewer.md` says the hook passes",)

# What the brief says of the name of the fourth review, under its section on the index (P05).
INDEX_SAYS = "What the index says of a review"
INDEX_HOLDS = (
    "The index, and a message that hands over a pull request, call the fourth review the review"
    " that runs the change, and name `/verify` only where a person started it",
)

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
    # G16, G18: which reviewers run under the hook, and how a review outside it counts.
    "the full form's reviewers, checkers and last look among them, runs as",
    "A review by a person, or outside Claude Code, counts as the index describes it",
    # H27: the root's trigger for the full form and its limits on a change that only adds tests.
    "changes a requirement of any capability but `project-standards`, or changes a file that"
    " steers, a workflow, `scripts/base_checks.py` or `scripts/reviewer_guard.py`",
    "a change that only adds tests, outside `tests/CLAUDE.md` and `tests/conftest.py`, and"
    " changes no line of a test that the default branch holds, may have one reviewer for all"
    " four reviews",
    # J13, J14: a guard that did not refuse the first command leaves no review, but in a
    # project's cloud thread, where the owner knows that none runs.
    "In any other session a review whose first command was not refused does not count: the owner"
    " is told, and the review runs again",
    "A project's cloud thread runs no hook of a repository, so a review there counts, and the"
    " index says that it ran unguarded",
)


def spaced(text: str) -> str:
    """Text with each run of spacing taken as one space."""
    return " ".join(text.split())


def section_problems(
    name: str, page: str, heading: str, wanted: tuple[str, ...], what: str
) -> list[str]:
    """Each item of `wanted` that the page's section `heading` lacks, its spacing aside, or
    why the check would examine nothing."""
    if not wanted:
        return [f"the test lists no {what}, so it would examine nothing"]
    body = section(page, heading)
    if not body.strip():
        return [f"{name} has no section {heading}"]
    held = spaced(body)
    return [
        f"{name}'s section {heading} lacks the {what} {item!r}"
        for item in wanted
        if spaced(item) not in held
    ]


def rule_problems(root: str, rules: tuple[str, ...] = RULES) -> list[str]:
    """Each rule on reviews that the root's section Every change lacks, its spacing aside."""
    return section_problems("the root", root, EVERY_CHANGE, rules, "sentence")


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
        "the test lists no sentence, so it would examine nothing"
    ]


# R343: the brief's skill.


def brief_problems(text: str, sections: tuple[str, ...] = SECTIONS) -> list[str]:
    """What is wrong with the brief's skill, by R343."""
    if not sections or not DESCRIPTION:
        return ["the test lists no section or no description, so it would examine nothing"]
    lines = text.split("\n")
    if lines[:1] != ["---"] or "---" not in lines[1:]:
        return [f"{BRIEF} opens with no front matter"]
    end = lines.index("---", 1)
    matter, problems = keys_and_values(f"{BRIEF}'s front matter", "\n".join(lines[1:end]))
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
        if len(line) > WIDTH:
            problems.append(f"{BRIEF}:{number} holds {len(line)} characters, over {WIDTH}")
    count = len(lines_of(text))
    if count > BRIEF_LINES:
        problems.append(f"{BRIEF} holds {count} lines, over {BRIEF_LINES}")
    problems += section_problems(BRIEF, text, WHERE, BRIEF_HOLDS, "sentence")
    problems += section_problems(BRIEF, text, SETTINGS_ENFORCE, ENFORCED_HOLDS, "sentence")
    problems += section_problems(BRIEF, text, INDEX_SAYS, INDEX_HOLDS, "sentence")
    variables = tuple(f"`{name}`" for name in settings_variables())
    return problems + section_problems(BRIEF, text, SETTINGS_ENFORCE, variables, "variable")


def settings_variables() -> list[str]:
    """The variables that `.claude/settings.json` sets, which a project's cloud thread does
    not, so that the brief names each (T395)."""
    return sorted(json.loads(read(ROOT, ".claude/settings.json")).get("env", {}))


def the_brief() -> str:
    return read(ROOT, BRIEF)


def untracked(root: Path, path: str) -> list[str]:
    """That a path is not tracked in the repository at the root, where git does not track it."""
    tracked = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--error-unmatch", "--", path],
        capture_output=True,
        check=False,
    )
    return [] if tracked.returncode == 0 else [f"{path} is not tracked"]


def test_the_brief_is_tracked_and_in_its_form() -> None:
    assert untracked(ROOT, BRIEF) == []
    assert settings_variables(), "the settings give no variable, so that check examines nothing"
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
        ("This is the part", "This is\r the part", "holds U+000D"),
        ("This is the part", "```\nThis is the part", "opens a code fence"),
        ("This is the part", "This is the part" + " word" * 30, "characters, over 100"),
        ("This is the part", "This is" + chr(0x200B) + " the part", "holds U+200B"),
        (
            "name: review-brief",
            "name: review-brief\nname: review-brief",
            "gives the key name more than once",
        ),
        ("`DO_NOT_TRACK`, ", "", "lacks the variable '`DO_NOT_TRACK`'"),
        ("A brief names no path", "A brief names a path", "lacks the sentence"),
        # P02: each of these was held by no case, so that nothing showed its check fail.
        ("Keep to the calls that", "Mind the calls that", "lacks the sentence"),
        ("it drives what was built", "it reads what was built", "lacks the sentence"),
        ("call the fourth review", "call the last review", "lacks the sentence"),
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


def test_a_brief_at_its_limits_passes_and_one_past_them_is_reported() -> None:
    # F35: the limits are held at their edge, not only far past it.
    good = the_brief()
    room = BRIEF_LINES - len(lines_of(good))
    assert room >= 0
    assert brief_problems(good + "- A line.\n" * room) == []
    found = brief_problems(good + "- A line.\n" * (room + 1))
    assert found == [f"{BRIEF} holds {BRIEF_LINES + 1} lines, over {BRIEF_LINES}"], found
    wide = "- " + "x" * (WIDTH - 2) + "\n"
    assert brief_problems(good + wide) == []
    found = brief_problems(good + "x" + wide)
    count = len(good.split("\n"))
    assert found == [f"{BRIEF}:{count} holds {WIDTH + 1} characters, over {WIDTH}"], found


def test_a_check_of_the_brief_with_no_description_examines_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys.modules[__name__], "DESCRIPTION", "")
    assert brief_problems(the_brief()) == [
        "the test lists no section or no description, so it would examine nothing"
    ]


def test_a_brief_that_git_does_not_track_is_reported(tmp_path: Path) -> None:
    # J34: the check that the brief is tracked fails on a brief that git does not track.
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "SKILL.md").write_text("x\n", encoding="utf-8")
    assert untracked(tmp_path, "SKILL.md") == ["SKILL.md is not tracked"]


def test_a_missing_brief_is_reported() -> None:
    assert brief_problems("") == [f"{BRIEF} opens with no front matter"]


def test_a_check_of_the_brief_that_examines_nothing_fails() -> None:
    assert brief_problems(the_brief(), ()) == [
        "the test lists no section or no description, so it would examine nothing"
    ]
    assert section_problems(BRIEF, the_brief(), WHERE, (), "sentence") == [
        "the test lists no sentence, so it would examine nothing"
    ]


# R346: the contributing page's section.


def contributing_problems(page: str, wanted: tuple[str, ...] = CONTRIBUTING) -> list[str]:
    """Each sentence or link that the section How a change is reviewed lacks."""
    return section_problems("CONTRIBUTING.md", page, REVIEWED, wanted, "sentence or link")


def test_the_contributing_page_says_how_a_change_is_reviewed() -> None:
    assert contributing_problems(read(ROOT, "CONTRIBUTING.md")) == []


def test_a_contributing_page_that_lacks_a_sentence_is_reported() -> None:
    page = read(ROOT, "CONTRIBUTING.md")
    assert "A review needs only read access" in page
    cut = page.replace("A review needs only read access", "A review needs access", 1)
    assert contributing_problems(cut) == [
        f"CONTRIBUTING.md's section {REVIEWED} lacks the sentence or link"
        " 'A review needs only read access'"
    ]


def test_a_contributing_page_without_the_section_is_reported() -> None:
    page = read(ROOT, "CONTRIBUTING.md").replace(f"## {REVIEWED}", "## Reviews", 1)
    assert contributing_problems(page) == [f"CONTRIBUTING.md has no section {REVIEWED}"]


def test_a_check_of_the_section_that_examines_nothing_fails() -> None:
    assert contributing_problems(read(ROOT, "CONTRIBUTING.md"), ()) == [
        "the test lists no sentence or link, so it would examine nothing"
    ]


HOOK_WORDS = (
    "passes only a plain command of a program that its list gives, and of git and `gh` only what"
    " reads or works locally"
)


def test_the_changelog_says_what_the_hook_passes_in_its_requirements_words() -> None:
    # H19: the changelog said that the hook refuses any command but a plain read, which R344
    # does not say. It copies R344's words, as the other pages do (G20).
    text = " ".join(read(ROOT, "CHANGELOG.md").split())
    assert HOOK_WORDS in text
    assert "any command but a plain read" not in text
