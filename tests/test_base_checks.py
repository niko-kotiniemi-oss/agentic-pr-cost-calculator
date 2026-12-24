"""Tests of the job that runs the base commit's own checks over a pull request (R299, R317).

The job runs `scripts/base_checks.py` from the base branch's checkout. It fetches the merge
commit that GitHub tests, checks that it merges the pull request's head, and runs the base's
own vendor check over that commit's tree where the pull request changes `vendor/`, saying in
its log what it compared or that nothing in scope changed. These tests run the real script
in a repository of their own, against a local remote that stands in for GitHub, with a stub
in the base's place of the sync script that says which copy ran: never the network. They run
it in a process of its own, as the job does, and in their own, where mutmut's mutants of it
are on (R330).
"""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType

import base_checks
import pytest
from coverage_copies import measured
from test_vendor_sync import git, isolated

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "base_checks.py"
NUMBER = "7"
REPOSITORY = "owner/repo"
MERGE_REF = f"refs/pull/{NUMBER}/merge"
MARKETPLACE = ".claude-plugin/marketplace.json"
CANNOT_FETCH = (
    f"base checks: cannot fetch the merge commit of pull request {NUMBER}: GitHub has not made"
    " it yet, or cannot, as where it conflicts with its base: "
)
# The modes that git gives a file, a link and a submodule.
FILE, LINK, SUBMODULE = "100644", "120000", "160000"
NO_MARKETPLACE_CHECK = (
    f"base checks: {MARKETPLACE} changed, and the base holds no marketplace check yet;"
    " task 6.9 adds them"
)

# The base's copy of the sync script: it says that it ran and with what, and exits with the
# status that the file beside it gives.
BASE_SYNC = """\
#!/usr/bin/env bash
echo "the base's sync ran with $*"
exit "$(cat "$(dirname "$0")/status")"
"""
PR_SYNC = """\
#!/usr/bin/env bash
echo "the pull request's sync ran"
exit 0
"""


@dataclass(frozen=True)
class Pull:
    base: Path
    server: Path
    head: str
    merge: str


def commit_files(work: Path, files: dict[str, str], message: str) -> str:
    for path, text in files.items():
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_text(text, encoding="utf-8")
        git("add", "--", path, cwd=work)
    git("commit", "-q", "--allow-empty", "-m", message, cwd=work)
    return git("rev-parse", "HEAD", cwd=work)


def pull(
    tmp_path: Path,
    changes: dict[str, str],
    merge_ref: bool = True,
    earlier: Sequence[dict[str, str]] = (),
) -> Pull:
    """A remote that holds the base and the merge commit that GitHub would test for a pull
    request with these changes, made after any earlier ones, each in a commit, and the base's
    checkout, which holds the job's script and a stub of the base's sync script."""
    work = tmp_path / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    base_files = {
        "scripts/base_checks.py": SCRIPT.read_text(encoding="utf-8"),
        "scripts/sync-superpowers.sh": BASE_SYNC,
        "scripts/status": "0\n",
        "vendor/superpowers/LICENSE": "as released\n",
        "README.md": "a readme\n",
    }
    base = commit_files(work, base_files, "base")
    git("checkout", "-q", "-b", "topic", cwd=work)
    for each in earlier:
        commit_files(work, each, "earlier in the pull request")
    head = commit_files(work, changes, "the pull request")
    git("checkout", "-q", "main", cwd=work)
    git("merge", "-q", "--no-ff", "--no-edit", "topic", cwd=work)
    merge = git("rev-parse", "HEAD", cwd=work)
    server = tmp_path / "server"
    bare = server / f"{REPOSITORY}.git"
    bare.parent.mkdir(parents=True)
    git("clone", "-q", "--bare", str(work), str(bare), cwd=tmp_path)
    git("update-ref", "refs/heads/main", base, cwd=bare)
    if merge_ref:
        git("update-ref", MERGE_REF, merge, cwd=bare)
    checkout = tmp_path / "base"
    git("clone", "-q", "--depth", "1", bare.as_uri(), str(checkout), cwd=tmp_path)
    (checkout / "scripts" / "sync-superpowers.sh").chmod(0o755)
    return Pull(checkout, server, head, merge)


def with_entry(case: Pull, mode: str, path: str) -> Pull:
    """The same pull request, whose merge commit also holds an entry of this mode at this
    path, as git holds one that no file system here need write."""
    bare = case.server / f"{REPOSITORY}.git"
    held = git("hash-object", "-w", "--stdin", cwd=bare, stdin="docs")
    entry = f"{mode},{case.head if mode == SUBMODULE else held},{path}"
    git("read-tree", case.merge, cwd=bare)
    git("update-index", "--add", "--cacheinfo", entry, cwd=bare)
    tree = git("write-tree", cwd=bare)
    parents = ("-p", f"{case.merge}^1", "-p", case.head)
    merge = git("commit-tree", *parents, "-m", "the merge commit", tree, cwd=bare)
    git("update-ref", MERGE_REF, merge, cwd=bare)
    return replace(case, merge=merge)


def environ(case: Pull, **given: str) -> dict[str, str]:
    return {
        "PR_NUMBER": NUMBER,
        "HEAD_SHA": case.head,
        "GITHUB_SERVER_URL": case.server.as_uri(),
        "GITHUB_REPOSITORY": REPOSITORY,
        **given,
    }


def loaded(case: Pull, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The script, in this process, with the environment that the job gives it and its root at
    the base's checkout, as the base's copy finds its own, so that a test can stand in for its
    waits: from this repository's file, which coverage measures here (R328). It runs in a
    folder that no repository holds, so that git finds none but the one that it is given."""
    for name in list(os.environ):
        monkeypatch.delenv(name)
    for name, value in isolated().items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(base_checks, "ROOT", case.base.resolve())
    monkeypatch.chdir(case.base.parent)
    return base_checks


@contextlib.contextmanager
def written_to(out: Path, err: Path) -> Iterator[None]:
    """What this process and those that it starts write goes to these files, which may be one,
    as a job's goes to its log: Python's output once it is flushed, and its errors by lines."""
    kept = os.dup(1), os.dup(2)
    with out.open("a") as to_out, err.open("a") as to_err:
        os.dup2(to_out.fileno(), 1)
        os.dup2(to_err.fileno(), 2)
    try:
        with (
            os.fdopen(os.dup(1), "w") as stdout,
            os.fdopen(os.dup(2), "w", buffering=1) as stderr,
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            yield
    finally:
        for number, descriptor in enumerate(kept, 1):
            os.dup2(descriptor, number)
            os.close(descriptor)


RunJob = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture(params=["as the job", "in this process"])
def run_the_job(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
) -> RunJob:
    """The base's copy of the script, run over a pull request in a process of its own as the
    job runs it, and the script in this one, where alone mutmut switches a mutant of it on
    (R330) and where it waits for no fetch. With one_log, its errors go where its output goes."""

    def run(case: Pull, one_log: bool = False, **given: str) -> subprocess.CompletedProcess[str]:
        values = environ(case, **given)
        if request.param == "as the job":
            copy = case.base / "scripts" / "base_checks.py"
            # The base's copy counts toward the script, once its text is the script's own (R328).
            return subprocess.run(
                ["python3", "-I", str(copy)],
                cwd=case.base,
                env=measured({**isolated(), **values}, {copy: SCRIPT}),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT if one_log else subprocess.PIPE,
                text=True,
            )
        logs = tmp_path_factory.mktemp("logs")
        out, err = logs / "out", logs / ("out" if one_log else "err")
        module = loaded(case, monkeypatch)
        with written_to(out, err):
            status = module.main(values, delays=())
        return subprocess.CompletedProcess([], status, out.read_text(), err.read_text())

    return run


def said(done: subprocess.CompletedProcess[str]) -> list[str]:
    """The lines that the job wrote between the one that turns GitHub's workflow commands off
    and the one that turns them on again, each of which must be there."""
    first, *lines, last = done.stdout.splitlines()
    token = first.removeprefix("::stop-commands::")
    assert re.fullmatch(r"[0-9a-f]{32}", token), first
    assert last == f"::{token}::"
    return lines


def test_a_pull_request_that_changes_nothing_in_scope_passes_and_says_so(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"base checks: nothing in scope changed, so nothing was compared at {case.merge}"
    ]


def test_a_pull_request_that_changes_the_vendored_copy_runs_the_base_s_check(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    case = pull(tmp_path, {"vendor/superpowers/LICENSE": "edited\n"})
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"the base's sync ran with --check-commit {case.merge}",
        f"base checks: ran the base's vendor check over {case.merge}, which exited 0",
    ]


@pytest.mark.parametrize("status", [1, 3])
def test_a_pull_request_whose_vendored_copy_the_base_refuses_fails(
    tmp_path: Path, run_the_job: RunJob, status: int
) -> None:
    case = pull(tmp_path, {"vendor/superpowers/LICENSE": "edited\n"})
    (case.base / "scripts" / "status").write_text(f"{status}\n", encoding="utf-8")
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (1, "")
    assert said(done) == [
        f"the base's sync ran with --check-commit {case.merge}",
        f"base checks: ran the base's vendor check over {case.merge}, which exited {status}",
    ]


def test_a_pull_request_that_weakens_the_check_and_changes_what_it_checks_runs_the_base_s(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    changes = {"scripts/sync-superpowers.sh": PR_SYNC, "vendor/superpowers/LICENSE": "edited\n"}
    case = pull(tmp_path, changes)
    (case.base / "scripts" / "status").write_text("1\n", encoding="utf-8")
    done = run_the_job(case)
    assert done.returncode == 1
    assert "the base's sync ran" in done.stdout
    assert "the pull request's sync ran" not in done.stdout


def test_a_pull_request_that_changes_the_root_marketplace_file_says_what_the_base_holds(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    done = run_the_job(pull(tmp_path, {MARKETPLACE: "{}\n"}))
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [NO_MARKETPLACE_CHECK]


def test_a_pull_request_that_changes_both_says_so_before_the_base_s_check_runs(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    changes = {MARKETPLACE: "{}\n", "vendor/superpowers/LICENSE": "edited\n"}
    case = pull(tmp_path, changes)
    (case.base / "scripts" / "status").write_text("1\n", encoding="utf-8")
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (1, "")
    assert said(done) == [
        NO_MARKETPLACE_CHECK,
        f"the base's sync ran with --check-commit {case.merge}",
        f"base checks: ran the base's vendor check over {case.merge}, which exited 1",
    ]


def test_the_job_fetches_the_merge_commit_and_what_it_merges_alone(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    """Of the pull request's other commits it fetches none, and no tag, though one is on the
    merge commit."""
    earlier = [{"notes.md": "one\n"}, {"notes.md": "two\n"}]
    case = pull(tmp_path, {"README.md": "changed\n"}, earlier=earlier)
    git("tag", "planted", case.merge, cwd=case.server / f"{REPOSITORY}.git")
    before = git("for-each-ref", "--format=%(refname)", cwd=case.base).splitlines()
    done = run_the_job(case)
    assert done.returncode == 0, done.stderr
    after = git("for-each-ref", "--format=%(refname)", cwd=case.base).splitlines()
    assert after == sorted([*before, base_checks.MERGE])
    fetched = git("rev-list", base_checks.MERGE, cwd=case.base).splitlines()
    base = git("rev-parse", "HEAD", cwd=case.base)
    assert sorted(fetched) == sorted([case.merge, case.head, base])


def test_the_job_fetches_nothing_for_a_submodule_though_git_is_set_to(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    library = tmp_path / "library"
    library.mkdir()
    git("init", "-q", "-b", "main", cwd=library)
    commit_files(library, {"a.txt": "a\n"}, "in the base's submodule")
    add = ("-c", "protocol.file.allow=always", "submodule", "--quiet", "add")
    git(*add, library.as_uri(), "library", cwd=case.base)
    git("commit", "-q", "-m", "the base holds a submodule", cwd=case.base)
    git("config", "fetch.recurseSubmodules", "true", cwd=case.base)
    newer = commit_files(library, {"a.txt": "b\n"}, "not in the base's submodule")
    done = run_the_job(case)
    assert done.returncode == 0, done.stderr
    held = git("cat-file", "--batch-check", cwd=case.base / "library", stdin=f"{newer}\n")
    assert held == f"{newer} missing"


def test_a_server_whose_address_starts_as_an_option_is_read_as_an_address(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    module = loaded(case, monkeypatch)
    assert module.main(environ(case, GITHUB_SERVER_URL="--upload-pack=x"), delays=()) == 1
    reason = capsys.readouterr().err.removeprefix(CANNOT_FETCH)
    assert f"'--upload-pack=x/{REPOSITORY}.git'" in reason, reason


def other_head(merge: str, merged: str, head: str) -> str:
    """What the job says where GitHub's merge commit merges another head than the event's."""
    return (
        f"base checks: GitHub's merge commit {merge} merges {merged}, not the pull request's"
        f" head {head}: GitHub has not made the merge commit of that head yet, or cannot, as"
        " where it conflicts with its base\n"
    )


def test_a_merge_commit_of_another_head_fails_after_each_wait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    module = loaded(case, monkeypatch)
    waits: list[float] = []
    status = module.main(environ(case, HEAD_SHA="1" * 40), delays=(1.0, 2.0), sleep=waits.append)
    assert status == 1
    assert waits == [1.0, 2.0]
    assert capsys.readouterr().err == other_head(case.merge, case.head, "1" * 40)


def test_a_commit_that_merges_nothing_in_the_merge_commit_s_place_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    base = git("rev-parse", "HEAD", cwd=case.base)
    git("update-ref", MERGE_REF, base, cwd=case.server / f"{REPOSITORY}.git")
    module = loaded(case, monkeypatch)
    assert module.main(environ(case), delays=()) == 1
    assert capsys.readouterr().err == other_head(base, "no head", case.head)


def test_a_merge_commit_that_cannot_be_fetched_fails_after_each_wait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"}, merge_ref=False)
    module = loaded(case, monkeypatch)
    waits: list[float] = []
    status = module.main(environ(case), delays=(1.0, 2.0), sleep=waits.append)
    assert status == 1
    assert waits == [1.0, 2.0]
    done = capsys.readouterr()
    assert done.err.startswith(CANNOT_FETCH)
    assert MERGE_REF in done.err.removeprefix(CANNOT_FETCH)
    assert "nothing in scope changed" not in done.out


def test_a_fetch_that_fails_with_no_word_of_why_is_named_by_git_s_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = loaded(pull(tmp_path, {"README.md": "changed\n"}), monkeypatch)
    silent = subprocess.CompletedProcess(["git", "fetch"], 3, "", "")
    monkeypatch.setattr(module, "git", lambda options, *names: silent)
    fetched = module.fetch_merge(NUMBER, "1" * 40, "a remote", (), pytest.fail)
    assert f"base checks: {fetched}" == f"{CANNOT_FETCH}git exited 3"


def test_a_merge_commit_that_github_makes_during_a_wait_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    bare = case.server / f"{REPOSITORY}.git"
    git("update-ref", "-d", MERGE_REF, cwd=bare)
    module = loaded(case, monkeypatch)

    def github_makes_it(delay: float) -> None:
        git("update-ref", MERGE_REF, case.merge, cwd=bare)

    status = module.main(environ(case), delays=(1.0,), sleep=github_makes_it)
    assert status == 0, capsys.readouterr().err
    assert "nothing in scope changed" in capsys.readouterr().out


def test_a_merge_commit_that_github_updates_during_a_wait_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    bare = case.server / f"{REPOSITORY}.git"
    git("update-ref", MERGE_REF, f"{case.merge}^1", cwd=bare)
    module = loaded(case, monkeypatch)

    def github_catches_up(delay: float) -> None:
        git("update-ref", MERGE_REF, case.merge, cwd=bare)

    status = module.main(environ(case), delays=(1.0,), sleep=github_catches_up)
    assert status == 0, capsys.readouterr().err
    assert "nothing in scope changed" in capsys.readouterr().out


def test_a_merge_commit_whose_changes_git_cannot_list_fails_naming_git_s_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    case = pull(tmp_path, {"vendor/superpowers/LICENSE": "edited\n"})
    module = loaded(case, monkeypatch)
    real = module.git

    def cannot_list(options: Sequence[str], *names: str) -> subprocess.CompletedProcess[str]:
        if options[0] == "diff-tree":
            return subprocess.CompletedProcess(["git", *options], 128, "", "fatal: planted\n")
        done: subprocess.CompletedProcess[str] = real(options, *names)
        return done

    monkeypatch.setattr(module, "git", cannot_list)
    assert module.main(environ(case), delays=()) == 1
    done = capsys.readouterr()
    assert done.err == f"base checks: cannot list what {case.merge} changes: fatal: planted\n"
    assert "ran the base's vendor check" not in done.out


@pytest.mark.parametrize(
    ("path", "line"),
    [
        ("vendor/superpowers/LICENSE", "the base's sync ran with "),
        ("Vendor/README.md", "base checks: the pull request changes 'Vendor/README.md', "),
    ],
)
def test_the_job_turns_workflow_commands_off_before_the_first_line_that_can_hold_one(
    tmp_path: Path, run_the_job: RunJob, path: str, line: str
) -> None:
    """In the one log that GitHub reads, the base's check writes its lines and the job its
    errors only once the commands are off, and on again only after them."""
    written = said(run_the_job(pull(tmp_path, {path: "edited\n"}), one_log=True))
    assert written[0].startswith(line)


def taken_for_a_checked_path(path: str) -> str:
    """What the job says of a path that is not spelt as the checked one that it could be."""
    return (
        f"base checks: the pull request changes {path!r}, which Windows or macOS could take for"
        " a checked path, though it is not spelt so\n"
    )


@pytest.mark.parametrize(
    "path",
    [
        "Vendor/superpowers/skills/x/SKILL.md",
        "vendor/Superpowers/skills/x/SKILL.md",
        "vendor/superpowers./skills/x/SKILL.md",
        "vendor/superpowers /skills/x/SKILL.md",
        ".claude-plugin/Marketplace.json",
        "Vendor/README.md",
        "vendor/SUPERP~1/skills/x/SKILL.md",
        "vendor/super" + chr(0x200C) + "powers/skills/x/SKILL.md",
    ],
)
def test_a_path_that_a_case_insensitive_system_writes_into_a_checked_path_fails(
    tmp_path: Path, run_the_job: RunJob, path: str
) -> None:
    done = run_the_job(pull(tmp_path, {path: "planted\n"}))
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == taken_for_a_checked_path(path)


@pytest.mark.parametrize(
    ("mode", "path"),
    [
        (LINK, "Vendor"),
        (SUBMODULE, "Vendor"),
        (LINK, ".Claude-Plugin"),
        (FILE, ".claude-plugin/Marketplace.json/notes.md"),
        (FILE, "CLAUDE~1/marketplace.json"),
    ],
)
def test_a_path_that_a_case_insensitive_system_puts_in_a_checked_path_s_place_fails(
    tmp_path: Path, run_the_job: RunJob, mode: str, path: str
) -> None:
    case = with_entry(pull(tmp_path, {MARKETPLACE: "{}\n"}), mode, path)
    done = run_the_job(case)
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == taken_for_a_checked_path(path)


@pytest.mark.parametrize(
    ("path", "wrong"),
    [
        ("vendor/superpowers/LICENSE", False),
        # As where a pull request puts a file, a link or a submodule in a folder's place.
        ("vendor/superpowers", False),
        ("vendor/Superpowers", True),
        ("vendor", False),
        ("Vendor", True),
        ("vendor.", True),
        ("vendor" + chr(0x200C), True),
        (".claude-plugin", False),
        (".Claude-Plugin", True),
        ("vendor/README.md", False),
        ("Vendor/README.md", True),
        ("vendor/notes~1.md", True),
        ("vendor/notes~2.md", True),
        ("vendor/notes~.md", False),
        ("vendor/notes" + chr(0x200C) + ".md", True),
        ("docs/Vendor/notes~1.md", False),
        ("docs/vendor", False),
        ("vendors", False),
        (".claude-plugin/marketplace.json", False),
        (".claude-plugin/marketplace.json.", True),
        (".claude-plugin/marketplace.json/notes.md", False),
        (".claude-plugin/Marketplace.json/notes.md", True),
        (".claude-plugin/Other.json", False),
        # As Windows can name a folder or a file once more: which one, the name does not say.
        ("CLAUDE~1", True),
        ("CLAUDE~1/marketplace.json", True),
        (".claude-plugin/MARKET~1.JSO", True),
        ("NOTES~1.md", True),
    ],
)
def test_a_path_in_scope_is_misspelt_unless_it_is_spelt_as_it_is_checked(
    path: str, wrong: bool
) -> None:
    assert base_checks.misspelt(path) is wrong


def test_each_part_of_a_path_is_folded_as_windows_and_macos_write_it() -> None:
    path = ".Hidden/a.B. ./Super" + chr(0x200C) + "powers/NOTEX"
    assert base_checks.folded(path) == ".hidden/a.b/superpowers/notex"


def test_a_path_that_is_not_utf_8_is_read(tmp_path: Path, run_the_job: RunJob) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    work = tmp_path / "odd"
    git("clone", "-q", str(case.server / f"{REPOSITORY}.git"), str(work), cwd=tmp_path)
    git("checkout", "-q", "--detach", case.head, cwd=work)
    (work / os.fsdecode(b"notes-\xff.txt")).write_text("odd\n", encoding="utf-8")
    git("add", "--", os.fsdecode(b"notes-\xff.txt"), cwd=work)
    git("commit", "-q", "-m", "an odd name", cwd=work)
    head = git("rev-parse", "HEAD", cwd=work)
    git("checkout", "-q", "--detach", case.merge + "^1", cwd=work)
    git("merge", "-q", "--no-ff", "--no-edit", head, cwd=work)
    merge = git("rev-parse", "HEAD", cwd=work)
    git(
        "push",
        "-q",
        str(case.server / f"{REPOSITORY}.git"),
        f"+{merge}:{MERGE_REF}",
        cwd=work,
    )
    done = run_the_job(case, HEAD_SHA=head)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"base checks: nothing in scope changed, so nothing was compared at {merge}"
    ]


WRONG = {
    "PR_NUMBER": "PR_NUMBER is not a pull request's number",
    "HEAD_SHA": "HEAD_SHA is not a full commit id",
    "GITHUB_REPOSITORY": "GITHUB_REPOSITORY is not an owner and a name",
    "GITHUB_SERVER_URL": "GITHUB_SERVER_URL is not set",
}


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("PR_NUMBER", "7; rm -rf /"),
        ("PR_NUMBER", ""),
        ("HEAD_SHA", "--output=x"),
        ("GITHUB_REPOSITORY", "owner/repo/../other"),
        ("GITHUB_REPOSITORY", "--upload-pack=x"),
        ("GITHUB_SERVER_URL", ""),
    ],
)
def test_an_event_value_of_another_form_stops_the_job(
    tmp_path: Path, run_the_job: RunJob, variable: str, value: str
) -> None:
    done = run_the_job(pull(tmp_path, {"README.md": "changed\n"}), **{variable: value})
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr == f"base checks: {WRONG[variable]}\n"


# The values that an event gives for a pull request to a repository on a server of its own.
EVENT = {
    "PR_NUMBER": NUMBER,
    "HEAD_SHA": "1" * 40,
    "GITHUB_REPOSITORY": REPOSITORY,
    "GITHUB_SERVER_URL": "https://github.example/X/",
}


def test_the_event_s_values_give_the_number_the_head_and_the_remote() -> None:
    remote = f"https://github.example/X/{REPOSITORY}.git"
    assert base_checks.given(EVENT) == (NUMBER, "1" * 40, remote)


@pytest.mark.parametrize("variable", list(WRONG))
def test_a_value_that_the_event_does_not_give_is_named(variable: str) -> None:
    given = {name: value for name, value in EVENT.items() if name != variable}
    assert base_checks.given(given) == WRONG[variable]


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("PR_NUMBER", "07"),
        ("HEAD_SHA", "1" * 39),
        ("GITHUB_REPOSITORY", "owner/.."),
        ("GITHUB_SERVER_URL", "/"),
    ],
)
def test_a_value_that_comes_close_to_its_form_is_named(variable: str, value: str) -> None:
    assert base_checks.given({**EVENT, variable: value}) == WRONG[variable]
