"""The rewording script lists every change that is more than a word to avoid replaced.

`scripts/rewording.py` compares HEAD with where it left the default branch, in the
Markdown files that the wording test reads, and prints, for the pull request, both
commits by their full hashes; each line that changed by more than the glossary's words
to avoid replaced with their terms, the context files' first and the guide's next; apart
from those, each line that only replaced a word that the base's glossary did not give for
its term; each file added, removed or renamed; each changed file that it did not compare;
and how many lines only replaced a word, by word (task 1.20; design decisions 14 and 21).
A renamed page is compared with what it was, and a context file paragraph by paragraph.
It reads a page as the wording test does, so a word inside code or in a title that an
accepted record quotes is never taken for a replacement, and a change to it is always
listed (T90, T94). A path, and each word to avoid and term
in the table, is written as a code span that nothing in it can close, and the script
refuses a glossary out of its form, in which no term holds a backslash, so that no
file's name and no row of the glossary writes the output's prose.
"""

from __future__ import annotations

import ast
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import conventions
import pytest
import test_roadmap
from rewording import CONTEXT_FILES as COMPARED_BY_PARAGRAPH
from rewording import code as code_span
from rewording import form, main, part, units
from test_context_files import CONTEXT_FILES
from wording import GLOSSARY

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "rewording.py"
# The way that the docstring gives to run the default branch's copies (T94): a folder of
# their own, one `git show` line for each file, and the run.
PROCEDURE = re.compile(
    r'\n    copy=\$\(mktemp -d "\$\{TMPDIR:-/tmp\}/tmp\.X{10}"\)\n'
    r"((?:    git show refs/remotes/origin/main:scripts/\S+ > \"\$copy/\S+\"\n)+)"
    r"    python3 \"\$copy/rewording\.py\"\n"
)
COPIED = re.compile(r"scripts/(\S+) > \"\$copy/(\S+)\"")
GIT_ENVIRONMENT = {
    **test_roadmap.GIT_ENVIRONMENT,
    "LC_ALL": "C",  # git gives its messages in the person's language, where it has it.
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}
GLOSSARY_TEXT = (
    "# Glossary\n"
    "\n"
    "## The tool\n"
    "\n"
    "| Term | Meaning | Words to avoid |\n"
    "|---|---|---|\n"
    "| the tool | What this repository builds. | the calculator |\n"
    "| capture step | The code that records calls. | capture hook |\n"
    "| bill of materials | What a release lists. | SBOM |\n"
    "| git common directory | The directory that worktrees share. | git directory |\n"
)
TITLE = "The calculator says so"
BEFORE = {
    GLOSSARY: GLOSSARY_TEXT,
    "CLAUDE.md": "# Rules\n\nRules for the calculator.\n",
    "docs/page.md": "The calculator counts calls.\nA capture hook runs.\n",
    "openspec/changes/demo/specs/thing/spec.md": f"#### Scenario: {TITLE}\n",
    "docs/decisions/DR-001-a-choice.md": f'- **Status:** accepted\n\nIt holds "{TITLE}".\n',
    "docs/threat-model.md": f'- **Held by:** `thing`: "{TITLE}"\n',
}
NOTHING_LISTED = "## Changed by more than a word to avoid\n\nNone.\n"
NOTHING_NEW = "## Only a word to avoid new to the glossary replaced\n\nNone.\n"
NOTHING_REPLACED = "## Only a word to avoid replaced\n\nNone.\n"
TABLE = "| Word to avoid | Term | Replaced | New to the glossary |\n|---|---|---|---|\n"


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in GIT_ENVIRONMENT.items():
        monkeypatch.setenv(name, value)


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    return done.stdout.decode().strip()


def write(root: Path, files: Mapping[str, str | None]) -> None:
    for path, text in files.items():
        target = root / path
        if text is None:
            target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def history(
    root: Path, after: Mapping[str, str | None], before: Mapping[str, str | None] | None = None
) -> str:
    """A repository whose `main` holds `before`, fetched as `origin/main`, and a branch
    checked out that changes it to `after` in one commit, None removing a file. Returns
    where the branch left `main`."""
    write(root, BEFORE if before is None else before)
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "Before")
    git(root, "update-ref", "refs/remotes/origin/main", "main")
    git(root, "checkout", "-q", "-b", "work")
    write(root, after)
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "After")
    return git(root, "rev-parse", "main")


def rewording(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, str, str]:
    """What the script gives for this repository, run from a folder outside it."""
    monkeypatch.chdir("/")
    code = main(list(args), root)
    out, err = capsys.readouterr()
    return code, out, err


def section(out: str, title: str) -> str:
    """What the output gives under one of its headings, up to the next."""
    start = out.index(f"\n## {title}\n\n") + len(title) + 6
    end = out.find("\n## ", start)
    return out[start : None if end == -1 else end]


def test_a_line_that_only_replaces_a_word_to_avoid_is_counted_and_not_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    since = history(tmp_path, {"docs/page.md": "The tool counts calls.\nA capture step runs.\n"})
    head = git(tmp_path, "rev-parse", "HEAD")
    assert rewording(tmp_path, monkeypatch, capsys) == (
        0,
        f"Compared HEAD at `{head}` with `{since}`, where it left"
        " `refs/remotes/origin/main`, in the Markdown files that the wording test reads.\n"
        "\n"
        "## Changed by more than a word to avoid\n"
        "\n"
        "None.\n"
        "\n"
        "## Only a word to avoid new to the glossary replaced\n"
        "\n"
        "None.\n"
        "\n"
        "## Added, removed or renamed\n"
        "\n"
        "None.\n"
        "\n"
        "## Not compared\n"
        "\n"
        "None.\n"
        "\n"
        "## Only a word to avoid replaced\n"
        "\n"
        "2 lines in 1 file changed only by a word to avoid replaced with its term:\n"
        "\n"
        f"{TABLE}"
        "| `the calculator` | `the tool` | 1 | no |\n"
        "| `capture hook` | `capture step` | 1 | no |\n",
        "",
    )


def test_a_line_that_replaces_a_word_the_base_s_glossary_did_not_list_is_listed_apart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {path: text for path, text in BEFORE.items() if path != GLOSSARY}
    after = {
        GLOSSARY: GLOSSARY_TEXT,
        "CLAUDE.md": "# Rules\n\nRules for the tool.\n",
        "docs/page.md": "The tool counts calls.\nA capture step runs.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Only a word to avoid new to the glossary replaced") == (
        "### `CLAUDE.md`\n"
        "\n"
        "Line 3:\n"
        "\n"
        "```diff\n"
        "- Rules for the calculator.\n"
        "+ Rules for the tool.\n"
        "```\n"
        "\n"
        "### `docs/page.md`\n"
        "\n"
        "Line 1:\n"
        "\n"
        "```diff\n"
        "- The calculator counts calls.\n"
        "+ The tool counts calls.\n"
        "```\n"
        "\n"
        "Line 2:\n"
        "\n"
        "```diff\n"
        "- A capture hook runs.\n"
        "+ A capture step runs.\n"
        "```\n"
    )
    assert NOTHING_LISTED in out
    assert (
        f"{TABLE}"
        "| `the calculator` | `the tool` | 2 | yes |\n"
        "| `capture hook` | `capture step` | 1 | yes |\n"
    ) in out


@pytest.mark.parametrize(
    ("glossary", "old", "new", "row"),
    [
        (
            GLOSSARY_TEXT + "| sometimes | Now and then. | never |\n",
            "Never merge a pull request.",
            "Sometimes merge a pull request.",
            "| `never` | `sometimes` | 1 | yes |",
        ),
        (
            GLOSSARY_TEXT.replace("| the tool |", "| the program |"),
            "The calculator counts calls.",
            "The program counts calls.",
            "| `the calculator` | `the program` | 1 | yes |",
        ),
    ],
    ids=["a new word to avoid", "a word to avoid given for a new term"],
)
def test_a_rule_that_the_pull_request_adds_is_listed_where_it_replaces_a_word(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    glossary: str,
    old: str,
    new: str,
    row: str,
) -> None:
    history(
        tmp_path, {GLOSSARY: glossary, "CLAUDE.md": new + "\n"}, {**BEFORE, "CLAUDE.md": old + "\n"}
    )
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Only a word to avoid new to the glossary replaced") == (
        f"### `CLAUDE.md`\n\nLine 1:\n\n```diff\n- {old}\n+ {new}\n```\n"
    )
    assert f"\n{row}\n" in out
    assert "### `docs/glossary.md`" in section(out, "Changed by more than a word to avoid")


def test_a_line_that_also_changes_another_word_is_listed_with_both(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    page = "The tool counts every call.\nA capture step runs.\n"
    history(tmp_path, {"docs/page.md": page})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Changed by more than a word to avoid") == (
        "### `docs/page.md`\n"
        "\n"
        "Line 1:\n"
        "\n"
        "```diff\n"
        "- The calculator counts calls.\n"
        "+ The tool counts every call.\n"
        "```\n"
    )
    assert "1 line in 1 file changed only by a word to avoid" in out
    assert "| `capture hook` | `capture step` | 1 |" in out
    assert "| `the calculator` |" not in out


def test_a_long_line_shows_each_change_with_a_few_words_around_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    words = " ".join(f"w{each}" for each in range(30))
    before = {"docs/page.md": f"The calculator {words} ends.\n"}
    after = {GLOSSARY: GLOSSARY_TEXT, "docs/page.md": f"The tool {words} stops.\n"}
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "Line 1:\n"
        "\n"
        "```diff\n"
        "- The calculator w0 w1 w2 w3 ...\n"
        "+ The tool w0 w1 w2 w3 ...\n"
        "- ... w26 w27 w28 w29 ends.\n"
        "+ ... w26 w27 w28 w29 stops.\n"
        "```\n"
    ) in out


def test_a_change_of_spaces_alone_is_shown_with_as_many_words_around_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    words = [f"w{each}" for each in range(30)]
    spaced = " ".join(words[:15]) + "  " + " ".join(words[15:])
    before = {"docs/page.md": spaced + "\n"}
    history(tmp_path, {GLOSSARY: GLOSSARY_TEXT, "docs/page.md": " ".join(words) + "\n"}, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "```diff\n"
        "- ... w11 w12 w13 w14  w15 w16 w17 w18 ...\n"
        "+ ... w11 w12 w13 w14 w15 w16 w17 w18 ...\n"
        "```\n"
    ) in out


@pytest.mark.parametrize(
    ("start", "end", "shown"),
    [
        (0, 5, "one two three"),
        (0, 4, "one two ..."),
        (0, 3, "one two ..."),
        (1, 5, "... two three"),
        (2, 5, "... two three"),
        (1, 4, "... two ..."),
    ],
)
def test_a_part_of_a_line_shows_where_the_line_goes_on(start: int, end: int, shown: str) -> None:
    assert part(["one", " ", "two", " ", "three"], start, end) == shown


def test_a_word_that_a_long_line_repeats_is_not_shown_as_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    same = "never " * 150
    before = {"docs/page.md": f"The calculator {same}stops.\n"}
    after = {GLOSSARY: GLOSSARY_TEXT, "docs/page.md": f"The tool {same}ends.\n"}
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "```diff\n"
        "- The calculator never never never never ...\n"
        "+ The tool never never never never ...\n"
        "- ... never never never never stops.\n"
        "+ ... never never never never ends.\n"
        "```\n"
    ) in out


def test_a_line_that_a_long_page_repeats_is_not_counted_as_changed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    same = "The same line.\n" * 250
    before = {**BEFORE, "docs/page.md": f"The calculator.\n{same}A capture hook.\n"}
    history(tmp_path, {"docs/page.md": f"The tool.\n{same}A capture step.\n"}, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert NOTHING_LISTED in out
    assert "\n2 lines in 1 file changed only by a word to avoid" in out


@pytest.mark.parametrize(
    ("term", "word", "found", "expected"),
    [
        ("the tool", "the calculator", "the calculator", "the tool"),
        ("the tool", "the calculator", "The calculator", "The tool"),
        ("the tool", "Calculator", "Calculator", "the tool"),
        ("bill of materials", "SBOM", "SBOM", "bill of materials"),
        ("bill of materials", "SBOM", "sbom", "bill of materials"),
        ("capture step", "capture hook", "Capture hooks", "Capture steps"),
        ("git common directory", "git directory", "git  directories", "git common directories"),
        ("relay", "hook", "hooks", "relays"),
    ],
)
def test_a_term_takes_the_plural_and_the_raised_letter_of_the_word_that_it_replaces(
    term: str, word: str, found: str, expected: str
) -> None:
    assert form(term, word, found) == expected


def test_a_word_to_avoid_that_the_base_gave_in_another_case_is_not_new(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {**BEFORE, GLOSSARY: GLOSSARY_TEXT.replace("| SBOM |", "| sbom |")}
    before["docs/page.md"] = "The SBOM lists them.\n"
    history(
        tmp_path,
        {GLOSSARY: GLOSSARY_TEXT, "docs/page.md": "The bill of materials lists them.\n"},
        before,
    )
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert NOTHING_NEW in out
    assert "| `SBOM` | `bill of materials` | 1 | no |" in out


def test_a_raised_first_letter_a_plural_and_a_word_to_avoid_in_another_case_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {
        GLOSSARY: GLOSSARY_TEXT,
        "docs/page.md": (
            "The calculator's code.\n"
            "Two capture hooks and git directories.\n"
            "The SBOM and the calculator.\n"
            "Its sbom.\n"
        ),
    }
    page = "The tool's code.\nTwo capture steps and git common directories.\n"
    page += "The bill of materials and the tool.\nIts bill of materials.\n"
    history(tmp_path, {"docs/page.md": page}, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert NOTHING_LISTED in out
    assert NOTHING_NEW in out
    assert (
        "4 lines in 1 file changed only by a word to avoid replaced with its term:\n"
        "\n"
        f"{TABLE}"
        "| `the calculator` | `the tool` | 2 | no |\n"
        "| `capture hook` | `capture step` | 1 | no |\n"
        "| `SBOM` | `bill of materials` | 2 | no |\n"
        "| `git directory` | `git common directory` | 1 | no |\n"
    ) in out


def test_lines_that_only_replace_a_word_are_counted_by_the_files_that_hold_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {
        **BEFORE,
        "docs/other.md": "About the calculator.\n",
        "docs/third.md": "A page.\n",
    }
    after = {
        "docs/page.md": "The tool counts calls.\nA capture step runs.\n",
        "docs/other.md": "About the tool.\n",
        "docs/third.md": "Another page.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert "\n3 lines in 2 files changed only by a word to avoid" in out
    assert "### `docs/third.md`" in out


@pytest.mark.parametrize(
    "page",
    [
        "the Tool counts calls.\nA capture step runs.\n",
        "The calculator counts calls.\nA capture steps runs.\n",
        "The tool  counts calls.\nA capture step runs.\n",
    ],
)
def test_a_replacement_in_another_form_is_listed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    page: str,
) -> None:
    history(tmp_path, {"docs/page.md": page})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert "### `docs/page.md`" in section(out, "Changed by more than a word to avoid")


def test_claude_md_s_changes_come_before_every_other_file_s(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {
        "CLAUDE.md": "Rules for the calculator.\n",
        ".github/pull_request_template.md": "Describe the calculator's change.\n",
        "AAA.md": "About the calculator.\n",
    }
    after = {
        GLOSSARY: GLOSSARY_TEXT,
        "CLAUDE.md": "Rules for the tool, always.\n",
        ".github/pull_request_template.md": "Describe the change to the tool.\n",
        "AAA.md": "All about the tool.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    listed = section(out, "Changed by more than a word to avoid")
    headings = [line for line in listed.split("\n") if line.startswith("### ")]
    assert headings == [
        "### `CLAUDE.md`",
        "### `.github/pull_request_template.md`",
        "### `AAA.md`",
    ]


def test_the_guide_s_changes_come_right_after_claude_md_s(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {
        "CLAUDE.md": "Rules for the calculator.\n",
        "docs/patterns.md": "How the calculator builds.\n",
        "AAA.md": "About the calculator.\n",
        "docs/about.md": "The calculator's page.\n",
    }
    after = {
        GLOSSARY: GLOSSARY_TEXT,
        "CLAUDE.md": "Rules for the tool, always.\n",
        "docs/patterns.md": "How the tool builds, always.\n",
        "AAA.md": "All about the tool.\n",
        "docs/about.md": "The page of the tool.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    listed = section(out, "Changed by more than a word to avoid")
    headings = [line for line in listed.split("\n") if line.startswith("### ")]
    assert headings == [
        "### `CLAUDE.md`",
        "### `docs/patterns.md`",
        "### `AAA.md`",
        "### `docs/about.md`",
    ]


def test_the_context_files_come_first_in_their_order_and_the_guide_next(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    names = ["AAA.md", "docs/patterns.md", "tests/CLAUDE.md", "docs/CLAUDE.md", "CLAUDE.md"]
    before = {name: f"Rules for the calculator in {name}.\n" for name in names}
    after = {
        GLOSSARY: GLOSSARY_TEXT,
        **{name: f"Rules for the tool, always, in {name}.\n" for name in names},
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    listed = section(out, "Changed by more than a word to avoid")
    headings = [line for line in listed.split("\n") if line.startswith("### ")]
    assert headings == [
        "### `CLAUDE.md`",
        "### `docs/CLAUDE.md`",
        "### `tests/CLAUDE.md`",
        "### `docs/patterns.md`",
        "### `AAA.md`",
    ]


def test_the_script_compares_by_paragraph_the_context_files_that_the_tests_hold() -> None:
    assert COMPARED_BY_PARAGRAPH == CONTEXT_FILES


WRAPPED_BEFORE = (
    "# CLAUDE.md: Agentic PR cost calculator, the tests\n"
    "\n"
    "These rules add to the root's for the calculator, whose tests run here, and they\n"
    "never loosen it.\n"
    "- A rule for the calculator that runs on, past the end of its first line, and onto a\n"
    "  second line, which a list item indents.\n"
    "- Another rule.\n"
)
# The paragraph of `WRAPPED_BEFORE` that a test replaces with one reflowed two ways.
PARAGRAPH = (
    "These rules add to the root's for the calculator, whose tests run here, and they\n"
    "never loosen it.\n"
)


def test_a_context_file_s_reflowed_paragraph_is_compared_by_its_words(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    after = WRAPPED_BEFORE.replace(
        "- A rule for the calculator that runs on, past the end of its first line, and onto a\n"
        "  second line, which a list item indents.\n",
        "- A rule for the calculator that runs on, well past the end of its first line, and\n"
        "  onto a second line, which a list item indents.\n",
    )
    history(tmp_path, {"tests/CLAUDE.md": after}, {**BEFORE, "tests/CLAUDE.md": WRAPPED_BEFORE})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "### `tests/CLAUDE.md`\n"
        "\n"
        "Lines 5 to 6:\n"
        "\n"
        "```diff\n"
        "- ... calculator that runs on, past the end of ...\n"
        "+ ... calculator that runs on, well past the end of ...\n"
        "```\n"
    ) in out


def test_a_context_file_s_paragraph_that_only_replaces_a_word_is_counted_by_its_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    after = WRAPPED_BEFORE.replace(
        "These rules add to the root's for the calculator, whose tests run here, and they\n"
        "never loosen it.\n",
        "These rules add to the root's for the tool, whose tests run here, and they never\n"
        "loosen it.\n",
    )
    history(tmp_path, {"tests/CLAUDE.md": after}, {**BEFORE, "tests/CLAUDE.md": WRAPPED_BEFORE})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert NOTHING_LISTED in out
    assert section(out, "Only a word to avoid replaced") == (
        "2 lines in 1 file changed only by a word to avoid replaced with its term:\n\n"
        + TABLE
        + "| `the calculator` | `the tool` | 1 | no |\n"
    )


def test_a_context_file_s_paragraph_added_or_removed_is_listed_by_its_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    after = WRAPPED_BEFORE.replace(
        "- Another rule.\n", "- A new rule, which runs onto\n  a second line.\n- Another rule.\n"
    ).replace("# CLAUDE.md: Agentic PR cost calculator, the tests\n\n", "")
    history(tmp_path, {"docs/CLAUDE.md": after}, {**BEFORE, "docs/CLAUDE.md": WRAPPED_BEFORE})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "Lines 1 to 2 of the base, removed:\n\n```diff\n"
        "- # CLAUDE.md: Agentic PR cost calculator, the tests\n- \n```"
    ) in out
    assert (
        "Lines 5 to 6, added:\n\n```diff\n+ - A new rule, which runs onto a second line.\n```"
    ) in out


def test_a_file_that_is_not_a_context_file_is_still_compared_line_by_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    after = WRAPPED_BEFORE.replace("on, past the end", "on, well past the end")
    history(tmp_path, {"docs/page.md": after}, {**BEFORE, "docs/page.md": WRAPPED_BEFORE})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "Line 5:\n\n```diff\n"
        "- ... calculator that runs on, past the end of ...\n"
        "+ ... calculator that runs on, well past the end of ...\n"
        "```\n"
    ) in out


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (
            "These rules add to the root's, as issue #46 asks, and they\nnever loosen it.\n",
            "These rules add to the root's, as issue\n#46 asks, and they never loosen it.\n",
        ),
        (
            "These rules add to the root's, whose ceiling is 200. They\nnever loosen it.\n",
            "These rules add to the root's, whose ceiling is\n200. They never loosen it.\n",
        ),
    ],
)
def test_a_context_file_s_paragraph_reflowed_onto_a_line_that_markdown_reads_as_text_is_not_listed(
    before: str,
    after: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert PARAGRAPH in WRAPPED_BEFORE
    base = {**BEFORE, "tests/CLAUDE.md": WRAPPED_BEFORE.replace(PARAGRAPH, before)}
    history(tmp_path, {"tests/CLAUDE.md": WRAPPED_BEFORE.replace(PARAGRAPH, after)}, base)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert NOTHING_LISTED in out


@pytest.mark.parametrize(
    ("before", "after", "listed"),
    [
        (
            "> A quoted rule holds until line 200. More follows.\n",
            "> A quoted rule holds until line\n200. More follows.\n",
            "+ 200. More follows.",
        ),
        (
            "- An item.\n\n  Its second paragraph ends at 2. Another follows.\n",
            "- An item.\n\n  Its second paragraph ends at\n2. Another follows.\n",
            "+ 2. Another follows.",
        ),
        ("***\n2. Another follows.\n", "*** 2. Another follows.\n", "- 2. Another follows."),
    ],
)
def test_a_context_file_s_paragraph_reflowed_onto_a_line_that_markdown_reads_as_a_list_is_listed(
    before: str,
    after: str,
    listed: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert PARAGRAPH in WRAPPED_BEFORE
    base = {**BEFORE, "tests/CLAUDE.md": WRAPPED_BEFORE.replace(PARAGRAPH, before)}
    history(tmp_path, {"tests/CLAUDE.md": WRAPPED_BEFORE.replace(PARAGRAPH, after)}, base)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert listed in section(out, "Changed by more than a word to avoid")


@pytest.mark.parametrize(
    ("text", "paragraphs"),
    [
        ("Text\n# A heading", ["Text", "# A heading"]),
        ("Text\n###### A heading", ["Text", "###### A heading"]),
        ("Text\n#", ["Text", "#"]),
        ("Text\n#\tA heading", ["Text", "#\tA heading"]),
        ("# A heading\nText", ["# A heading", "Text"]),
        ("Text\n#46 asks", ["Text #46 asks"]),
        ("Text\n####### Seven", ["Text ####### Seven"]),
        ("Text\n#46 asks\nmore", ["Text #46 asks more"]),
        ("Text\n- An item", ["Text", "- An item"]),
        ("Text\n1. An item", ["Text", "1. An item"]),
        ("Text\n1) An item", ["Text", "1) An item"]),
        ("Text\n01. An item", ["Text", "01. An item"]),
        ("Text\n200. More", ["Text 200. More"]),
        ("Text\n0. More", ["Text 0. More"]),
        ("> A quote ends at\nline 200.", ["> A quote ends at line 200."]),
        ("> A quote ends at line\n200. More", ["> A quote ends at line", "200. More"]),
        (
            "- An item\n\n  Its later paragraph ends at\n2. Another",
            ["- An item", "", "  Its later paragraph ends at", "2. Another"],
        ),
        (
            "- An item\n\n\tIts later paragraph ends at\n2. Another",
            ["- An item", "", "\tIts later paragraph ends at", "2. Another"],
        ),
        ("***\n2. Another", ["***", "2. Another"]),
        ("- An item\n2. Another", ["- An item", "2. Another"]),
        ("1. An item\n2. Another", ["1. An item", "2. Another"]),
        ("- An item\n123456789. Another", ["- An item", "123456789. Another"]),
        ("- An item\n1234567890. More", ["- An item 1234567890. More"]),
    ],
)
def test_a_wrapped_line_starts_a_paragraph_of_its_own_only_where_markdown_starts_a_block(
    text: str, paragraphs: list[str]
) -> None:
    assert [unit.text for unit in units(text, text, wrapped=True)] == paragraphs


def test_a_read_text_with_fewer_lines_than_the_file_s_is_refused() -> None:
    with pytest.raises(ValueError, match="shorter"):
        units("One line.\nAnother.", "One line.", wrapped=False)


def test_the_guide_renamed_with_changes_keeps_its_place(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    guide = "".join(f"Line {n} of how the project builds.\n" for n in range(9))
    before = {"CLAUDE.md": "Rules.\n", "docs/patterns.md": guide, "AAA.md": "About it.\n"}
    after = {
        GLOSSARY: GLOSSARY_TEXT,
        "CLAUDE.md": "Rules for the tool, always.\n",
        "docs/patterns.md": None,
        "docs/a-guide.md": guide + "How the tool builds, always.\n",
        "AAA.md": "All about the tool.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    listed = section(out, "Changed by more than a word to avoid")
    headings = [line for line in listed.split("\n") if line.startswith("### ")]
    assert headings == ["### `CLAUDE.md`", "### `docs/a-guide.md`", "### `AAA.md`"]


def test_a_hunk_whose_removed_and_added_lines_differ_in_number_is_listed_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    page = "The tool counts calls.\nIt has one more line.\nA capture step runs.\n"
    history(tmp_path, {"docs/page.md": page})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "### `docs/page.md`\n"
        "\n"
        "Lines 1 to 3, in place of lines 1 to 2:\n"
        "\n"
        "```diff\n"
        "- The calculator counts calls.\n"
        "- A capture hook runs.\n"
        "+ The tool counts calls.\n"
        "+ It has one more line.\n"
        "+ A capture step runs.\n"
        "```\n"
    ) in out
    assert NOTHING_REPLACED in out


@pytest.mark.parametrize(
    ("page", "expected"),
    [
        (
            "The calculator counts calls.\nA new line.\n",
            "Line 2:\n\n```diff\n- A capture hook runs.\n+ A new line.\n```",
        ),
        (
            "A capture hook runs.\n",
            "Line 1 of the base, removed:\n\n```diff\n- The calculator counts calls.\n```",
        ),
        (
            "The calculator counts calls.\nA capture hook runs.\nAnd one more.\n",
            "Line 3, added:\n\n```diff\n+ And one more.\n```",
        ),
    ],
)
def test_lines_added_and_removed_alone_are_listed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    page: str,
    expected: str,
) -> None:
    history(tmp_path, {"docs/page.md": page})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert expected in out


def test_an_added_and_a_removed_file_are_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    history(tmp_path, {"docs/page.md": None, "docs/new.md": "A new page.\n"})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Added, removed or renamed") == (
        "- Added: `docs/new.md`\n"
        "- Removed: `docs/page.md`\n"
        "\n"
        "An added file's lines are not compared, since the base holds none of them.\n"
    )


def test_a_removed_file_alone_says_nothing_of_added_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    history(tmp_path, {"docs/page.md": None})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Added, removed or renamed") == "- Removed: `docs/page.md`\n"


RENAMED = "The calculator counts calls.\nIt reads its ledger.\nIt prices each call.\n"


def test_a_renamed_page_is_compared_with_what_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {**BEFORE, "docs/old.md": RENAMED + "It writes a comment.\nIt stops.\n"}
    after = {
        "docs/old.md": None,
        "docs/new.md": RENAMED.replace("calculator", "tool") + "It writes a comment.\nIt ends.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        section(out, "Added, removed or renamed") == "- Renamed: `docs/old.md` to `docs/new.md`\n"
    )
    assert section(out, "Changed by more than a word to avoid") == (
        "### `docs/new.md`\n\nLine 5:\n\n```diff\n- It stops.\n+ It ends.\n```\n"
    )
    assert "\n1 line in 1 file changed only by a word to avoid" in out


def test_each_changed_file_that_is_not_compared_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    record = "docs/decisions/DR-001-a-choice.md"
    archived = "openspec/changes/archive/2026-01-01-demo/page.md"
    after = {
        "docs/page.md": None,
        archived: BEFORE["docs/page.md"],
        record: BEFORE[record] + "Changed.\n",
        ".github/ISSUE_TEMPLATE/bug_report.yml": "name: Something the calculator does\n",
        "zizmor.yml": "rules: {}\n",
    }
    history(tmp_path, after)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Not compared") == (
        "- `.github/ISSUE_TEMPLATE/bug_report.yml`, which is not a Markdown file\n"
        f"- `{record}`, which keeps its words as written\n"
        f"- `docs/page.md`, renamed to `{archived}`, which keeps its words as written\n"
        "- `zizmor.yml`, which is not a Markdown file\n"
    )
    assert section(out, "Added, removed or renamed") == "None.\n"


def test_a_file_that_keeps_its_words_is_never_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    kept = [
        "docs/decisions/DR-001-a-choice.md",
        "docs/decisions/README.md",
        "openspec/changes/archive/2026-01-01-old/proposal.md",
        "vendor/superpowers/README.md",
        ".claude/skills/openspec-propose/SKILL.md",
    ]
    before: dict[str, str | None] = {**BEFORE, **{path: "The calculator.\n" for path in kept}}
    after: dict[str, str | None] = {path: "Something else, about the tool.\n" for path in kept[1:]}
    after[kept[0]] = BEFORE[kept[0]] + "Changed.\n"
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert NOTHING_LISTED in out
    assert NOTHING_REPLACED in out
    assert section(out, "Not compared") == "".join(
        f"- `{path}`, which keeps its words as written\n" for path in sorted(kept)
    )


def test_a_word_in_code_or_in_a_quoted_title_is_never_taken_for_a_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before: dict[str, str | None] = {
        **BEFORE,
        "docs/page.md": "Set `the calculator` here.\n\n```text\nthe calculator\n```\n",
    }
    after = {
        "docs/page.md": "Set `the tool` here.\n\n```text\nthe tool\n```\n",
        "docs/threat-model.md": BEFORE["docs/threat-model.md"].replace("calculator", "tool"),
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "### `docs/page.md`\n"
        "\n"
        "Line 1:\n"
        "\n"
        "```diff\n"
        "- Set `the calculator` here.\n"
        "+ Set `the tool` here.\n"
        "```\n"
        "\n"
        "Line 4:\n"
        "\n"
        "```diff\n"
        "- the calculator\n"
        "+ the tool\n"
        "```\n"
        "\n"
        "### `docs/threat-model.md`\n"
        "\n"
        "Line 1:\n"
    ) in out
    assert NOTHING_REPLACED in out


def test_a_word_in_a_released_version_s_section_is_never_taken_for_a_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    changelog = "## [Unreleased]\n\n- The {0}.\n\n## [0.1.0] - 2026-01-01\n\n- The {0}.\n"
    before = {**BEFORE, "CHANGELOG.md": changelog.format("calculator")}
    history(tmp_path, {"CHANGELOG.md": changelog.format("tool")}, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Changed by more than a word to avoid") == (
        "### `CHANGELOG.md`\n\nLine 7:\n\n```diff\n- - The calculator.\n+ - The tool.\n```\n"
    )
    assert "\n1 line in 1 file changed only by a word to avoid" in out


def test_a_word_among_the_glossary_s_words_to_avoid_is_never_taken_for_a_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    row = "| budget | What the {0} may spend. | the {0} budget |\n"
    before = {**BEFORE, GLOSSARY: GLOSSARY_TEXT + row.format("calculator")}
    history(tmp_path, {GLOSSARY: GLOSSARY_TEXT + row.format("tool")}, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert "### `docs/glossary.md`\n\nLine 11:\n" in out
    assert NOTHING_REPLACED in out


def test_a_title_that_the_base_keeps_is_listed_when_the_branch_renames_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec = "openspec/changes/demo/specs/thing/spec.md"
    history(tmp_path, {spec: BEFORE[spec].replace("calculator", "tool")})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert f"### `{spec}`" in out
    assert NOTHING_REPLACED in out


def test_every_markdown_file_is_compared_from_any_folder_of_the_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {
        **BEFORE,
        "NOTES.MARKDOWN": "The calculator.\n",
        "other/README.MD": "The calculator.\n",
        "docs/page.mkd": "The calculator.\n",
        "other/contents.lr": "The calculator.\n",
    }
    after = {
        "NOTES.MARKDOWN": "All about the tool.\n",
        "other/README.MD": "The tool.\n",
        "docs/page.mkd": "All about the tool.\n",
        "other/contents.lr": "The tool.\n",
        "docs/threat-model.md": BEFORE["docs/threat-model.md"].replace("calculator", "tool"),
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path / "docs", monkeypatch, capsys)
    headings = [line for line in out.split("\n") if line.startswith("### ")]
    assert headings == [
        "### `NOTES.MARKDOWN`",
        "### `docs/page.mkd`",
        "### `docs/threat-model.md`",
    ]
    assert "\n2 lines in 2 files changed only by a word to avoid" in out


def test_a_word_to_avoid_added_to_the_glossary_is_listed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    glossary = GLOSSARY_TEXT.replace("| capture hook |", "| capture hook, hook script |")
    history(tmp_path, {GLOSSARY: glossary})
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert (
        "### `docs/glossary.md`\n"
        "\n"
        "Line 8:\n"
        "\n"
        "```diff\n"
        "- ... records calls. | capture hook |\n"
        "+ ... records calls. | capture hook, hook script |\n"
        "```\n"
    ) in out
    assert "## Added, removed or renamed\n\nNone.\n" in out


def test_a_fence_in_the_output_is_longer_than_any_backticks_it_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    before = {"docs/page.md": "Write ```` here.\n"}
    history(tmp_path, {GLOSSARY: GLOSSARY_TEXT, "docs/page.md": "Write ````` here.\n"}, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert "``````diff\n- Write ```` here.\n+ Write ````` here.\n``````\n" in out


@pytest.mark.parametrize(
    ("path", "shown"),
    [
        ("docs/x` @someone `y.md", "``docs/x` @someone `y.md``"),
        ("`docs.md", "`` `docs.md ``"),
        ("docs/a\n@someone.md", "`docs/a\\x0a@someone.md`"),
    ],
    ids=["backticks inside it", "a backtick first", "a line break"],
)
def test_a_path_is_written_as_code_that_it_cannot_close(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    path: str,
    shown: str,
) -> None:
    history(
        tmp_path, {path: "The tool counts every call.\n"}, {**BEFORE, path: "The calculator.\n"}
    )
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Changed by more than a word to avoid").startswith(f"### {shown}\n")
    history_root = tmp_path / "added"
    history_root.mkdir()
    history(history_root, {path: "A page.\n"})
    _, out, _ = rewording(history_root, monkeypatch, capsys)
    assert section(out, "Added, removed or renamed").startswith(f"- Added: {shown}\n")


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        ("a page.md", "`a page.md`"),
        (" page.md", "`  page.md `"),
        ("page.md ", "` page.md  `"),
        ("`page.md", "`` `page.md ``"),
        ("page.md`", "`` page.md` ``"),
        ("a``page`.md", "```a``page`.md```"),
        ("a\x00\n\x1f\x7f~\x80", "`a\\x00\\x0a\\x1f\\x7f~\x80`"),
    ],
)
def test_a_text_is_written_as_code_that_it_cannot_close(text: str, shown: str) -> None:
    assert code_span(text) == shown


def test_a_term_and_its_word_to_avoid_are_written_as_code_that_they_cannot_close(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    term = "@someone, see [the rules](https://example.invalid/x) `x`"
    before = {**BEFORE, "docs/page.md": "A gadget runs.\n"}
    after = {
        GLOSSARY: GLOSSARY_TEXT + f"| {term} | A row. | gadget |\n",
        "docs/page.md": f"A {term} runs.\n",
    }
    history(tmp_path, after, before)
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert section(out, "Only a word to avoid replaced") == (
        "1 line in 1 file changed only by a word to avoid replaced with its term:\n"
        "\n"
        f"{TABLE}"
        "| `gadget` | `` @someone, see [the rules](https://example.invalid/x) `x` `` | 1 | yes |\n"
    )


def test_a_path_or_a_line_that_is_not_utf_8_is_shown_with_a_replacement_character(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    history(tmp_path, {})
    (tmp_path / os.fsdecode(b"docs/caf\xe9.txt")).write_bytes(b"A file.\n")
    (tmp_path / "docs/page.md").write_bytes(b"The tool caf\xe9 counts.\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "Not UTF-8")
    code, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert code == 0
    assert section(out, "Not compared") == "- `docs/caf\ufffd.txt`, which is not a Markdown file\n"
    assert "+ The tool caf\ufffd counts.\n" in section(out, "Changed by more than a word to avoid")


def test_a_file_named_as_git_names_the_branch_s_commit_does_not_stop_the_comparison(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    history(tmp_path, {"HEAD": "A file.\n", "docs/page.md": "The tool counts calls.\n"})
    code, out, err = rewording(tmp_path, monkeypatch, capsys)
    assert (code, err) == (0, "")
    assert section(out, "Not compared") == "- `HEAD`, which is not a Markdown file\n"


def test_only_what_the_branch_changed_is_compared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    since = history(tmp_path, {})
    git(tmp_path, "checkout", "-q", "main")
    write(tmp_path, {"docs/later.md": "A page that the default branch gained later.\n"})
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "Later")
    git(tmp_path, "update-ref", "refs/remotes/origin/main", "main")
    git(tmp_path, "checkout", "-q", "work")
    _, out, _ = rewording(tmp_path, monkeypatch, capsys)
    assert f"with `{since}`, where it left `refs/remotes/origin/main`," in out
    assert "docs/later.md" not in out
    later = git(tmp_path, "rev-parse", "main")
    code, out, _ = rewording(tmp_path, monkeypatch, capsys, later)
    assert code == 0 and f"with `{since}`, where it left `{later}`," in out


@pytest.mark.parametrize(
    ("after", "args", "message"),
    [
        ({GLOSSARY: None}, (), f"rewording: HEAD holds no {GLOSSARY}"),
        (
            {
                GLOSSARY: GLOSSARY_TEXT.replace("| the calculator |", "| |")
                .replace("| capture hook |", "| |")
                .replace("| SBOM |", "| |")
                .replace("| git directory |", "| |")
            },
            (),
            f"rewording: {GLOSSARY} at HEAD gives no word to avoid",
        ),
        (
            {GLOSSARY: GLOSSARY_TEXT + "| @someone \\\\| x | A row. | gadget |\n"},
            (),
            f"rewording: {GLOSSARY} at HEAD is not in its form:\n{GLOSSARY}:11: the term"
            ' "@someone \\\\| x" holds a backslash, so a pipe after it could split a table\'s'
            " cell",
        ),
        (
            {},
            ("no-such-branch",),
            "rewording: no-such-branch is not a commit",
        ),
        (
            {},
            ("HEAD:CLAUDE.md",),
            "rewording: HEAD:CLAUDE.md is not a commit",
        ),
        ({}, ("main..work",), "rewording: main..work is not a commit"),
        ({}, ("main", "work"), "usage: python3 scripts/rewording.py [BASE]"),
    ],
)
def test_what_cannot_be_compared_exits_2(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    after: dict[str, str | None],
    args: tuple[str, ...],
    message: str,
) -> None:
    history(tmp_path, after)
    assert rewording(tmp_path, monkeypatch, capsys, *args) == (2, "", message + "\n")


def test_a_base_that_shares_no_history_with_head_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    history(tmp_path, {})
    git(tmp_path, "checkout", "-q", "--orphan", "unrelated")
    git(tmp_path, "commit", "-q", "-m", "Unrelated")
    git(tmp_path, "checkout", "-q", "work")
    assert rewording(tmp_path, monkeypatch, capsys, "unrelated") == (
        2,
        "",
        "rewording: HEAD shares no history with unrelated\n",
    )


@pytest.mark.parametrize(
    ("commit", "path", "shown"),
    [
        ("main", "docs/page.md", "docs/page.md"),
        ("HEAD", "docs/page.md", "docs/page.md"),
        ("main", os.fsdecode(b"docs/caf\xe9.md"), r"docs/caf\xE9.md"),
        ("main", "docs/\x1b\x9b\u202e\U000e0041.md", "docs/U+001BU+009BU+202EU+E0041.md"),
        ("main", "docs/a\nrewording: b.md", "docs/aU+000Arewording: b.md"),
        (
            "main",
            "openspec/changes/demo/specs/thing/spec.md",
            "openspec/changes/demo/specs/thing/spec.md",
        ),
    ],
    ids=[
        "a page",
        "a page of HEAD",
        "a page whose name is not UTF-8",
        "a page whose name holds characters that hide or turn text",
        "a page whose name holds a line feed",
        "a spec, read for its titles",
    ],
)
def test_a_git_command_that_fails_where_it_should_not_exits_2_with_git_s_words(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    commit: str,
    path: str,
    shown: str,
) -> None:
    history(tmp_path, {path: "The tool.\n"}, {**BEFORE, path: "The calculator.\n"})
    gone = git(tmp_path, "rev-parse", f"{commit}:{path}")
    (tmp_path / ".git" / "objects" / gone[:2] / gone[2:]).unlink()
    # The script names the page itself, by the command that failed, since git's words, which it
    # gives as the git that runs says them (R339), can leave it out in another version. All of it is
    # one line of printable ASCII, since a branch gives the name. The script gives git the base by
    # its id.
    named = "HEAD" if commit == "HEAD" else git(tmp_path, "rev-parse", commit)
    asked = ["git", "cat-file", "blob", f"{named}:{path}"]
    refused = subprocess.run(asked, cwd=tmp_path, capture_output=True, check=False)
    assert refused.returncode != 0 and refused.stderr
    said = conventions.shown(refused.stderr.decode(errors="surrogateescape").strip())
    assert rewording(tmp_path, monkeypatch, capsys) == (
        2,
        "",
        f"rewording: git cat-file blob {named}:{shown}: {said}\n",
    )


def test_the_script_runs_as_a_command(tmp_path: Path) -> None:
    history(tmp_path, {"docs/page.md": "The tool counts calls.\n"})
    done = subprocess.run(
        [sys.executable, str(SCRIPT)], cwd=tmp_path, capture_output=True, text=True, check=False
    )
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.startswith("Compared HEAD at `")
    assert "where it left `refs/remotes/origin/main`," in done.stdout
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "no-such-branch"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (done.returncode, done.stdout) == (2, "")


def test_the_default_branch_s_copies_run_from_a_folder_that_holds_only_them(
    tmp_path: Path,
) -> None:
    """T94's answer runs the copies of the files that the docstring's `git show` lines
    name, in a folder that holds nothing else, so each module that they import must be
    among them: one left out stops the run, and the quick ways round it run the pull
    request's own copy. The copies are this tree's, as the default branch holds them
    once it merges, and they print what the script prints where it lies."""
    docstring = ast.get_docstring(ast.parse(SCRIPT.read_text(encoding="utf-8")), clean=False)
    procedure = PROCEDURE.search(docstring or "")
    assert procedure, "the docstring gives no way to run the default branch's copies"
    named = COPIED.findall(procedure[1])
    assert all(source == target for source, target in named), named
    copy = tmp_path / "copy"
    copy.mkdir()
    for name, _ in named:
        shutil.copyfile(SCRIPT.parent / name, copy / name)
    repository = tmp_path / "repository"
    repository.mkdir()
    history(repository, {"docs/page.md": "The tool counts calls.\n"})
    environment = {key: value for key, value in os.environ.items() if not key.startswith("PYTHON")}
    copied, in_place = (
        subprocess.run(
            [sys.executable, str(script)],
            cwd=repository,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        for script in (copy / "rewording.py", SCRIPT)
    )
    assert (copied.returncode, copied.stderr) == (0, ""), copied.stderr
    assert copied.stdout == in_place.stdout
    assert in_place.stdout.startswith("Compared HEAD at `")
