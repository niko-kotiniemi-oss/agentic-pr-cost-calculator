"""Run the base commit's own checks over the merge commit that GitHub tests for a pull
request (R299, R317, DR-312).

The workflow of the base commit's checks runs this file from the base branch's checkout,
on `pull_request_target`, so that a pull request that changes a check together with what
it checks cannot change the check that judges it. It reads the pull request's tree only
from git's objects: it checks nothing out, runs nothing from that tree, and gives each
name to git after `--end-of-options`.

It fetches the merge commit that GitHub tests, fails where it cannot or where that commit
merges another head than the event's, and runs the base's own vendor check over the
commit's tree where the pull request changes `vendor/`. The base holds no marketplace
check until task 6.9 adds them, which the log says where the root marketplace file
changes. Either way, the log says what was compared, or that nothing in scope changed.

The event's values reach it only through the environment: `PR_NUMBER`, `HEAD_SHA`, and
GitHub's own `GITHUB_SERVER_URL` and `GITHUB_REPOSITORY`.

It reads each changed path as Windows or macOS writes it (R323), so that a path that
either could take for `vendor/`, the root marketplace file, or one that falls under or leads
to either, is in scope and, spelt otherwise, fails. GitHub's workflow commands stay off
while it runs, so that a path or a line of the pull request's tree in the log cannot act as
one.
"""

from __future__ import annotations

import os
import re
import secrets
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MERGE = "refs/base-checks/merge"
NUMBER = re.compile(r"[1-9][0-9]{0,9}")
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
VENDOR = "vendor"
COPY = "vendor/superpowers"
MARKETPLACE = ".claude-plugin/marketplace.json"
# The characters that macOS leaves out of a name, as git's own check of `.git` lists them,
# and a part in Windows' short form, such as `SUPERP~1`.
IGNORED = re.compile(
    "[" + "".join(map(chr, [*range(0x200C, 0x2010), *range(0x202A, 0x202F),
                            *range(0x206A, 0x2070), 0xFEFF])) + "]"
)  # fmt: skip
SHORT = re.compile(r"~[0-9]")
# How long to wait before each new fetch while GitHub's merge commit still merges an
# earlier head, as it can just after a push, since the event does not wait for it.
DELAYS = (5.0, 10.0, 20.0)


def git(*options: str, names: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """What git does on the base's checkout, given these options and, after their end, each
    name, so that it reads none of the names as an option."""
    # surrogateescape: a path that is not UTF-8 is read rather than stopping the job.
    return subprocess.run(
        ["git", "-C", str(ROOT), *options, "--end-of-options", *names],
        capture_output=True,
        errors="surrogateescape",
    )


def folded(path: str) -> str:
    """The path as Windows and macOS write it: each part in lower case, with no trailing
    dot or space and none of the characters that macOS leaves out."""
    return "/".join(IGNORED.sub("", part).rstrip(". ").casefold() for part in path.split("/"))


def alike(part: str, name: str) -> bool:
    """Whether a part of a path is this name, or in Windows' short form, which can stand for
    any."""
    return part == name or bool(SHORT.search(part))


def meets(path: str, checked: str) -> bool:
    """Whether a path is this checked one, falls under it or leads to it."""
    return all(map(alike, path.split("/"), checked.split("/")))


def misspelt(path: str) -> bool:
    """Whether Windows or macOS could take a path for a checked one, or for one that falls
    under or leads to it, though it is not spelt so, or holds a character that macOS leaves
    out or a part in Windows' short form."""
    fold = folded(path)
    odd = bool(IGNORED.search(path) or SHORT.search(path))
    return any(
        meets(fold, checked) and (odd or not meets(path, checked))
        for checked in (VENDOR, COPY, MARKETPLACE)
    )


def given(environ: Mapping[str, str]) -> tuple[str, str, str] | str:
    """The pull request's number, its head and the remote to fetch from, or what is wrong
    with the value that the event gave."""
    number, head, repository, server = (
        environ.get(name, "")
        for name in ("PR_NUMBER", "HEAD_SHA", "GITHUB_REPOSITORY", "GITHUB_SERVER_URL")
    )
    server = server.rstrip("/")
    if not NUMBER.fullmatch(number):
        return "PR_NUMBER is not a pull request's number"
    if not COMMIT.fullmatch(head):
        return "HEAD_SHA is not a full commit id"
    if not REPOSITORY.fullmatch(repository) or ".." in repository:
        return "GITHUB_REPOSITORY is not an owner and a name"
    if not server:
        return "GITHUB_SERVER_URL is not set"
    return number, head, f"{server}/{repository}.git"


def fetch_merge(
    number: str, head: str, remote: str, delays: Sequence[float], sleep: Callable[[float], None]
) -> tuple[str, str] | str:
    """GitHub's merge commit for the pull request and the head that it merges, fetched
    again after each delay while it cannot be fetched or merges another head than the
    event's; or what is wrong."""
    for delay in [0.0, *delays]:
        if delay:
            sleep(delay)
        fetched = git(
            "fetch",
            "--no-tags",
            "--no-recurse-submodules",
            "--depth=2",
            names=(remote, f"+refs/pull/{number}/merge:{MERGE}"),
        )
        if fetched.returncode != 0:
            reason = fetched.stderr.strip() or f"git exited {fetched.returncode}"
            problem = (
                f"cannot fetch the merge commit of pull request {number}: GitHub has not made it"
                f" yet, or cannot, as where it conflicts with its base: {reason}"
            )
            continue
        merge = git("rev-parse", "--verify", names=(f"{MERGE}^{{commit}}",)).stdout.strip()
        merged = git("rev-parse", "--verify", names=(f"{merge}^2",)).stdout.strip()
        if merged == head:
            return merge, merged
        problem = (
            f"GitHub's merge commit {merge} merges {merged or 'no head'}, not the pull request's"
            f" head {head}: GitHub has not made the merge commit of that head yet, or cannot, as"
            " where it conflicts with its base"
        )
    return problem


def changes(merge: str) -> list[str] | str:
    """The paths that the merge commit adds to its first parent, the base, or changes or
    removes there, or what is wrong."""
    listed = git("diff-tree", "-r", "-z", "--name-only", names=(f"{merge}^1", merge))
    if listed.returncode != 0:
        return f"cannot list what {merge} changes: {listed.stderr.strip()}"
    return listed.stdout.split("\0")[:-1]


def main(
    environ: Mapping[str, str],
    delays: Sequence[float] = DELAYS,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    values = given(environ)
    if isinstance(values, str):
        print(f"base checks: {values}", file=sys.stderr)
        return 2
    number, head, remote = values
    # No workflow command acts until the token is printed again (GitHub's stop-commands).
    token = secrets.token_hex(16)
    print(f"::stop-commands::{token}", flush=True)
    try:
        return checks(number, head, remote, delays, sleep)
    finally:
        print(f"::{token}::")


def checks(
    number: str, head: str, remote: str, delays: Sequence[float], sleep: Callable[[float], None]
) -> int:
    fetched = fetch_merge(number, head, remote, delays, sleep)
    if isinstance(fetched, str):
        print(f"base checks: {fetched}", file=sys.stderr)
        return 1
    merge, _ = fetched
    changed = changes(merge)
    if isinstance(changed, str):
        print(f"base checks: {changed}", file=sys.stderr)
        return 1
    wrong = [path for path in changed if misspelt(path)]
    for path in wrong:
        print(
            f"base checks: the pull request changes {path!r}, which Windows or macOS could"
            " take for a checked path, though it is not spelt so",
            file=sys.stderr,
        )
    if wrong:
        return 1
    vendored = any(meets(path, VENDOR) for path in changed)
    if any(meets(path, MARKETPLACE) for path in changed):
        print(
            f"base checks: {MARKETPLACE} changed, and the base holds no marketplace check yet;"
            " task 6.9 adds them"
        )
    elif not vendored:
        print(f"base checks: nothing in scope changed, so nothing was compared at {merge}")
    if not vendored:
        return 0
    sys.stdout.flush()
    checked = subprocess.run(
        ["bash", str(ROOT / "scripts" / "sync-superpowers.sh"), "--check-commit", merge]
    )
    print(
        f"base checks: ran the base's vendor check over {merge}, which exited {checked.returncode}"
    )
    return 1 if checked.returncode else 0


if __name__ == "__main__":
    sys.exit(main(os.environ))
