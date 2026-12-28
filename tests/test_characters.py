"""`scripts/characters.py` names each character that the list refuses, as a refresh leaves it.

A refresh of the vendored Superpowers or of OpenSpec's skills runs it over the folder that it
wrote (R338, design decision 30, DR-349). It reads each file there that others write, tracked
by git or not, and says of it what the test of characters says of the same file, through the
same code, but for what only a loader decodes and for a file's path, which it leaves to that
test (T363). It fails on a file that it cannot read and where it read none, follows no link,
and prints only printable ASCII. `tests/test_vendor_sync.py` and `tests/test_verify_openspec.py`
run the two refreshes on a made-up release, and `tests/test_conventions.py` holds the list.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import unicodedata
from collections.abc import Mapping
from pathlib import Path

import pytest
from characters import (
    MARKDOWN_ALONE,
    NEVER_LISTED,
    NOT_LISTED,
    SELECTOR,
    escapes,
    executable,
    is_markdown,
    main,
    may_be_listed,
    refresh_problems,
    refused,
    refused_characters,
)
from conventions import named
from hypothesis import given, settings
from hypothesis import strategies as st
from test_conventions import IN_TREE, character_problems, git, plant
from test_spec_form import pipe
from wording import MARKDOWN

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "characters.py"
FOLDERS = ("vendor/superpowers", ".claude/skills")
SKILLS = "vendor/superpowers/skills"
COPYRIGHT, SECTION, OVERRIDE, WARNING = "\u00a9", "\u00a7", "\u202e", "\u26a0"
NOTHING = "the reading of characters read no file that others write"

# Files that others write, by their path, and what is said of each after its path.
REFUSED = {
    f"{SKILLS}/a/SKILL.md": (f"One.\nab{COPYRIGHT}c\n", ":2:3 holds ", COPYRIGHT, NOT_LISTED),
    f"{SKILLS}/a/hidden.md": (f"{OVERRIDE}a\n", ":1:1 holds ", OVERRIDE, NEVER_LISTED),
    f"{SKILLS}/a/run.sh": (f"# {SECTION}\n", ":1:3 holds ", SECTION, MARKDOWN_ALONE),
    ".claude/skills/openspec/SKILL.md": (f"{COPYRIGHT}\n", ":1:1 holds ", COPYRIGHT, NOT_LISTED),
    ".claude/skills/openspec-new/a.md": ("a\\u202e\n", ":1:2 writes ", OVERRIDE, NEVER_LISTED),
}
PASSED = {
    "vendor/superpowers/LICENSE": "Printable.\n",
    f"{SKILLS}/b/SKILL.md": f"\tA tab, {SECTION} and {WARNING}{SELECTOR}.\n",
    f"{SKILLS}/b/PAGE.MD": f"{SECTION}\n",
    f"{SKILLS}/b/contents.lr": f"{SECTION}\n",
    f"{SKILLS}/b/windows.md": "Saved on Windows.\r\n",
    ".claude/skills/openspec/SKILL.md": f"{SECTION}\n",
}


REFUSED_TEXTS = {path: text for path, (text, *_) in REFUSED.items()}


def said(path: str) -> str:
    """What the reading says of one of the refused files."""
    _, where, character, reason = REFUSED[path]
    by = " by an escape" if "writes" in where else ""
    return f"{path}{where}{named(character)}{by}{reason}"


def written(root: Path, files: Mapping[str, str | bytes]) -> Path:
    """A folder that holds these files, and no git repository."""
    for path, content in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(content if isinstance(content, bytes) else content.encode())
    return root


def test_each_character_that_the_list_refuses_is_named_where_git_tracks_no_file(
    tmp_path: Path,
) -> None:
    root = written(tmp_path, REFUSED_TEXTS)
    assert refresh_problems(root, FOLDERS) == [
        said(path)
        for folder in FOLDERS
        for path in sorted(REFUSED)
        if path.startswith(f"{folder}/")
    ]


def test_the_characters_that_the_list_gives_pass(tmp_path: Path) -> None:
    assert refresh_problems(written(tmp_path, PASSED), FOLDERS) == []


def test_only_the_folders_given_are_read(tmp_path: Path) -> None:
    root = written(tmp_path, REFUSED_TEXTS)
    assert refresh_problems(root, FOLDERS[1:]) == [
        said(".claude/skills/openspec-new/a.md"),
        said(".claude/skills/openspec/SKILL.md"),
    ]


def test_the_reading_says_what_the_test_of_characters_says(tmp_path: Path) -> None:
    """T363: the two are fed the same made-up files."""
    files = {**PASSED, **REFUSED_TEXTS}
    # With this repository's attributes, git's index holds each page saved on Windows with
    # line feeds.
    root = plant(tmp_path, {".gitattributes": "* text=auto eol=lf\n", **files})
    problems = refresh_problems(root, FOLDERS)
    assert len(problems) == len(REFUSED)
    assert sorted(problems) == sorted(character_problems(root))


def test_a_file_that_this_repository_writes_is_not_read(tmp_path: Path) -> None:
    files = {
        "vendor/superpowers/UPSTREAM.lock": f"{COPYRIGHT}\n",
        ".claude/skills/own/SKILL.md": f"{COPYRIGHT}\n",
        "vendor/superpowers/LICENSE": "Printable.\n",
    }
    assert refresh_problems(written(tmp_path, files), FOLDERS) == []


@pytest.mark.parametrize("folders", [FOLDERS, ()], ids=["empty folders", "no folder"])
def test_a_reading_that_reads_no_file_fails(tmp_path: Path, folders: tuple[str, ...]) -> None:
    for folder in FOLDERS:
        (tmp_path / folder).mkdir(parents=True)
    assert refresh_problems(tmp_path, folders) == [NOTHING]


def test_a_folder_that_cannot_be_listed_fails_and_is_named(tmp_path: Path) -> None:
    root = written(tmp_path, PASSED)
    assert refresh_problems(root, [*FOLDERS, "vendor/su per"]) == [
        "vendor/suU+0020per cannot be listed"
    ]


def test_a_file_that_is_not_utf_8_fails_and_the_rest_is_read(tmp_path: Path) -> None:
    path = f"{SKILLS}/a/SKILL.md"
    latin = f"{SKILLS}/a/L{OVERRIDE}\n.md"
    root = written(tmp_path, {latin: b"caf\xe9\n", path: REFUSED[path][0]})
    assert refresh_problems(root, FOLDERS[:1]) == [
        f"{SKILLS}/a/LU+202EU+000A.md is not UTF-8, so it cannot be read as text",
        said(path),
    ]


def test_a_link_or_a_pipe_fails_and_nothing_is_read_through_it(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    root = written(tmp_path / "repository", PASSED)
    written(outside, {"SKILL.md": f"{COPYRIGHT}\n"})
    (root / SKILLS / f"file{OVERRIDE}\n.md").symlink_to(outside / "SKILL.md")
    (root / SKILLS / "folder").symlink_to(outside)
    pipe(root / SKILLS / "pipe")
    path = f"{SKILLS}/z/SKILL.md"
    written(root, {path: f"{COPYRIGHT}\n"})
    assert refresh_problems(root, FOLDERS) == [
        f"{SKILLS}/fileU+202EU+000A.md is no file that can be read: link",
        f"{SKILLS}/folder is no file that can be read: link",
        f"{SKILLS}/pipe is no file that can be read: other",
        f"{path}:1:1 holds {named(COPYRIGHT)}{NOT_LISTED}",
    ]


def test_a_link_in_the_place_of_a_skill_that_others_write_fails(tmp_path: Path) -> None:
    root = written(tmp_path, {".claude/skills/openspec-a/SKILL.md": "Printable.\n"})
    (root / ".claude/skills/openspec-b").symlink_to(root / ".claude/skills/openspec-a")
    # This repository's own, before the others in order.
    (root / ".claude/skills/a").symlink_to(root / ".claude/skills/openspec-a")
    assert refresh_problems(root, FOLDERS[1:]) == [
        ".claude/skills/openspec-b is no file that can be read: link"
    ]


def test_a_file_that_goes_while_the_folder_is_read_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = written(tmp_path, PASSED)
    monkeypatch.setattr("characters.in_working_tree", lambda *_: None)
    assert refresh_problems(root, FOLDERS)[0] == (
        "vendor/superpowers/LICENSE is no file that can be read: missing"
    )


def test_a_script_that_holds_a_carriage_return_fails_where_a_page_does_not(tmp_path: Path) -> None:
    root = written(tmp_path, {f"{SKILLS}/a.sh": "true\r\n", f"{SKILLS}/a.md": "True.\r\n"})
    assert refresh_problems(root, FOLDERS[:1]) == [
        f"{SKILLS}/a.sh:1:5 holds {named(chr(13))}{NEVER_LISTED}"
    ]


@pytest.mark.skipif(os.name == "nt", reason="Windows keeps no executable bit of a file")
def test_an_executable_file_that_holds_a_carriage_return_fails(tmp_path: Path) -> None:
    """R276: git stages an executable file, or one that names its interpreter, as it is, and
    any other text file with line feeds alone, as the test of characters reads each."""
    path = f"{SKILLS}/a/helper"
    root = plant(tmp_path, {".gitattributes": "* text=auto eol=lf\n", path: "true\r\n"})
    assert refresh_problems(root, FOLDERS[:1]) == character_problems(root) == []
    (root / path).chmod(0o744)
    git(root, "add", "--", path).check_returncode()
    reason = f"holds {named(chr(13))}{NEVER_LISTED}"
    assert refresh_problems(root, FOLDERS[:1]) == [f"{path}:1:5 {reason}"]
    assert f"{path}:1:5{IN_TREE} {reason}" in character_problems(root)


def test_a_path_is_markdown_where_git_s_patterns_say_so(tmp_path: Path) -> None:
    """The two readings ask no git, which lists no file that it does not track, so what they
    take for Markdown is held to git's own reading of the patterns in `scripts/wording.py`."""
    endings = ("md", "MD", "Mkdn", "litcoffee", "md.txt", "mdd", "sh", "lr")
    paths = [f"{folder}a.{ending}" for folder in ("", "b/") for ending in endings]
    paths += ["contents.lr", "c/Contents.LR", "d/contents.lr/a", "xcontents.lr", "e/.md", "md"]
    # Git knows the case of ASCII's letters alone: this is the Kelvin sign, a K in lower case.
    paths += ["f/a.m\u212adn"]
    root = plant(tmp_path, {path: "Text.\n" for path in paths})
    listed = git(root, "ls-files", "-z", "--", *MARKDOWN).stdout.decode().split("\0")[:-1]
    assert sorted(path for path in paths if is_markdown(path)) == sorted(listed)
    assert listed


WITHOUT = "after which the list does not give it"


@pytest.mark.parametrize(
    ("character", "before", "markdown", "ending"),
    [
        (COPYRIGHT, "", True, "the owner decides whether it does"),
        (SECTION, "", False, "not for this kind of file; the owner decides whether it does"),
        (
            SELECTOR,
            SECTION,
            True,
            f" right after {named(SECTION)}, {WITHOUT}; the owner decides whether it does",
        ),
        (SELECTOR, "a", True, f" right after {named('a')}, {WITHOUT} and may not"),
        (SELECTOR, "", True, f" right after the start of a line, {WITHOUT} and may not"),
        (OVERRIDE, "", True, "may not, since it gives only punctuation and symbols that show"),
    ],
)
def test_each_refusal_says_whether_the_owner_decides(
    character: str, before: str, markdown: bool, ending: str
) -> None:
    """R338: a refresh gives no step for adding a character, and says who decides."""
    assert refused(character, before, True, markdown).endswith(ending)


def test_printable_ascii_and_a_line_feed_are_never_refused() -> None:
    """A loader decodes a line feed from an escape, though no line of a file holds one."""
    for others in (True, False):
        assert [refused(character, "", others, False) for character in " ~\n"] == [""] * 3
        assert all(refused(character, "", others, False) for character in "\x1f\x7f")


def test_the_list_may_give_only_punctuation_and_symbols_that_show() -> None:
    """The last is a code that Unicode gives to no character yet, which a later one can."""
    assert [may_be_listed(chr(code)) for code in (0xA9, 0x2019, 0x378)] == [True] * 3
    assert [may_be_listed(chr(code)) for code in (0x41, 0x2800, 0x1D159, 0x200B)] == [False] * 4


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # An escape that writes no character ends the run, so that what follows it stands
        # after its last character in the line, and the escapes after it are still read.
        (r"\N{NOT A NAME}\ufe0f", [(15, SELECTOR, "}")]),
        (r"\N{LATIN SMALL LETTER R WITH TILDE}\ufe0f", [(36, SELECTOR, "}")]),
        (r"\u{10ffff}\u{110000}\ufe0f", [(1, "\U0010ffff", ""), (21, SELECTOR, "}")]),
        (r"\N{}\ufe0f", [(5, SELECTOR, "}")]),
        # The first and the last of each half of a surrogate pair, and what is next to them.
        (r"\ud800\udc00", [(1, "\U00010000", "")]),
        (r"\udbff\udfff", [(1, "\U0010ffff", "")]),
        (r"\ud7ff\udc00", [(1, "\ud7ff", ""), (7, "\udc00", "\ud7ff")]),
        (r"\udc00\udc00", [(1, "\udc00", ""), (7, "\udc00", "\udc00")]),
        (r"\ud800\udbff", [(1, "\ud800", ""), (7, "\udbff", "\ud800")]),
        (r"\ud800\ue000", [(1, "\ud800", ""), (7, "\ue000", "\ud800")]),
        (r"\ud800 \udc00", [(1, "\ud800", ""), (8, "\udc00", " ")]),
        (r"\ud83c\udfaf\ufe0f", [(1, "\U0001f3af", ""), (13, SELECTOR, "\U0001f3af")]),
        (r"a\u26a0\ufe0f", [(2, WARNING, "a"), (8, SELECTOR, WARNING)]),
    ],
)
def test_an_escape_is_read_as_a_loader_reads_it(
    line: str, expected: list[tuple[int, str, str]]
) -> None:
    assert list(escapes(line)) == expected


def pieces() -> st.SearchStrategy[list[tuple[str, str]]]:
    """Characters of a line, each as itself or by one of the escapes that write it."""
    characters = st.sampled_from(
        f"g~\t\x1b{COPYRIGHT}{SECTION}{OVERRIDE}{WARNING}{SELECTOR}\U0001f3af"
    )
    forms = st.sampled_from(["itself", "\\u{{{:x}}}", "\\U{:08X}", "\\N"])
    return st.lists(st.tuples(characters, forms))


@settings(max_examples=200)
@given(pieces(), st.booleans(), st.booleans())
def test_each_character_of_a_line_is_held_wherever_it_stands(
    line: list[tuple[str, str]], others: bool, markdown: bool
) -> None:
    """Each character is refused, or not, by itself and by what comes before it, and is named
    by its line and column, whatever else the line holds."""
    text, itself, by_escape = "", [], []
    last, escaped = "", False
    for character, form in line:
        at = f"a.md:2:{len(text) + 1} there"
        if form == "\\N":
            form = f"\\N{{{{{unicodedata.name(character, 'NO NAME')}}}}}"
            if "NO NAME" in form:
                form = "itself"
        if form == "itself":
            reason = refused(character, text[-1:], others, markdown)
            itself += [f"{at} holds {named(character)}{reason}"] if reason else []
            text, escaped = text + character, False
        else:
            before = last if escaped else text[-1:]
            reason = refused(character, before, others, markdown) if others else ""
            by_escape += [f"{at} writes {named(character)} by an escape{reason}"] if reason else []
            text, escaped = text + form.format(ord(character)), True
        last = character
    found = refused_characters("a.md", f"\n{text}\n", " there", others, markdown)
    assert found == itself + by_escape


def test_the_reading_imports_nothing_but_the_standard_library_and_the_scripts() -> None:
    """CI's `openspec` job installs no package, though the runner's own Python may have some."""
    own = {"characters", "conventions", "wording"}
    imported = set()
    for name in own:
        for node in ast.walk(ast.parse((SCRIPT.parent / f"{name}.py").read_text("utf-8"))):
            if isinstance(node, ast.Import):
                imported |= {alias.name.partition(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").partition(".")[0])
    assert {"conventions", "wording", "re"} <= imported
    # mutmut's copy of a script, which the mutation gate runs the tests in, imports mutmut.
    assert imported - own - {"mutmut"} <= sys.stdlib_module_names


def test_a_file_that_goes_before_its_mode_is_read_is_no_executable_one(tmp_path: Path) -> None:
    assert not executable(tmp_path / "gone")


def run(root: Path, *folders: str) -> subprocess.CompletedProcess[bytes]:
    """The script as a refresh runs it."""
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *folders],
        cwd=root,
        capture_output=True,
        check=False,
    )


def test_the_script_names_what_it_finds_in_printable_ascii(tmp_path: Path) -> None:
    path = f"{SKILLS}/a {OVERRIDE}\n.md"
    root = written(tmp_path, {path: f"{OVERRIDE}\n"})
    done = run(root, "vendor/superpowers")
    assert (done.returncode, done.stdout) == (1, b"")
    assert done.stderr.decode("ascii") == (
        f"{SKILLS}/aU+0020U+202EU+000A.md:1:1 holds {named(OVERRIDE)}{NEVER_LISTED}\n"
    )


def test_the_script_passes_what_this_repository_holds() -> None:
    done = run(ROOT, *FOLDERS)
    assert (done.returncode, done.stdout, done.stderr) == (0, b"", b"")


def test_the_command_reads_the_folder_that_it_is_run_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = f"{SKILLS}/a/SKILL.md"
    monkeypatch.chdir(written(tmp_path, {path: REFUSED[path][0]}))
    assert main(["vendor/superpowers"]) == 1
    assert capsys.readouterr() == ("", f"{said(path)}\n")
    written(tmp_path, {path: "Printable.\n"})
    assert main(["vendor/superpowers"]) == 0
    assert capsys.readouterr() == ("", "")
