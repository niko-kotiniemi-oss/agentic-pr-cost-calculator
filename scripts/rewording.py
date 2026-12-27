"""List each line that a rewording changed by more than a word to avoid replaced with its term.

    python3 scripts/rewording.py [BASE]

Run in the repository, it compares HEAD with where HEAD left BASE, which is
`refs/remotes/origin/main` unless given, in the Markdown files that the wording test
reads, and prints Markdown for the pull request (task 1.20; design decision 14; T90,
T94). It names both commits by their full hashes, compares a renamed page with what it
was, and names each changed file that it does not compare. It lists the changes to the
context files first, the root `CLAUDE.md` and then the folder files, and those to the guide
next, since they steer, and compares the context files, which are wrapped at 100
characters, paragraph by paragraph, so that a paragraph that a change reflows shows as the
words that changed (design decision 21). It reads each page with
`scripts/wording.py`, as the wording test does, so that a word inside code, among the
glossary's words to avoid or in a title that an accepted record quotes is never taken
for a replacement. A replacement is judged by the glossary at HEAD, and a line that
replaces a word that the base's glossary does not give for the same term is also listed
apart, since that rule is the pull request's own. It exits 2, saying why, when it cannot
compare, as when the glossary at HEAD is not in its form.

Its output is a pull request's account of its own rewording, so run the copies of this
script, of `scripts/wording.py` and of `scripts/conventions.py`, which `scripts/wording.py`
imports, that the default branch holds, not the pull request's (T94):

    copy=$(mktemp -d "${TMPDIR:-/tmp}/tmp.XXXXXXXXXX")
    git show refs/remotes/origin/main:scripts/rewording.py > "$copy/rewording.py"
    git show refs/remotes/origin/main:scripts/wording.py > "$copy/wording.py"
    git show refs/remotes/origin/main:scripts/conventions.py > "$copy/conventions.py"
    python3 "$copy/rewording.py"
"""

from __future__ import annotations

import difflib
import functools
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from wording import (
    BACKTICKS,
    DEFAULT_BRANCH,
    FINAL_Y,
    GLOSSARY,
    MARKDOWN,
    Entry,
    found_words,
    glossary,
    keeps_its_words,
    kept_at,
    readable,
    same,
    shown,
)

USAGE = "usage: python3 scripts/rewording.py [BASE]"
# The context files, which are wrapped at 100 characters and compared paragraph by paragraph.
CONTEXT_FILES = ("CLAUDE.md", "docs/CLAUDE.md", "tests/CLAUDE.md")
# The files that steer, whose changes are listed first, in this order (T94).
STEERING = (*CONTEXT_FILES, "docs/patterns.md")
# A heading at column 0, as Markdown reads one there: one to six `#`, then a space, a tab or
# the line's end, so that a wrapped line that starts with an issue's number, such as `#46`, is
# text.
HEADING = re.compile(r"#{1,6}(?:[ \t]|$)")
# A list item at column 0: a bullet, or a number of one to nine digits and `.` or `)`, then a
# space.
ITEM = re.compile(r"(?:[-*+]|(?P<number>[0-9]{1,9})[.)]) ")
# A thematic break at column 0, as Markdown reads one there: three or more of one of `-`, `*`
# and `_`, with nothing else on the line but spaces and tabs.
BREAK = re.compile(r"([-*_])(?:[ \t]*\1){2,}[ \t]*$")
TOKEN = re.compile(r"\S+|\s+")
# Compares two lists of texts. Unless told otherwise, difflib takes for noise each text whose
# repeats after the first make up more than 1% of a list of 200 or more, as those of a blank line
# or a space can, and then takes some that did not change for changed.
matched = functools.partial(difflib.SequenceMatcher[str], None, autojunk=False)
# How many tokens, each a word or the spaces after one, are shown on each side of a change.
CONTEXT = 8
# A control character, a line break among them, written as its escape inside a code span.
CONTROL = {char: f"\\x{char:02x}" for char in [*range(32), 127]}
ADDED = "An added file's lines are not compared, since the base holds none of them."
KEPT_AS_WRITTEN = "which keeps its words as written"


class RefusedError(Exception):
    """Why the comparison cannot be made."""


class Unit(NamedTuple):
    """What a comparison takes as one line: its first line's index and the index after its
    last, its text, and its text as the wording test reads it, which keeps each character's
    place."""

    start: int
    end: int
    text: str
    read: str


def starts_a_block(line: str, unit: str) -> bool:
    """Whether a line that follows a line of text in the unit given starts a block of its
    own: a heading or a list item, each read only at column 0, and an item's marker only
    before a space. A numbered item other than 1 continues a unit whose first line is a
    paragraph's text at column 0, which Markdown lets no such item interrupt, so that a
    wrapped line that starts with a sentence's last number, such as `200.`, continues its
    paragraph. After any other, a list item, a quote, a thematic break or an indented line
    such as a list item's later paragraph, it starts a block, as Markdown does but for an
    indented paragraph outside a list, where the line is then listed rather than joined.
    Any other line is taken for text, though Markdown starts a block at some, such as an
    indented marker or heading, a `>`, a thematic break or a marker before a tab: a rewrap
    onto one of those that changes no word is not listed, while a change of words is, since
    it changes the joined text."""
    item = ITEM.match(line)
    if item and item["number"] and int(item["number"]) != 1:
        return unit[:1] in (" ", "\t", ">") or bool(ITEM.match(unit) or BREAK.match(unit))
    return bool(item or HEADING.match(line))


def units(text: str, read: str, wrapped: bool) -> list[Unit]:
    """A file's lines, or, for a file wrapped in its paragraphs, its paragraphs: a line that
    follows a line of text, other than a heading, and starts no block of its own continues
    it, joined to it by one space in place of its line break and its indent."""
    lines, reads = text.split("\n"), read.split("\n")
    found: list[Unit] = []
    for at, (line, seen) in enumerate(zip(lines, reads, strict=True)):
        previous = lines[at - 1] if at else ""
        if (
            wrapped
            and previous.strip()
            and not HEADING.match(previous)
            and line.strip()
            and not starts_a_block(line, found[-1].text)
        ):
            indent = len(line) - len(line.lstrip(" "))
            last = found[-1]
            found[-1] = Unit(
                last.start, at + 1, f"{last.text} {line[indent:]}", f"{last.read} {seen[indent:]}"
            )
        else:
            found.append(Unit(at, at + 1, line, seen))
    return found


def asked(root: Path, *args: str, refused: str) -> str:
    """What a git command prints. Raises RefusedError, for the reason given, when it fails."""
    try:
        return shown(root, *args)
    except subprocess.CalledProcessError:
        raise RefusedError(refused) from None


def blob(root: Path, commit: str, path: str) -> str:
    return shown(root, "cat-file", "blob", f"{commit}:{path}")


def ticks(text: str, least: int = 1) -> str:
    """A run of backticks longer than any in the text, and at least this long, so that the
    text cannot close it."""
    longest = max((len(run) for run in BACKTICKS.findall(text)), default=0)
    return "`" * max(least, longest + 1)


def code(text: str) -> str:
    """Text as a code span that nothing in it can close: its backticks outrun every run in
    the text, and each control character, a line break among them, is written as its
    escape. A space pads a text that starts or ends with a backtick or a space."""
    text = text.translate(CONTROL)
    run = ticks(text)
    pad = " " if text[:1] in ("`", " ") or text[-1:] in ("`", " ") else ""
    return f"{run}{pad}{text}{pad}{run}"


def entries_at(root: Path, commit: str) -> list[Entry]:
    """The glossary's entries in a commit, none where it holds no glossary."""
    if not shown(root, "ls-tree", "--full-tree", commit, GLOSSARY):
        return []
    return glossary(blob(root, commit, GLOSSARY))[0]


def new_words(entries: list[Entry], base: list[Entry]) -> frozenset[str]:
    """The words to avoid that the base's glossary does not give for the same term."""
    return frozenset(
        word
        for entry in entries
        for word in entry.avoid
        if not any(
            other.term == entry.term and any(same(word, given) for given in other.avoid)
            for other in base
        )
    )


def changed_files(root: Path, since: str) -> list[tuple[str, str, str]]:
    """Each Markdown file that the branch changed, as its status, its path at the base and
    its path at HEAD, a rename's two paths differing."""
    fields = shown(
        root, "diff-tree", "-r", "-z", "-M", "--name-status", since, "HEAD", "--", *MARKDOWN
    ).split("\0")[:-1]
    changes = []
    at = 0
    while at < len(fields):
        status = fields[at]
        if status.startswith("R"):
            changes.append((status, fields[at + 1], fields[at + 2]))
            at += 3
        else:
            changes.append((status, fields[at + 1], fields[at + 1]))
            at += 2
    return changes


def form(term: str, word: str, found: str) -> str:
    """The term in the form that the word to avoid was found in: plural where that was, and
    with its first letter raised where only the found word's was."""
    if found.split()[-1].casefold() != word.split()[-1].casefold():
        term = term[:-1] + "ies" if FINAL_Y.search(term) else term + "s"
    if found[0].isupper() and word[0].islower():
        term = term[0].upper() + term[1:]
    return term


def replaced(line: str, read: str, entries: list[Entry]) -> tuple[str, list[str]]:
    """A line with each word to avoid that its readable text holds replaced with its term,
    and those words, as the glossary gives them."""
    found = found_words(read, entries)
    text, at = "", 0
    for start, end, word, term in found:
        text += line[at:start] + form(term, word, line[start:end])
        at = end
    return text + line[at:], [word for _, _, word, _ in found]


def part(tokens: list[str], start: int, end: int) -> str:
    """These tokens of a line, with three full stops on each side where the line goes on."""
    text = "".join(tokens[start:end])
    if start > 0:
        text = "... " + text.lstrip()
    if end < len(tokens):
        text = text.rstrip() + " ..."
    return text


def changed_words(old: str, new: str) -> list[str]:
    """Each group of words that a pair of lines changed, with a few words around it."""
    before, after = TOKEN.findall(old), TOKEN.findall(new)
    shown = []
    for group in matched(before, after).get_grouped_opcodes(CONTEXT):
        _, start, _, new_start, _ = group[0]
        _, _, end, _, new_end = group[-1]
        shown += [f"- {part(before, start, end)}", f"+ {part(after, new_start, new_end)}"]
    return shown


def lines(start: int, end: int) -> str:
    """The lines from this index up to that one, by their numbers."""
    return f"line {start + 1}" if end - start == 1 else f"lines {start + 1} to {end}"


def listed(label: str, shown: list[str]) -> list[str]:
    """A hunk as Markdown: its label, then its lines in a fence longer than any run of
    backticks that they hold."""
    text = "\n".join(shown)
    fence = ticks(text, 3)
    return [f"{label[0].upper()}{label[1:]}:", f"{fence}diff\n{text}\n{fence}"]


def compared(
    path: str,
    old: str,
    new: str,
    entries: list[Entry],
    kept: frozenset[str],
    fresh: frozenset[str],
) -> tuple[list[str], list[str], Counter[str], int]:
    """A changed file's hunks that are more than words to avoid replaced, and its lines that
    replace only words to avoid, one of them new to the glossary, as Markdown; the words
    that the lines that replace only words replaced; and how many lines those are. A
    context file is compared paragraph by paragraph, each labelled by its lines."""
    wrapped = path in CONTEXT_FILES
    before = units(old, readable(path, old, kept)[0], wrapped)
    after = units(new, new, wrapped)
    hunks: list[str] = []
    renewed: list[str] = []
    words: Counter[str] = Counter()
    only = 0
    matcher = matched([unit.text for unit in before], [unit.text for unit in after])
    for tag, start, end, new_start, new_end in matcher.get_opcodes():
        if tag == "replace" and end - start == new_end - new_start:
            for at in range(start, end):
                was, now = before[at], after[new_start + at - start]
                expected, found = replaced(was.text, was.read, entries)
                if expected == now.text:
                    words.update(found)
                    only += now.end - now.start
                    if fresh.intersection(found):
                        shown = changed_words(was.text, now.text)
                        renewed += listed(lines(now.start, now.end), shown)
                else:
                    shown = changed_words(was.text, now.text)
                    hunks += listed(lines(now.start, now.end), shown)
        elif tag != "equal":
            shown = [f"- {unit.text}" for unit in before[start:end]]
            shown += [f"+ {unit.text}" for unit in after[new_start:new_end]]
            if tag == "replace":
                label = (
                    f"{lines(after[new_start].start, after[new_end - 1].end)}, in place of "
                    f"{lines(before[start].start, before[end - 1].end)}"
                )
            elif tag == "delete":
                label = f"{lines(before[start].start, before[end - 1].end)} of the base, removed"
            else:
                label = f"{lines(after[new_start].start, after[new_end - 1].end)}, added"
            hunks += listed(label, shown)
    return hunks, renewed, words, only


def counted(number: int, noun: str) -> str:
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"


def listed_first(change: tuple[str, str, str]) -> tuple[int, str]:
    """Where a changed file is listed: the files that steer first, in their order, a
    rename by either of its paths, then the rest by path."""
    _, old, new = change
    ranks = [STEERING.index(path) if path in STEERING else len(STEERING) for path in (old, new)]
    return (min(ranks), new)


def report(root: Path, base: str) -> str:
    """The comparison of HEAD with where HEAD left the base, as Markdown. Raises RefusedError
    when it cannot be made, and CalledProcessError when a git command fails that should not."""
    tip = asked(
        root, "rev-parse", "--verify", f"{base}^{{commit}}", refused=f"{base} is not a commit"
    ).strip()
    since = asked(
        root, "merge-base", tip, "HEAD", refused=f"HEAD shares no history with {base}"
    ).strip()
    head = shown(root, "rev-parse", "HEAD").strip()
    text = asked(root, "cat-file", "blob", f"HEAD:{GLOSSARY}", refused=f"HEAD holds no {GLOSSARY}")
    entries, problems = glossary(text)
    if problems:
        raise RefusedError("\n".join([f"{GLOSSARY} at HEAD is not in its form:", *problems]))
    if not any(entry.avoid for entry in entries):
        raise RefusedError(f"{GLOSSARY} at HEAD gives no word to avoid")
    fresh = new_words(entries, entries_at(root, since))
    kept = kept_at(root, since)
    changes = sorted(changed_files(root, since), key=listed_first)
    seen = {path for _, old, new in changes for path in (old, new)}
    every = shown(root, "diff-tree", "-r", "-z", "--name-only", since, "HEAD", "--")
    skipped = [
        (path, f"- {code(path)}, which is not a Markdown file")
        for path in every.split("\0")[:-1]
        if path not in seen
    ]
    hunks: list[str] = []
    renewed: list[str] = []
    files: list[str] = []
    note: list[str] = []
    words: Counter[str] = Counter()
    only = touched = 0
    for status, old, new in changes:
        if keeps_its_words(new):
            moved = f", renamed to {code(new)}" if old != new else ""
            skipped.append((old, f"- {code(old)}{moved}, {KEPT_AS_WRITTEN}"))
        elif status == "A":
            files.append(f"- Added: {code(new)}")
            note = [ADDED]
        elif status == "D":
            files.append(f"- Removed: {code(new)}")
        else:
            if old != new:
                files.append(f"- Renamed: {code(old)} to {code(new)}")
            found, fresh_found, replacements, replacing = compared(
                new, blob(root, since, old), blob(root, "HEAD", new), entries, kept, fresh
            )
            if found:
                hunks += [f"### {code(new)}", *found]
            if fresh_found:
                renewed += [f"### {code(new)}", *fresh_found]
            words += replacements
            only += replacing
            touched += bool(replacing)
    table = [
        f"| {code(word)} | {code(entry.term)} | {words[word]} |"
        f" {'yes' if word in fresh else 'no'} |"
        for entry in entries
        for word in entry.avoid
        if words[word]
    ]
    summary = [
        f"{counted(only, 'line')} in {counted(touched, 'file')} changed only by a word to avoid"
        " replaced with its term:",
        "\n".join(
            [
                "| Word to avoid | Term | Replaced | New to the glossary |",
                "|---|---|---|---|",
                *table,
            ]
        ),
    ]
    blocks = [
        f"Compared HEAD at {code(head)} with {code(since)}, where it left {code(base)}, in the"
        " Markdown files that the wording test reads.",
        "## Changed by more than a word to avoid",
        *(hunks or ["None."]),
        "## Only a word to avoid new to the glossary replaced",
        *(renewed or ["None."]),
        "## Added, removed or renamed",
        "\n".join(files) or "None.",
        *note,
        "## Not compared",
        "\n".join(line for _, line in sorted(skipped)) or "None.",
        "## Only a word to avoid replaced",
        *(summary if only else ["None."]),
    ]
    return "\n\n".join(blocks) + "\n"


def main(argv: list[str], root: Path) -> int:
    if len(argv) > 1:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        text = report(root, argv[0] if argv else DEFAULT_BRANCH)
    except RefusedError as refusal:
        print(f"rewording: {refusal}", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as failed:
        # The command names what git could not read, which git's own words can leave out, and which
        # can be a name with a control character in it, as a branch gives it.
        asked = " ".join(failed.cmd).translate(CONTROL)
        said = os.fsencode(asked) + b": " + failed.stderr.strip()
        print(f"rewording: {said.decode(errors='replace')}", file=sys.stderr)
        return 2
    sys.stdout.write(text.encode(errors="surrogateescape").decode(errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], Path.cwd()))
