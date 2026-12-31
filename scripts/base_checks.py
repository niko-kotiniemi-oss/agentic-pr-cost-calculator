"""Run the base commit's own checks over the merge commit that GitHub tests for a pull
request (R299, R317, DR-312).

The workflow of the base commit's checks runs this file from the base branch's checkout,
on `pull_request_target`, so that a pull request that changes a check together with what
it checks cannot change the check that judges it. It reads the pull request's tree only
from git's objects: it checks nothing out, runs nothing from that tree, and gives each
name to git after `--end-of-options`.

It fetches the merge commit that GitHub tests, fails where it cannot or where that commit
merges another head than the event's, and runs the base's own vendor check over the commit's
tree where the pull request changes `vendor/`, and the base's own pin check over its workflows
where it changes `.github/workflows/` (R34, DR-359). It fails a pull request that changes a
file of the reviewer's definitions, or a command or a skill that OpenSpec does not write, the
brief among them, or the program that judges a reviewer's calls, together with any other path
than their tests and records, or a `.claude` folder below the top (R345). The base holds no
marketplace check until task 6.9 adds them, which the log says where the root marketplace file
changes. Either way, the log says what was compared, or that nothing in scope changed.

The event's values reach it only through the environment: `PR_NUMBER`, `HEAD_SHA`, and
GitHub's own `GITHUB_SERVER_URL` and `GITHUB_REPOSITORY`.

It fails on each changed path that holds what lets Windows or macOS write it as another, and
on each that only the case of its letters keeps out of what it checks (R323), so that none
reaches `vendor/` or the root marketplace file there, or takes the place of either, unseen.
GitHub's workflow commands stay off while it runs, so that a path or a line of the pull
request's tree in the log cannot act as one.
"""

from __future__ import annotations

import os
import re
import secrets
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from operator import eq
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MERGE = "refs/base-checks/merge"
NUMBER = re.compile(r"[1-9][0-9]{0,9}")
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
VENDOR = "vendor"
COPY = "vendor/superpowers"
MARKETPLACE = ".claude-plugin/marketplace.json"
WORKFLOWS = ".github/workflows"
# The files that steer how a change is reviewed, by their folders or alone, which a pull
# request changes with nothing but their tests and records, so that every other pull request is
# reviewed by the copies that the base holds, and a fix of them can come with its test (R345).
REVIEW = (
    ".claude/agents",
    # Each skill, since one may name itself as a review's in more ways than one (M01), but
    # those that OpenSpec writes, by `generated`.
    ".claude/skills",
    # The brief's and the four reviews', of which a guarded reviewer loads all but the last by
    # name (J11), each here so that a folder that only its case tells from one of them fails.
    ".claude/skills/review-brief",
    ".claude/skills/simplify",
    ".claude/skills/security-review",
    ".claude/skills/code-review",
    ".claude/skills/verify",
    # Claude Code makes a skill of a command too, by its name (K04).
    ".claude/commands",
    # What the hook of `.claude/settings.json` hands a reviewer's calls (DR-368).
    "scripts/reviewer_guard.py",
)
ITS_OWN = (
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
# And of OpenSpec, a change's proposal, design, tasks and metadata, active or archived, and
# `project-standards`' specs, where R342 to R346 stand, so that no other capability's
# requirement comes with such a change.
SPECS_OWN = re.compile(
    r"openspec/(?:changes/(?:archive/)?[^/]+/"
    r"(?:proposal\.md|design\.md|tasks\.md|\.openspec\.yaml|specs/project-standards/spec\.md)"
    r"|specs/project-standards/spec\.md)"
)
# What lets Windows or macOS write a path as another, none of which a tracked path here holds
# (R268, R277): a character beyond printable ASCII, of which macOS leaves some out, a space,
# which Windows drops at the end of a name and, by a page of Microsoft's, at its start, a `\`,
# which it reads as `/`, a `:`, at which it ends a name, a `~`, as in its short name
# `SUPERP~1`, and a dot at the end of a part, which it drops.
ANOTHER = re.compile(r"[^!-~]|[\\:~]|\.(?:/|$)")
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


# The name of a page in a folder of a change's own: no folder below it, and no file that
# steers, such as `.mcp.json` or a `CLAUDE.md` of its own, which a name of this form is not (H28).
PAGE = re.compile(r"(?!(?:CLAUDE|AGENTS|GEMINI)\.md$)[A-Za-z0-9-]+\.md")


def owned(path: str, own: str) -> bool:
    """Whether a path is this file of a change's own, or a page in this folder, which ends in
    `/`, so that no path below a file's name, or beside a folder's, is taken for one (F29)."""
    if own.endswith("/"):
        return path.startswith(own) and bool(PAGE.fullmatch(path[len(own) :]))
    return path == own


def plain(merge: str, path: str) -> bool:
    """Whether the merge commit holds this path as a file, or not at all: not as a link or a
    submodule."""
    # Only the mode is read, which leads each line however git quotes the path after it.
    listed = git("ls-tree", merge, names=(path,))
    return listed.returncode == 0 and listed.stdout[:6] not in ("120000", "160000")


def meets(path: str, checked: str) -> bool:
    """Whether a path is this checked one, falls under it or leads to it."""
    return all(map(eq, path.split("/"), checked.split("/")))


# A file of a skill that OpenSpec writes, by its folder's name.
GENERATED = re.compile(r"\.claude/skills/(openspec(?:-[^/]+)?)/")
# The front matter of such a skill: its name first, and no second one, then each key plain and at
# the left, with what belongs to it on lines below it that start with a space, so that no reader of
# YAML finds another name there (N03, P01).
FRONT = re.compile(r"---\nname: (\S+)(?:\n(?!name:)[a-z-]+:(?: .*)?(?:\n .*)*)*")


def generated(merge: str, path: str) -> bool:
    """Whether a path lies in the folder of a skill that OpenSpec writes, which the merge
    either no longer holds or holds under the folder's own name, as the one skill there, so
    that no skill there takes the name of one that a reviewer loads (M01)."""
    found = GENERATED.match(path)
    if not found:
        return False
    held = git("ls-tree", "-r", "-z", "--name-only", merge, names=(found[0],)).stdout
    if not held:
        return True
    # A computer that ignores case reads a `skill.md` as the folder's own file, and a folder below
    # may hold a skill too (Q02).
    skill = f"{found[0]}SKILL.md"
    if [name for name in held.split("\0") if name.lower().endswith("/skill.md")] != [skill]:
        return False
    front = git("show", names=(f"{merge}:{skill}",)).stdout.partition("\n---\n")[0]
    # A line ends where any reader ends one, as at a next line or a line separator.
    named = FRONT.fullmatch("\n".join(front.splitlines()))
    return named is not None and named[1] == found[1]


def misspelt(path: str) -> bool:
    """Whether a path holds what lets Windows or macOS write it as another, or is a checked
    one, falls under one or leads to it only in lower case."""
    return bool(ANOTHER.search(path)) or any(
        meets(path.lower(), checked.lower()) and not meets(path, checked)
        for checked in (VENDOR, COPY, MARKETPLACE, *REVIEW)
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
    ref = f"refs/pull/{number}/merge"
    for delay in [0.0, *delays]:
        if delay:
            sleep(delay)
        fetched = git(
            "fetch",
            "--no-tags",
            "--no-recurse-submodules",
            "--depth=2",
            names=(remote, f"+{ref}:{MERGE}"),
        )
        if fetched.returncode != 0:
            reason = fetched.stderr.strip() or f"git exited {fetched.returncode}"
            problem = (
                f"cannot fetch {ref}, the merge commit of pull request {number}, from {remote}:"
                " GitHub has not made it yet, or cannot, as where it conflicts with its base:"
                f" {reason}"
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
    listed = git(
        "diff-tree",
        "-r",
        "-z",
        "--name-only",
        "--ignore-submodules=none",  # Whatever the base's `.gitmodules` has git ignore.
        names=(f"{merge}^1", merge),
    )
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
            f"base checks: the pull request changes {path!r}, which holds what lets Windows or"
            " macOS write it as another path, or which only the case of its letters keeps out"
            " of what this job checks",
            file=sys.stderr,
        )
    if wrong:
        return 1
    for path in changed:
        if ".claude" in path.lower().split("/")[1:]:
            print(
                f"base checks: the pull request changes {path}, in a `.claude` folder below the"
                " top, where Claude Code finds the skills that a reviewer loads (R345)",
                file=sys.stderr,
            )
            return 1
    review = [
        path
        for path in changed
        if any(meets(path, steers) for steers in REVIEW) and not generated(merge, path)
    ]
    others = [
        path
        for path in changed
        if path not in review
        and not any(owned(path, own) for own in ITS_OWN)
        and not SPECS_OWN.fullmatch(path)
    ]
    for path in review:
        if not plain(merge, path):
            print(
                f"base checks: the pull request makes {path} other than a plain file, and it"
                " steers how a change is reviewed (R345)",
                file=sys.stderr,
            )
            return 1
    if review and others:
        print(
            f"base checks: the pull request changes {', '.join(review)}, which steer how a change"
            f" is reviewed, together with {', '.join(others)}: a change to them comes alone, or"
            " with their tests and records (R345)",
            file=sys.stderr,
        )
        return 1
    if review:
        print(
            f"base checks: the pull request changes {', '.join(review)}, which steer how a change"
            " is reviewed, and nothing else but their tests and records, as R345 asks"
        )
    # The base's own copy of each check whose folder the pull request changes.
    scripts = ROOT / "scripts"
    wanted = []
    if any(meets(path, VENDOR) for path in changed):
        sync = ["bash", str(scripts / "sync-superpowers.sh"), "--check-commit"]
        wanted.append(("vendor check", sync))
    if any(meets(path, WORKFLOWS) for path in changed):
        pins = [sys.executable, "-I", str(scripts / "pinned_actions.py"), "--commit"]
        wanted.append(("pin check", pins))
    if any(meets(path, MARKETPLACE) for path in changed):
        print(
            f"base checks: {MARKETPLACE} changed, and the base holds no marketplace check yet;"
            " task 6.9 adds them"
        )
    elif not wanted:
        # After R345's line, the other checks found nothing of theirs (H30).
        some = "nothing else" if review else "nothing"
        print(f"base checks: {some} in scope changed, so nothing was compared at {merge}")
    statuses = []
    for what, command in wanted:
        sys.stdout.flush()
        checked = subprocess.run([*command, merge])
        print(f"base checks: ran the base's {what} over {merge}, which exited {checked.returncode}")
        statuses.append(checked.returncode)
    return 1 if any(statuses) else 0


if __name__ == "__main__":
    sys.exit(main(os.environ))
