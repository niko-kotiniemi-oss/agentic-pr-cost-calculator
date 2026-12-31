"""Tests of the job that runs the base commit's own checks over a pull request (R299, R317).

The job runs `scripts/base_checks.py` from the base branch's checkout. It fetches the merge
commit that GitHub tests, checks that it merges the pull request's head, and runs the base's
own vendor check over that commit's tree where the pull request changes `vendor/`, and its own
pin check over the commit's workflows where it changes `.github/workflows/`, saying in its log
what it compared or that nothing in scope changed. These tests run the real script in a
repository of their own, against a local remote that stands in for GitHub, with stubs in the
base's place of the sync script and the pin check that say which copy ran: never the network.
They run it in a process of its own, as the job does, and in their own, where mutmut's mutants
of it are on (R330).
"""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from types import ModuleType

import base_checks
import pytest
import yaml
from coverage_copies import measured
from test_repository import tracked_files
from test_vendor_sync import git, isolated

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "base_checks.py"
NUMBER = "7"
REPOSITORY = "owner/repo"
MERGE_REF = f"refs/pull/{NUMBER}/merge"
MARKETPLACE = ".claude-plugin/marketplace.json"
# What the job says of a merge commit that it cannot fetch from an address, before git's words.
CANNOT_FETCH = (
    f"base checks: cannot fetch {MERGE_REF}, the merge commit of pull request {NUMBER}, from {{}}:"
    " GitHub has not made it yet, or cannot, as where it conflicts with its base: "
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
# The base's copy of the pin check, which does the same with the file `pin-status`.
BASE_PINS = """\
import sys
from pathlib import Path
print("the base's pin check ran with", *sys.argv[1:], flush=True)
sys.exit(int((Path(__file__).parent / "pin-status").read_text(encoding="utf-8")))
"""
PR_PINS = """\
print("the pull request's pin check ran")
"""
WORKFLOW = ".github/workflows/ci.yml"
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


def commit_files(work: Path, files: Mapping[str, str | None], message: str) -> str:
    """A commit of these files, each with its text, or taken away where it has none."""
    for path, text in files.items():
        if text is None:
            git("rm", "-q", "--", path, cwd=work)
            continue
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_text(text, encoding="utf-8")
        git("add", "--", path, cwd=work)
    git("commit", "-q", "--allow-empty", "-m", message, cwd=work)
    return git("rev-parse", "HEAD", cwd=work)


def pull(
    tmp_path: Path,
    changes: Mapping[str, str | None],
    merge_ref: bool = True,
    earlier: Sequence[dict[str, str]] = (),
    base_extra: Mapping[str, str] | None = None,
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
        "scripts/pinned_actions.py": BASE_PINS,
        "scripts/pin-status": "0\n",
        WORKFLOW: "on: push\n",
        "vendor/superpowers/LICENSE": "as released\n",
        "README.md": "a readme\n",
        **(base_extra or {}),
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
    given = isolated()  # Read from the environment that the next lines empty.
    for name in list(os.environ):
        monkeypatch.delenv(name)
    for name, value in given.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(base_checks, "ROOT", case.base.resolve())
    monkeypatch.chdir(case.base.parent)
    return base_checks


RunJob = Callable[..., subprocess.CompletedProcess[str]]


@pytest.fixture(params=["as the job", "in this process"])
def run_the_job(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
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
        module = loaded(case, monkeypatch)
        if one_log:
            os.dup2(1, 2)
        # As the job's process writes: its output once it is flushed, and its errors by lines.
        with (
            open(os.dup(1), "w") as out,
            open(os.dup(2), "w", buffering=1) as err,
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            status = module.main(values, delays=())
        return subprocess.CompletedProcess([], status, *capfd.readouterr())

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


@pytest.mark.parametrize(
    "changes",
    [
        {"vendor/superpowers/LICENSE": "edited\n"},
        {"vendor/README.md": "beside the copy\n"},
        {"vendor/superpowers/LICENSE": None, "docs/LICENSE": "as released\n"},
    ],
)
def test_a_pull_request_that_changes_the_vendored_folder_runs_the_base_s_check(
    tmp_path: Path, run_the_job: RunJob, changes: dict[str, str | None]
) -> None:
    case = pull(tmp_path, changes)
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


@pytest.mark.parametrize(
    "changes",
    [
        {WORKFLOW: "on: pull_request\n"},
        {".github/workflows/new.yml": "on: push\n"},
        {WORKFLOW: None},
    ],
)
def test_a_pull_request_that_changes_a_workflow_runs_the_base_s_pin_check(
    tmp_path: Path, run_the_job: RunJob, changes: dict[str, str | None]
) -> None:
    case = pull(tmp_path, changes)
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"the base's pin check ran with --commit {case.merge}",
        f"base checks: ran the base's pin check over {case.merge}, which exited 0",
    ]


@pytest.mark.parametrize("status", [1, 2])
def test_a_pull_request_whose_pins_the_base_refuses_fails(
    tmp_path: Path, run_the_job: RunJob, status: int
) -> None:
    case = pull(tmp_path, {WORKFLOW: "on: pull_request\n"})
    (case.base / "scripts" / "pin-status").write_text(f"{status}\n", encoding="utf-8")
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (1, "")
    assert said(done) == [
        f"the base's pin check ran with --commit {case.merge}",
        f"base checks: ran the base's pin check over {case.merge}, which exited {status}",
    ]


def test_a_pull_request_that_weakens_the_pin_check_and_changes_a_workflow_runs_the_base_s(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    case = pull(tmp_path, {"scripts/pinned_actions.py": PR_PINS, WORKFLOW: "on: pull_request\n"})
    (case.base / "scripts" / "pin-status").write_text("1\n", encoding="utf-8")
    done = run_the_job(case)
    assert done.returncode == 1
    assert "the base's pin check ran" in done.stdout
    assert "the pull request's pin check ran" not in done.stdout


def test_a_change_beside_the_workflows_runs_no_pin_check(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    case = pull(tmp_path, {".github/dependabot.yml": "version: 2\n", ".github/workflowsx": "x\n"})
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"base checks: nothing in scope changed, so nothing was compared at {case.merge}"
    ]


@pytest.mark.parametrize(("mode", "path"), [(LINK, ".github"), (LINK, ".github/workflows")])
def test_a_link_in_the_workflows_place_runs_the_pin_check(
    tmp_path: Path, run_the_job: RunJob, mode: str, path: str
) -> None:
    case = pull(tmp_path, {"README.md": "changed\n"})
    bare = case.server / f"{REPOSITORY}.git"
    git("read-tree", case.merge, cwd=bare)
    git("rm", "-q", "-r", "--cached", "--", ".github", cwd=bare)
    tree = git("write-tree", cwd=bare)
    parents = ("-p", f"{case.merge}^1", "-p", case.head)
    merge = git("commit-tree", *parents, "-m", "the merge commit", tree, cwd=bare)
    git("update-ref", MERGE_REF, merge, cwd=bare)
    case = with_entry(replace(case, merge=merge), mode, path)
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"the base's pin check ran with --commit {case.merge}",
        f"base checks: ran the base's pin check over {case.merge}, which exited 0",
    ]


@pytest.mark.parametrize(("vendor", "pins", "status"), [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)])
def test_a_pull_request_that_changes_both_runs_both_and_fails_where_either_fails(
    tmp_path: Path, run_the_job: RunJob, vendor: int, pins: int, status: int
) -> None:
    case = pull(tmp_path, {"vendor/superpowers/LICENSE": "edited\n", WORKFLOW: "on: x\n"})
    (case.base / "scripts" / "status").write_text(f"{vendor}\n", encoding="utf-8")
    (case.base / "scripts" / "pin-status").write_text(f"{pins}\n", encoding="utf-8")
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (status, "")
    assert said(done) == [
        f"the base's sync ran with --check-commit {case.merge}",
        f"base checks: ran the base's vendor check over {case.merge}, which exited {vendor}",
        f"the base's pin check ran with --commit {case.merge}",
        f"base checks: ran the base's pin check over {case.merge}, which exited {pins}",
    ]


def test_the_job_runs_the_real_pin_check_over_the_merge_commit(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    """The base's own pin check reads the merge commit's workflows from git's objects: one
    whose action is pinned by no full commit fails without the network."""
    case = pull(
        tmp_path, {WORKFLOW: "jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v1\n"}
    )
    real = (ROOT / "scripts" / "pinned_actions.py").read_text(encoding="utf-8")
    (case.base / "scripts" / "pinned_actions.py").write_text(real, encoding="utf-8")
    done = run_the_job(case, one_log=True)
    assert done.returncode == 1
    assert said(done) == [
        "pinned_actions: ci.yml:4: uses actions/checkout@v1, which is not pinned to a full commit",
        f"base checks: ran the base's pin check over {case.merge}, which exited 1",
    ]


def test_a_pull_request_that_changes_the_root_marketplace_file_says_what_the_base_holds(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    done = run_the_job(pull(tmp_path, {MARKETPLACE: "{}\n"}))
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [NO_MARKETPLACE_CHECK]


@pytest.mark.parametrize(
    ("mode", "path"), [(LINK, ".claude-plugin"), (FILE, f"{MARKETPLACE}/notes.md")]
)
def test_a_link_or_a_folder_in_the_root_marketplace_file_s_place_is_in_scope(
    tmp_path: Path, run_the_job: RunJob, mode: str, path: str
) -> None:
    done = run_the_job(with_entry(pull(tmp_path, {"README.md": "changed\n"}), mode, path))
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
    address = f"--upload-pack=x/{REPOSITORY}.git"
    assert module.main(environ(case, GITHUB_SERVER_URL="--upload-pack=x"), delays=()) == 1
    assert capsys.readouterr().err == CANNOT_FETCH.format(address) + refused(case, address)


def test_the_changed_paths_are_each_file_s_own_and_both_of_one_that_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    changes = {"vendor/superpowers/LICENSE": None, "docs/LICENSE": "as released\n"}
    case = pull(tmp_path, changes)
    monkeypatch.setattr(base_checks, "ROOT", case.server / f"{REPOSITORY}.git")
    assert base_checks.changes(case.merge) == ["docs/LICENSE", "vendor/superpowers/LICENSE"]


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
    assert module.main(environ(case, HEAD_SHA="1" * 40), sleep=waits.append) == 1
    assert waits == [5.0, 10.0, 20.0]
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


def refused(case: Pull, address: str) -> str:
    """What git itself says, in the words of the git that runs, where it cannot fetch the merge
    commit from this address, which it is given where it can read no option."""
    fetch = ["git", "fetch", "--end-of-options", address, MERGE_REF]
    done = subprocess.run(fetch, cwd=case.base, capture_output=True, text=True, env=isolated())
    assert done.returncode != 0 and done.stderr, "git refused nothing"
    return done.stderr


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
    address = f"{case.server.as_uri()}/{REPOSITORY}.git"
    assert done.err == CANNOT_FETCH.format(address) + refused(case, address)
    assert "nothing in scope changed" not in done.out


def test_a_fetch_that_fails_with_no_word_of_why_is_named_by_git_s_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    silent = subprocess.CompletedProcess(["git", "fetch"], 3, "", "")
    monkeypatch.setattr(base_checks, "git", lambda *options, names: silent)
    waits: list[float] = []
    fetched = base_checks.fetch_merge(NUMBER, "1" * 40, "a remote", (), waits.append)
    assert f"base checks: {fetched}" == f"{CANNOT_FETCH.format('a remote')}git exited 3"
    assert waits == []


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
    # As the merge commit of an earlier head, from which the new one does not come.
    earlier = git("commit-tree", "-m", "earlier", f"{case.merge}^{{tree}}", cwd=bare)
    git("update-ref", MERGE_REF, earlier, cwd=bare)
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

    def cannot_list(*options: str, names: Sequence[str]) -> subprocess.CompletedProcess[str]:
        if options[0] == "diff-tree":
            return subprocess.CompletedProcess(["git", *options], 128, "", "fatal: planted\n")
        done: subprocess.CompletedProcess[str] = real(*options, names=names)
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


def misspelt(path: str) -> str:
    """What the job says of a path that it refuses."""
    return (
        f"base checks: the pull request changes {path!r}, which holds what lets Windows or macOS"
        " write it as another path, or which only the case of its letters keeps out of what this"
        " job checks\n"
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
    assert done.stderr == misspelt(path)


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
    assert done.stderr == misspelt(path)


@pytest.mark.parametrize(
    "path",
    [
        "vendor\\superpowers\\hooks\\run-hook.cmd",
        "docs\\..\\vendor\\README.md",
        ".claude-plugin/marketplace.json::$DATA",
        ".claude-plugin/ marketplace.json",
        "docs/notes~1.md",
        os.fsdecode(b"notes-\xff.txt"),
    ],
)
def test_a_path_that_windows_or_macos_could_write_as_another_fails(
    tmp_path: Path, run_the_job: RunJob, path: str
) -> None:
    done = run_the_job(with_entry(pull(tmp_path, {"README.md": "changed\n"}), FILE, path))
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == misspelt(path)


def test_a_submodule_that_the_base_has_git_ignore_is_seen(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    case = with_entry(pull(tmp_path, {"README.md": "changed\n"}), SUBMODULE, "Vendor")
    ignored = '[submodule "Vendor"]\n\tpath = Vendor\n\turl = ./Vendor\n\tignore = all\n'
    (case.base / ".gitmodules").write_text(ignored, encoding="utf-8")
    done = run_the_job(case)
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == misspelt("Vendor")


@pytest.mark.parametrize(
    ("path", "wrong"),
    [
        ("vendor/superpowers/LICENSE", False),
        # Within the copy, the base's vendor check reads each name.
        ("vendor/superpowers/Hooks/run.cmd", False),
        # As where a pull request puts a file, a link or a submodule in a folder's place.
        ("vendor/superpowers", False),
        ("vendor/Superpowers", True),
        ("vendor", False),
        ("Vendor", True),
        ("vendor/README.md", False),
        ("Vendor/README.md", True),
        (".claude-plugin", False),
        (".Claude-Plugin", True),
        (".claude-plugin/marketplace.json", False),
        (".claude-plugin/marketplace.JSON", True),
        (".claude-plugin/marketplace.json/notes.md", False),
        (".claude-plugin/Marketplace.json/notes.md", True),
        (".claude-plugin/Other.json", False),
        ("docs/Vendor/notes.md", False),
        ("Vendors/README.md", False),
        # Of the characters beyond printable ASCII, macOS leaves some out, such as the
        # zero-width non-joiner, and reads others as the same letter, such as the long s.
        ("docs/notes" + chr(0x200C) + ".md", True),
        ("vendor/" + chr(0x17F) + "uperpowers/LICENSE", True),
        ("docs/notes" + chr(0x7F), True),
        ("docs/notes" + chr(0x1F), True),
        ("docs/notes~", True),
        ("docs/notes:", True),
        ("docs/notes\\", True),
        ("docs/notes.", True),
        ("docs./notes", True),
        # Windows drops a space at the end of a name and, by a page of Microsoft's, at its start.
        ("docs/notes ", True),
        ("docs/ notes", True),
        (" docs/notes", True),
        ("docs/a note", True),
        (".docs/a.note.of.mine", False),
        # Every other character of printable ASCII can stand in a name.
        ("docs/!\"#$%&'()*+,-.09;<=>?@AZ[]^_`az{|}", False),
    ],
)
def test_a_path_is_misspelt_where_windows_or_macos_could_write_it_as_another(
    path: str, wrong: bool
) -> None:
    assert base_checks.misspelt(path) is wrong


def test_no_path_that_this_repository_tracks_is_misspelt() -> None:
    """A pull request that changed one, were it to take it away, could not pass."""
    paths = tracked_files()
    assert paths
    assert [path for path in paths if base_checks.misspelt(path)] == []


WRONG = {
    "PR_NUMBER": "PR_NUMBER is not a pull request's number",
    "HEAD_SHA": "HEAD_SHA is not a full commit id",
    "GITHUB_REPOSITORY": "GITHUB_REPOSITORY is not an owner and a name",
    "GITHUB_SERVER_URL": "GITHUB_SERVER_URL is not set",
}


def test_an_event_value_of_another_form_stops_the_job(tmp_path: Path, run_the_job: RunJob) -> None:
    done = run_the_job(pull(tmp_path, {"README.md": "changed\n"}), PR_NUMBER="7; rm -rf /")
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr == f"base checks: {WRONG['PR_NUMBER']}\n"


# The values that an event gives for a pull request to a repository on a server of its own.
EVENT = {
    "PR_NUMBER": NUMBER,
    "HEAD_SHA": "1" * 40,
    "GITHUB_REPOSITORY": REPOSITORY,
    "GITHUB_SERVER_URL": "https://github.example/X/",
}


@pytest.mark.parametrize("number", [NUMBER, "1234567890"])
@pytest.mark.parametrize("head", ["1" * 40, "a" * 64])
def test_the_event_s_values_give_the_number_the_head_and_the_remote(number: str, head: str) -> None:
    remote = f"https://github.example/X/{REPOSITORY}.git"
    given = base_checks.given({**EVENT, "PR_NUMBER": number, "HEAD_SHA": head})
    assert given == (number, head, remote)


def test_each_run_turns_workflow_commands_on_again_with_a_token_of_its_own(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(base_checks, "checks", lambda *given: 0)
    last_lines = set()
    for _ in range(2):
        assert base_checks.main(EVENT) == 0
        last_lines.add(capsys.readouterr().out.splitlines()[-1])
    assert len(last_lines) == 2, last_lines


@pytest.mark.parametrize("variable", list(WRONG))
def test_a_value_that_the_event_does_not_give_is_named(variable: str) -> None:
    given = {name: value for name, value in EVENT.items() if name != variable}
    assert base_checks.given(given) == WRONG[variable]


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("PR_NUMBER", ""),
        ("PR_NUMBER", "07"),
        ("PR_NUMBER", "12345678901"),
        ("HEAD_SHA", "--output=x"),
        ("HEAD_SHA", "1" * 39),
        ("HEAD_SHA", "1" * 41),
        ("HEAD_SHA", "A" * 40),
        ("GITHUB_REPOSITORY", "--upload-pack=x"),
        ("GITHUB_REPOSITORY", "owner/.."),
        ("GITHUB_REPOSITORY", "owner/repo/../other"),
        ("GITHUB_SERVER_URL", ""),
        ("GITHUB_SERVER_URL", "/"),
    ],
)
def test_a_value_of_another_form_is_named(variable: str, value: str) -> None:
    assert base_checks.given({**EVENT, variable: value}) == WRONG[variable]


# R345: a change to how a change is reviewed comes alone, or with its tests and records.

BRIEF = ".claude/skills/review-brief/SKILL.md"
REVIEWER = ".claude/agents/reviewer.md"
GUARD = "scripts/reviewer_guard.py"
OPENSPEC = ".claude/skills/openspec"
# As OpenSpec writes one: each key plain at the left, and the metadata's own below it, a `name`
# among them that names no skill.
GENERATED = "---\nname: openspec\ndescription: x\nmetadata:\n  name: x\n---\n"
ITS_OWN = {
    "tests/test_reviewer_definition.py": "x\n",
    "tests/test_reviewer_guard.py": "x\n",
    "tests/test_reviews.py": "x\n",
    "tests/test_context_files.py": "x\n",
    "docs/decisions/DR-999-x.md": "x\n",
    "docs/threat-model.md": "x\n",
    "docs/assumptions/claude-code.md": "x\n",
    "docs/risk-register.md": "x\n",
    "docs/requirements.md": "x\n",
    "docs/features/project-standards.md": "x\n",
    "openspec/changes/a/tasks.md": "x\n",
    "openspec/changes/a/design.md": "x\n",
    "openspec/changes/a/proposal.md": "x\n",
    "openspec/changes/a/specs/project-standards/spec.md": "x\n",
    "openspec/specs/project-standards/spec.md": "x\n",
    "openspec/changes/a/.openspec.yaml": "x\n",
    "openspec/changes/archive/2026-12-30-a/proposal.md": "x\n",
    "openspec/changes/archive/2026-12-30-a/design.md": "x\n",
    "openspec/changes/archive/2026-12-30-a/tasks.md": "x\n",
    "openspec/changes/archive/2026-12-30-a/.openspec.yaml": "x\n",
    "openspec/changes/archive/2026-12-30-a/specs/project-standards/spec.md": "x\n",
    "docs/how-it-works.md": "x\n",
    "docs/roadmap.md": "x\n",
    "docs/backlog/B-999-x.md": "x\n",
    "CONTRIBUTING.md": "x\n",
    "CHANGELOG.md": "x\n",
}


def not_alone(review: Sequence[str], others: Sequence[str]) -> str:
    return (
        f"base checks: the pull request changes {', '.join(review)}, which steer how a change is"
        f" reviewed, together with {', '.join(others)}: a change to them comes alone, or with their"
        " tests and records (R345)\n"
    )


@pytest.mark.parametrize(
    "changes",
    [
        {REVIEWER: "x\n", "docs/assumptions/.claude/skills/x/SKILL.md": "x\n"},
        {"docs/x/.claude/skills/code-review/SKILL.md": "x\n", "scripts/x.py": "x\n"},
        {"docs/x/.claude/commands/verify.md": "x\n"},
        # Right below the top's first folder, and holding the file itself (mutants 42 and 44).
        {"docs/.claude/verify.md": "x\n"},
        # A last part so named, and one that only its case keeps apart (L04).
        {"docs/.claude": "x\n", "scripts/x.py": "x\n"},
        {"docs/.Claude/verify.md": "x\n"},
    ],
)
def test_a_pull_request_with_a_claude_folder_below_the_top_fails(
    tmp_path: Path, run_the_job: RunJob, changes: dict[str, str | None]
) -> None:
    # K04: Claude Code finds skills in a `.claude` folder below the top, which R345 holds.
    case = pull(tmp_path, changes, base_extra={BRIEF: "as on main\n"})
    done = run_the_job(case)
    nested = next(path for path in changes if ".claude" in path.lower().split("/")[1:])
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == (
        f"base checks: the pull request changes {nested}, in a `.claude` folder below the top,"
        " where Claude Code finds the skills that a reviewer loads (R345)\n"
    )


@pytest.mark.parametrize(
    ("changes", "review", "others"),
    [
        ({BRIEF: "weakened\n", "README.md": "changed\n"}, [BRIEF], ["README.md"]),
        ({REVIEWER: "weakened\n", "scripts/x.py": "x\n"}, [REVIEWER], ["scripts/x.py"]),
        # The program that judges a reviewer's calls steers a review as its definition does.
        ({GUARD: "weakened\n", "scripts/x.py": "x\n"}, [GUARD], ["scripts/x.py"]),
        ({BRIEF: "a\n", REVIEWER: "b\n", "docs/a.md": "c\n"}, [REVIEWER, BRIEF], ["docs/a.md"]),
        ({BRIEF: None, "README.md": "changed\n"}, [BRIEF], ["README.md"]),
        (
            {".claude/agents/helper.md": "name: reviewer\n", "scripts/x.py": "x\n"},
            [".claude/agents/helper.md"],
            ["scripts/x.py"],
        ),
        (
            {".claude/skills/review-brief/notes.md": "x\n", "README.md": "x\n"},
            [".claude/skills/review-brief/notes.md"],
            ["README.md"],
        ),
        (
            {REVIEWER: "x\n", "tests/test_other.py": "x\n", "CLAUDE.md": "x\n"},
            [REVIEWER],
            ["CLAUDE.md", "tests/test_other.py"],
        ),
        ({BRIEF: "x\n", "docs/patterns.md": "x\n"}, [BRIEF], ["docs/patterns.md"]),
        (
            {REVIEWER: "x\n", "openspec/specs/ledger/spec.md": "x\n"},
            [REVIEWER],
            ["openspec/specs/ledger/spec.md"],
        ),
        (
            {REVIEWER: "x\n", "openspec/changes/a/specs/ledger/spec.md": "x\n"},
            [REVIEWER],
            ["openspec/changes/a/specs/ledger/spec.md"],
        ),
        (
            {REVIEWER: "x\n", "openspec/changes/a/notes.md": "x\n"},
            [REVIEWER],
            ["openspec/changes/a/notes.md"],
        ),
        # A path below one of a file's name is no file of the list (F29).
        ({REVIEWER: "x\n", "CHANGELOG.md/run.py": "x\n"}, [REVIEWER], ["CHANGELOG.md/run.py"]),
        (
            {REVIEWER: "x\n", "tests/test_reviews.py/conftest.py": "x\n"},
            [REVIEWER],
            ["tests/test_reviews.py/conftest.py"],
        ),
        # Nor is a path that only leads to a folder of the list, or begins with its name.
        ({REVIEWER: "x\n", "docs/decisionsX.md": "x\n"}, [REVIEWER], ["docs/decisionsX.md"]),
        (
            {REVIEWER: "x\n", "openspec/changes/archive/a/specs/ledger/spec.md": "x\n"},
            [REVIEWER],
            ["openspec/changes/archive/a/specs/ledger/spec.md"],
        ),
        (
            {REVIEWER: "x\n", "openspec/changes/a/b/proposal.md": "x\n"},
            [REVIEWER],
            ["openspec/changes/a/b/proposal.md"],
        ),
        # A folder of the list admits only a page in it, and a spec folder only its spec,
        # so that a file that steers cannot come in under one (H28).
        (
            {REVIEWER: "x\n", "docs/assumptions/.mcp.json": "x\n"},
            [REVIEWER],
            ["docs/assumptions/.mcp.json"],
        ),
        ({REVIEWER: "x\n", "docs/decisions/a/x.md": "x\n"}, [REVIEWER], ["docs/decisions/a/x.md"]),
        ({REVIEWER: "x\n", "docs/backlog/.x.md": "x\n"}, [REVIEWER], ["docs/backlog/.x.md"]),
        # A page named as a context file is no page of the list (J12).
        (
            {REVIEWER: "x\n", "docs/assumptions/CLAUDE.md": "x\n"},
            [REVIEWER],
            ["docs/assumptions/CLAUDE.md"],
        ),
        (
            {REVIEWER: "x\n", "docs/backlog/AGENTS.md": "x\n"},
            [REVIEWER],
            ["docs/backlog/AGENTS.md"],
        ),
        (
            {REVIEWER: "x\n", "docs/decisions/GEMINI.md": "x\n"},
            [REVIEWER],
            ["docs/decisions/GEMINI.md"],
        ),
        # A skill may name itself as a review's in more ways than one, in a file spelt otherwise
        # and with files of its own, so each file of a skill counts, whatever it holds (L05, M01).
        (
            {".claude/skills/other/SKILL.md": "---\nname: other\n---\n", "scripts/x.py": "x\n"},
            [".claude/skills/other/SKILL.md"],
            ["scripts/x.py"],
        ),
        (
            {".claude/skills/other/run.sh": "x\n", "scripts/x.py": "x\n"},
            [".claude/skills/other/run.sh"],
            ["scripts/x.py"],
        ),
        (
            {".claude/skills/OpenSpec/SKILL.md": GENERATED, "scripts/x.py": "x\n"},
            [".claude/skills/OpenSpec/SKILL.md"],
            ["scripts/x.py"],
        ),
        # A command of the same name, or a skill in a folder below, is a skill too (K04).
        (
            {".claude/commands/code-review.md": "x\n", "scripts/x.py": "x\n"},
            [".claude/commands/code-review.md"],
            ["scripts/x.py"],
        ),
        # The skills that a guarded reviewer loads steer it as the brief does (J11).
        (
            {".claude/skills/code-review/SKILL.md": "x\n", "scripts/x.py": "x\n"},
            [".claude/skills/code-review/SKILL.md"],
            ["scripts/x.py"],
        ),
        (
            {".claude/skills/verify/SKILL.md": "x\n", "scripts/x.py": "x\n"},
            [".claude/skills/verify/SKILL.md"],
            ["scripts/x.py"],
        ),
        (
            {".claude/skills/simplify/SKILL.md": "x\n", "scripts/x.py": "x\n"},
            [".claude/skills/simplify/SKILL.md"],
            ["scripts/x.py"],
        ),
        (
            {".claude/skills/security-review/SKILL.md": "x\n", "scripts/x.py": "x\n"},
            [".claude/skills/security-review/SKILL.md"],
            ["scripts/x.py"],
        ),
        (
            {REVIEWER: "x\n", "openspec/specs/project-standards/CLAUDE.md": "x\n"},
            [REVIEWER],
            ["openspec/specs/project-standards/CLAUDE.md"],
        ),
        (
            {REVIEWER: "x\n", "openspec/changes/a/specs/project-standards/x/spec.md": "x\n"},
            [REVIEWER],
            ["openspec/changes/a/specs/project-standards/x/spec.md"],
        ),
    ],
)
def test_a_pull_request_that_changes_the_brief_or_the_definition_with_anything_else_fails(
    tmp_path: Path,
    run_the_job: RunJob,
    changes: dict[str, str | None],
    review: list[str],
    others: list[str],
) -> None:
    case = pull(tmp_path, changes, base_extra={BRIEF: "as on main\n"})
    done = run_the_job(case)
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == not_alone(review, others)


@pytest.mark.parametrize(
    "changes",
    [
        {f"{OPENSPEC}/SKILL.md": GENERATED + "refreshed\n"},
        {f"{OPENSPEC}/references/answers.md": "refreshed\n"},
        # What the body says is no front matter.
        {f"{OPENSPEC}/SKILL.md": GENERATED + "\nname: code-review\n\n---\n"},
        # A new version of OpenSpec may write a skill more, or one fewer.
        {".claude/skills/openspec-new/SKILL.md": "---\nname: openspec-new\n---\n"},
        {f"{OPENSPEC}/SKILL.md": None, f"{OPENSPEC}/references/answers.md": None},
    ],
)
def test_a_pull_request_that_refreshes_the_skills_that_openspec_writes_passes(
    tmp_path: Path, run_the_job: RunJob, changes: dict[str, str | None]
) -> None:
    base = {f"{OPENSPEC}/SKILL.md": GENERATED, f"{OPENSPEC}/references/answers.md": "x\n"}
    case = pull(tmp_path, {**changes, "package.json": "x\n"}, base_extra=base)
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"base checks: nothing in scope changed, so nothing was compared at {case.merge}"
    ]


def test_a_pull_request_that_changes_every_skill_of_openspecs_here_passes(
    tmp_path: Path, run_the_job: RunJob
) -> None:
    # Q03: the form of the front matter is held by the skills that OpenSpec did write.
    changes = {
        path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8")
        for path in ROOT.glob(".claude/skills/openspec*/SKILL.md")
    }
    assert f"{OPENSPEC}/SKILL.md" in changes
    done = run_the_job(pull(tmp_path, {**changes, "package.json": "x\n"}))
    assert (done.returncode, done.stderr) == (0, "")


@pytest.mark.parametrize(
    ("path", "text"),
    [
        (f"{OPENSPEC}/SKILL.md", "---\nname: code-review\n---\n"),
        (f"{OPENSPEC}/SKILL.md", '---\nname: "openspec"\n---\n'),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec-x\n---\n"),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\nname: code-review\n---\n"),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\nname : code-review\n---\n"),
        # A second name in a spelling that is no plain key, after the first and before it (N03).
        (f"{OPENSPEC}/SKILL.md", '---\nname: openspec\n"name": code-review\n---\n'),
        (f"{OPENSPEC}/SKILL.md", '---\n"name": code-review\nname: openspec\n---\n'),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\n? name\n: code-review\n---\n"),
        # A name that only a reader of YAML finds: keys below a space, with OpenSpec's name in a
        # quoted value, and one after a line's end that is no line feed (P01).
        (f"{OPENSPEC}/SKILL.md", '---\n name: code-review\n x: "\nname: openspec\n y"\n---\n'),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\nx: y\u2028name: code-review\n---\n"),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\nx: y\x85name: code-review\n---\n"),
        # A name that is not the first key, or that goes on below its line.
        (f"{OPENSPEC}/SKILL.md", "---\ndescription: x\nname: openspec\n---\n"),
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\n code-review\n---\n"),
        # A line that is no key at all, since no space follows its colon.
        (f"{OPENSPEC}/SKILL.md", "---\nname: openspec\nx:y\n---\n"),
        (f"{OPENSPEC}/SKILL.md", "no front matter\n"),
        (f"{OPENSPEC}/SKILL.md", "no front matter\nname: openspec\n"),
        # A second skill's file beside the folder's own, or in a folder below it (Q02).
        (f"{OPENSPEC}/skill.md", "---\nname: code-review\n---\n"),
        (f"{OPENSPEC}/code-review/SKILL.md", "---\nname: code-review\n---\n"),
        # The file that names the skill is gone, and another of its files stays.
        (f"{OPENSPEC}/SKILL.md", None),
        # A folder that OpenSpec may write, with no `SKILL.md`, or one spelt otherwise.
        (".claude/skills/openspec-x/skill.md", "---\nname: openspec-x\n---\n"),
    ],
)
def test_a_skill_in_a_folder_of_openspecs_under_another_name_counts_as_a_reviewers(
    tmp_path: Path, run_the_job: RunJob, path: str, text: str | None
) -> None:
    base = {f"{OPENSPEC}/SKILL.md": GENERATED, f"{OPENSPEC}/references/answers.md": "x\n"}
    done = run_the_job(pull(tmp_path, {path: text, "package.json": "x\n"}, base_extra=base))
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == not_alone([path], ["package.json"])


# Parts of a front matter. The plain ones stand in some that the check passes. Each of the others
# spells another name in a way that YAML takes, or puts one, or hides OpenSpec's own, where a
# reader by lines does not look.
PLAIN_PARTS = ("name: openspec", "description: x", "description:", "description: >-", " x")
OTHER_PARTS = (
    "name: code-review",
    "name:\n code-review",
    "name : code-review",
    '"name": code-review',
    "'name': code-review",
    '"\\x6eame": code-review',
    "? name\n: code-review",
    "&k name: code-review",
    "!!str name: code-review",
    "description: &k name\n*k : code-review",
    ' name: code-review\n description: "x',
    ' x"',
    'description: x\n x"',
    "description: x\rname: code-review",
    "description: x\x85name: code-review",
    "description: x\u2028name: code-review",
    "description: x\u2029name: code-review",
    # Dashes that do not end a front matter: with more on their line, and after a space.
    "---x: y\nname: code-review",
    "description: >-\n ---\nname: code-review",
)


def names_in(front: str) -> list[str] | None:
    """What a reader of YAML finds under each key `name` of a front matter, or None where YAML
    does not let it be read. PyYAML's `compose` keeps a key given twice, which `safe_load`
    does not."""
    try:
        node = yaml.compose(front, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return None
    if not isinstance(node, yaml.MappingNode):
        return []
    return [str(value.value) for key, value in node.value if key.value == "name"]


def test_a_front_matter_that_passes_for_openspecs_gives_a_yaml_reader_its_name_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R345's check reads a front matter by a pattern, so PyYAML says what it must not pass
    over: of every one to three of the parts above, in any order, that passes and that PyYAML can
    read, it finds the folder's name and no other. One that PyYAML cannot read is set aside: the
    check passes some, such as one with another name on a line below a plain value. Three reviews
    of #142 in turn found by hand a name that a reader of YAML finds and the check of that day did
    not (#147)."""
    skill = f"{OPENSPEC}/SKILL.md"
    printed = {"ls-tree": f"{skill}\0"}

    def git_prints(*options: str, names: Sequence[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(options, 0, printed[options[0]], "")

    monkeypatch.setattr(base_checks, "git", git_prints)
    found = {
        parts: names_in("\n".join(parts))
        for count in (1, 2, 3)
        for parts in product((*PLAIN_PARTS, *OTHER_PARTS), repeat=count)
    }
    another = {parts for parts, names in found.items() if set(names or ()) - {"openspec"}}
    wrong, passed, needed = [], set(), set()
    for parts, names in found.items():
        front = "\n".join(parts)
        printed["show"] = f"---\n{front}\n---\n"
        if names is not None and base_checks.generated("merge", skill):
            passed |= set(parts)
            if names != ["openspec"]:
                wrong.append((front, names))
        if parts in another and "name: openspec" in parts:
            needed |= {
                part
                for at, part in enumerate(parts)
                if another.isdisjoint((*parts[:at], x, *parts[at + 1 :]) for x in PLAIN_PARTS)
            }
    assert wrong == []
    assert passed >= set(PLAIN_PARTS)
    # Each other part gives another name in a text that holds the plain name too, where no plain
    # part in its place does.
    assert needed >= set(OTHER_PARTS)


@pytest.mark.parametrize(
    "changes",
    [
        {BRIEF: "changed\n"},
        {REVIEWER: "changed\n"},
        {GUARD: "changed\n"},
        {BRIEF: "a\n", REVIEWER: "b\n", GUARD: "c\n"},
    ],
)
def test_a_pull_request_that_changes_only_the_brief_and_the_definition_passes(
    tmp_path: Path, run_the_job: RunJob, changes: dict[str, str]
) -> None:
    case = pull(tmp_path, changes)
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done) == [
        f"base checks: the pull request changes {', '.join(sorted(changes))}, which steer how a"
        " change is reviewed, and nothing else but their tests and records, as R345 asks",
        f"base checks: nothing else in scope changed, so nothing was compared at {case.merge}",
    ]


@pytest.mark.parametrize("mode", [LINK, SUBMODULE])
@pytest.mark.parametrize(
    "path",
    # The brief, the definition, a skill's file and folder, and one where OpenSpec's stand.
    [REVIEWER, BRIEF, GUARD, ".claude/skills/other", f"{OPENSPEC}/SKILL.md", OPENSPEC],
)
def test_a_pull_request_that_makes_the_brief_or_the_definition_a_link_fails(
    tmp_path: Path, run_the_job: RunJob, path: str, mode: str
) -> None:
    # H29: R345 read names alone, so a link in place of the file, with a loosened link test,
    # would let later pull requests change what it points at unseen.
    case = with_entry(pull(tmp_path, {path: "x\n"}), mode, path)
    done = run_the_job(case)
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == (
        f"base checks: the pull request makes {path} other than a plain file, and it steers how"
        " a change is reviewed (R345)\n"
    )


def test_the_lists_of_r345_hold_cases() -> None:
    # A test over an empty list is skipped, and the run still exits 0 (F18).
    assert ITS_OWN
    assert base_checks.ITS_OWN


def test_r345_admits_only_the_paths_that_dr_366_gives() -> None:
    # A path added to the script's list passes every other test here unseen (G37); DR-366
    # lists the same paths (H31).
    assert base_checks.ITS_OWN == (
        "tests/test_reviewer_definition.py",
        "tests/test_reviewer_guard.py",
        "tests/test_reviews.py",
        "tests/test_context_files.py",
        "docs/decisions/",
        "docs/threat-model.md",
        "docs/risk-register.md",
        "docs/assumptions/",
        "docs/requirements.md",
        "docs/features/project-standards.md",
        "docs/how-it-works.md",
        "docs/roadmap.md",
        "docs/backlog/",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
    )
    record = (SCRIPT.parents[1] / "docs/decisions").glob("DR-366-*.md")
    (text,) = [path.read_text(encoding="utf-8") for path in record]
    assert [own for own in base_checks.ITS_OWN if f"`{own}`" not in text] == []


@pytest.mark.parametrize("own", sorted(ITS_OWN))
def test_the_brief_or_the_definition_with_its_own_tests_and_records_passes(
    tmp_path: Path, run_the_job: RunJob, own: str
) -> None:
    case = pull(tmp_path, {REVIEWER: "fixed\n", own: ITS_OWN[own]})
    done = run_the_job(case)
    assert (done.returncode, done.stderr) == (0, "")
    assert said(done)[0] == (
        f"base checks: the pull request changes {REVIEWER}, which steer how a change is"
        " reviewed, and nothing else but their tests and records, as R345 asks"
    )


@pytest.mark.parametrize(
    "path",
    [
        ".claude/Agents/reviewer.md",
        "scripts/Reviewer_Guard.py",
        ".Claude/skills/review-brief/SKILL.md",
        ".claude/skills/Review-Brief/SKILL.md",
        ".claude/skills/Simplify/SKILL.md",
        ".claude/skills/Security-Review/SKILL.md",
        ".claude/skills/Code-Review/SKILL.md",
        ".claude/skills/Verify/SKILL.md",
        ".claude/Commands/verify.md",
        ".Claude/skills/other/SKILL.md",
    ],
)
def test_a_path_that_differs_from_the_brief_or_the_definition_by_case_fails(
    tmp_path: Path, run_the_job: RunJob, path: str
) -> None:
    done = run_the_job(pull(tmp_path, {path: "planted\n"}))
    assert (done.returncode, said(done)) == (1, [])
    assert done.stderr == misspelt(path)
