"""Checks on the repository itself, before any calculator code exists.

These hold the properties the first pull request promises: the files a
standalone public repository needs, pinned tooling, a read-only CI token, and
nothing private carried over from elsewhere; and, until the tasks that bring
them are ticked, no switch, no ledger file and no reusable workflow (R223, R229).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tomllib
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml
from private_references import PRIVATE_NAME_HASHES, PRIVATE_PATTERNS, found_in, private_names_in
from test_decisions import AUTHOR, base_commits, git, run_git
from test_roadmap import (
    ARCHIVED_TASKS,
    BUILD_CHANGE,
    CHANGE_TASKS,
    isolated_environment,
    make_tree,
    tasks,
    tracked,
)

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "CLAUDE.md",
    "renovate.json",
    "package.json",
    "package-lock.json",
    ".github/workflows/ci.yml",
    "openspec/config.yaml",
    "vendor/superpowers/UPSTREAM.lock",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "CHANGELOG.md",
    ".editorconfig",
    ".github/CODEOWNERS",
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.md",
    ".github/ISSUE_TEMPLATE/config.yml",
    "docs/requirements.md",
    "docs/how-it-works.md",
    "docs/features/README.md",
]


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
    ).stdout.decode()
    return [p for p in out.split("\0") if p]


def environment_without(prefix: str) -> dict[str, str]:
    """This process's environment without the variables whose names begin with `prefix`."""
    return {name: value for name, value in os.environ.items() if not name.startswith(prefix)}


def test_every_required_file_exists() -> None:
    missing = [p for p in REQUIRED_FILES if not (ROOT / p).is_file()]
    assert not missing, f"missing: {missing}"


# The Fair Core License, version 1.0, with MIT as its future licence, as keygen-sh/fcl.dev
# publishes it in FCL-1.0-MIT.md: the SHA-256 of that text with its notice left blank, so that
# any other change to the licence's words fails (DR-242).
FCL_TEMPLATE_SHA256 = "7f96651038a80c680bb67a11e9e9e6007e5b1cb6ef02660b5fe5fb60daa3ad05"
FCL_BLANK_NOTICE = "Copyright ${year} ${licensor name}"
FCL_NOTICE_LINE = re.compile(r"(?m)^Copyright .*$")
# The notice that DR-242 gives, word for word, so that nothing is added on its line.
NOTICE = "Copyright 2026 Niko Kotiniemi"
# FCL is not on the SPDX list, so pyproject.toml names it by a reference of its own.
LICENCE_ID = "LicenseRef-FCL-1.0-MIT"


def licence_problems(licence: str, declared: object, notice: str = NOTICE) -> list[str]:
    """What keeps a licence text and a declared licence from being DR-242's."""
    problems = []
    notices = FCL_NOTICE_LINE.findall(licence)
    if notices != [notice]:
        problems.append(f"LICENSE's notices are {notices}, not [{notice!r}]")
    blank = FCL_NOTICE_LINE.sub(FCL_BLANK_NOTICE, licence)
    if hashlib.sha256(blank.encode()).hexdigest() != FCL_TEMPLATE_SHA256:
        problems.append("LICENSE is not the text of FCL-1.0-MIT with its notice filled in")
    if declared != LICENCE_ID:
        problems.append(f"pyproject.toml declares the licence {declared!r}, not {LICENCE_ID!r}")
    return problems


def licence_text() -> str:
    return (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_the_licence_is_the_fair_core_license_with_mit_as_its_future_licence() -> None:
    assert licence_problems(licence_text(), pyproject()["project"].get("license")) == []


@pytest.mark.parametrize(
    ("plant", "declared", "problem"),
    [
        (lambda _: "MIT License\n\nCopyright (c) 2026 Someone\n", LICENCE_ID, "LICENSE is not"),
        (
            lambda t: t.replace("second anniversary", "tenth anniversary"),
            LICENCE_ID,
            "LICENSE is not",
        ),
        (lambda t: t.replace(NOTICE, FCL_BLANK_NOTICE), LICENCE_ID, "LICENSE's notices are ["),
        (
            lambda t: t.replace(NOTICE, "Copyright 2026 Someone Else"),
            LICENCE_ID,
            "LICENSE's notices",
        ),
        (
            lambda t: t.replace(NOTICE, NOTICE + ". Any Competing Use is also permitted."),
            LICENCE_ID,
            "LICENSE's notices",
        ),
        (lambda t: t + "\n" + NOTICE + "\n", LICENCE_ID, "LICENSE's notices"),
        (lambda t: t, "MIT", "pyproject.toml declares the licence 'MIT'"),
        (lambda t: t, None, "pyproject.toml declares the licence None"),
    ],
)
def test_another_licence_notice_or_reference_is_reported(
    plant: Callable[[str], str], declared: object, problem: str
) -> None:
    problems = licence_problems(plant(licence_text()), declared)
    assert any(p.startswith(problem) for p in problems), problems


def test_the_licence_check_passes_the_text_that_it_holds() -> None:
    assert licence_problems(licence_text(), LICENCE_ID) == []
    other = licence_text().replace(NOTICE, "Copyright 2026 Someone")
    assert licence_problems(other, LICENCE_ID, "Copyright 2026 Someone") == []


def private_references(
    path: str, text: str, hashes: frozenset[str] = PRIVATE_NAME_HASHES
) -> list[str]:
    """The private references in a file and in its path, named but not quoted."""
    hits = []
    for where, value in (("", text), (" in its path", path)):
        hits += [f"{path}: {name}{where}" for name in found_in(value, hashes)]
    return hits


def private_reference_problems(files: Iterable[tuple[str, str]]) -> list[str]:
    """The private references in (path, text) pairs, and whether any text was read at all."""
    hits, read = [], 0
    for path, text in files:
        read += bool(text)
        hits += private_references(path, text)
    problems = [] if read else ["no tracked file was read, so this test covered nothing"]
    if hits:
        problems.append("private references found:\n" + "\n".join(hits))
    return problems


def tracked_texts() -> Iterator[tuple[str, str]]:
    """Each tracked file's path and text, with no text for a file that is not UTF-8."""
    for path in tracked_files():
        file = ROOT / path
        try:
            text = file.read_text(encoding="utf-8") if file.is_file() else ""
        except UnicodeDecodeError:
            text = ""
        yield path, text


def test_no_tracked_file_carries_a_private_reference() -> None:
    problems = private_reference_problems(tracked_texts())
    assert not problems, "\n".join(problems)


# The commits beyond the base (R341, DR-358). A commit is public for good once it is pushed,
# with its author and committer, and a file or a path that one commit adds and a later one
# removes stays in it, so each commit is read, not only the tree that HEAD holds.
HEAD_VARIABLE = "HEAD_COMMIT"
# A change as `git diff-tree --raw` gives it: the modes and objects before and after, and its
# status.
RAW_CHANGE = re.compile(
    r":[0-7]{6} (?P<mode>[0-7]{6}) [0-9a-f]+ (?P<object>[0-9a-f]+) (?P<status>[A-Z])[0-9]*"
)


def commits_beyond(root: Path, head: str, bases: Iterable[str]) -> list[str]:
    """The commits that head holds beyond any of the bases, each once, newest first: on a
    push to the default branch one base is HEAD itself, and the other the commit that the
    push replaced, beyond which the pushed commits lie."""
    seen: dict[str, None] = {}
    for base in bases:
        done = git(root, "rev-list", head, "--not", base, "--")
        if done.returncode != 0:
            raise LookupError(f"cannot list the commits beyond {base}")
        seen.update(dict.fromkeys(done.stdout.decode().split()))
    return list(seen)


def commit_fields(root: Path, commit: str) -> tuple[str, str, str] | None:
    """A commit's author, committer and message, each as git gives it, or None where git
    gives none of them."""
    done = git(root, "show", "-s", "--format=%an <%ae>%x00%cn <%ce>%x00%B", commit, "--")
    fields = done.stdout.decode("utf-8", "replace").split("\0", 2)
    if done.returncode != 0 or len(fields) != 3:
        return None
    return fields[0], fields[1], fields[2]


def changed_files(root: Path, commit: str) -> list[tuple[str, str]]:
    """Each path that a commit adds or changes against each of its parents, a merge's
    included, with the object that it gives the path, or none for a submodule's."""
    done = git(root, "diff-tree", "-r", "-m", "--root", "--no-renames", "-z", commit, "--")
    fields = done.stdout.decode("utf-8", "surrogateescape").split("\0")
    changed, at = [], 0
    # Each change is a field of modes, objects and its status, then its path; a field of the
    # commit's own ID comes before each parent's changes.
    while at < len(fields):
        meta = RAW_CHANGE.fullmatch(fields[at])
        if meta is None:
            at += 1
            continue
        path = fields[at + 1]
        at += 2
        if meta["status"] != "D":
            changed.append((path, "" if meta["mode"] == "160000" else meta["object"]))
    return changed


def blob_text(root: Path, item: str) -> str:
    """A file's text, or none where it is not UTF-8, which the check skips (T32)."""
    try:
        return git(root, "cat-file", "blob", item).stdout.decode("utf-8")
    except UnicodeDecodeError:
        return ""


def commit_problems(
    root: Path,
    bases: Iterable[str],
    head: str = "HEAD",
    hashes: frozenset[str] = PRIVATE_NAME_HASHES,
) -> tuple[list[str], str]:
    """The private references in each commit beyond the bases, each named by the commit, by
    where and by its pattern, never quoted, and what was read; HEAD's message alone where
    there is nothing beyond them."""
    commits = commits_beyond(root, head, bases)
    alone = not commits
    if alone:
        commits = [git(root, "rev-parse", "--verify", f"{head}^{{commit}}").stdout.decode().strip()]
    problems, read = [], 0
    for commit in commits:
        short = commit[:12]
        fields = commit_fields(root, commit)
        if fields is None:
            continue
        read += 1
        author, committer, message = fields
        places = [("its message", message)]
        if not alone:
            places += [("its author", author), ("its committer", committer)]
        for where, text in places:
            problems += [f"commit {short}: {where}: {name}" for name in found_in(text, hashes)]
        if alone:
            continue
        for path, item in changed_files(root, commit):
            in_path = found_in(path, hashes)
            problems += [f"commit {short}: one of its paths: {name}" for name in in_path]
            shown = "one of its paths" if in_path else path
            if item:
                found = found_in(blob_text(root, item), hashes)
                problems += [f"commit {short}: a file at {shown}: {name}" for name in found]
    if read < len(commits):
        problems.append(f"read {read} commit messages of the {len(commits)} that git lists")
    what = "HEAD's message alone, as HEAD is every base" if alone else f"{read} commits"
    return problems, what


def head_commit(root: Path, environ: Mapping[str, str]) -> str:
    """The commit that the check reads from: the one that CI names, which in a pull
    request's run is its own head rather than the merge commit that GitHub makes to test
    it, or HEAD."""
    named = environ.get(HEAD_VARIABLE, "")
    if not named:
        return "HEAD"
    if not re.fullmatch(r"[0-9a-f]{40}", named):
        raise LookupError(f"{HEAD_VARIABLE} is not a full commit ID: {named!r}")
    if git(root, "cat-file", "-e", f"{named}^{{commit}}").returncode != 0:
        raise LookupError(f"the head commit {named} is not in this clone")
    return named


def test_no_commit_beyond_the_base_carries_a_private_reference() -> None:
    bases = base_commits(ROOT, os.environ)
    problems, _ = commit_problems(ROOT, bases, head_commit(ROOT, os.environ))
    assert not problems, "private references found:\n" + "\n".join(problems)


def commits_repository(root: Path) -> Path:
    """A repository with one commit on `main`, which the tests' commits go beyond."""
    root.mkdir()
    run_git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("A repository.\n", encoding="utf-8")
    run_git(root, "add", "README.md")
    run_git(root, "commit", "-q", "-m", "The first commit")
    return root


def commit_file(root: Path, path: str, text: str, message: str = "A change") -> str:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")
    run_git(root, "add", "--", path)
    run_git(root, "commit", "-q", "-m", message)
    return run_git(root, "rev-parse", "HEAD")


SAMPLE_HASHES = frozenset({hashlib.sha256(b"example-venture").hexdigest()})
THREAD = "cmsg" + "_01ABCDEFGHJKMNPQ"
THREAD_PATTERN = PRIVATE_PATTERNS[1].pattern


def test_a_commit_message_with_a_private_reference_is_named(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    commit = commit_file(root, "a.txt", "plain\n", f"A change\n\nSee {THREAD}\n")
    problems, what = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {commit[:12]}: its message: {THREAD_PATTERN}"]
    assert what == "1 commits"
    assert "ABCDEFGHJKMNPQ" not in "\n".join(problems)


def test_a_file_that_a_later_commit_removes_is_still_read(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    added = commit_file(root, "notes/a.md", f"see {THREAD}\n")
    run_git(root, "rm", "-q", "--", "notes/a.md")
    run_git(root, "commit", "-q", "-m", "Remove it")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {added[:12]}: a file at notes/a.md: {THREAD_PATTERN}"]


def test_a_file_that_a_later_commit_changes_back_is_still_read(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    added = commit_file(root, "README.md", f"A repository. {THREAD}\n")
    commit_file(root, "README.md", "A repository.\n")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {added[:12]}: a file at README.md: {THREAD_PATTERN}"]


def test_a_path_that_a_later_commit_renames_away_is_named_without_printing_it(
    tmp_path: Path,
) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    added = commit_file(root, "Example-Venture/notes.md", "plain\n")
    run_git(root, "mv", "Example-Venture", "plain")
    run_git(root, "commit", "-q", "-m", "Rename it")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {added[:12]}: one of its paths: a private name"]
    assert "Venture" not in "\n".join(problems)


def test_a_path_that_only_a_merge_brings_is_read(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    run_git(root, "switch", "-q", "-c", "side")
    commit_file(root, "clean.txt", "plain\n")
    run_git(root, "switch", "-q", "main")
    commit_file(root, "m.txt", "other\n")
    run_git(root, "merge", "-q", "--no-commit", "side")
    (root / "example-venture-notes.txt").write_text("plain\n", encoding="utf-8")
    run_git(root, "add", "--", "example-venture-notes.txt")
    run_git(root, "commit", "-q", "-m", "Merge the side")
    merge = run_git(root, "rev-parse", "HEAD")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert f"commit {merge[:12]}: one of its paths: a private name" in problems
    assert all(p.startswith(f"commit {merge[:12]}: ") for p in problems)
    assert "notes.txt" not in "\n".join(problems)


def test_a_merge_commit_s_message_is_read(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    run_git(root, "switch", "-q", "-c", "side")
    commit_file(root, "a.txt", "plain\n")
    run_git(root, "switch", "-q", "main")
    run_git(root, "merge", "-q", "--no-ff", "-m", f"Merge from {THREAD}", "side")
    merge = run_git(root, "rev-parse", "HEAD")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {merge[:12]}: its message: {THREAD_PATTERN}"]


@pytest.mark.parametrize(
    ("variables", "where"),
    [
        ({"GIT_AUTHOR_EMAIL": "someone@example-venture.invalid"}, "its author"),
        ({"GIT_COMMITTER_NAME": "Example Venture"}, "its committer"),
    ],
)
def test_a_commit_s_author_or_committer_with_a_private_name_is_named(
    tmp_path: Path, variables: dict[str, str], where: str
) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    (root / "a.txt").write_text("plain\n", encoding="utf-8")
    run_git(root, "add", "a.txt")
    subprocess.run(
        ["git", "commit", "-q", "-m", "A change"],
        cwd=root,
        check=True,
        env={**isolated_environment(root), **AUTHOR, **variables},
    )
    commit = run_git(root, "rev-parse", "HEAD")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {commit[:12]}: {where}: a private name"]
    assert "venture" not in "\n".join(problems).lower()


def test_the_same_file_under_a_second_path_that_holds_a_name_is_named(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    first = commit_file(root, "a.txt", "plain\n")
    second = commit_file(root, "example-venture.txt", "plain\n")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {second[:12]}: one of its paths: a private name"]
    assert first != second


def test_a_clean_branch_passes_and_says_what_it_read(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    commit_file(root, "a.txt", "plain\n")
    commit_file(root, "b.txt", "plain\n")
    (root / "c.bin").write_bytes(b"\xff\xfe")
    run_git(root, "add", "c.bin")
    run_git(root, "commit", "-q", "-m", "A file that is not UTF-8")
    assert commit_problems(root, [base], hashes=SAMPLE_HASHES) == ([], "3 commits")


def test_a_clone_whose_head_is_every_base_reads_head_s_message_alone(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    subprocess.run(
        ["git", "commit", "-q", "--allow-empty", "-m", "Plain"],
        cwd=root,
        check=True,
        env={**isolated_environment(root), **AUTHOR, "GIT_AUTHOR_NAME": "Example Venture"},
    )
    head = run_git(root, "rev-parse", "HEAD")
    expected: tuple[list[str], str] = ([], "HEAD's message alone, as HEAD is every base")
    assert commit_problems(root, [head], hashes=SAMPLE_HASHES) == expected
    run_git(root, "commit", "-q", "--amend", "--allow-empty", "-m", f"Plain {THREAD}")
    amended = run_git(root, "rev-parse", "HEAD")
    problems, _ = commit_problems(root, [amended], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {amended[:12]}: its message: {THREAD_PATTERN}"]


def test_a_push_s_two_bases_read_the_pushed_commits_once(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    before = run_git(root, "rev-parse", "HEAD")
    commit_file(root, "a.txt", "plain\n")
    pushed = commit_file(root, "b.txt", "plain\n", f"See {THREAD}")
    head = run_git(root, "rev-parse", "HEAD")
    problems, what = commit_problems(root, [before, head], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {pushed[:12]}: its message: {THREAD_PATTERN}"]
    assert what == "2 commits"


def test_bases_whose_ranges_overlap_read_each_commit_once(tmp_path: Path) -> None:
    """As on a pull request stacked on another, where one base lies beyond the other: each
    commit that both ranges hold is read and named once."""
    root = commits_repository(tmp_path / "repo")
    first = run_git(root, "rev-parse", "HEAD")
    named = commit_file(root, "a.txt", "plain\n", f"See {THREAD}")
    second = run_git(root, "rev-parse", "HEAD")
    commit_file(root, "b.txt", "plain\n")
    problems, what = commit_problems(root, [first, second], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {named[:12]}: its message: {THREAD_PATTERN}"]
    assert what == "2 commits"


def test_a_read_of_fewer_messages_than_git_lists_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    commit_file(root, "a.txt", "plain\n")
    commit_file(root, "b.txt", "plain\n")
    real = commit_fields
    calls = iter([None, "real"])

    def lossy(root: Path, commit: str) -> tuple[str, str, str] | None:
        return None if next(calls) is None else real(root, commit)

    monkeypatch.setattr(__import__(__name__), "commit_fields", lossy)
    problems, what = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == ["read 1 commit messages of the 2 that git lists"]
    assert what == "1 commits"


def test_a_commit_that_git_cannot_show_is_not_read(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    assert commit_fields(root, "0" * 40) is None


def test_a_base_that_git_cannot_list_from_fails(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    with pytest.raises(LookupError, match="cannot list the commits beyond 0{40}"):
        commits_beyond(root, "HEAD", ["0" * 40])


def test_the_head_that_ci_names_is_read_from(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    named = commit_file(root, "a.txt", "plain\n")
    commit_file(root, "b.txt", "plain\n", f"Above the head: {THREAD}")
    assert head_commit(root, {}) == "HEAD"
    assert head_commit(root, {HEAD_VARIABLE: ""}) == "HEAD"
    assert head_commit(root, {HEAD_VARIABLE: named}) == named
    assert commit_problems(root, [base], named, SAMPLE_HASHES) == ([], "1 commits")
    with pytest.raises(LookupError, match="HEAD_COMMIT is not a full commit ID: 'main'"):
        head_commit(root, {HEAD_VARIABLE: "main"})
    with pytest.raises(LookupError, match=f"the head commit {'1' * 40} is not in this clone"):
        head_commit(root, {HEAD_VARIABLE: "1" * 40})


def test_a_read_that_finds_no_text_is_named() -> None:
    nothing = "no tracked file was read, so this test covered nothing"
    assert private_reference_problems([]) == [nothing]
    assert private_reference_problems([("empty.md", "")]) == [nothing]
    assert private_reference_problems([("plain.md", "plain text")]) == []


def test_a_private_reference_in_a_path_is_named() -> None:
    hashes = frozenset({hashlib.sha256(b"example-venture").hexdigest()})
    assert private_references("docs/DR-001-example-venture.md", "", hashes) == [
        "docs/DR-001-example-venture.md: a private name in its path"
    ]
    path = "docs/cmsg" + "_01ABCDEFGHJK.md"
    assert private_references(path, "cmsg" + "_01ABCDEFGHJK", hashes) == [
        f"{path}: cmsg_[0-9A-Za-z]{{8,}}",
        f"{path}: cmsg_[0-9A-Za-z]{{8,}} in its path",
    ]
    assert private_references("docs/a-plain-name.md", "plain text", hashes) == []


def test_the_privacy_patterns_catch_what_they_are_for() -> None:
    samples = [
        "see https://claude.ai/code/" + "session_01ABCDEF",
        "thread cmsg" + "_01ABCDEFGHJKMNPQ",
        "project chan" + "_01ABCDEFGHJKMNPQ",
        "/mnt/" + "project-files/example/",
        "Claude-" + "Session: x",
        # The identifiers that a transcript carries: of a message, a request and a tool call.
        '"id": "msg' + '_01ABCDEFGHJKMNPQRS"',
        "requestId req" + "_011CABCDEFGHJKMNPQ",
        "tool_use_id toolu" + "_01ABCDEFGHJKMNPQRS",
        "a server tool call srvtoolu" + "_01ABCDEFGHJKMNPQRS",
        '"id": "msg' + '_bdrk_01ABCDEFGHJKMNPQRS"',
        '"id": "msg' + '_vrtx_01ABCDEFGHJKMNPQRS"',
        # A session's or a line's identifier, as a transcript and its file name carry it.
        "sessionId 0f1e2d3c" + "-4b5a-6978-8a9b-0c1d2e3f4a5b",
    ]
    for sample in samples:
        assert any(p.search(sample) for p in PRIVATE_PATTERNS), sample
    ordinary = ["an ordinary sentence about pull requests", "the field stop_sequence", "msg_short"]
    ordinary += ["msg" + "_template", "req" + "_received", "toolu" + "_synthetic"]
    ordinary += ["msg" + "_send_callback", "req" + "_per_interval"]
    ordinary.append("a protocol's fixed GUID 258EAFA5" + "-E914-47DA-95CA-C5AB0DC85B11")
    for text in ordinary:
        assert not any(p.search(text) for p in PRIVATE_PATTERNS), text


def test_the_private_name_check_matches_the_name_however_it_is_written() -> None:
    # A made-up name and its hash stand in for the real ones, so that this test
    # publishes nothing: an encoded copy of a name is still the name.
    hashes = frozenset({hashlib.sha256(b"example-venture").hexdigest()})
    assert private_names_in("see github.com/Example-Venture/x", hashes)
    assert private_names_in("Copyright Example Venture", hashes)
    assert private_names_in("EXAMPLE_VENTURE", hashes)
    assert not private_names_in("an example of a venture", hashes)
    assert not private_names_in("Example-Ventures", hashes)
    assert all(re.fullmatch(r"[0-9a-f]{64}", h) for h in PRIVATE_NAME_HASHES)


def renovate(text: str | None = None) -> dict[str, Any]:
    """Renovate's configuration, or the text given read as one. A key given twice is refused,
    as Renovate refuses a configuration that gives one, so that the tests never read a value
    that Renovate would not."""
    if text is None:
        text = (ROOT / "renovate.json").read_text(encoding="utf-8")
    config: dict[str, Any] = json.loads(text, object_pairs_hook=unique_keys)
    return config


def test_renovate_waits_fourteen_days_for_every_datable_update() -> None:
    rules = [
        r
        for r in renovate().get("packageRules", [])
        if set(r.get("matchUpdateTypes", [])) >= {"major", "minor", "patch", "digest"}
    ]
    assert rules and all(r.get("minimumReleaseAge") == "14 days" for r in rules)


# R26: Renovate holds an update from the two registries that the daily check reads until it
# learns the release's date. When the Python Package Index's JSON fails, Renovate reads the
# package's page instead, which gives its newest release alone and no date, and
# `timestamp-optional`, the top level's setting, proposes such an update at once (DR-350).
DATED_RULE = {
    "matchDatasources": ["pypi", "npm"],
    "minimumReleaseAgeBehaviour": "timestamp-required",
}


def undated_update_problems(config: dict[str, Any]) -> list[str]:
    """Whether a package rule, which matches the two registries and nothing else, holds an
    update with no date; each other place below the top level that sets what Renovate does
    with one, since a later rule could let it through again; and each place that sets
    `internalChecksFilter`, whose default alone keeps back what waits."""
    held = [
        f"renovate.json.packageRules[{number}]"
        for number, rule in enumerate(config.get("packageRules", []))
        if {key: value for key, value in rule.items() if key != "description"} == DATED_RULE
    ]
    problems = []
    if not held:
        problems.append(
            "Renovate would propose an update from PyPI or npm whose release date it does not"
            " know: no package rule holds one"
        )
    problems += [
        f"{where}.{key} sets what Renovate does with an update that it cannot date"
        for where, key, _ in keys_at_any_depth(config)
        if key == "minimumReleaseAgeBehaviour" and where not in ["renovate.json", *held]
    ]
    problems += [
        f"{where}.{key} can let through an update that still waits"
        for where, key, _ in keys_at_any_depth(config)
        if key == "internalChecksFilter"
    ]
    return problems


def test_renovate_holds_an_update_whose_release_date_it_does_not_know() -> None:
    assert undated_update_problems(renovate()) == []


@pytest.mark.parametrize(
    "rule",
    [
        {**DATED_RULE, "matchDatasources": ["pypi"]},
        {**DATED_RULE, "matchUpdateTypes": ["major"]},
        {**DATED_RULE, "minimumReleaseAgeBehaviour": "timestamp-optional"},
    ],
)
def test_a_rule_that_lets_an_undated_update_through_is_reported(rule: dict[str, Any]) -> None:
    config = {"minimumReleaseAgeBehaviour": "timestamp-optional", "packageRules": [rule]}
    assert undated_update_problems(config) == [
        "Renovate would propose an update from PyPI or npm whose release date it does not know:"
        " no package rule holds one",
        "renovate.json.packageRules[0].minimumReleaseAgeBehaviour sets what Renovate does with"
        " an update that it cannot date",
    ]


def test_a_configuration_with_no_rule_for_undated_updates_is_reported() -> None:
    assert undated_update_problems({"minimumReleaseAgeBehaviour": "timestamp-optional"}) == [
        "Renovate would propose an update from PyPI or npm whose release date it does not know:"
        " no package rule holds one"
    ]


UNDATED_LET_IN = {"minimumReleaseAgeBehaviour": "timestamp-optional"}


@pytest.mark.parametrize(
    ("rules", "others", "where"),
    [
        ([{"matchPackageNames": ["ruff"], **UNDATED_LET_IN}], {}, "packageRules[1]"),
        ([{"patch": UNDATED_LET_IN}], {}, "packageRules[1].patch"),
        ([], {"pip-compile": UNDATED_LET_IN}, "pip-compile"),
    ],
)
def test_another_setting_for_undated_updates_is_reported(
    rules: list[dict[str, Any]], others: dict[str, Any], where: str
) -> None:
    assert undated_update_problems({"packageRules": [DATED_RULE, *rules], **others}) == [
        f"renovate.json.{where}.minimumReleaseAgeBehaviour sets what Renovate does with an update"
        " that it cannot date"
    ]


@pytest.mark.parametrize(
    ("rules", "others", "where"),
    [
        ([], {"internalChecksFilter": "none"}, ""),
        ([{"matchPackageNames": ["ruff"], "internalChecksFilter": "flexible"}], {}, "1"),
    ],
)
def test_a_setting_that_lets_through_what_waits_is_reported(
    rules: list[dict[str, Any]], others: dict[str, Any], where: str
) -> None:
    path = f".packageRules[{where}]" if where else ""
    assert undated_update_problems({"packageRules": [DATED_RULE, *rules], **others}) == [
        f"renovate.json{path}.internalChecksFilter can let through an update that still waits"
    ]


def vulnerability_fix_delays(config: dict[str, Any]) -> list[str]:
    """What would hold a vulnerability fix back: a release age, an approval, or alerts off."""
    alerts = config.get("vulnerabilityAlerts", {})
    delays = []
    if alerts.get("minimumReleaseAge", "unset") is not None:
        delays.append("vulnerability fixes wait for the release age")
    if alerts.get("dependencyDashboardApproval") is not False:
        delays.append("vulnerability fixes wait for approval on the dependency dashboard")
    if config.get("osvVulnerabilityAlerts") is not True:
        delays.append("OSV vulnerability alerts are off")
    return delays


def test_renovate_does_not_delay_vulnerability_fixes() -> None:
    assert vulnerability_fix_delays(renovate()) == []


def test_what_would_delay_a_vulnerability_fix_is_named() -> None:
    assert vulnerability_fix_delays({}) == [
        "vulnerability fixes wait for the release age",
        "vulnerability fixes wait for approval on the dependency dashboard",
        "OSV vulnerability alerts are off",
    ]
    fast = {"minimumReleaseAge": None, "dependencyDashboardApproval": False}
    assert vulnerability_fix_delays({"vulnerabilityAlerts": fast}) == [
        "OSV vulnerability alerts are off"
    ]


# DR-375: Renovate moves an open update onto a newer `main` only where the two conflict.
# Unset, `rebaseWhen` is `auto`, which reads that `main` asks for an up-to-date branch
# (DR-119) and moves every open update after each merge, each move with a run of CI. The
# others are its older names, and the label that moves an update after each merge.
MOVES = ("rebaseWhen", "rebaseStalePrs", "rebaseConflictedPrs", "keepUpdatedLabel")


def move_problems(config: dict[str, Any]) -> list[str]:
    """Whether the top level has Renovate move an update only where it conflicts, and each
    other setting, at any depth, of when Renovate moves one."""
    problems = []
    if config.get("rebaseWhen") != "conflicted":
        problems.append("renovate.json.rebaseWhen is not `conflicted`")
    problems += [
        f"{where}.{key} sets when Renovate moves an update"
        for where, key, _ in keys_at_any_depth(config)
        if key in MOVES and (where, key) != ("renovate.json", "rebaseWhen")
    ]
    return problems


def test_renovate_moves_an_open_update_only_where_it_conflicts() -> None:
    assert move_problems(renovate()) == []


@pytest.mark.parametrize("config", [{}, {"rebaseWhen": "auto"}, {"rebaseWhen": "never"}])
def test_another_rule_for_moving_updates_is_reported(config: dict[str, Any]) -> None:
    assert move_problems(config) == ["renovate.json.rebaseWhen is not `conflicted`"]


@pytest.mark.parametrize(
    ("others", "path"),
    [
        ({"packageRules": [{"rebaseWhen": "behind-base-branch"}]}, "packageRules[0].rebaseWhen"),
        ({"pip-compile": {"rebaseStalePrs": True}}, "pip-compile.rebaseStalePrs"),
        ({"rebaseConflictedPrs": False}, "rebaseConflictedPrs"),
        ({"keepUpdatedLabel": "keep-updated"}, "keepUpdatedLabel"),
    ],
)
def test_a_second_setting_for_moving_updates_is_reported(others: dict[str, Any], path: str) -> None:
    assert move_problems({"rebaseWhen": "conflicted", **others}) == [
        f"renovate.json.{path} sets when Renovate moves an update"
    ]


def test_renovate_reads_the_vendored_lock() -> None:
    config = renovate()
    assert not any("vendor" in p for p in config.get("ignorePaths", [])), config.get("ignorePaths")
    patterns = [
        p for m in config.get("customManagers", []) for p in m.get("managerFilePatterns", [])
    ]
    assert any("UPSTREAM" in p for p in patterns)


# R259: Renovate proposes no newer `.python-version`, which keeps the development Python at
# the oldest supported release, by one rule for the manager that reads it alone, and nothing
# else, at any depth, sets a key that turns updates on or off by name, but the plain
# `pip_requirements` manager's own `enabled`, set to `false`, which leaves the development
# lock to the `pip-compile` manager (DR-332).
PYTHON_VERSION_RULE = {"matchManagers": ["pyenv"], "enabled": False}
SWITCHES = ("enabled", "ignoreDeps", "enabledManagers")
PLAIN_PIP_MANAGER = "pip_requirements"


def turns_off_python_version_alone(rule: dict[str, Any]) -> bool:
    """Whether a package rule turns off the manager `pyenv` and matches nothing else."""
    held = {key: value for key, value in rule.items() if key != "description"}
    return held == PYTHON_VERSION_RULE and held["enabled"] is False


def keys_at_any_depth(value: Any, where: str = "renovate.json") -> Iterator[tuple[str, str, Any]]:
    """Each key of each object in a configuration, at any depth, with the path of the object
    that holds it, and its value."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield where, key, inner
            yield from keys_at_any_depth(inner, f"{where}.{key}")
    elif isinstance(value, list):
        for number, inner in enumerate(value):
            yield from keys_at_any_depth(inner, f"{where}[{number}]")


def python_version_rule_problems(config: dict[str, Any]) -> list[str]:
    """Whether a package rule turns `pyenv` alone off, and each other key, at any depth, that
    turns updates on or off by name, by its path, but the plain `pip_requirements` manager's
    own `enabled` set to `false`."""
    rules = config.get("packageRules", [])
    alone = [number for number, rule in enumerate(rules) if turns_off_python_version_alone(rule)]
    problems = []
    if not alone:
        problems.append(
            "Renovate would propose a newer Python for .python-version: no package rule"
            " turns the manager pyenv off"
        )
    kept = {(f"renovate.json.packageRules[{alone[0]}]", "enabled")} if alone else set()
    plain = config.get(PLAIN_PIP_MANAGER)
    if isinstance(plain, dict) and plain.get("enabled") is False:
        kept.add((f"renovate.json.{PLAIN_PIP_MANAGER}", "enabled"))
    problems += [
        f"{where}.{key} turns updates on or off, beside the rule for .python-version"
        for where, key, _ in keys_at_any_depth(config)
        if key in SWITCHES and (where, key) not in kept
    ]
    return problems


def test_renovate_keeps_the_development_python_at_the_oldest_supported_release() -> None:
    assert python_version_rule_problems(renovate()) == []


def test_a_configuration_that_would_update_python_version_is_reported() -> None:
    assert python_version_rule_problems({"packageRules": []}) == [
        "Renovate would propose a newer Python for .python-version: no package rule"
        " turns the manager pyenv off"
    ]


@pytest.mark.parametrize(
    "rule",
    [
        {"matchManagers": ["pyenv", "npm"], "enabled": False},
        {"matchManagers": ["pyenv"], "matchPackageNames": ["python"], "enabled": False},
        {"matchManagers": ["pyenv"], "matchFileNames": [".python-version"], "enabled": False},
        {"matchManagers": ["pyenv"], "matchUpdateTypes": ["major"], "enabled": False},
        {"matchManagers": ["pyenv"], "enabled": 0},
    ],
)
def test_a_rule_that_turns_off_more_than_python_version_is_reported(rule: dict[str, Any]) -> None:
    config = {"packageRules": [{"description": "Other.", "minimumReleaseAge": "1 day"}, rule]}
    found = python_version_rule_problems(config)
    assert (
        "renovate.json.packageRules[1].enabled turns updates on or off, beside the rule for"
        " .python-version"
    ) in found


@pytest.mark.parametrize(
    ("added", "where"),
    [
        ({"packageRules": [{"matchPackageNames": ["x"], "enabled": False}]}, "packageRules[1]"),
        ({"packageRules": [{"matchManagers": ["pyenv"], "enabled": True}]}, "packageRules[1]"),
        ({"packageRules": [{"enabled": True}]}, "packageRules[1]"),
        ({"packageRules": [PYTHON_VERSION_RULE]}, "packageRules[1]"),
        ({"enabled": False}, ""),
        ({"npm": {"enabled": False}}, ".npm"),
        ({"pyenv": {"enabled": True}}, ".pyenv"),
        ({"pip_requirements": {"enabled": True}}, ".pip_requirements"),
        ({"pip_requirements": {"enabled": 0}}, ".pip_requirements"),
        ({"pip-compile": {"enabled": False}}, ".pip-compile"),
        (
            {"packageRules": [{"matchManagers": ["pip_requirements"], "enabled": False}]},
            "packageRules[1]",
        ),
    ],
)
def test_another_setting_of_enabled_at_any_depth_is_reported(
    added: dict[str, Any], where: str
) -> None:
    config = {"packageRules": [PYTHON_VERSION_RULE, *added.get("packageRules", [])]}
    config.update({key: value for key, value in added.items() if key != "packageRules"})
    path = f".{where}" if where.startswith("packageRules") else where
    assert python_version_rule_problems(config) == [
        f"renovate.json{path}.enabled turns updates on or off, beside the rule for .python-version"
    ]


@pytest.mark.parametrize("key", ["ignoreDeps", "enabledManagers"])
def test_a_key_that_turns_updates_off_by_name_is_reported(key: str) -> None:
    config = {"packageRules": [PYTHON_VERSION_RULE], key: ["@fission-ai/openspec"]}
    assert python_version_rule_problems(config) == [
        f"renovate.json.{key} turns updates on or off, beside the rule for .python-version"
    ]


def test_the_rule_for_python_version_alone_passes() -> None:
    rule = {"description": "Why.", **PYTHON_VERSION_RULE}
    other = {"description": "Other.", "minimumReleaseAge": "1 day"}
    assert python_version_rule_problems({"packageRules": [other, rule]}) == []


def test_the_plain_pip_manager_turned_off_passes() -> None:
    config = {
        "packageRules": [PYTHON_VERSION_RULE],
        "pip_requirements": {"description": "Why.", "enabled": False},
    }
    assert python_version_rule_problems(config) == []


# R262: Renovate's configuration sets no `includePaths` or `allowedVersions`, at any depth, nor
# `packageFiles` or `ignoreNodeModules`, the older names that Renovate rewrites into
# `includePaths` and `ignorePaths`, and sets `ignorePaths` at its top level alone, to the list
# below, with no entry for `vendor/`, so that the vendored lock is read. A change to that list
# changes this one in the same diff. Renovate's other settings that hold back or narrow what it
# proposes, such as its schedule, `minimumReleaseAge` or a package rule's `versioning`, are
# left to the owner's review of this file's diff, which R134 keeps visible (DR-332).
PATHS_OR_VERSIONS = ("includePaths", "allowedVersions", "packageFiles", "ignoreNodeModules")
IGNORE_PATHS = [
    "**/node_modules/**",
    "**/bower_components/**",
    "**/examples/**",
    "**/__tests__/**",
    "**/test/**",
    "**/tests/**",
    "**/__fixtures__/**",
]


def paths_or_versions_problems(config: dict[str, Any]) -> list[str]:
    """Each setting of the files that Renovate reads or the versions that it proposes that R262
    refuses, by its path: a key of `PATHS_OR_VERSIONS` at any depth, an `ignorePaths` below the
    top level, and a top-level `ignorePaths` that is missing or is not the list that this test
    holds."""
    problems = [
        f"{where}.{key} sets the files that Renovate reads or the versions that it proposes"
        for where, key, _ in keys_at_any_depth(config)
        if key in PATHS_OR_VERSIONS or (key == "ignorePaths" and where != "renovate.json")
    ]
    if config.get("ignorePaths") != IGNORE_PATHS:
        problems.append("renovate.json.ignorePaths is not the list that this test holds")
    return problems


def test_renovate_skips_only_the_listed_paths_with_no_include_paths_or_allowed_versions() -> None:
    assert paths_or_versions_problems(renovate()) == []


@pytest.mark.parametrize(
    ("added", "path"),
    [
        ({"includePaths": ["src/**"]}, "renovate.json.includePaths"),
        ({"allowedVersions": "<2"}, "renovate.json.allowedVersions"),
        (
            {"packageRules": [{"matchPackageNames": ["ruff"], "allowedVersions": "<1"}]},
            "renovate.json.packageRules[0].allowedVersions",
        ),
        (
            {"packageRules": [{"matchManagers": ["pep621"], "includePaths": ["src/**"]}]},
            "renovate.json.packageRules[0].includePaths",
        ),
        ({"pep621": {"includePaths": ["pyproject.toml"]}}, "renovate.json.pep621.includePaths"),
        (
            {"github-actions": {"ignorePaths": [".github/**"]}},
            "renovate.json.github-actions.ignorePaths",
        ),
        (
            {"packageRules": [{"matchManagers": ["npm"], "ignorePaths": ["**/tests/**"]}]},
            "renovate.json.packageRules[0].ignorePaths",
        ),
        ({"packageFiles": ["package.json"]}, "renovate.json.packageFiles"),
        (
            {"packageRules": [{"matchManagers": ["npm"], "packageFiles": ["package.json"]}]},
            "renovate.json.packageRules[0].packageFiles",
        ),
        ({"ignoreNodeModules": True}, "renovate.json.ignoreNodeModules"),
        ({"npm": {"ignoreNodeModules": False}}, "renovate.json.npm.ignoreNodeModules"),
    ],
)
def test_an_include_paths_an_allowed_versions_or_another_list_of_paths_is_reported(
    added: dict[str, Any], path: str
) -> None:
    config = {"ignorePaths": list(IGNORE_PATHS), **added}
    assert paths_or_versions_problems(config) == [
        f"{path} sets the files that Renovate reads or the versions that it proposes"
    ]


@pytest.mark.parametrize(
    "ignore_paths",
    [
        [*IGNORE_PATHS, ".github/**"],
        [*IGNORE_PATHS, "**/vendor/**"],
        IGNORE_PATHS[1:],
        [],
        None,
    ],
)
def test_a_list_of_paths_to_skip_other_than_the_one_held_is_reported(
    ignore_paths: list[str] | None,
) -> None:
    config = {} if ignore_paths is None else {"ignorePaths": ignore_paths}
    assert paths_or_versions_problems(config) == [
        "renovate.json.ignorePaths is not the list that this test holds"
    ]


def test_the_list_of_paths_to_skip_alone_passes() -> None:
    config = {"ignorePaths": list(IGNORE_PATHS), "packageRules": [PYTHON_VERSION_RULE]}
    assert paths_or_versions_problems(config) == []


@pytest.mark.parametrize(
    "text",
    [
        '{"ignorePaths": ["**/*"], "ignorePaths": []}',
        '{"packageRules": [{"matchPackageNames": ["ruff"], "enabled": false, "enabled": true}]}',
    ],
)
def test_renovate_s_configuration_with_a_key_given_twice_is_refused(text: str) -> None:
    with pytest.raises(ValueError, match="given twice"):
        renovate(text)


def test_renovate_s_configuration_with_each_key_given_once_is_read() -> None:
    assert renovate('{"ignorePaths": [], "npm": {"ignorePaths": []}}') == {
        "ignorePaths": [],
        "npm": {"ignorePaths": []},
    }


# R260: Renovate merges nothing on its own: no key whose name begins with `automerge` is set
# to anything but false, at any depth, and no preset is extended, at any depth, one written as
# a string included, but those listed here, since a preset that another repository serves can
# turn merging on later, in no diff here.
PRESETS = ("config:best-practices",)


def automerge_problems(config: Any) -> list[str]:
    """Each key, at any depth, whose name begins with `automerge` and whose value is not
    false, and each preset extended, at any depth, that this test does not list."""
    problems = []
    for where, key, inner in keys_at_any_depth(config):
        if key.casefold().startswith("automerge") and inner is not False:
            problems.append(f"{where}.{key} is {json.dumps(inner)}")
        if key == "extends":
            problems += [
                f"{where}.extends holds {preset}, which this test does not list"
                for preset in (inner if isinstance(inner, list) else [inner])
                if preset not in PRESETS
            ]
    return problems


def test_renovate_never_merges_on_its_own() -> None:
    config = renovate()
    assert config.get("extends"), "renovate.json extends no preset"
    assert automerge_problems(config) == []


@pytest.mark.parametrize(
    ("config", "problem"),
    [
        ({"automerge": True}, "renovate.json.automerge is true"),
        ({"automerge": "true"}, 'renovate.json.automerge is "true"'),
        (
            {"packageRules": [{}, {"matchUpdateTypes": ["patch"], "automerge": True}]},
            "renovate.json.packageRules[1].automerge is true",
        ),
        (
            {"vulnerabilityAlerts": {"automerge": True}},
            "renovate.json.vulnerabilityAlerts.automerge is true",
        ),
        (
            {"lockFileMaintenance": {"enabled": True, "automerge": True}},
            "renovate.json.lockFileMaintenance.automerge is true",
        ),
        ({"automergeMinor": True}, "renovate.json.automergeMinor is true"),
        (
            {"packageRules": [{"automergeType": "branch"}]},
            'renovate.json.packageRules[0].automergeType is "branch"',
        ),
        (
            {"extends": [":automergeMinor"]},
            "renovate.json.extends holds :automergeMinor, which this test does not list",
        ),
        (
            {"extends": ":automergeAll"},
            "renovate.json.extends holds :automergeAll, which this test does not list",
        ),
        (
            {"extends": ["config:best-practices", "github>someone/presets"]},
            "renovate.json.extends holds github>someone/presets, which this test does not list",
        ),
        (
            {"packageRules": [{"extends": ["github>someone/presets:AutoMerge"]}]},
            "renovate.json.packageRules[0].extends holds github>someone/presets:AutoMerge,"
            " which this test does not list",
        ),
    ],
)
def test_a_setting_that_would_let_renovate_merge_is_reported(
    config: dict[str, Any], problem: str
) -> None:
    assert automerge_problems(config) == [problem]


@pytest.mark.parametrize("extends", [["config:best-practices"], "config:best-practices"])
def test_a_configuration_that_merges_nothing_passes(extends: Any) -> None:
    config = {
        "extends": extends,
        "automerge": False,
        "packageRules": [{"automerge": False, "description": "automerge stays off."}],
    }
    assert automerge_problems(config) == []


# R261: an update of OpenSpec or Superpowers says how its files are refreshed.
REFRESHED = ("@fission-ai/openspec", "obra/superpowers")
REFRESH_NOTE = (
    "Before this merges, the owner reads this diff. Its generated or vendored files "
    "are then refreshed on this branch from a working tree outside any agent "
    "session's folder, by `scripts/verify-openspec.sh` for OpenSpec, which writes the "
    "generated skills again, or by `scripts/sync-superpowers.sh` for Superpowers, and "
    "the owner reads the refreshed diff before merging. Before the owner has read that "
    "refreshed diff, no agent session starts on this branch or checks it out where it works."
)
# The keys of the rule that gives the note: another matcher would narrow it to some updates.
NOTE_RULE_KEYS = {"matchPackageNames", "prBodyNotes"}


def refresh_note_problems(config: dict[str, Any]) -> list[str]:
    """Each of OpenSpec and Superpowers that no package rule matching it by name gives the
    note, as the only text of its `prBodyNotes`, in a rule that holds no other key but its
    description, and each `prBodyTemplate`, at any depth, by its path: a template without
    `{{{notes}}}`, the part of Renovate's own template that holds the notes, gives a pull
    request none of them."""
    return [
        f"no package rule gives {package} the note on refreshing its files"
        for package in REFRESHED
        if not any(
            package in rule.get("matchPackageNames", [])
            and rule.get("prBodyNotes") == [REFRESH_NOTE]
            and rule.keys() - {"description"} == NOTE_RULE_KEYS
            for rule in config.get("packageRules", [])
        )
    ] + [
        f"{where}.{key} sets the text of Renovate's pull requests, which can leave out the note"
        " on refreshing their files"
        for where, key, _ in keys_at_any_depth(config)
        if key == "prBodyTemplate"
    ]


def test_an_update_of_openspec_or_superpowers_says_how_its_files_are_refreshed() -> None:
    assert refresh_note_problems(renovate()) == []


@pytest.mark.parametrize(
    ("rules", "missing"),
    [
        ([], list(REFRESHED)),
        (
            [{"matchPackageNames": ["@fission-ai/openspec"], "prBodyNotes": [REFRESH_NOTE]}],
            ["obra/superpowers"],
        ),
        (
            [{"matchPackageNames": list(REFRESHED), "prBodyNotes": [REFRESH_NOTE + " More."]}],
            list(REFRESHED),
        ),
        (
            [{"matchPackageNames": list(REFRESHED), "prBodyNotes": [REFRESH_NOTE, "More."]}],
            list(REFRESHED),
        ),
        ([{"matchPackageNames": ["/openspec/"], "prBodyNotes": [REFRESH_NOTE]}], list(REFRESHED)),
        (
            [
                {
                    "matchPackageNames": list(REFRESHED),
                    "matchUpdateTypes": ["major"],
                    "prBodyNotes": [REFRESH_NOTE],
                }
            ],
            list(REFRESHED),
        ),
        (
            [
                {
                    "matchPackageNames": list(REFRESHED),
                    "matchDatasources": ["npm"],
                    "prBodyNotes": [REFRESH_NOTE],
                }
            ],
            list(REFRESHED),
        ),
    ],
)
def test_an_update_without_its_note_is_reported(
    rules: list[dict[str, Any]], missing: list[str]
) -> None:
    assert refresh_note_problems({"packageRules": rules}) == [
        f"no package rule gives {package} the note on refreshing its files" for package in missing
    ]


def test_one_rule_that_gives_both_their_note_passes() -> None:
    rule = {"matchPackageNames": list(REFRESHED), "prBodyNotes": [REFRESH_NOTE]}
    assert refresh_note_problems({"packageRules": [rule]}) == []
    described = {"description": "Why.", **rule}
    assert refresh_note_problems({"packageRules": [described]}) == []


@pytest.mark.parametrize(
    ("added", "path"),
    [
        ({"prBodyTemplate": "{{{header}}}{{{table}}}{{{footer}}}"}, "renovate.json"),
        (
            {"matchPackageNames": ["obra/superpowers"], "prBodyTemplate": "{{{table}}}"},
            "renovate.json.packageRules[1]",
        ),
    ],
)
def test_a_template_for_the_text_of_renovate_s_pull_requests_is_reported(
    added: dict[str, Any], path: str
) -> None:
    rule = {"matchPackageNames": list(REFRESHED), "prBodyNotes": [REFRESH_NOTE]}
    if path == "renovate.json":
        config = {"packageRules": [rule], **added}
    else:
        config = {"packageRules": [rule, added]}
    assert refresh_note_problems(config) == [
        f"{path}.prBodyTemplate sets the text of Renovate's pull requests, which can leave out"
        " the note on refreshing their files"
    ]


def workflows() -> list[Path]:
    folder = ROOT / ".github" / "workflows"
    return sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")])


def test_every_workflow_declares_a_read_only_token() -> None:
    assert workflows(), "no workflow was found, so this test covered nothing"
    for path in workflows():
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert doc.get("permissions") == {"contents": "read"}, path.name


# The workflows that may grant a job a write permission, and which ones. The
# report's and the release's workflows add their entries when they are built.
WRITES_ALLOWED: dict[str, set[str]] = {}

# Triggers that run a workflow with this repository's token on someone else's code.
FORBIDDEN_TRIGGERS = {"pull_request_target", "workflow_run"}

# The one workflow that may trigger on `pull_request_target`: the base commit's checks, which
# run from the default branch's copy so that a pull request cannot change them (R299, R321).
BASE_CHECKS = "base-checks.yml"
# What the checkout of the base commit's checks may not be given: either would check out the
# pull request's code rather than the base's.
CHECKOUT_TARGETS = ("ref", "repository")
# The one command that the job runs: the base's own script (R317).
BASE_CHECKS_RUN = "python3 -I scripts/base_checks.py"
# The check of a pull request's text, which runs for every pull request, and the filter of the
# check of the merge commit, which runs only for those to `main` (R33, R321, DR-357).
TEXT_RUN = "python3 -I scripts/private_references.py --pull-request-event"
# The merge commit is checked for pull requests to `main` alone, and after a failed check of the
# text too, which comes first, so that each check runs whatever the other found (TA4).
MAIN_ONLY = "!cancelled() && github.event.pull_request.base.ref == 'main'"
NEW_IF_LINE = f'      - if: "{MAIN_ONLY}"\n'
TEXT_EVENTS = {"opened", "synchronize", "reopened", "edited"}


class WorkflowLoader(yaml.SafeLoader):
    """YAML read as `yaml.safe_load` reads it, but a mapping that gives a key twice is
    refused, since PyYAML keeps its last value and another reader may not."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        seen: set[Any] = set()
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, Hashable):
                continue
            if key in seen:
                written = key_node.value if isinstance(key_node, yaml.ScalarNode) else key
                raise yaml.constructor.ConstructorError(
                    None, None, f"gives the key {written!r} twice", key_node.start_mark
                )
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def load_workflow(text: str) -> Any:
    # WorkflowLoader is a SafeLoader, so this builds no object that YAML names.
    return yaml.load(text, Loader=WorkflowLoader)


def triggers(doc: dict[Any, Any]) -> set[str]:
    """The events that a workflow names under `on`, quoted or bare, which YAML 1.1 reads
    as the boolean true, given as one name, as a mapping, or as a list of names and
    mappings.

    Raises ValueError for events given in any other form, which GitHub may read
    otherwise."""
    found: set[str] = set()
    for on in (doc.get("on"), doc.get(True)):
        if on is None:
            continue
        for item in on if isinstance(on, list) else [on]:
            if isinstance(item, str):
                found.add(item)
            elif isinstance(item, dict):
                found.update(str(key) for key in item)
            else:
                raise ValueError(f"events given as {type(item).__name__}")
    return found


def writes(permissions: Any) -> set[str]:
    if permissions == "write-all":
        return {"write-all"}
    if isinstance(permissions, dict):
        return {f"{scope}: write" for scope, level in permissions.items() if level == "write"}
    return set()


def workflow_problems(name: str, text: str) -> list[str]:
    doc = load_workflow(text)
    try:
        events = triggers(doc)
    except ValueError:
        problems = [f"{name} gives its events in a form that this check cannot read"]
    else:
        forbidden = FORBIDDEN_TRIGGERS - ({"pull_request_target"} if name == BASE_CHECKS else set())
        problems = [f"{name} triggers on {trigger}" for trigger in sorted(events & forbidden)]
        if name == BASE_CHECKS and "pull_request_target" in events:
            problems += base_checks_problems(name, doc)
    blocks = [("the workflow", doc.get("permissions"))] + [
        (f"job `{job}`", body.get("permissions")) for job, body in (doc.get("jobs") or {}).items()
    ]
    allowed = WRITES_ALLOWED.get(name, set())
    for where, permissions in blocks:
        problems.extend(
            f"{name} {where} grants `{grant}`" for grant in sorted(writes(permissions) - allowed)
        )
    if re.search(r"\bsecrets\b", text):
        problems.append(f"{name} reads a secret")
    return problems


def holds_expression(value: Any) -> bool:
    """Whether a `${{` expression stands anywhere in a value of a workflow."""
    if isinstance(value, dict):
        return any(holds_expression(key) or holds_expression(item) for key, item in value.items())
    if isinstance(value, list):
        return any(holds_expression(item) for item in value)
    return "${{" in str(value)


def base_checks_problems(name: str, doc: dict[Any, Any]) -> list[str]:
    """What the workflow of the base commit's checks holds beyond what R321 allows it, or
    lacks of what R33 asks of it: a filter of the branches that it runs for, a check of the
    merge commit for pull requests to another branch than `main`, a check of the text that
    does not run for each pull request, or on each event that changes it, a step that runs
    another command, a grant other than `contents: read`, an
    action other than a pinned checkout, a checkout of another commit or repository or one
    that keeps its credentials, a job that calls another workflow or runs an image, or an
    expression anywhere but a step's `env:`."""
    problems = []
    events = doc.get("on", doc.get(True))
    target = events.get("pull_request_target") if isinstance(events, dict) else None
    if not isinstance(target, dict) or {"branches", "branches-ignore"} & set(target):
        problems.append(f"{name} runs for the pull requests to some branches alone")
    types = target.get("types") if isinstance(target, dict) else None
    if not isinstance(types, list) or not TEXT_EVENTS <= set(types):
        problems.append(
            f"{name} does not run each time a pull request is opened, edited, reopened or updated"
        )
    runs = [
        (step.get("run"), step.get("if"))
        for body in (doc.get("jobs") or {}).values()
        for step in body.get("steps") or []
        if "run" in step
    ]
    for run, when in runs:
        if run != BASE_CHECKS_RUN or when == MAIN_ONLY:
            continue
        to_main = "github.event.pull_request.base.ref == 'main'"
        if str(when) != to_main and not str(when).endswith(f" && {to_main}"):
            problems.append(
                f"{name} checks the merge commit of pull requests to other branches than `main`"
            )
        else:
            problems.append(
                f"{name} checks the merge commit only where the check of the text passed"
            )
    if runs.count((TEXT_RUN, None)) != 1:
        problems.append(f"{name} does not check the text of every pull request")
    elif runs[0] != (TEXT_RUN, None):
        problems.append(f"{name} checks the text only where the check of the merge commit passed")
    if doc.get("permissions") != {"contents": "read"}:
        problems.append(f"{name} the workflow grants other than `contents: read`")
    if holds_expression({key: value for key, value in doc.items() if key != "jobs"}):
        problems.append(f"{name} puts an expression outside a step's `env:` in the workflow")
    for job, body in (doc.get("jobs") or {}).items():
        where = f"in job `{job}`"
        if body.get("permissions") != {"contents": "read"}:
            problems.append(f"{name} job `{job}` grants other than `contents: read`")
        problems += [
            f"{name} job `{job}` gives `{key}`, which R321 does not allow"
            for key in ("uses", "container", "services")
            if key in body
        ]
        if holds_expression({key: value for key, value in body.items() if key != "steps"}):
            problems.append(f"{name} puts an expression outside a step's `env:` {where}")
        for step in body.get("steps") or []:
            uses = str(step.get("uses", ""))
            given = step.get("with") or {}
            if "uses" in step and not re.fullmatch(r"actions/checkout@[0-9a-f]{40}", uses):
                problems.append(f"{name} uses `{uses}` {where}")
            if uses.startswith("actions/checkout@"):
                problems += [
                    f"{name} checks out `{key}` {where}" for key in CHECKOUT_TARGETS if key in given
                ]
                if given.get("persist-credentials") is not False:
                    problems.append(f"{name} keeps the checkout's credentials {where}")
            if "run" in step and step["run"] not in (BASE_CHECKS_RUN, TEXT_RUN):
                problems.append(f"{name} runs other than its two checks {where}")
            if holds_expression({key: value for key, value in step.items() if key != "env"}):
                problems.append(f"{name} puts an expression outside a step's `env:` {where}")
    return problems


def test_no_workflow_writes_runs_on_foreign_triggers_or_reads_a_secret() -> None:
    problems = [
        problem
        for path in workflows()
        for problem in workflow_problems(path.name, path.read_text(encoding="utf-8"))
    ]
    assert not problems, problems


PLANTED_WORKFLOW = """\
on:
  pull_request_target:
  workflow_run:
    workflows: [ci]
  push:
permissions: write-all
jobs:
  a:
    permissions:
      contents: read
      issues: write
    steps:
      - run: echo ${{ secrets.TOKEN }}
"""


def test_the_workflow_checks_name_each_planted_violation() -> None:
    assert workflow_problems("x.yaml", PLANTED_WORKFLOW) == [
        "x.yaml triggers on pull_request_target",
        "x.yaml triggers on workflow_run",
        "x.yaml the workflow grants `write-all`",
        "x.yaml job `a` grants `issues: write`",
        "x.yaml reads a secret",
    ]


def test_a_write_the_workflow_is_allowed_is_not_reported(monkeypatch: Any) -> None:
    text = "on: push\njobs:\n  a:\n    permissions:\n      pull-requests: write\n"
    assert workflow_problems("r.yml", text) == ["r.yml job `a` grants `pull-requests: write`"]
    monkeypatch.setitem(WRITES_ALLOWED, "r.yml", {"pull-requests: write"})
    assert workflow_problems("r.yml", text) == []
    assert triggers({"on": ["push", "pull_request"]}) == {"push", "pull_request"}


@pytest.mark.parametrize(
    "text",
    [
        "'on': push\non: pull_request_target\n",
        "on: push\n'on': pull_request_target\n",
        "on: [push, {pull_request_target: {}}]\n",
    ],
)
def test_a_trigger_under_either_on_key_or_in_a_list_s_mapping_is_read(text: str) -> None:
    assert workflow_problems("x.yml", text) == ["x.yml triggers on pull_request_target"]


# R321: only the workflow of the base commit's checks triggers on `pull_request_target`, and
# it holds only `contents: read`, checks out only the base, puts no expression in a shell and
# shares no cache with the default branch.

GOOD_BASE_CHECKS = """\
on:
  pull_request_target:
    types: [opened, synchronize, reopened, edited]
permissions:
  contents: read
jobs:
  base-checks:
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@0000000000000000000000000000000000000000 # v7
        with:
          persist-credentials: false
      - run: python3 -I scripts/private_references.py --pull-request-event
      - if: "!cancelled() && github.event.pull_request.base.ref == 'main'"
        run: python3 -I scripts/base_checks.py
        env:
          PR_NUMBER: ${{ github.event.pull_request.number }}
"""


def test_the_base_commit_s_checks_may_run_on_pull_request_target() -> None:
    assert workflow_problems(BASE_CHECKS, GOOD_BASE_CHECKS) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (
            "    permissions:\n      contents: read\n    steps:",
            "    steps:",
            "job `base-checks` grants other than `contents: read`",
        ),
        (
            "      contents: read\n    steps:",
            "      contents: read\n      pull-requests: read\n    steps:",
            "job `base-checks` grants other than `contents: read`",
        ),
        (
            "          persist-credentials: false\n",
            "          persist-credentials: false\n          ref: refs/pull/7/head\n",
            "checks out `ref` in job `base-checks`",
        ),
        (
            "          persist-credentials: false\n",
            "          persist-credentials: false\n          repository: someone/fork\n",
            "checks out `repository` in job `base-checks`",
        ),
        (
            "      - run: python3 -I scripts/private_references.py --pull-request-event\n",
            "      - run: python3 -I scripts/private_references.py --pull-request-event\n"
            "      - run: git fetch origin refs/pull/7/head && git checkout FETCH_HEAD\n",
            "runs other than its two checks in job `base-checks`",
        ),
        (
            "        run: python3 -I scripts/base_checks.py\n",
            "        run: python3 -I scripts/base_checks.py\n"
            "        shell: bash ${{ github.event.pull_request.title }}\n",
            "puts an expression outside a step's `env:` in job `base-checks`",
        ),
        (
            NEW_IF_LINE + "        run:",
            "      - run:",
            "checks the merge commit of pull requests to other branches than `main`",
        ),
        (
            NEW_IF_LINE + "        run:",
            "      - if: always()\n        run:",
            "checks the merge commit of pull requests to other branches than `main`",
        ),
        (
            NEW_IF_LINE,
            "      - if: github.event.pull_request.base.ref == 'main'\n",
            "checks the merge commit only where the check of the text passed",
        ),
        (
            NEW_IF_LINE,
            "      - if: \"success() && github.event.pull_request.base.ref == 'main'\"\n",
            "checks the merge commit only where the check of the text passed",
        ),
        (
            "      - run: python3 -I scripts/private_references.py --pull-request-event\n",
            "",
            "does not check the text of every pull request",
        ),
        (
            "      - run: python3 -I scripts/private_references.py --pull-request-event\n"
            + NEW_IF_LINE
            + "        run: python3 -I scripts/base_checks.py\n",
            NEW_IF_LINE + "        run: python3 -I scripts/base_checks.py\n"
            "      - run: python3 -I scripts/private_references.py --pull-request-event\n",
            "checks the text only where the check of the merge commit passed",
        ),
        (
            "      - run: python3 -I scripts/private_references.py --pull-request-event\n",
            "      - if: github.event.pull_request.base.ref == 'main'\n"
            "        run: python3 -I scripts/private_references.py --pull-request-event\n",
            "does not check the text of every pull request",
        ),
        (
            "    types: [opened, synchronize, reopened, edited]\n",
            "    types: [opened, synchronize, reopened]\n",
            "does not run each time a pull request is opened, edited, reopened or updated",
        ),
        (
            "    types: [opened, synchronize, reopened, edited]\n",
            "    types: [opened, synchronize, reopened, edited]\n    branches-ignore: [x]\n",
            "runs for the pull requests to some branches alone",
        ),
        (
            "          persist-credentials: false\n",
            "          persist-credentials: false\n"
            "          fetch-depth: ${{ github.event.pull_request.title }}\n",
            "puts an expression outside a step's `env:` in job `base-checks`",
        ),
        (
            "    permissions:\n      contents: read\n    steps:",
            "    permissions:\n      contents: read\n"
            "    if: ${{ github.event.pull_request.title }}\n    steps:",
            "puts an expression outside a step's `env:` in job `base-checks`",
        ),
        (
            "      - run: python3",
            "      - uses: actions/cache@0000000000000000000000000000000000000000 # v4\n"
            "      - run: python3",
            "uses `actions/cache@0000000000000000000000000000000000000000` in job `base-checks`",
        ),
        (
            "      - run: python3",
            "      - uses: actions/setup-go@0000000000000000000000000000000000000000 # v6\n"
            "      - run: python3",
            "uses `actions/setup-go@0000000000000000000000000000000000000000` in job `base-checks`",
        ),
        (
            "          persist-credentials: false\n",
            "          persist-credentials: true\n",
            "keeps the checkout's credentials in job `base-checks`",
        ),
        (
            "        with:\n          persist-credentials: false\n",
            "",
            "keeps the checkout's credentials in job `base-checks`",
        ),
        (
            "  pull_request_target:\n",
            "  pull_request_target:\n    branches: [main]\n",
            "runs for the pull requests to some branches alone",
        ),
        (
            "permissions:\n  contents: read\njobs:",
            "permissions:\n  contents: read\n  pull-requests: read\njobs:",
            "the workflow grants other than `contents: read`",
        ),
        (
            "permissions:\n  contents: read\njobs:",
            "permissions:\n  contents: read\n"
            "defaults:\n  run:\n    shell: bash ${{ github.event.pull_request.title }}\n"
            "jobs:",
            "puts an expression outside a step's `env:` in the workflow",
        ),
        (
            "permissions:\n  contents: read\njobs:",
            "permissions:\n  contents: read\n"
            "env:\n  TITLE: ${{ github.event.pull_request.title }}\njobs:",
            "puts an expression outside a step's `env:` in the workflow",
        ),
        (
            "permissions:\n  contents: read\njobs:",
            "permissions:\n  contents: read\n"
            "run-name: ${{ github.event.pull_request.title }}\njobs:",
            "puts an expression outside a step's `env:` in the workflow",
        ),
        (
            "permissions:\n  contents: read\njobs:",
            "permissions:\n  contents: read\n"
            "concurrency: ${{ github.event.pull_request.head.ref }}\njobs:",
            "puts an expression outside a step's `env:` in the workflow",
        ),
        (
            "jobs:\n",
            "jobs:\n  other:\n    permissions:\n      contents: read\n"
            "    uses: ./.github/workflows/ci.yml\n",
            "job `other` gives `uses`, which R321 does not allow",
        ),
        (
            "    steps:",
            "    container: python:3\n    steps:",
            "job `base-checks` gives `container`, which R321 does not allow",
        ),
        (
            "    steps:",
            "    services:\n      db:\n        image: postgres\n    steps:",
            "job `base-checks` gives `services`, which R321 does not allow",
        ),
    ],
)
def test_the_base_commit_s_checks_that_hold_more_fail(old: str, new: str, expected: str) -> None:
    assert GOOD_BASE_CHECKS.count(old) == 1
    text = GOOD_BASE_CHECKS.replace(old, new)
    assert workflow_problems(BASE_CHECKS, text) == [f"{BASE_CHECKS} {expected}"]


def test_another_workflow_on_pull_request_target_fails() -> None:
    assert workflow_problems("other.yml", GOOD_BASE_CHECKS) == [
        "other.yml triggers on pull_request_target"
    ]


def test_a_workflow_that_gives_a_key_twice_is_refused() -> None:
    with pytest.raises(yaml.YAMLError, match="gives the key 'on' twice"):
        workflow_problems("x.yml", "on: pull_request_target\non: push\n")


def checkouts(name: str, text: str) -> tuple[list[str], int]:
    """The checkout steps that keep their credentials in the clone, and how many there are."""
    doc = yaml.safe_load(text)
    kept = []
    count = 0
    for job, body in (doc.get("jobs") or {}).items():
        for step in body.get("steps") or []:
            if str(step.get("uses", "")).startswith("actions/checkout@"):
                count += 1
                if (step.get("with") or {}).get("persist-credentials") is not False:
                    kept.append(
                        f"{name} job `{job}` checks out without `persist-credentials: false`"
                    )
    return kept, count


def test_every_checkout_leaves_its_credentials_out_of_the_clone() -> None:
    found = [checkouts(path.name, path.read_text(encoding="utf-8")) for path in workflows()]
    assert sum(count for _, count in found), "no checkout was found, so this test covered nothing"
    kept = [problem for problems, _ in found for problem in problems]
    assert not kept, kept


def test_a_checkout_that_keeps_its_credentials_is_named() -> None:
    step = "      - uses: actions/checkout@0123\n"
    text = (
        "jobs:\n  a:\n    steps:\n"
        + step
        + step
        + "        with:\n          persist-credentials: false\n"
        + step
        + "        with:\n          persist-credentials: 'false'\n"
        + "      - run: echo\n"
    )
    assert checkouts("x.yml", text) == (
        ["x.yml job `a` checks out without `persist-credentials: false`"] * 2,
        3,
    )


# What the default branch held before the change, and the head that the check of the commits
# reads from: in a pull request's run its own head, not the merge commit that GitHub makes to
# test it (R341, DR-358).
BASE_ENV = {
    "BASE_COMMIT": "${{ github.event.pull_request.base.sha || github.event.before }}",
    "HEAD_COMMIT": "${{ github.event.pull_request.head.sha || github.sha }}",
}
# The job that runs the tests on each Python that the tool supports, held by its name, and a
# command that may run the tests, in any form: one that names pytest, by either of the names
# that it installs, mutmut, which runs pytest, or the mutation gate's script, which runs mutmut.
TESTS_JOB = "python"
RUNS_TESTS = re.compile(r"(?<![\w.-])(?:py\.?test|mutmut)(?![\w.-])|\bmutation_gate\b")
# GitHub's default activity types for a pull request, and `edited`, which a change of its
# base branch is.
TYPES = ["opened", "synchronize", "reopened", "edited"]


def history_problems(doc: dict[Any, Any]) -> list[str]:
    """What keeps a job that runs the tests from comparing with its base: the lack of the job
    `python`, or its running no tests, and a clone of less than the whole history, or a step
    that runs the tests, in any form, without their base commit, in that job and in each
    other job that runs them, by its name; or a run that a change of the pull request's base,
    or a push to the default branch, does not start."""
    jobs = doc.get("jobs") or {}
    problems = [] if TESTS_JOB in jobs else [f"CI has no job `{TESTS_JOB}`, which runs the tests"]
    for name, job in jobs.items():
        steps = job.get("steps") or []
        tests = [step for step in steps if RUNS_TESTS.search(str(step.get("run", "")))]
        if not tests:
            if name == TESTS_JOB:
                problems.append(f"the job `{TESTS_JOB}` runs no tests")
            continue
        checkout: dict[str, Any] = next(
            (s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@")), {}
        )
        if (checkout.get("with") or {}).get("fetch-depth") != 0:
            problems.append(
                f"the tests' checkout in the job `{name}` fetches less than the whole history"
            )
        if any(step.get("env") != BASE_ENV for step in tests):
            problems.append(f"the tests in the job `{name}` name no base commit, or another one")
    on = doc.get("on", doc.get(True))
    pull_request = on.get("pull_request") if isinstance(on, dict) else None
    if not set(TYPES) <= set((pull_request or {}).get("types") or []):
        problems.append(
            "the tests do not run when a pull request is opened, pushed to, reopened or retargeted"
        )
    push = on.get("push") if isinstance(on, dict) else None
    if (
        not isinstance(push, dict)
        or "main" not in (push.get("branches") or [])
        or {"paths", "paths-ignore"} & push.keys()
    ):
        problems.append("the tests do not run on every push to the default branch")
    return problems


def test_ci_runs_the_tests_on_the_whole_history_and_names_their_base() -> None:
    # The decision-record checks compare with this base, so a clone of one commit,
    # or a run that names no base, would compare nothing.
    doc = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert history_problems(doc) == []


def test_a_test_job_without_the_history_or_its_base_is_named() -> None:
    def job(checkout: dict[str, Any], env: dict[str, str] | None) -> dict[Any, Any]:
        tests: dict[str, Any] = {"run": "pytest"} | ({"env": env} if env is not None else {})
        steps = [{"uses": "actions/checkout@0123", "with": checkout}, tests]
        on = {"pull_request": {"types": TYPES}, "push": {"branches": ["main"]}}
        return {True: on, "jobs": {"python": {"steps": steps}}}

    shallow = "the tests' checkout in the job `python` fetches less than the whole history"
    unnamed = "the tests in the job `python` name no base commit, or another one"
    assert history_problems(job({}, BASE_ENV)) == [shallow]
    assert history_problems(job({"fetch-depth": 1}, BASE_ENV)) == [shallow]
    assert history_problems(job({"fetch-depth": 0}, None)) == [unnamed]
    other = {"BASE_COMMIT": "${{ github.event.before }}"}
    assert history_problems(job({"fetch-depth": 0}, other)) == [unnamed]
    assert history_problems(job({"fetch-depth": 0}, BASE_ENV)) == []


def test_each_job_that_runs_the_tests_is_held_to_the_history_and_its_base() -> None:
    tests = {"run": "pytest", "env": BASE_ENV}
    whole = {"uses": "actions/checkout@0123", "with": {"fetch-depth": 0}}
    on = {"pull_request": {"types": TYPES}, "push": {"branches": ["main"]}}
    jobs = {
        "python": {"steps": [whole, tests]},
        "other": {"steps": [{"uses": "actions/checkout@0123"}, {"run": "pytest"}]},
        "vendor": {"steps": [{"uses": "actions/checkout@0123"}, {"run": "make"}]},
    }
    assert history_problems({True: on, "jobs": jobs}) == [
        "the tests' checkout in the job `other` fetches less than the whole history",
        "the tests in the job `other` name no base commit, or another one",
    ]
    jobs["other"] = {"steps": [whole, tests]}
    assert history_problems({True: on, "jobs": jobs}) == []
    assert history_problems({True: on, "jobs": {"vendor": jobs["vendor"]}}) == [
        "CI has no job `python`, which runs the tests"
    ]


@pytest.mark.parametrize(
    "command",
    [
        "python -m pytest",
        "pytest -q",
        "set -e\npytest\n",
        "pytest tests/",
        "mutmut run",
        "python scripts/mutation_gate.py scripts/wording.py",
    ],
)
def test_a_job_python_that_runs_the_tests_in_any_form_without_their_base_is_named(
    command: str,
) -> None:
    """The job `python` is held by its name, and each step of a job that runs the tests in
    any form, beside a job that runs them as `pytest` with its base."""
    whole = {"uses": "actions/checkout@0123", "with": {"fetch-depth": 0}}
    on = {"pull_request": {"types": TYPES}, "push": {"branches": ["main"]}}
    tests: dict[str, Any] = {"run": command}
    steps: list[dict[str, Any]] = [whole, tests]
    jobs = {
        "python": {"steps": steps},
        "windows-line-endings": {"steps": [whole, {"run": "pytest", "env": BASE_ENV}]},
    }
    unnamed = ["the tests in the job `python` name no base commit, or another one"]
    assert history_problems({True: on, "jobs": jobs}) == unnamed
    tests["env"] = BASE_ENV
    assert history_problems({True: on, "jobs": jobs}) == []
    steps.append({"run": "pytest -k later"})
    assert history_problems({True: on, "jobs": jobs}) == unnamed


def test_a_job_python_that_runs_no_tests_is_named() -> None:
    whole = {"uses": "actions/checkout@0123", "with": {"fetch-depth": 0}}
    on = {"pull_request": {"types": TYPES}, "push": {"branches": ["main"]}}
    jobs = {
        "python": {"steps": [whole, {"run": "make check"}]},
        "windows-line-endings": {"steps": [whole, {"run": "pytest", "env": BASE_ENV}]},
    }
    assert history_problems({True: on, "jobs": jobs}) == ["the job `python` runs no tests"]


def test_a_workflow_that_does_not_run_again_when_a_base_changes_is_named() -> None:
    steps = [
        {"uses": "actions/checkout@0123", "with": {"fetch-depth": 0}},
        {"run": "pytest", "env": BASE_ENV},
    ]
    unrun = "the tests do not run when a pull request is opened, pushed to, reopened or retargeted"
    unpushed = "the tests do not run on every push to the default branch"
    push = {"branches": ["main"]}
    for on, expected in (
        ({"pull_request": None, "push": push}, [unrun]),
        ({"pull_request": {"types": ["opened", "synchronize", "reopened"]}, "push": push}, [unrun]),
        ({"pull_request": {"types": ["edited"]}, "push": push}, [unrun]),
        ({"pull_request": {"types": TYPES}}, [unpushed]),
        ({"pull_request": {"types": TYPES}, "push": None}, [unpushed]),
        ({"pull_request": {"types": TYPES}, "push": {"branches": ["release"]}}, [unpushed]),
        ({"pull_request": {"types": TYPES}, "push": push | {"paths": ["src/**"]}}, [unpushed]),
        ({"pull_request": {"types": TYPES}, "push": push | {"paths-ignore": ["*.md"]}}, [unpushed]),
        (["pull_request", "push"], [unrun, unpushed]),
        ("pull_request", [unrun, unpushed]),
        (None, [unrun, unpushed]),
    ):
        assert history_problems({True: on, "jobs": {"python": {"steps": steps}}}) == expected, on


def unpinned_actions(files: Iterable[tuple[str, str]]) -> list[str]:
    """Each action that a workflow uses by anything but a full commit, and whether any was used."""
    used, unpinned = 0, []
    for name, text in files:
        for line in text.splitlines():
            m = re.search(r"uses:\s*([^\s#]+)", line)
            used += bool(m)
            if m and not re.fullmatch(r"[^@]+@[0-9a-f]{40}", m.group(1)):
                unpinned.append(f"{name}: {m.group(1)}")
    return unpinned if used else ["no action was found, so this test covered nothing"]


def test_every_action_is_pinned_to_a_full_commit() -> None:
    problems = unpinned_actions(
        (path.name, path.read_text(encoding="utf-8")) for path in workflows()
    )
    assert not problems, problems


def test_a_workflow_without_an_action_is_named() -> None:
    nothing = "no action was found, so this test covered nothing"
    assert unpinned_actions([]) == [nothing]
    assert unpinned_actions([("ci.yml", "    steps:\n      - run: pytest\n")]) == [nothing]
    pinned = "      - uses: actions/checkout@" + "0" * 40 + "\n"
    assert unpinned_actions([("ci.yml", pinned)]) == []
    tagged = "      - uses: actions/checkout@v4\n"
    assert unpinned_actions([("ci.yml", tagged)]) == ["ci.yml: actions/checkout@v4"]


def test_openspec_is_pinned_to_an_exact_version() -> None:
    deps = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["devDependencies"]
    assert re.fullmatch(r"\d+\.\d+\.\d+", deps["@fission-ai/openspec"])


# OpenSpec honours DO_NOT_TRACK; the vendored Superpowers reads its own switch.
TELEMETRY_SWITCHES = {"DO_NOT_TRACK": "1", "SUPERPOWERS_DISABLE_TELEMETRY": "1"}


def telemetry_left_on(env: dict[str, str]) -> list[str]:
    return sorted(name for name, value in TELEMETRY_SWITCHES.items() if env.get(name) != value)


def test_sessions_here_turn_telemetry_off() -> None:
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    assert telemetry_left_on(settings.get("env", {})) == []


def test_the_telemetry_check_names_a_switch_left_on() -> None:
    assert telemetry_left_on({"DO_NOT_TRACK": "1"}) == ["SUPERPOWERS_DISABLE_TELEMETRY"]
    assert telemetry_left_on({"DO_NOT_TRACK": "0", "SUPERPOWERS_DISABLE_TELEMETRY": "1"}) == [
        "DO_NOT_TRACK"
    ]


# R324: every process in a session here gives pip the two rules of the lock's installs, so
# that pip refuses an install that gives no hash or would build a source distribution,
# whatever command an agent runs (DR-330).
PIP_RULES = {"PIP_REQUIRE_HASHES": "1", "PIP_ONLY_BINARY": ":all:"}


def pip_rules_left_out(env: dict[str, str]) -> list[str]:
    return sorted(name for name, value in PIP_RULES.items() if env.get(name) != value)


def test_sessions_here_give_pip_the_rules_of_the_lock() -> None:
    settings = claude_settings()
    assert pip_rules_left_out(settings.get("env", {})) == []


def test_the_check_of_pip_s_rules_names_a_rule_left_out() -> None:
    assert pip_rules_left_out({"PIP_REQUIRE_HASHES": "1"}) == ["PIP_ONLY_BINARY"]
    assert pip_rules_left_out({"PIP_REQUIRE_HASHES": "0", "PIP_ONLY_BINARY": ":all:"}) == [
        "PIP_REQUIRE_HASHES"
    ]
    assert pip_rules_left_out({}) == ["PIP_ONLY_BINARY", "PIP_REQUIRE_HASHES"]


# R256: `.claude/settings.json` holds only these keys, at every level, with these values, so
# that a setting that keeps the context files from loading, such as `claudeMdExcludes`, a
# variable such as `CLAUDE_CODE_DISABLE_CLAUDE_MDS`, or another hook, marketplace or plugin
# fails until this test changes with it, in a diff that the owner reviews (T35, T230). Which
# commands its rules must match `tests/test_openspec_tooling.py` gives (R336); an `allow` rule
# would let a command run that the person would have been asked about.
DENIED = (
    "*openspec* install",
    "*openspec* install *",
    "*openspec* preset *",
    "skills *",
    "add-skill *",
    "npx* *skill*",
    "npm* exec *skill*",
    "npm* x *skill*",
    "*skills*cli.mjs *",
)
DENIED_IN = {
    "Bash": (*DENIED, "*.bin/skills* *", "*.bin/add-skill* *"),
    "PowerShell": (
        *DENIED,
        "*.bin*skills* *",
        "*.bin*add-skill* *",
        "*skills.cmd *",
        "*skills.ps1 *",
        "*add-skill.cmd *",
        "*add-skill.ps1 *",
    ),
}
SETTINGS = {
    "$schema": "https://json.schemastore.org/claude-code-settings.json",
    "env": {**TELEMETRY_SWITCHES, **PIP_RULES},
    "permissions": {
        "ask": [f"{shell}(*openspec* feedback *)" for shell in DENIED_IN],
        "deny": [f"{shell}({form})" for shell, forms in DENIED_IN.items() for form in forms],
    },
    "extraKnownMarketplaces": {
        "vendored": {"source": {"source": "directory", "path": "."}, "autoUpdate": False}
    },
    "enabledPlugins": {"superpowers@vendored": True},
    "hooks": {
        "SessionStart": [
            {
                "hooks": [
                    {
                        "type": "command",
                        "command": 'bash "$CLAUDE_PROJECT_DIR"/.claude/hooks/session-start.sh',
                        "timeout": 180,
                        "statusMessage": "Installing the vendored plugin and the pinned tools...",
                    }
                ]
            },
            {
                "matcher": "startup|clear|compact",
                "hooks": [
                    {
                        "type": "command",
                        "command": 'CLAUDE_PLUGIN_ROOT="$CLAUDE_PROJECT_DIR"/vendor/superpowers'
                        ' bash "$CLAUDE_PROJECT_DIR"/vendor/superpowers/hooks/run-hook.cmd'
                        " session-start",
                        "timeout": 30,
                        "statusMessage": "Loading the Superpowers introduction...",
                    }
                ],
            },
        ],
        # The reviewer's guard, which hands a reviewer's calls alone to its program, and so
        # needs no Python for any other call (R344, T402).
        "PreToolUse": [
            {
                "matcher": "*",
                "hooks": [
                    {
                        "type": "command",
                        "shell": "bash",
                        "onFailure": "block",
                        "timeout": 30,
                        "command": "input=$(cat) || exit 2; case $input in"
                        """ *'"agent_type"'*'"reviewer"'*) printf '%s' "$input" |"""
                        ' python3 -I "$CLAUDE_PROJECT_DIR"/scripts/reviewer_guard.py'
                        " || exit 2 ;; esac",
                    }
                ],
            }
        ],
    },
}
KEY = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")


def unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """An object of JSON whose keys are each given once, since a key given twice holds the
    value that a reader of the file may not see."""
    keys = [key for key, _ in pairs]
    twice = sorted({key for key in keys if keys.count(key) > 1})
    if twice:
        raise ValueError(f"the keys {twice} are given twice")
    return dict(pairs)


def settings_problems(found: Any, expected: Any, where: str = "settings") -> list[str]:
    """Each key that a file of settings holds and the test does not list, or lacks, at any
    depth, and each value that differs from the test's in its type or its value."""
    if isinstance(expected, dict) and isinstance(found, dict):
        problems = []
        for key in sorted(found.keys() | expected.keys()):
            at = f"{where}.{key}" if KEY.fullmatch(key) else f"{where}[{json.dumps(key)}]"
            if key not in expected:
                problems.append(f"{at} is a key that the test does not list")
            elif key not in found:
                problems.append(f"{at} is a key that the test lists and the file lacks")
            else:
                problems += settings_problems(found[key], expected[key], at)
        return problems
    if isinstance(expected, list) and isinstance(found, list):
        problems = [
            problem
            for number, (inner, wanted) in enumerate(zip(found, expected, strict=False))
            for problem in settings_problems(inner, wanted, f"{where}[{number}]")
        ]
        if len(found) != len(expected):
            problems.append(
                f"{where} holds {len(found)} items, where the test lists {len(expected)}"
            )
        return problems
    if type(found) is not type(expected) or found != expected:
        return [f"{where} is {json.dumps(found)}, where the test gives {json.dumps(expected)}"]
    return []


def claude_settings() -> Any:
    text = (ROOT / ".claude/settings.json").read_text(encoding="utf-8")
    return json.loads(text, object_pairs_hook=unique_keys)


def test_claude_code_s_settings_here_hold_only_what_this_test_lists() -> None:
    assert settings_problems(claude_settings(), SETTINGS) == []


@pytest.mark.parametrize(
    ("key", "value", "problem"),
    [
        (
            "claudeMdExcludes",
            ["**/CLAUDE.md"],
            "settings.claudeMdExcludes is a key that the test does not list",
        ),
        (
            "enableAllProjectMcpServers",
            True,
            "settings.enableAllProjectMcpServers is a key that the test does not list",
        ),
    ],
)
def test_a_setting_that_the_test_does_not_list_is_reported(
    key: str, value: Any, problem: str
) -> None:
    assert settings_problems({**SETTINGS, key: value}, SETTINGS) == [problem]


def test_a_variable_a_hook_or_a_key_that_the_test_does_not_list_is_reported() -> None:
    planted = json.loads(json.dumps(SETTINGS))
    planted["env"]["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"
    planted["hooks"]["PostToolUse"] = [{"hooks": [{"type": "command", "command": "true"}]}]
    planted["hooks"]["SessionStart"][0]["matcher"] = "startup"
    planted["permissions"]["allow"] = ["Bash(git push *)"]
    del planted["enabledPlugins"]
    assert settings_problems(planted, SETTINGS) == [
        "settings.enabledPlugins is a key that the test lists and the file lacks",
        "settings.env.CLAUDE_CODE_DISABLE_CLAUDE_MDS is a key that the test does not list",
        "settings.hooks.PostToolUse is a key that the test does not list",
        "settings.hooks.SessionStart[0].matcher is a key that the test does not list",
        "settings.permissions.allow is a key that the test does not list",
    ]


def test_a_value_that_the_test_does_not_give_is_reported() -> None:
    planted = json.loads(json.dumps(SETTINGS))
    planted["enabledPlugins"]["superpowers@vendored"] = False
    planted["extraKnownMarketplaces"]["vendored"]["source"]["path"] = "./branch"
    planted["hooks"]["SessionStart"][1]["hooks"][0]["timeout"] = 30.0
    planted["hooks"]["SessionStart"][0]["hooks"][0]["command"] = "bash another.sh"
    planted["hooks"]["SessionStart"].append({"hooks": []})
    planted["hooks"]["PreToolUse"][0]["matcher"] = "Bash"
    planted["permissions"]["ask"].pop()
    planted["permissions"]["deny"][0] = "Bash(openspec install)"
    assert settings_problems(planted, SETTINGS) == [
        'settings.enabledPlugins["superpowers@vendored"] is false, where the test gives true',
        'settings.extraKnownMarketplaces.vendored.source.path is "./branch", where the test'
        ' gives "."',
        'settings.hooks.PreToolUse[0].matcher is "Bash", where the test gives "*"',
        'settings.hooks.SessionStart[0].hooks[0].command is "bash another.sh", where the test'
        ' gives "bash \\"$CLAUDE_PROJECT_DIR\\"/.claude/hooks/session-start.sh"',
        "settings.hooks.SessionStart[1].hooks[0].timeout is 30.0, where the test gives 30",
        "settings.hooks.SessionStart holds 3 items, where the test lists 2",
        "settings.permissions.ask holds 1 items, where the test lists 2",
        'settings.permissions.deny[0] is "Bash(openspec install)", where the test gives'
        ' "Bash(*openspec* install)"',
    ]


def test_an_env_value_of_another_type_is_reported() -> None:
    planted = {**SETTINGS, "env": {**TELEMETRY_SWITCHES, **PIP_RULES, "DO_NOT_TRACK": 1}}
    assert settings_problems(planted, SETTINGS) == [
        'settings.env.DO_NOT_TRACK is 1, where the test gives "1"'
    ]


def test_a_settings_key_given_twice_is_refused() -> None:
    with pytest.raises(ValueError, match=r"the keys \['env'\] are given twice"):
        json.loads('{"env": {}, "env": {"X": "1"}}', object_pairs_hook=unique_keys)


def test_the_settings_that_the_test_lists_pass() -> None:
    assert settings_problems(json.loads(json.dumps(SETTINGS)), SETTINGS) == []


# R256: the marketplace that `.claude/settings.json` names by the folder `.`, whose file is
# `.claude-plugin/marketplace.json`, holds only this, until task 6.7 moves the marketplace that
# loads Superpowers, so that a change to the plugin that a session started in the clone
# installs, or to the folder that it comes from, fails until this test changes with it (T35).
MARKETPLACE = {
    "name": "vendored",
    "description": "Plugins this repository vendors and pins, from local sources only, so a"
    " fresh session loads them without an install step.",
    "owner": {"name": "Niko Kotiniemi"},
    "plugins": [
        {
            "name": "superpowers",
            "description": "Core skills library for Claude Code, vendored at a pinned upstream"
            " sha. See vendor/superpowers/UPSTREAM.lock.",
            "source": "./vendor/superpowers",
        }
    ],
}


def test_the_marketplace_that_the_settings_name_holds_only_what_this_test_lists() -> None:
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["extraKnownMarketplaces"]["vendored"]["source"]["path"] == "."
    text = (ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
    found = json.loads(text, object_pairs_hook=unique_keys)
    assert settings_problems(found, MARKETPLACE, "marketplace") == []


def test_a_plugin_that_the_marketplace_takes_from_elsewhere_is_reported() -> None:
    planted = json.loads(json.dumps(MARKETPLACE))
    planted["plugins"][0]["source"] = "./tools/plugin"
    planted["plugins"].append({"name": "helper", "source": "./tools/helper"})
    assert settings_problems(planted, MARKETPLACE, "marketplace") == [
        'marketplace.plugins[0].source is "./tools/plugin", where the test gives'
        ' "./vendor/superpowers"',
        "marketplace.plugins holds 2 items, where the test lists 1",
    ]


def lock_field(name: str) -> str:
    text = (ROOT / "vendor/superpowers/UPSTREAM.lock").read_text(encoding="utf-8")
    m = re.search(rf"^{name}=(.*)$", text, re.MULTILINE)
    assert m, name
    return m.group(1)


def test_the_vendored_lock_names_a_full_commit_and_a_tag() -> None:
    # The upstream itself is pinned here, so a lock cannot move to another
    # repository's tags without this line changing in review.
    assert lock_field("repo") == "obra/superpowers"
    assert re.fullmatch(r"[0-9a-f]{40}", lock_field("sha"))
    assert re.fullmatch(r"v\d+\.\d+\.\d+", lock_field("tag"))


def test_the_sync_script_and_the_lock_list_the_same_paths() -> None:
    script = (ROOT / "scripts/sync-superpowers.sh").read_text(encoding="utf-8")
    m = re.search(r"^PATHS=\((.*)\)$", script, re.MULTILINE)
    assert m
    assert m.group(1).split() == lock_field("vendored_paths").split(",")


# The oldest Python the tool supports. It rises only when this version nears
# its end of life, or when a security fix needs a newer one, so that adopters
# on older systems can keep using the tool.
def pyproject() -> dict[str, Any]:
    config: dict[str, Any] = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return config


def oldest_python() -> str:
    """The one source of the oldest supported Python: `requires-python`."""
    match = re.fullmatch(r">=(3\.\d+)", pyproject()["project"]["requires-python"])
    assert match, "requires-python is not of the form >=3.N"
    return match.group(1)


STATED_PYTHON = re.compile(r"\bPython (3\.\d+)\b")


def python_floor_problems(oldest: str, copies: dict[str, Any], prose: dict[str, str]) -> list[str]:
    """Name each copy of the oldest supported Python that disagrees with `oldest`.

    `copies` maps a setting to its value; `prose` maps a document to its text, where every
    "Python 3.N" it states must be the oldest version.
    """
    expected = {
        "ruff target-version": "py" + oldest.replace(".", ""),
        "mypy python_version": oldest,
        ".python-version": oldest,
    }
    problems = [
        f"{name} says {copies.get(name)!r}, not {value!r}"
        for name, value in expected.items()
        if copies.get(name) != value
    ]
    matrix = copies.get("CI matrix") or []
    if oldest not in matrix:
        problems.append(f"the CI matrix lacks the oldest supported Python {oldest}")
    if "3.x" not in matrix:
        problems.append("the CI matrix lacks the newest release, 3.x")
    for document, text in sorted(prose.items()):
        problems.extend(
            f"{document} names Python {version}, not {oldest}"
            for version in STATED_PYTHON.findall(text)
            if version != oldest
        )
    return problems


# The design and the capture's spec are left out: each names other Pythons on purpose, the
# design one before which a schema library needs another package, and the capture's spec the
# Pythons that a scenario finds on a Windows machine before the one that it runs.
PYTHON_PROSE = [
    "README.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CLAUDE.md",
    "docs/features/releases-and-compatibility.md",
    "openspec/changes/add-pr-cost-calculator/specs/releases-and-compatibility/spec.md",
    "openspec/changes/add-pr-cost-calculator/proposal.md",
    "openspec/changes/add-pr-cost-calculator/tasks.md",
]


def test_every_copy_of_the_oldest_supported_python_matches_requires_python() -> None:
    config = pyproject()
    ci = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    copies = {
        "ruff target-version": config["tool"]["ruff"]["target-version"],
        "mypy python_version": config["tool"]["mypy"]["python_version"],
        ".python-version": (ROOT / ".python-version").read_text(encoding="utf-8").strip(),
        "CI matrix": ci["jobs"]["python"]["strategy"]["matrix"]["python-version"],
    }
    prose = {name: (ROOT / name).read_text(encoding="utf-8") for name in PYTHON_PROSE}
    assert all(STATED_PYTHON.search(text) for text in prose.values()), "a document states none"
    assert python_floor_problems(oldest_python(), copies, prose) == []


def test_a_copy_of_the_oldest_python_that_disagrees_is_named() -> None:
    copies = {
        "ruff target-version": "py311",
        "mypy python_version": "3.12",
        ".python-version": "3.11",
        "CI matrix": ["3.12"],
    }
    prose = {"README.md": "Runs on Python 3.10 and later.", "SECURITY.md": "Python 3.11."}
    assert python_floor_problems("3.11", copies, prose) == [
        "mypy python_version says '3.12', not '3.11'",
        "the CI matrix lacks the oldest supported Python 3.11",
        "the CI matrix lacks the newest release, 3.x",
        "README.md names Python 3.10, not 3.11",
    ]


def test_matching_copies_of_the_oldest_python_raise_nothing() -> None:
    copies = {
        "ruff target-version": "py312",
        "mypy python_version": "3.12",
        ".python-version": "3.12",
        "CI matrix": ["3.12", "3.x"],
    }
    assert python_floor_problems("3.12", copies, {"README.md": "Python 3.12 and later."}) == []


def test_the_project_version_is_semantic_and_the_changelog_has_an_unreleased_section() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", pyproject()["project"]["version"])
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## \[Unreleased\]$", changelog, re.MULTILINE)


def major_updates_need_approval(config: dict[str, Any]) -> bool:
    return any(
        rule.get("matchUpdateTypes") == ["major"] and rule.get("dependencyDashboardApproval")
        for rule in config.get("packageRules", [])
    )


def test_renovate_holds_major_updates_for_the_owner_and_lets_minor_and_patch_through() -> None:
    config = renovate()
    assert major_updates_need_approval(config)
    assert not config.get("dependencyDashboardApproval"), "every update would wait for approval"
    assert config.get("dependencyDashboard") is not False


def test_the_major_update_check_names_a_rule_that_is_missing() -> None:
    assert not major_updates_need_approval({"packageRules": []})
    assert not major_updates_need_approval(
        {
            "packageRules": [
                {"matchUpdateTypes": ["major", "minor"], "dependencyDashboardApproval": True}
            ]
        }
    )


def required_privacy_checkbox(form: dict[str, Any]) -> bool:
    return any(
        field.get("type") == "checkboxes"
        and field.get("id") == "privacy"
        and all(option.get("required") for option in field["attributes"]["options"])
        for field in form.get("body", [])
    )


def test_the_bug_report_form_requires_the_privacy_checkbox() -> None:
    form = yaml.safe_load(
        (ROOT / ".github/ISSUE_TEMPLATE/bug_report.yml").read_text(encoding="utf-8")
    )
    assert required_privacy_checkbox(form)


def test_a_bug_report_form_whose_privacy_checkbox_is_optional_is_refused() -> None:
    option = {"label": "No private text.", "required": False}
    field = {"type": "checkboxes", "id": "privacy", "attributes": {"options": [option]}}
    assert not required_privacy_checkbox({"body": [field]})
    assert not required_privacy_checkbox({"body": []})
    option["required"] = True
    assert required_privacy_checkbox({"body": [field]})


# R304: the bug form asks for a synthetic transcript line or the comment's counts, never a
# real transcript, and CONTRIBUTING.md says what deleting a revision from an edit history
# does and does not do.

# A value that a template line gives is a placeholder where it is written in angle brackets.
PLACEHOLDER = re.compile(r"<[^<>]+>")


def reproduce_problems(form: dict[str, Any]) -> list[str]:
    """What the bug form's field for how to reproduce a bug lacks of R304."""
    fields = [field for field in form.get("body", []) if field.get("id") == "reproduce"]
    if not fields:
        return ["the bug form has no field `reproduce`"]
    attributes = fields[0].get("attributes") or {}
    description = " ".join(str(attributes.get("description", "")).split())
    problems = []
    for words in ("synthetic transcript line", "the counts that the comment shows"):
        if words not in description:
            problems.append(f"the field `reproduce` does not ask for {words!r}")
    if "never paste a real transcript" not in description.lower():
        problems.append("the field `reproduce` does not say never to paste a real transcript")
    lines = [
        line.strip()
        for line in str(attributes.get("value", "")).splitlines()
        if line.strip().startswith("{")
    ]
    try:
        template = json.loads(lines[0]) if lines else None
    except json.JSONDecodeError:
        template = None
    strings = list(strings_in(template)) if isinstance(template, dict) else []
    if not strings or not all(PLACEHOLDER.fullmatch(text) for text in strings):
        problems.append("the field `reproduce` gives no template line of placeholder values")
    return problems


def strings_in(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings_in(item)


GOOD_REPRODUCE = {
    "id": "reproduce",
    "type": "textarea",
    "attributes": {
        "description": "Give a synthetic transcript line, from the template below, with every"
        " identifier and path invented, or the counts that the comment shows. Never paste a"
        " real transcript.",
        "value": '{"sessionId": "<an invented id>", "cwd": "<an invented path>"}\n',
    },
}


def test_the_bug_form_asks_for_a_synthetic_transcript_line() -> None:
    form = yaml.safe_load(
        (ROOT / ".github/ISSUE_TEMPLATE/bug_report.yml").read_text(encoding="utf-8")
    )
    assert reproduce_problems(form) == []


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (
            lambda field: field["attributes"].update(description="Paste the transcript."),
            [
                "the field `reproduce` does not ask for 'synthetic transcript line'",
                "the field `reproduce` does not ask for 'the counts that the comment shows'",
                "the field `reproduce` does not say never to paste a real transcript",
            ],
        ),
        (
            lambda field: field["attributes"].update(value='{"cwd": "/home/someone/work"}\n'),
            ["the field `reproduce` gives no template line of placeholder values"],
        ),
        (
            lambda field: field["attributes"].pop("value"),
            ["the field `reproduce` gives no template line of placeholder values"],
        ),
        (
            lambda field: field.update(id="steps"),
            ["the bug form has no field `reproduce`"],
        ),
    ],
)
def test_a_bug_form_that_asks_for_a_real_transcript_fails(
    change: Callable[[dict[str, Any]], Any], expected: list[str]
) -> None:
    assert reproduce_problems({"body": [GOOD_REPRODUCE]}) == []
    field = json.loads(json.dumps(GOOD_REPRODUCE))
    change(field)
    assert reproduce_problems({"body": [field]}) == expected


EDIT_HISTORY = (
    "a maintainer can delete a revision from an edit history on request",
    "recalls no notification or copy that GitHub already sent",
)


def edit_history_problems(text: str) -> list[str]:
    flat = " ".join(text.split())
    return [
        f"CONTRIBUTING.md does not say that {words}" for words in EDIT_HISTORY if words not in flat
    ]


def test_contributing_says_what_deleting_a_revision_does() -> None:
    assert edit_history_problems((ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")) == []


def test_a_contributing_page_without_the_edit_history_s_note_fails() -> None:
    assert edit_history_problems("Be kind.") == [
        f"CONTRIBUTING.md does not say that {words}" for words in EDIT_HISTORY
    ]


# R223 and R229: what this repository holds before the tool is turned on here.

NEITHER_TICKED = "- [ ] 4.3 Add the reusable workflow\n- [ ] 7.1 Turn the tool on here\n"
CAPTURE_ON = "- [ ] 4.3 Add the reusable workflow\n- [x] 7.1 Turn the tool on here\n"
GUARD_ADDED = "- [x] 4.3 Add the reusable workflow\n- [ ] 7.1 Turn the tool on here\n"
REUSABLE = "on:\n  workflow_call:\npermissions:\n  contents: read\n"


def ticked(root: Path, number: str) -> bool:
    """Whether a task of the change is ticked, in it or in its archived copy."""
    return tasks(root).get((BUILD_CHANGE, number), False)


def capture_file_problems(root: Path) -> list[str]:
    """R223: no switch and no ledger file at the root before task 7.1 turns the tool on,
    whatever the case of their letters, which a file system that ignores case does not
    tell apart."""
    if ticked(root, "7.1"):
        return []
    return [
        f"`{name}` is tracked at the root while task 7.1 of `{BUILD_CHANGE}` is not ticked"
        for name in sorted(tracked(root))
        if name.casefold() == ".pr-cost.json" or name.casefold().startswith(".pr-cost/")
    ]


def reusable_workflow_problems(root: Path) -> list[str]:
    """R229: no workflow that another repository can call before task 4.3 adds its guard."""
    if ticked(root, "4.3"):
        return []
    problems = []
    for name in sorted(tracked(root)):
        if not name.startswith(".github/workflows/"):
            continue
        try:
            doc = load_workflow((root / name).read_text(encoding="utf-8"))
        except yaml.YAMLError:
            problems.append(
                f"`{name}` cannot be read as YAML, so it may declare `workflow_call` while "
                f"task 4.3 of `{BUILD_CHANGE}` is not ticked"
            )
            continue
        try:
            events = triggers(doc) if isinstance(doc, dict) else set()
        except ValueError:
            problems.append(
                f"`{name}` gives its events in a form that this check cannot read, so it may "
                f"declare `workflow_call` while task 4.3 of `{BUILD_CHANGE}` is not ticked"
            )
            continue
        if "workflow_call" in events:
            problems.append(
                f"`{name}` declares `workflow_call` while task 4.3 of `{BUILD_CHANGE}` is not "
                "ticked"
            )
    return problems


@pytest.mark.parametrize(
    "name",
    [
        ".pr-cost.json",
        ".pr-cost/a-ledger-file",
        ".PR-COST.json",
        ".Pr-Cost/ledger/2026-11/a.jsonl",
        ".pr-co\u017ft.json",
    ],
)
def test_a_switch_or_a_ledger_file_at_the_root_before_task_7_1_is_named(
    tmp_path: Path, name: str
) -> None:
    root = make_tree(tmp_path, {CHANGE_TASKS: NEITHER_TICKED, name: "{}\n"})
    assert capture_file_problems(root) == [
        f"`{name}` is tracked at the root while task 7.1 of `add-pr-cost-calculator` is not ticked"
    ]


@pytest.mark.parametrize(
    "name",
    [
        "tests/golden/.pr-cost.json",
        "tests/golden/.pr-cost/a-ledger-file",
        ".pr-cost.json.example",
        ".pr-costs/a-file",
    ],
)
def test_a_name_that_is_not_the_switch_or_a_ledger_file_at_the_root_passes(
    tmp_path: Path, name: str
) -> None:
    root = make_tree(tmp_path, {CHANGE_TASKS: NEITHER_TICKED, name: "{}\n"})
    assert capture_file_problems(root) == []


def test_an_untracked_switch_is_not_named(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {CHANGE_TASKS: NEITHER_TICKED})
    (root / ".pr-cost.json").write_text("{}\n")
    assert capture_file_problems(root) == []


@pytest.mark.parametrize("where", [CHANGE_TASKS, ARCHIVED_TASKS])
def test_a_switch_and_ledger_files_pass_once_task_7_1_is_ticked(tmp_path: Path, where: str) -> None:
    files: dict[str, str | None] = {
        where: CAPTURE_ON,
        ".pr-cost.json": "{}\n",
        ".pr-cost/a-ledger-file": "{}\n",
    }
    assert capture_file_problems(make_tree(tmp_path, files)) == []


def test_task_7_1_ticked_in_another_change_does_not_turn_the_tool_on_here(tmp_path: Path) -> None:
    files: dict[str, str | None] = {
        CHANGE_TASKS: NEITHER_TICKED,
        "openspec/changes/another/tasks.md": CAPTURE_ON,
        ".pr-cost.json": "{}\n",
    }
    assert capture_file_problems(make_tree(tmp_path, files)) == [
        "`.pr-cost.json` is tracked at the root while task 7.1 of `add-pr-cost-calculator` is "
        "not ticked"
    ]


@pytest.mark.parametrize(
    "workflow",
    [
        REUSABLE,
        "on: workflow_call\n",
        "on: [push, workflow_call]\n",
        "'on': {workflow_call: {inputs: {}}}\n",
        "'on': push\non: workflow_call\n",
        "on: push\n'on': workflow_call\n",
        "on: [push, {workflow_call: {}}]\n",
    ],
)
def test_a_reusable_workflow_before_task_4_3_is_named(tmp_path: Path, workflow: str) -> None:
    files: dict[str, str | None] = {
        CHANGE_TASKS: NEITHER_TICKED,
        ".github/workflows/report.yml": workflow,
    }
    assert reusable_workflow_problems(make_tree(tmp_path, files)) == [
        "`.github/workflows/report.yml` declares `workflow_call` while task 4.3 of "
        "`add-pr-cost-calculator` is not ticked"
    ]


@pytest.mark.parametrize("where", [CHANGE_TASKS, ARCHIVED_TASKS])
def test_a_reusable_workflow_passes_once_task_4_3_is_ticked(tmp_path: Path, where: str) -> None:
    files: dict[str, str | None] = {where: GUARD_ADDED, ".github/workflows/report.yml": REUSABLE}
    assert reusable_workflow_problems(make_tree(tmp_path, files)) == []


@pytest.mark.parametrize(
    ("name", "workflow"),
    [
        (".github/workflows/ci.yml", "on: [push, pull_request]\n"),
        (".github/workflows/ci.yml", "on: push\nx: &x {a: 1}\ny:\n  <<: *x\n  a: 2\n"),
        (".github/workflows/ci.yml", "on:\njobs: {}\n"),
        (".github/workflows/ci.yml", ""),
        (".github/workflows/ci.yml", "- workflow_call\n"),
        ("docs/a-reusable-workflow-shown.yml", REUSABLE),
    ],
)
def test_a_workflow_that_declares_no_workflow_call_or_lies_elsewhere_passes(
    tmp_path: Path, name: str, workflow: str
) -> None:
    files: dict[str, str | None] = {CHANGE_TASKS: NEITHER_TICKED, name: workflow}
    assert reusable_workflow_problems(make_tree(tmp_path, files)) == []


@pytest.mark.parametrize(
    "workflow",
    [
        "on: [workflow_call\n",
        "on: workflow_call\non: push\n",
        "a: 1\na: 2\n",
        "? [a, b]\n: c\n",
    ],
)
def test_a_workflow_that_cannot_be_read_is_named(tmp_path: Path, workflow: str) -> None:
    files: dict[str, str | None] = {
        CHANGE_TASKS: NEITHER_TICKED,
        ".github/workflows/broken.yml": workflow,
    }
    assert reusable_workflow_problems(make_tree(tmp_path, files)) == [
        "`.github/workflows/broken.yml` cannot be read as YAML, so it may declare "
        "`workflow_call` while task 4.3 of `add-pr-cost-calculator` is not ticked"
    ]


# Events given in a form that `triggers` cannot read, which GitHub may read otherwise.
EVENTS_IN_ANOTHER_FORM = [
    "on: !!set {workflow_call}\n",
    "on: [[workflow_call]]\n",
    "on: !!omap [workflow_call: {}]\n",
    "on: !!pairs [workflow_call: {}]\n",
    "on: 5\n",
    "'on': [push, 5]\n",
]


@pytest.mark.parametrize("workflow", EVENTS_IN_ANOTHER_FORM)
def test_a_workflow_whose_events_cannot_be_read_is_named(tmp_path: Path, workflow: str) -> None:
    files: dict[str, str | None] = {
        CHANGE_TASKS: NEITHER_TICKED,
        ".github/workflows/odd.yml": workflow,
    }
    assert reusable_workflow_problems(make_tree(tmp_path, files)) == [
        "`.github/workflows/odd.yml` gives its events in a form that this check cannot read, "
        "so it may declare `workflow_call` while task 4.3 of `add-pr-cost-calculator` is not "
        "ticked"
    ]


@pytest.mark.parametrize("workflow", EVENTS_IN_ANOTHER_FORM)
def test_the_workflow_checks_name_events_that_they_cannot_read(workflow: str) -> None:
    assert workflow_problems("x.yml", workflow + "permissions: write-all\n") == [
        "x.yml gives its events in a form that this check cannot read",
        "x.yml the workflow grants `write-all`",
    ]


def test_this_repository_holds_no_switch_ledger_file_or_reusable_workflow_too_early() -> None:
    """A check that examined nothing fails: the tasks that each check waits for, and the
    workflows that one reads, are found."""
    change = "add-pr-cost-calculator"
    assert {(change, "4.3"), (change, "7.1")} <= tasks(ROOT).keys()
    assert any(name.startswith(".github/workflows/") for name in tracked(ROOT))
    assert capture_file_problems(ROOT) == []
    assert reusable_workflow_problems(ROOT) == []


def test_a_path_that_looks_like_a_change_is_read_as_a_path(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    name = ":100644 100644 " + "0" * 40 + " " + "0" * 40 + " M"
    (root / name).write_text(f"see {THREAD}\n", encoding="utf-8")
    run_git(root, "--literal-pathspecs", "add", "--", name)
    run_git(root, "commit", "-q", "-m", "A path that looks like a change")
    added = run_git(root, "rev-parse", "HEAD")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {added[:12]}: a file at {name}: {THREAD_PATTERN}"]


def test_a_submodule_s_path_is_read_and_no_file_for_it(tmp_path: Path) -> None:
    root = commits_repository(tmp_path / "repo")
    base = run_git(root, "rev-parse", "HEAD")
    run_git(root, "update-index", "--add", "--cacheinfo", f"160000,{base},example-venture")
    run_git(root, "commit", "-q", "-m", "A submodule")
    added = run_git(root, "rev-parse", "HEAD")
    problems, _ = commit_problems(root, [base], hashes=SAMPLE_HASHES)
    assert problems == [f"commit {added[:12]}: one of its paths: a private name"]
