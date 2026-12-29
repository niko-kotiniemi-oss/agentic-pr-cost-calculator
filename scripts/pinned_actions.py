"""The check that every action a workflow uses is a commit that a release tag of a listed
repository names, and that no workflow uses a container image.

R34 in `project-standards`, DR-068, DR-359 and DR-360 give what it holds. For each `uses:` of
each workflow under `.github/workflows/`, read line by line since a YAML reader drops the
comment beside a pin, it requires a repository on `ALLOWED`, a full commit, and a comment that
names a full release tag, `v1.2.3` or `1.2.3`, never a moving major or minor tag such as `v7`
(T326); it reads that repository's tags from GitHub and requires the tag to name the commit,
peeled where it is annotated (T63, T377). It refuses every `container`, `services` and
`docker://` image, whose check is not built (DR-360), every local action or workflow, whose own
uses it would not read, a path that leaves its repository, and every line in another form than
the plain block YAML that it reads, where a YAML reader could find a key that it would not
(T376).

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
# The check reads a workflow line by line, since a YAML reader drops the comment beside a pin,
# and reads only the plain block form of YAML that the workflows here are written in: each key
# plain, on a line of its own, after the dashes of the sequences that hold it, with its value on
# that line; a value plain, quoted on its line alone, a flow sequence of quoted items and of
# plain ones with no colon, or a block scalar, whose lines it skips, unless it is the value of
# a `uses`, a `container` or a `services` key. It fails on every other line, since a YAML
# reader could find there one of those three keys that it would not: a flow mapping, a pair
# inside a flow sequence, a quoted key, an anchor, an alias, a tag, an explicit key, or a value
# that runs on to the next line (TA1, TA2, SR1, V1, CR1, NR1).
LINE = re.compile(r"(?P<indent> *)(?P<items>(?:-(?: +|$))*)(?P<body>.*)")
KEY = re.compile(r"(?P<key>[A-Za-z0-9_][A-Za-z0-9_.-]*):(?: +(?P<value>.*))?")
BLOCK = re.compile(r"[|>](?:[-+]?[1-9]?|[1-9][-+])(?: +#.*)?")
DOUBLE = re.compile(r'"(?:[^"\\]|\\.)*" *(?:#.*)?')
SINGLE = re.compile(r"'(?:[^']|'')*' *(?:#.*)?")
# A flow sequence of quoted items, which may hold any character, and of plain ones, which hold
# no colon, so that no item is a mapping of one pair (NR1). A plain item ends in a sign that is
# no space, and spaces stand in one place between two signs, so that a line matches in one way
# only and no line stalls the check (MT3, MN2).
QUOTED = r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\''
ITEM = rf"(?:{QUOTED}|[^\s\"'\[\]{{}},:#&*!?|>%@`](?:[^\[\]{{}},:#]*[^\s\[\]{{}},:#])?)"
FLOW = re.compile(rf"\[ *(?:{ITEM} *(?:, *{ITEM} *)*(?:, *)?)?\] *(?:#.*)?")
# What no plain value may start with, as YAML reads it: a flow mapping, an anchor, an alias, a
# tag, an explicit key, a directive, or what YAML keeps for itself.
INDICATOR = "{}&*!?%@`,"
# A use's value holds no backslash, which a double-quoted value would read as an escape (NR2),
# and no sign that opens a block scalar, whose lines the check skips. A comment comes after a
# space, as YAML reads one: a `#` that touches the value is part of it (MR2, MT1).
USES = re.compile(r"""(?P<quote>["']?)(?P<value>(?!#)[^\s"'\\|>]+)(?P=quote)(?P<rest>(?: .*)?)""")
COMMENT = re.compile(r" +# *(?P<tag>\S+) *")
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
    "is written in a form of YAML that this check does not read: give each key plain, on a"
    " line of its own, with its value on that line, and only printable ASCII"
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


def value_problem(value: str | None) -> bool:
    """Whether a value on a key's line, or an item of a sequence, is one that the check does
    not read."""
    if not value or value.startswith("#"):
        return False
    if value[0] == '"':
        return DOUBLE.fullmatch(value) is None
    if value[0] == "'":
        return SINGLE.fullmatch(value) is None
    if value[0] == "[":
        return FLOW.fullmatch(value) is None
    plain = value.split(" #")[0]  # A comment beside it may hold any sign (MT2).
    return plain[0] in INDICATOR or ": " in plain or plain.endswith(":")


def read_lines(text: str) -> Iterable[tuple[int, str | None, str | None]]:
    """Each line of a workflow that holds a key, with its number, its key and its value, and
    each that the check does not read, with no key; a line inside a block scalar, a comment or a
    blank line gives nothing. A key whose value is a block scalar gives the sign that opens it."""
    # The column of the key whose block scalar holds the lines that follow, if any.
    block: int | None = None
    for number, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        # YAML readers differ on which signs beyond printable ASCII end a line, in a comment or
        # a block scalar too, so the check reads no line that holds one.
        if not (line.isascii() and line.isprintable()):
            yield number, None, None
            continue
        found = LINE.fullmatch(line)
        assert found is not None  # Every line matches: each part may be empty.
        indent, items, body = len(found["indent"]), found["items"], found["body"]
        if block is not None and (not line.strip() or indent > block):
            continue
        block = None
        if not body.strip() or body.startswith("#"):
            continue
        key = KEY.fullmatch(body)
        if key is None:
            if items and not value_problem(body) and not BLOCK.fullmatch(body):
                continue
            yield number, None, None
            continue
        value = key["value"]
        if value is not None and BLOCK.fullmatch(value):
            block = indent + len(items)
            yield number, key["key"], value
            continue
        if value_problem(value):
            yield number, None, None
            continue
        yield number, key["key"], value


def pins_in(name: str, text: str) -> tuple[list[Pin], list[str]]:
    """Each pin of a workflow's text, by where it stands, and what is wrong with the others."""
    pins, problems = [], []
    for number, key, given in read_lines(text):
        where = f"{name}:{number}"
        if key is None:
            problems.append(f"{where}: {UNREAD}")
            continue
        if key in ("container", "services"):
            problems.append(f"{where}: gives a `{key}` image, and the check of images is not built")
            continue
        if key != "uses":
            continue
        uses = USES.fullmatch(given or "")
        if uses is None:
            problems.append(f"{where}: {UNREAD}")
            continue
        value = uses["value"]
        if value.startswith("./"):
            problems.append(f"{where}: uses {value}, {LOCAL}")
            continue
        if {".", ".."} & set(re.split("[/@]", value)):
            problems.append(f"{where}: uses {value}, whose path leaves its repository")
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
                if blob.returncode != 0:
                    raise LookupError(f"git cannot give {found['name']} of {commit}")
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
