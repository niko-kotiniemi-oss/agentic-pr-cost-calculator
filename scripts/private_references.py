"""The private patterns and name hashes that every check of private references here shares,
and the check of a pull request's title, body and branch name.

R33 and R341 in `project-standards`, DR-069, DR-357 and DR-358 give what they are for.
`tests/test_repository.py` reads every tracked file and every commit beyond the base with
these patterns. The workflow of the base commit's checks runs this file, from the base's own
checkout, as `python3 -I scripts/private_references.py --pull-request-event`: it reads the
pull request from the file that GitHub names in `GITHUB_EVENT_PATH`, never from a command's
text, and names each pattern that matches and where, quoting none of the text (T65, T382).
It uses the standard library only.
"""

from __future__ import annotations

import hashlib
import html
import itertools
import json
import os
import re
import sys
import unicodedata
import urllib.parse
from collections.abc import Mapping, Sequence
from pathlib import Path

# Built from parts so that this file does not match its own patterns.
PRIVATE_PATTERNS = [
    # A host's name is read in any case, and so is a trailer's key (TA5).
    re.compile(re.escape("claude.ai/code/" + "session_"), re.IGNORECASE),
    re.compile("cmsg" + r"_[0-9A-Za-z]{8,}"),
    re.compile("chan" + r"_[0-9A-Za-z]{8,}"),
    re.compile(re.escape("/mnt/" + "project-files")),
    re.compile("Claude-" + "Session:", re.IGNORECASE),
    # The identifiers that a transcript carries, of a message, a request and a tool call (T186).
    # A server tool call's too, and a message's with a platform's infix.
    # Its value holds a digit, which an ordinary name such as a field's does not.
    re.compile(
        r"\b(?:msg|req|toolu|srvtoolu)" + r"_(?:(?:bdrk|vrtx)_)?(?=[A-Za-z]*[0-9])[0-9A-Za-z]{8,}"
    ),
    # A session's or a line's identifier, a UUID in lower case (T190), as Claude Code writes it;
    # not in upper case, which fixed identifiers that protocols publish are written in.
    re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}" + r"-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b"),
]

# Names that must not appear in this repository, kept as SHA-256 hashes so that this file
# does not publish them. A text is lower-cased and split into words; every word and every
# pair of adjacent words joined by a hyphen is hashed and looked up, so a two-word name is
# caught however it is separated.
PRIVATE_NAME_HASHES = frozenset(
    {
        "9e55544b519dc9d719dd78d15d7c454ac85830b977a93e5c086275dc6b8732ce",
    }
)

A_NAME = "a private name"
USAGE = "usage: python3 -I scripts/private_references.py --pull-request-event"


def private_names_in(text: str, hashes: frozenset[str] = PRIVATE_NAME_HASHES) -> bool:
    """Whether a word of the text, or two adjacent words joined by a hyphen, is a private name."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    candidates = set(words) | {f"{a}-{b}" for a, b in itertools.pairwise(words)}
    return any(hashlib.sha256(c.encode()).hexdigest() in hashes for c in candidates)


def found_in(text: str, hashes: frozenset[str] = PRIVATE_NAME_HASHES) -> list[str]:
    """What matches in the text, each named by its pattern or as a private name, never quoted."""
    found = [p.pattern for p in PRIVATE_PATTERNS if p.search(text)]
    return found + [A_NAME] if private_names_in(text, hashes) else found


# What a page that renders Markdown leaves out of what it shows: a comment of HTML's, a tag,
# and the backslash before a sign that Markdown escapes. A tag is an open or closing one as
# CommonMark reads it, with its attributes, and no other text in angle brackets (NR3, NS1).
ATTRIBUTE = r"""\s+[A-Za-z_:][A-Za-z0-9_.:-]*(?:\s*=\s*(?:[^\s"'=<>`]+|'[^']*'|"[^"]*"))?"""
TAG = rf"<[A-Za-z][A-Za-z0-9-]*(?:{ATTRIBUTE})*\s*/?>|</[A-Za-z][A-Za-z0-9-]*\s*>"
HIDDEN = re.compile(rf"<!--.*?-->|{TAG}|\\(?=[!-/:-@\[-`{{-~])", re.S)
# The characters that no one sees and that are no format characters, as Unicode's default
# ignorable code points give them (V2, CR2).
UNSEEN = re.compile(
    "[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2060-\u206f\u3164\ufe00-\ufe0f\uffa0\ufff0-\ufff8\U000e0000-\U000e0fff]"
)


def plain(text: str) -> str:
    """The text with each character that no one sees taken out, and each letter of another width
    read as its plain one."""
    shown = UNSEEN.sub("", unicodedata.normalize("NFKC", text))
    return "".join(c for c in shown if unicodedata.category(c) != "Cf")


def as_shown(text: str) -> list[str]:
    """The ways a page that renders Markdown may show the text, near enough for the patterns:
    each escape of a sign read as the sign, by a percent sign or as HTML writes it, with HTML's
    comments and tags and Markdown's escapes left out before the escapes are read, after, and
    not at all, each plain (TA5, V2, CR2). A reference found in any of them fails (NS1, NT1,
    NT2). They are for a link that a tool adds, in one piece: one that someone splits on
    purpose can pass all of them (T65, DR-361)."""

    def decoded(text: str) -> str:
        return html.unescape(urllib.parse.unquote(text))

    readings = [decoded(text), decoded(HIDDEN.sub("", text)), HIDDEN.sub("", decoded(text))]
    return [plain(reading) for reading in readings]


def pull_request_problems(event: object, hashes: frozenset[str] = PRIVATE_NAME_HASHES) -> list[str]:
    """What a pull request's event gives that holds a private reference, or that it does not
    give: its title, its body, which may be empty or null, and its branch's name."""
    pull = event.get("pull_request") if isinstance(event, dict) else None
    if not isinstance(pull, dict):
        return ["the event holds no pull request"]
    title, body, head = pull.get("title"), pull.get("body"), pull.get("head")
    ref = head.get("ref") if isinstance(head, dict) else None
    if not isinstance(title, str):
        return ["the event holds no title of the pull request"]
    if body is not None and not isinstance(body, str):
        return ["the event holds a body of the pull request that is not text"]
    if not isinstance(ref, str):
        return ["the event holds no branch name of the pull request"]
    problems = []
    for where, text in (("title", title), ("body", body or ""), ("branch name", ref)):
        found = dict.fromkeys(
            found_in(text, hashes)
            + [n for shown in as_shown(text) for n in found_in(shown, hashes)]
        )
        problems += [f"the pull request's {where}: {name}" for name in found]
    return problems


def main(argv: Sequence[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    environ = os.environ if environ is None else environ
    if list(argv) != ["--pull-request-event"]:
        print(f"private_references: {USAGE}", file=sys.stderr)
        return 2
    path = environ.get("GITHUB_EVENT_PATH")
    if not path:
        print("private_references: GITHUB_EVENT_PATH names no file", file=sys.stderr)
        return 1
    try:
        # JSON as bytes, which json reads as UTF-8, UTF-16 or UTF-32 by what they hold.
        event = json.loads(Path(path).read_bytes())
    except OSError as error:
        print(f"private_references: cannot read the event's file: {error}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"private_references: the event's file is not JSON: {error}", file=sys.stderr)
        return 1
    problems = pull_request_problems(event)
    for problem in problems:
        print(f"private_references: {problem}", file=sys.stderr)
    if problems:
        return 1
    pull = event["pull_request"]
    lengths = [len(pull["title"]), len(pull["body"] or ""), len(pull["head"]["ref"])]
    print(
        "private_references: read the pull request's title ({} characters), body ({} characters)"
        " and branch name ({} characters), and found no private reference".format(*lengths)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
