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

import os
import subprocess
import sys
from pathlib import Path

import pytest
from characters import (
    MARKDOWN_ALONE,
    NEVER_LISTED,
    NOT_LISTED,
    SELECTOR,
    is_markdown,
    main,
    refresh_problems,
)
from conventions import named
from test_conventions import character_problems, markdown_files, plant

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


def said(path: str) -> str:
    """What the reading says of one of the refused files."""
    _, where, character, reason = REFUSED[path]
    by = " by an escape" if "writes" in where else ""
    return f"{path}{where}{named(character)}{by}{reason}"


def written(root: Path, files: dict[str, str | bytes]) -> Path:
    """A folder that holds these files, and no git repository."""
    for path, content in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(content if isinstance(content, bytes) else content.encode())
    return root


def test_each_character_that_the_list_refuses_is_named_where_git_tracks_no_file(
    tmp_path: Path,
) -> None:
    root = written(tmp_path, {path: text for path, (text, *_) in REFUSED.items()})
    assert refresh_problems(root, FOLDERS) == [
        said(path)
        for folder in FOLDERS
        for path in sorted(REFUSED)
        if path.startswith(f"{folder}/")
    ]


def test_the_characters_that_the_list_gives_pass(tmp_path: Path) -> None:
    assert refresh_problems(written(tmp_path, dict(PASSED)), FOLDERS) == []


def test_only_the_folders_given_are_read(tmp_path: Path) -> None:
    root = written(tmp_path, {path: text for path, (text, *_) in REFUSED.items()})
    assert refresh_problems(root, FOLDERS[1:]) == [
        said(".claude/skills/openspec-new/a.md"),
        said(".claude/skills/openspec/SKILL.md"),
    ]


def test_the_reading_says_what_the_test_of_characters_says(tmp_path: Path) -> None:
    """T363: the two are fed the same files, among them each that this repository holds."""
    files = {**PASSED, **{path: text for path, (text, *_) in REFUSED.items()}}
    # With this repository's attributes, git's index holds each page saved on Windows with
    # line feeds.
    root = plant(tmp_path, {".gitattributes": "* text=auto eol=lf\n", **files})
    problems = refresh_problems(root, FOLDERS)
    assert len(problems) == len(REFUSED)
    assert sorted(problems) == sorted(character_problems(root))
    assert refresh_problems(ROOT, FOLDERS) == []


def test_a_file_that_this_repository_writes_is_not_read(tmp_path: Path) -> None:
    files = {
        "vendor/superpowers/UPSTREAM.lock": f"{COPYRIGHT}\n",
        ".claude/skills/own/SKILL.md": f"{COPYRIGHT}\n",
        "vendor/superpowers/LICENSE": "Printable.\n",
    }
    assert refresh_problems(written(tmp_path, dict(files)), FOLDERS) == []


@pytest.mark.parametrize("folders", [FOLDERS, ()], ids=["empty folders", "no folder"])
def test_a_reading_that_reads_no_file_fails(tmp_path: Path, folders: tuple[str, ...]) -> None:
    for folder in FOLDERS:
        (tmp_path / folder).mkdir(parents=True)
    assert refresh_problems(tmp_path, folders) == [NOTHING]


def test_a_folder_that_cannot_be_listed_fails_and_is_named(tmp_path: Path) -> None:
    root = written(tmp_path, dict(PASSED))
    assert refresh_problems(root, [*FOLDERS, "vendor/su per"]) == [
        "vendor/suU+0020per cannot be listed"
    ]


def test_a_file_that_is_not_utf_8_fails_and_the_rest_is_read(tmp_path: Path) -> None:
    path = f"{SKILLS}/a/SKILL.md"
    root = written(tmp_path, {f"{SKILLS}/a/LATIN.md": b"caf\xe9\n", path: REFUSED[path][0]})
    assert refresh_problems(root, FOLDERS[:1]) == [
        f"{SKILLS}/a/LATIN.md is not UTF-8, so it cannot be read as text",
        said(path),
    ]


def test_a_link_or_a_pipe_fails_and_nothing_is_read_through_it(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    root = written(tmp_path / "repository", dict(PASSED))
    written(outside, {"SKILL.md": f"{COPYRIGHT}\n"})
    (root / SKILLS / "file.md").symlink_to(outside / "SKILL.md")
    (root / SKILLS / "folder").symlink_to(outside)
    os.mkfifo(root / SKILLS / "pipe")
    path = f"{SKILLS}/z/SKILL.md"
    written(root, {path: f"{COPYRIGHT}\n"})
    assert refresh_problems(root, FOLDERS) == [
        f"{SKILLS}/file.md is no file that can be read: link",
        f"{SKILLS}/folder is no file that can be read: link",
        f"{SKILLS}/pipe is no file that can be read: other",
        f"{path}:1:1 holds {named(COPYRIGHT)}{NOT_LISTED}",
    ]


def test_a_file_that_goes_while_the_folder_is_read_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = written(tmp_path, dict(PASSED))
    monkeypatch.setattr("characters.in_working_tree", lambda *_: None)
    assert refresh_problems(root, FOLDERS)[0] == (
        "vendor/superpowers/LICENSE is no file that can be read: missing"
    )


def test_a_script_that_holds_a_carriage_return_fails_where_a_page_does_not(tmp_path: Path) -> None:
    root = written(tmp_path, {f"{SKILLS}/a.sh": "true\r\n", f"{SKILLS}/a.md": "True.\r\n"})
    assert refresh_problems(root, FOLDERS[:1]) == [
        f"{SKILLS}/a.sh:1:5 holds {named(chr(13))}{NEVER_LISTED}"
    ]


def test_a_path_is_markdown_where_git_s_patterns_say_so(tmp_path: Path) -> None:
    """The reading asks no git, which lists no file that it does not track, so what it takes
    for Markdown is held to the patterns that the test of characters gives git."""
    endings = ("md", "MD", "Mkdn", "litcoffee", "md.txt", "mdd", "sh", "lr")
    paths = [f"{folder}a.{ending}" for folder in ("", "b/") for ending in endings]
    paths += ["contents.lr", "c/Contents.LR", "d/contents.lr/a", "xcontents.lr", "e/.md", "md"]
    root = plant(tmp_path, {path: "Text.\n" for path in paths})
    assert {path for path in paths if is_markdown(path)} == markdown_files(root)
    assert markdown_files(root)


def run(
    root: Path, *folders: str, options: tuple[str, ...] = ()
) -> subprocess.CompletedProcess[bytes]:
    """The script as a refresh runs it, with these options of Python's beside its own."""
    return subprocess.run(
        [sys.executable, *options, "-B", str(SCRIPT), *folders],
        cwd=root,
        capture_output=True,
        check=False,
    )


def test_the_script_names_what_it_finds_in_printable_ascii_with_no_package(tmp_path: Path) -> None:
    path = f"{SKILLS}/a {OVERRIDE}\n.md"
    root = written(tmp_path, {path: f"{OVERRIDE}\n"})
    # `-S` leaves out every package that is installed, as where CI's `openspec` job has none.
    done = run(root, "vendor/superpowers", options=("-S",))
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
