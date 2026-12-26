"""Which characters a file that others write may hold, and a reading of those files for them.

A file that others write, which `scripts/conventions.py` tells, holds only printable ASCII,
tabs, line feeds and the visible characters that `VISIBLE` lists, each for Markdown alone or
for any file, and variation selector 16 only right after a character listed for it, as itself
or by an escape (R269, DR-349). `tests/test_conventions.py` holds every tracked file to this,
the files that this repository writes among them, and the list itself to what it may give.

Run with the folder that a refresh wrote, this reads each file there that others write, tracked
by git or not, and names each character that the list refuses, in the words of that test, so
that whoever refreshes an update learns of it before a push (R338, design decision 30). It
leaves to the test what only a loader decodes, such as JSON's escape of a carriage return, and
a file's path.

Usage: python3 -B scripts/characters.py FOLDER ...

Run it at the repository's root, as `scripts/sync-superpowers.sh` and
`scripts/verify-openspec.sh` do. It runs on Python 3.11 and later with the standard library
alone, since CI's `openspec` job installs no Python package. Exit 0 when it read a file and
found nothing, and 1, naming what it found, when not.
"""

from __future__ import annotations

import os
import re
import stat
import sys
import unicodedata
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import NamedTuple

from conventions import in_working_tree, named, shown_path, staged_bytes, written_by_others
from wording import MARKDOWN_ENDINGS, MARKDOWN_NAME


class Visible(NamedTuple):
    """A visible character beyond printable ASCII that a file that others write may hold,
    by its code point and its Unicode name: in Markdown alone or in any file, and whether
    variation selector 16 may follow it."""

    code_point: int
    name: str
    markdown_only: bool
    selector: bool = False


# What the files that others write may hold beyond printable ASCII, tabs and line feeds
# (R269, DR-349). The owner decides whether the list gives a character, in the pull request
# that adds it, and `list_problems` of
# `tests/test_conventions.py` holds each entry to punctuation or a symbol that does not
# show as blank, under the name that Unicode gives it. In December 2026 those files held these
# twenty-one, the first seven in files other than Markdown too, and variation selector 16 only
# after the warning sign. Superpowers 7.1.0 brought the en dash into a script too, in a
# pattern that reads a plan's headings.
VISIBLE = (
    Visible(0x2014, "EM DASH", markdown_only=False),
    Visible(0x2026, "HORIZONTAL ELLIPSIS", markdown_only=False),
    Visible(0x2192, "RIGHTWARDS ARROW", markdown_only=False),
    Visible(0x26A0, "WARNING SIGN", markdown_only=False, selector=True),
    Visible(0x2705, "WHITE HEAVY CHECK MARK", markdown_only=False),
    Visible(0x1F3AF, "DIRECT HIT", markdown_only=False),
    Visible(0x1F50D, "LEFT-POINTING MAGNIFYING GLASS", markdown_only=False),
    Visible(0x00A7, "SECTION SIGN", markdown_only=True),
    Visible(0x00D7, "MULTIPLICATION SIGN", markdown_only=True),
    Visible(0x2013, "EN DASH", markdown_only=False),
    Visible(0x2019, "RIGHT SINGLE QUOTATION MARK", markdown_only=True),
    Visible(0x2190, "LEFTWARDS ARROW", markdown_only=True),
    Visible(0x2260, "NOT EQUAL TO", markdown_only=True),
    Visible(0x2264, "LESS-THAN OR EQUAL TO", markdown_only=True),
    Visible(0x2265, "GREATER-THAN OR EQUAL TO", markdown_only=True),
    Visible(0x2500, "BOX DRAWINGS LIGHT HORIZONTAL", markdown_only=True),
    Visible(0x2514, "BOX DRAWINGS LIGHT UP AND RIGHT", markdown_only=True),
    Visible(0x251C, "BOX DRAWINGS LIGHT VERTICAL AND RIGHT", markdown_only=True),
    Visible(0x2713, "CHECK MARK", markdown_only=True),
    Visible(0x2717, "BALLOT X", markdown_only=True),
    Visible(0x274C, "CROSS MARK", markdown_only=True),
)
LISTED = {chr(entry.code_point): entry for entry in VISIBLE}
SELECTED = frozenset(chr(entry.code_point) for entry in VISIBLE if entry.selector)
# Variation selector 16, which asks for a character's emoji form and shows as nothing itself.
SELECTOR = "\ufe0f"
# Characters of those categories that show as blank, which no entry may give: the blank
# Braille pattern, which a check by category alone once let through (DR-152), and the
# musical null notehead, which a font draws as nothing.
BLANK = frozenset({0x2800, 0x1D159})

# An escape that writes a character by its code, as JSON, JavaScript, YAML and bash allow
# it, the last with fewer digits too, or by its name, as Python allows it (T263).
ESCAPE = re.compile(
    r"\\(?:u\{([0-9A-Fa-f]+)\}|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|x([0-9A-Fa-f]{1,2})"
    r"|N\{([^{}\n]*)\})"
)
# The paths that git's patterns of `wording.MARKDOWN` take, which know the case of the letters
# of ASCII alone.
MARKDOWN_PATH = re.compile(
    rf"(?:{'|'.join(map(re.escape, MARKDOWN_ENDINGS))}|(?:\A|/){re.escape(MARKDOWN_NAME)})\Z",
    re.IGNORECASE | re.ASCII,
)
# Why a file may not hold a character.
NOT_ASCII = ", which is not printable ASCII"
OWNER = "; the owner decides whether it does"
NOT_LISTED = f", which the list does not give{OWNER}"
NEVER_LISTED = (
    ", which the list does not give and may not, since it gives only punctuation and symbols"
    " that show"
)
MARKDOWN_ALONE = f", which the list gives for Markdown alone, not for this kind of file{OWNER}"
# What the reading takes a path for that has gone since its folder was listed.
MISSING = ("missing", b"")


def may_be_listed(character: str) -> bool:
    """Whether the list may give a character: punctuation or a symbol that shows, or one that
    this Python's Unicode database does not know, which a later one can tell (T255)."""
    category = unicodedata.category(character)
    return category == "Cn" or (category.startswith(("P", "S")) and ord(character) not in BLANK)


def refused(character: str, before: str, others: bool, markdown: bool) -> str:
    """Why a file may not hold a character that follows another, or nothing when it may."""
    if " " <= character <= "~" or character == "\n":
        return ""
    if not others:
        return NOT_ASCII
    if character == "\t":
        return ""
    if character == SELECTOR:
        if before in SELECTED:
            return ""
        after = named(before) if before else "the start of a line"
        may = OWNER if before and may_be_listed(before) else " and may not"
        return f" right after {after}, after which the list does not give it{may}"
    entry = LISTED.get(character)
    if entry is None:
        return NOT_LISTED if may_be_listed(character) else NEVER_LISTED
    return MARKDOWN_ALONE if entry.markdown_only and not markdown else ""


def escaped(found: re.Match[str]) -> int | None:
    """The code that an escape writes, or None where it writes no character: a name that
    Unicode gives to none, or to more than one, or a code past the last."""
    if found[5] is None:
        code = int(next(filter(None, found.groups())), 16)
        return code if code <= 0x10FFFF else None
    try:
        named_so = unicodedata.lookup(found[5])
    except KeyError:
        return None
    return ord(named_so) if len(named_so) == 1 else None


def escapes(line: str) -> Iterator[tuple[int, str, str]]:
    """Each character that an escape on the line writes, with its column and the character
    before it, so that a surrogate pair is read as the character that it writes and variation
    selector 16 as what follows the character before it, as a loader reads them."""
    written = []
    for found in ESCAPE.finditer(line):
        code = escaped(found)
        if code is not None:
            written.append((found.start(), found.end(), code))
    before, end, index = "", 0, 0
    while index < len(written):
        start, stop, code = written[index]
        if start != end:
            before = line[start - 1]
        index += 1
        if index < len(written) and written[index][0] == stop:
            low = written[index][2]
            if 0xD800 <= code < 0xDC00 <= low < 0xE000:
                code = 0x10000 + ((code - 0xD800) << 10) + low - 0xDC00
                stop = written[index][1]
                index += 1
        yield start + 1, chr(code), before
        before, end = chr(code), stop


def refused_characters(path: str, text: str, where: str, others: bool, markdown: bool) -> list[str]:
    """Each character of a file's text that its writer may not use, by line and column, and
    each that an escape writes in a file that others write."""
    name = shown_path(path)
    problems = []
    for number, line in enumerate(text.split("\n"), 1):
        for column, character in enumerate(line, 1):
            # Nothing comes before a line's first character, where this slice is empty.
            reason = refused(character, line[column - 2 : column - 1], others, markdown)
            if reason:
                problems.append(f"{name}:{number}:{column}{where} holds {named(character)}{reason}")
        if others:
            for column, character, before in escapes(line):
                reason = refused(character, before, others, markdown)
                if reason:
                    problems.append(
                        f"{name}:{number}:{column}{where} writes {named(character)} by an "
                        f"escape{reason}"
                    )
    return problems


def is_markdown(path: str) -> bool:
    """Whether a path is one that `wording.MARKDOWN` has git list as Markdown, told without
    git, which lists no file that it does not track."""
    return bool(MARKDOWN_PATH.search(path))


def paths_below(root: Path, folder: str, problems: list[str]) -> list[str]:
    """Each path below a folder of the working tree that is no folder, a link to one among
    them, in order, with each folder that cannot be listed added to the problems."""

    def unlisted(error: OSError) -> None:
        problems.append(f"{shown_path(relative(str(error.filename)))} cannot be listed")

    def relative(path: str) -> str:
        return os.path.relpath(path, root).replace(os.sep, "/")

    found = []
    for where, folders, files in os.walk(root / folder, onerror=unlisted):
        links = [name for name in folders if os.path.islink(os.path.join(where, name))]
        found += [relative(os.path.join(where, name)) for name in files + links]
    return sorted(found)


def executable(file: Path) -> bool:
    """Whether git would record a file as executable once it is staged, where the system keeps
    that of a file. One that has gone since it was read is none."""
    try:
        return bool(file.lstat().st_mode & stat.S_IXUSR)
    except OSError:
        return False


def refresh_problems(root: Path, folders: Sequence[str]) -> list[str]:
    """What the files that others write below these folders of the working tree hold that the
    list refuses, each file that cannot be read as text, and that there was none to read
    (R338). A file is read as git will stage it (R276)."""
    problems: list[str] = []
    kinds: dict[str, str] = {}
    read = False  # pragma: no mutate - None is as false
    for folder in folders:
        for path in paths_below(root, folder, problems):
            kind, data = in_working_tree(root, path, kinds) or MISSING
            # A link can stand in the place of a folder whose files others write.
            if not written_by_others(f"{path}/" if kind == "link" else path):
                continue
            read = True
            if kind != "file":
                problems.append(f"{shown_path(path)} is no file that can be read: {kind}")
                continue
            try:
                text = staged_bytes(path, data, executable(root / path)).decode()
            except UnicodeDecodeError:
                problems.append(f"{shown_path(path)} is not UTF-8, so it cannot be read as text")
                continue
            problems += refused_characters(path, text, "", True, is_markdown(path))
    if not read:
        problems.append("the reading of characters read no file that others write")
    return problems


def main(arguments: Sequence[str]) -> int:
    problems = refresh_problems(Path.cwd(), arguments)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
