"""The check that every action a workflow uses is a commit that a release tag of a listed
repository names, and that no workflow uses a container image.

R34 in `project-standards`, DR-068, DR-359 and DR-360 give what it holds. For each `uses:` of
each workflow under `.github/workflows/`, read line by line since a YAML reader drops the
comment beside a pin, it requires a repository on `ALLOWED`, a full commit, and a comment that
names a full release tag, `v1.2.3` or `1.2.3`, never a moving major or minor tag such as `v7`
(T326); it reads that repository's tags from GitHub and requires the tag to name the commit,
peeled where it is annotated (T63, T377). It refuses every `container`, `services` and
`docker://` image, whose check is not built (DR-360), every local action or workflow, whose own
uses it would not read, and every line that gives a `uses`, `container` or `services` key in a
form that it does not read, such as a flow mapping or a quoted key, which a YAML reader would
read (T376).

It reads the tags with `git ls-remote` over HTTPS, in an empty folder and an environment built
from nothing but what a connection needs, above which git looks for no repository, so that
no configuration of the session's, the person's, the clone's or a repository around the
temporary folder sends the read elsewhere (T385). It fails and says so where GitHub
cannot be reached, and where it found no action. It uses the standard library only.

Run it as `python3 -I scripts/pinned_actions.py`, over the working tree's workflows, as CI's
job `pins` does, or with `--commit <id>` over a commit's, read from git's objects alone, as the
base commit's checks run it over a pull request's merge commit (T376). `--source <folder>`
reads each repository's tags from `<folder>/<owner>/<repo>` in place of GitHub: the tests
alone give it, and a test holds that no workflow does.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ".github/workflows"
# The repositories whose actions the workflows may use. A new one comes in a pull request that
# adds it here alone, which the base's copy then lets the next pull request use (T377, T378).
ALLOWED = ("actions/checkout", "actions/setup-node", "actions/setup-python")
GITHUB = "https://github.com/"
# How long a read of one repository's tags may take before GitHub counts as out of reach.
TIMEOUT = 60.0
USES = re.compile(
    r"""^\s*(?:-\s+)?uses:\s*(?P<quote>["']?)(?P<value>[^\s"'#]+)(?P=quote)\s*(?P<rest>.*)$"""
)
IMAGE = re.compile(r"^\s*(?:-\s+)?(?P<key>container|services):")
# A `uses`, `container` or `services` key in any form that YAML gives one: plain, quoted, with
# a tag or an anchor before it, in a flow mapping, or spaced from its colon; and the start of
# an explicit key, or a quoted key that an escape spells. The check reads only the forms that
# `USES` and `IMAGE` match, so a line that holds such a key in another fails (TA1, TA2).
ANY_KEY = re.compile(
    r"""(?:^|[\s{,\[])["']?(?:uses|container|services)["']?\s*:(?:\s|$)"""
    r"""|^\s*(?:-\s+)?\?(?:\s|$)"""
    r"""|"[^"]*\\[^"]*"\s*:(?:\s|$)"""
)
# The value of `uses:` that the line reader reads: one that does not stand on the next line.
LONE_USES = re.compile(r"^\s*(?:-\s+)?uses:\s*(?:#.*)?$")
COMMENT = re.compile(r"#\s*(?P<tag>\S+)\s*$")
ACTION = re.compile(r"(?P<repo>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)(?:/[^@\s]+)?@(?P<pin>\S+)")
COMMIT = re.compile(r"[0-9a-f]{40}")
FULL_TAG = re.compile(r"v?[0-9]+\.[0-9]+\.[0-9]+")
MOVING_TAG = re.compile(r"v?[0-9]+(?:\.[0-9]+)?")
# An entry of `git ls-tree -z`: its mode, kind and object, a tab, then its name, which may
# hold a tab itself.
TREE_ENTRY = re.compile(
    r"(?P<mode>[0-7]{6}) (?P<kind>[a-z]+) (?P<item>[0-9a-f]+)\t(?P<name>.*)", re.S
)
TAG_LINE = re.compile(r"(?P<commit>[0-9a-f]{40})\trefs/tags/(?P<tag>\S+?)(?P<peeled>\^\{\})?")
# What a connection needs of the environment, and nothing that steers git.
CONNECTION = ("PATH", "SYSTEMROOT", "SSL_CERT_FILE", "SSL_CERT_DIR", "GIT_SSL_CAINFO")
PROXIES = ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "NO_PROXY")


UNREAD = (
    "holds a `uses`, `container` or `services` key in a form that this check does not read:"
    " give each as a key of its own line, unquoted, with its value on that line"
)
LOCAL = "an action or a workflow of this repository's own, whose check is not built"


class UnreachableError(Exception):
    """GitHub, or the source that the tests give, could not be read."""


@dataclass(frozen=True)
class Pin:
    where: str
    repo: str
    commit: str
    tag: str


def pins_in(name: str, text: str) -> tuple[list[Pin], list[str]]:
    """Each pin of a workflow's text, by where it stands, and what is wrong with the others."""
    pins, problems = [], []
    for number, line in enumerate(text.splitlines(), 1):
        where = f"{name}:{number}"
        image = IMAGE.match(line)
        if image:
            problems.append(
                f"{where}: gives a `{image['key']}` image, and the check of images is not built"
            )
            continue
        uses = USES.match(line)
        if uses is None or LONE_USES.match(line):
            # A comment's line holds no key. A comment after a key is read with it, since a
            # ` #` in a quoted value starts none, and failing on one costs a reword.
            if ANY_KEY.search(line) and not line.lstrip().startswith("#"):
                problems.append(f"{where}: {UNREAD}")
            continue
        value = uses["value"]
        if value.startswith("./"):
            problems.append(f"{where}: uses {value}, {LOCAL}")
            continue
        if value.startswith("docker://"):
            problems.append(f"{where}: uses {value}, and the check of images is not built")
            continue
        action = ACTION.fullmatch(value)
        if action is None:
            problems.append(f"{where}: uses {value}, which names no repository and pin")
            continue
        repo, pin = action["repo"], action["pin"]
        comment = COMMENT.fullmatch(uses["rest"])
        tag = comment["tag"] if comment else ""
        if repo not in ALLOWED:
            problems.append(f"{where}: uses {value}, whose repository is not on the list")
        elif not COMMIT.fullmatch(pin):
            problems.append(f"{where}: uses {value}, which is not pinned to a full commit")
        elif not tag:
            problems.append(f"{where}: pins {value} with no comment that names its release tag")
        elif MOVING_TAG.fullmatch(tag):
            problems.append(
                f"{where}: pins {value} with the comment {tag}, a moving tag: name the full"
                " release tag, such as v1.2.3, that names the commit"
            )
        elif not FULL_TAG.fullmatch(tag):
            problems.append(f"{where}: pins {value} with the comment {tag}, not a release tag")
        else:
            pins.append(Pin(where, repo, pin, tag))
    return pins, problems


def connection_environment(environ: Mapping[str, str], home: str) -> dict[str, str]:
    """An environment built from nothing but what a connection needs, with an empty home and
    no configuration of git's, and no search for a repository above the empty folder in which
    git runs, which a temporary folder inside a clone would give (TB1), so that git reads no
    setting that would send it elsewhere."""
    kept = {name: environ[name] for name in CONNECTION if name in environ}
    for name in PROXIES:
        for spelt in (name, name.lower()):
            if spelt in environ:
                kept[spelt] = environ[spelt]
    return kept | {
        "HOME": home,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CEILING_DIRECTORIES": str(Path(home).parent),
    }


def read_tags(
    repo: str, source: str | None, environ: Mapping[str, str], timeout: float = TIMEOUT
) -> dict[str, str]:
    """Each tag of a repository and the commit that it names, peeled where it is annotated."""
    address = f"{GITHUB}{repo}" if source is None else str(Path(source) / repo)
    allowed = ["-c", "protocol.allow=never", "-c", "protocol.https.allow=always"]
    if source is not None:
        allowed += ["-c", "protocol.file.allow=always"]
    with tempfile.TemporaryDirectory() as empty:
        try:
            done = subprocess.run(
                ["git", *allowed, "ls-remote", "--tags", "--end-of-options", address],
                cwd=empty,
                env=connection_environment(environ, empty),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as error:
            raise UnreachableError(f"reading the tags of {repo} took over {timeout:g} s") from error
        except OSError as error:
            raise UnreachableError(f"cannot run git to read the tags of {repo}: {error}") from error
    if done.returncode != 0:
        reason = done.stderr.strip() or f"git exited {done.returncode}"
        raise UnreachableError(f"cannot read the tags of {repo}: {reason}")
    tags: dict[str, str] = {}
    for line in done.stdout.splitlines():
        found = TAG_LINE.fullmatch(line)
        if found and (found["peeled"] or found["tag"] not in tags):
            tags[found["tag"]] = found["commit"]
    return tags


def problems_of(
    files: Iterable[tuple[str, str]],
    tags_of: Callable[[str], dict[str, str]],
) -> tuple[list[str], str]:
    """What is wrong with the workflows' pins, and what was checked."""
    pins, problems = [], []
    for name, text in files:
        found, wrong = pins_in(name, text)
        pins += found
        problems += wrong
    if not pins and not problems:
        return ["no workflow uses an action, so nothing was checked"], ""
    repos = sorted({pin.repo for pin in pins})
    for repo in repos:
        try:
            tags = tags_of(repo)
        except UnreachableError as error:
            problems.append(f"GitHub could not be reached: {error}")
            continue
        for pin in (pin for pin in pins if pin.repo == repo):
            named = tags.get(pin.tag)
            if named is None:
                problems.append(f"{pin.where}: {repo} has no tag {pin.tag}")
            elif named != pin.commit:
                problems.append(
                    f"{pin.where}: {repo}'s tag {pin.tag} names {named}, not the pin {pin.commit}"
                )
    return problems, f"{len(pins)} pins of {len(repos)} repositories"


def workflow_files(root: Path, commit: str | None) -> list[tuple[str, str]]:
    """Each workflow's name and text, from the working tree or from a commit's objects."""
    if commit is None:
        folder = root / WORKFLOWS
        return [
            (path.name, path.read_bytes().decode())
            for path in sorted(folder.iterdir())
            if path.suffix in (".yml", ".yaml") and path.is_file()
        ]
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-tree", "-z", "--end-of-options", f"{commit}:{WORKFLOWS}"],
        capture_output=True,
        text=True,
    )
    if listed.returncode != 0:
        raise LookupError(f"cannot list the workflows of {commit}: {listed.stderr.strip()}")
    files = []
    for entry in filter(None, listed.stdout.split("\0")):
        found = TREE_ENTRY.fullmatch(entry)
        if found and found["kind"] == "blob" and found["mode"] != "120000":
            if found["name"].endswith((".yml", ".yaml")):
                blob = subprocess.run(
                    ["git", "-C", str(root), "cat-file", "blob", found["item"]],
                    capture_output=True,
                )
                files.append((found["name"], blob.stdout.decode()))
    return files


USAGE = "usage: python3 -I scripts/pinned_actions.py [--commit <id>] [--source <folder>]"


def main(
    argv: Sequence[str] | None = None,
    environ: Mapping[str, str] | None = None,
    root: Path = ROOT,
) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    given: dict[str, str] = {}
    while argv:
        option = argv.pop(0)
        if option not in ("--commit", "--source") or option in given or not argv:
            print(f"pinned_actions: {USAGE}", file=sys.stderr)
            return 2
        given[option] = argv.pop(0)
    commit, source = given.get("--commit"), given.get("--source")
    if commit is not None and not COMMIT.fullmatch(commit):
        print(f"pinned_actions: --commit is not a full commit ID: {commit!r}", file=sys.stderr)
        return 2
    try:
        files = workflow_files(root, commit)
    except (LookupError, OSError, UnicodeDecodeError) as error:
        print(f"pinned_actions: {error}", file=sys.stderr)
        return 1
    problems, checked = problems_of(files, lambda repo: read_tags(repo, source, environ))
    for problem in problems:
        print(f"pinned_actions: {problem}", file=sys.stderr)
    if problems:
        return 1
    print(f"pinned_actions: {checked}, each a commit that its comment's release tag names")
    return 0


if __name__ == "__main__":
    sys.exit(main())
