"""The private patterns and name hashes that every check of private references shares, and the
check of a pull request's title, body and branch name that the base commit's checks run (R33).

`scripts/private_references.py` holds the patterns, which `tests/test_repository.py` reads
tracked files and commits with (R341), and the command that the workflow of the base commit's
checks runs, which reads the pull request's text from the event's file alone and names each
pattern that it finds and where, quoting none of the text (DR-357, T65, T381, T382). These
tests call it in their own process, where alone mutmut switches a mutant of it on (R330), and
run it once as the workflow's step does.
"""

from __future__ import annotations

import hashlib
import json
import runpy
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st
from private_references import (
    PRIVATE_NAME_HASHES,
    PRIVATE_PATTERNS,
    found_in,
    main,
    private_names_in,
    pull_request_problems,
)

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "private_references.py"
# A made-up name and its hash stand in for the real ones, so that these tests publish nothing.
HASHES = frozenset({hashlib.sha256(b"example-venture").hexdigest()})
# Built from parts so that this file does not match the patterns itself.
LINK = "https://claude.ai/code/" + "session_01ABCDEFGHJK"
THREAD = "cmsg" + "_01ABCDEFGHJKMNPQ"
SESSION_LINE = "Claude-" + "Session: x"


def event(title: Any = "A title", body: Any = "A body", ref: Any = "a-branch") -> dict[str, Any]:
    """An event of GitHub's as its file gives it, with what a test gives in place of the text."""
    return {
        "action": "edited",
        "pull_request": {"title": title, "body": body, "head": {"ref": ref}},
    }


def run(tmp_path: Path, payload: object, capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    """main() run on an event's file that holds the payload as JSON, and what it printed."""
    path = tmp_path / "event.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    status = main(["--pull-request-event"], {"GITHUB_EVENT_PATH": str(path)})
    out = capsys.readouterr()
    return status, out.out + out.err


def test_the_patterns_and_the_hashes_are_the_ones_the_tracked_files_are_checked_against() -> None:
    import test_repository

    shared = vars(test_repository)
    assert shared["PRIVATE_PATTERNS"] is PRIVATE_PATTERNS
    assert shared["PRIVATE_NAME_HASHES"] is PRIVATE_NAME_HASHES
    assert shared["private_names_in"] is private_names_in


def test_what_is_found_is_named_by_its_pattern_or_as_a_private_name() -> None:
    assert found_in(f"see {LINK} and {THREAD}", HASHES) == [
        PRIVATE_PATTERNS[0].pattern,
        PRIVATE_PATTERNS[1].pattern,
    ]
    assert found_in("Copyright Example Venture", HASHES) == ["a private name"]
    assert found_in("an ordinary sentence", HASHES) == []
    assert found_in("", HASHES) == []


@pytest.mark.parametrize(
    ("given_event", "where"),
    [
        (event(title=f"Fix it, see {LINK}"), "the pull request's title"),
        (event(body=f"Text\n\n{SESSION_LINE}\n"), "the pull request's body"),
        (event(ref=f"claude/{THREAD}"), "the pull request's branch name"),
    ],
)
def test_a_private_reference_in_the_text_is_named_where_and_by_its_pattern(
    given_event: dict[str, Any], where: str
) -> None:
    problems = pull_request_problems(given_event, HASHES)
    assert len(problems) == 1
    assert problems[0].startswith(f"{where}: ")
    assert any(problems[0] == f"{where}: {p.pattern}" for p in PRIVATE_PATTERNS)


def test_a_private_name_in_the_text_is_named_and_not_quoted() -> None:
    problems = pull_request_problems(event(body="Made at Example-Venture"), HASHES)
    assert problems == ["the pull request's body: a private name"]


def test_each_place_that_holds_a_reference_is_named() -> None:
    problems = pull_request_problems(event(title=LINK, body=LINK, ref=THREAD), HASHES)
    assert problems == [
        f"the pull request's title: {PRIVATE_PATTERNS[0].pattern}",
        f"the pull request's body: {PRIVATE_PATTERNS[0].pattern}",
        f"the pull request's branch name: {PRIVATE_PATTERNS[1].pattern}",
    ]


@pytest.mark.parametrize("body", [None, ""])
def test_a_pull_request_with_no_body_is_read(body: object) -> None:
    assert pull_request_problems(event(body=body), HASHES) == []


def test_a_null_body_is_read_as_no_text_at_all() -> None:
    # Whatever word stood in for a null body would be read; the hash of one stands for it.
    every_word = frozenset(hashlib.sha256(w.encode()).hexdigest() for w in ("xxxx", "none"))
    assert pull_request_problems(event(body=None), every_word) == []


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"action": "opened"}, "the event holds no pull request"),
        ({"pull_request": "a text"}, "the event holds no pull request"),
        ([], "the event holds no pull request"),
        (event(title=None), "the event holds no title of the pull request"),
        (event(title=7), "the event holds no title of the pull request"),
        (event(body=7), "the event holds a body of the pull request that is not text"),
        (event(ref=None), "the event holds no branch name of the pull request"),
        (
            {"pull_request": {"title": "t", "body": "b"}},
            "the event holds no branch name of the pull request",
        ),
        (
            {"pull_request": {"title": "t", "body": "b", "head": "x"}},
            "the event holds no branch name of the pull request",
        ),
    ],
)
def test_an_event_that_does_not_give_the_text_fails(payload: object, expected: str) -> None:
    assert pull_request_problems(payload, HASHES) == [expected]


def test_the_command_fails_and_names_what_it_found_without_the_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "event.json"
    path.write_text(json.dumps(event(title=f"About {THREAD}", body=f"See {LINK}")), "utf-8")
    status = main(["--pull-request-event"], {"GITHUB_EVENT_PATH": str(path)})
    out = capsys.readouterr()
    assert status == 1
    assert out.out == ""
    printed = out.err
    assert THREAD not in printed and "01ABCDEFGHJK" not in printed
    assert f"private_references: the pull request's title: {PRIVATE_PATTERNS[1].pattern}" in printed
    assert f"private_references: the pull request's body: {PRIVATE_PATTERNS[0].pattern}" in printed


def test_the_command_says_how_much_it_read_when_it_finds_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed = run(tmp_path, event(title="A title", body=None, ref="topic"), capsys)
    assert status == 0
    assert printed == (
        "private_references: read the pull request's title (7 characters), body (0 characters)"
        " and branch name (5 characters), and found no private reference\n"
    )


def test_the_command_fails_on_an_event_that_holds_no_title(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed = run(tmp_path, {"action": "opened", "pull_request": {}}, capsys)
    assert status == 1
    assert printed == "private_references: the event holds no title of the pull request\n"


def test_the_command_fails_on_an_event_s_file_that_it_cannot_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.json"
    assert main(["--pull-request-event"], {"GITHUB_EVENT_PATH": str(missing)}) == 1
    assert "private_references: cannot read the event's file: " in capsys.readouterr().err
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    assert main(["--pull-request-event"], {"GITHUB_EVENT_PATH": str(broken)}) == 1
    assert "private_references: the event's file is not JSON: " in capsys.readouterr().err
    undecodable = tmp_path / "undecodable.json"
    undecodable.write_bytes(b'{"x": "\xff"}')
    assert main(["--pull-request-event"], {"GITHUB_EVENT_PATH": str(undecodable)}) == 1
    assert "private_references: the event's file is not JSON: " in capsys.readouterr().err


def test_the_command_fails_where_no_event_s_file_is_named(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["--pull-request-event"], {}) == 1
    assert capsys.readouterr().err == "private_references: GITHUB_EVENT_PATH names no file\n"
    assert main(["--pull-request-event"], {"GITHUB_EVENT_PATH": ""}) == 1
    assert capsys.readouterr().err == "private_references: GITHUB_EVENT_PATH names no file\n"


@pytest.mark.parametrize("argv", [[], ["--other"], ["--pull-request-event", "x"]])
def test_the_command_takes_only_its_one_option(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(argv, {}) == 2
    assert capsys.readouterr().err == (
        "private_references: usage: python3 -I scripts/private_references.py --pull-request-event\n"
    )


def test_the_command_runs_as_the_workflow_s_step_runs_it(tmp_path: Path) -> None:
    path = tmp_path / "event.json"
    path.write_text(json.dumps(event(body=f"x {LINK}")), encoding="utf-8")
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--pull-request-event"],
        env={"GITHUB_EVENT_PATH": str(path)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1, done.stderr
    assert "the pull request's body: " in done.stderr
    assert "01ABCDEFGHJK" not in done.stdout + done.stderr


def test_the_command_reads_its_arguments_and_the_environment_where_none_are_given(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "event.json"
    path.write_text(json.dumps(event()), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--pull-request-event"])
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(path))
    assert main() == 0
    assert "found no private reference" in capsys.readouterr().out


def test_the_script_s_entry_point_exits_with_main_s_status(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / "event.json"
    path.write_text(json.dumps(event()), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--pull-request-event"])
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(path))
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert stopped.value.code == 0


# Text around a planted reference: printable ASCII, so that the reference stays one word.
AROUND = st.text(alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7E), max_size=40)


@given(before=AROUND, after=AROUND, which=st.sampled_from(["title", "body", "ref"]))
def test_no_problem_quotes_the_text_that_it_found(before: str, after: str, which: str) -> None:
    secret = "cmsg" + "_01QWERTYUIOPASDF"
    text = f"{before} {secret} {after}"
    problems = pull_request_problems(event(**{which: text}), HASHES)
    assert problems
    joined = "\n".join(problems)
    assert "QWERTYUIOPASDF" not in joined


# What a page that renders the text shows, though the text spells it otherwise (TA5 of the
# threat review of the build): a host in capitals, an escape of a sign by its code, a character
# that no one sees, and a full-width letter, each of which GitHub's page shows as the link.
OTHERWISE = [
    LINK.replace("claude.ai", "CLAUDE.AI"),
    LINK.replace("/", "%2F"),
    LINK.replace("/", "%2f"),
    LINK.replace("_", "&#95;"),
    LINK.replace("_", "&lowbar;"),
    LINK.replace("session", "ses\u200bsion"),
    LINK.replace("/", "\uff0f"),
    SESSION_LINE.replace("Session", "SESSION"),
    # What the lanes found a page still shows as the link (V2, CR2): a Markdown escape, an empty
    # tag, a comment of HTML's, and a character that no one sees though it is no format one.
    LINK.replace("_", "\\_"),
    LINK.replace("claude", "clau<b></b>de"),
    LINK.replace("claude", "clau<!-- x -->de"),
    LINK.replace("claude", "clau<a href='x' title=\"y\" hidden></a >de"),
    LINK.replace("session", "ses\u034fsion"),
    LINK.replace("session", "ses\ufe0fsion"),
    # What the narrow review found the text check still missed (NR3, NR4): an escape inside angle
    # brackets that are no tag, and the default ignorable characters that are not yet assigned.
    "<" + LINK.replace("_", "&#95;") + ">",
    "<" + LINK.replace("https://", "").replace("_", "&#95;") + ">",
    "<b " + LINK.replace("_", "&#95;") + ">",
    "<a " + LINK.replace("https://", "").replace("_", "&#95;") + ">",
    "&lt;b " + LINK.replace("_", "&#95;") + "&gt;",
    "&lt;b&gt;" + LINK.replace("_", "&#95;"),
    # What the third narrow review found (NT1, NT2): a tag that an escaped bracket shows as text,
    # and a comment that a page closes at once. Each reading of the text is checked.
    '\\<b x="' + LINK.replace("_", "&#95;") + '">',
    '\\<b x="&gt;' + LINK.replace("_", "&#95;") + '">',
    "<!-->" + LINK.replace("_", "&#95;") + "-->",
    "<!--->" + LINK.replace("_", "&#95;") + "-->",
    # One that only leaving the tags out before the escapes are read finds, and one that only
    # leaving them out after finds.
    '&lt;b x="' + LINK.replace("_", "&#95;").replace("claude", "clau<i></i>de") + '"&gt;',
    LINK.replace("_", "&#95;").replace("claude", "clau%3Ci%3E%3C/i%3Ede"),
    LINK.replace("session", "ses\u2065sion"),
    LINK.replace("session", "ses\ufff0sion"),
    LINK.replace("session", "ses\U000e0080sion"),
    LINK.replace("session", "ses\U0001bca0sion"),
]


@pytest.mark.parametrize("text", OTHERWISE)
def test_a_reference_spelt_otherwise_than_a_page_shows_it_fails_the_text_check(text: str) -> None:
    problems = pull_request_problems(event(body=f"See {text} there"), HASHES)
    assert len(problems) == 1, problems
    assert problems[0].startswith("the pull request's body: ")
    assert text not in problems[0]


def test_a_reference_found_both_as_written_and_as_shown_is_named_once() -> None:
    assert pull_request_problems(event(title=f"{LINK} and {LINK.upper()}"), HASHES) == [
        f"the pull request's title: {PRIVATE_PATTERNS[0].pattern}"
    ]


def test_text_that_shows_no_reference_however_it_is_read_passes() -> None:
    body = (
        "Read 100%25 of it &amp; more, at https://example.com/code/%E2%9C%93, a <b>bold</b> \\_ x"
    )
    assert pull_request_problems(event(body=body, title="A \uff21 title"), HASHES) == []


@pytest.mark.parametrize(
    "body",
    [
        # Found as a page shows it alone: the escape is read as the hyphen that it spells.
        "Made at Example&#45;Venture",
        # Found as written alone: once the unseen character is taken out, the words run on.
        "Made at Example\u200bVenture",
    ],
)
def test_a_private_name_found_either_as_written_or_as_shown_is_named(body: str) -> None:
    assert pull_request_problems(event(body=body), HASHES) == [
        "the pull request's body: a private name"
    ]
