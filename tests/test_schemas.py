"""Every published schema of `docs/schemas/`, whichever format it is of (R156, DR-379).

A person who checks a file with a schema trusts each rule of it, and a rule that was loosened
by mistake looks as one that was not (T118, T409). So each file of the folder is of a format
whose page links it and whose test reads it, keeps to the language that `scripts/schema_form.py`
describes, and gives each rule on one value in the words below, the same in each schema that
gives it. `tests/test_ledger_format.py`, `tests/test_store_format.py` and
`tests/test_comment_block.py` hold the objects to their pages.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from schema_form import KEPT_EXACTLY, PRINTABLE_ALONE, problems
from test_comment_block import BLOCK
from test_comment_block import TABLES as BLOCK_TABLES
from test_ledger_format import (
    COUNTS,
    ENTRY,
    FIRST,
    SCHEMAS,
    VALUES,
    bare,
    lines_under,
    page_text,
    ref,
    schema,
)
from test_store_format import END_OF_9999, STORE
from test_store_format import TABLES as STORE_TABLES

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = {
    FIRST: "docs/ledger-format.md",
    ENTRY: "docs/ledger-format.md",
    STORE: "docs/ledger-format.md",
    BLOCK: "docs/comment-block.md",
}
# The texts that a person's machine gives in any form, which no pattern holds and the store's
# page lists: a transcript's path and a worktree's name. The page lists the three objects whose
# keys are hashes too, since no keyword of the language holds a key.
ANY_KEY = "holds the keys of what it holds to no form"
FREE = {
    STORE: [
        f"properties/sessions/additionalProperties: {ANY_KEY}",
        f"properties/taken/additionalProperties: {ANY_KEY}",
        f"$defs/session/properties/transcripts/additionalProperties: {ANY_KEY}",
        "$defs/plain: holds its text by no pattern, list or value",
    ]
}


def text(pattern: str) -> dict[str, Any]:
    return {"type": "string", "pattern": pattern, "not": PRINTABLE_ALONE}


def whole(least: int, most: int) -> dict[str, Any]:
    return {"type": "integer", "minimum": least, "maximum": most}


def either(*names: str) -> dict[str, Any]:
    return {"anyOf": [ref(name) for name in names]}


def pair(**properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


FIGURE, EXACT = ref("figure"), ref("exact")
# What each rule of a schema's `$defs` says of a value, but for the objects that a table of
# their format's page gives.
RULES: dict[str, dict[str, Any]] = {
    "byte": whole(0, KEPT_EXACTLY),
    "commit": text("^([0-9a-f]{40}|[0-9a-f]{64})$"),
    "cost": either("figure", "range"),
    "count": whole(0, VALUES["The count ceiling"]),
    "currency": text("^[A-Z]{3}$"),
    "day": text("^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$"),
    "exact": text("^(0|[1-9][0-9]{0,8})([.][0-9]{1,12})?$"),
    "figure": either("shown", "under"),
    "hash": text("^[0-9a-f]{64}$"),
    "item": {"type": "string", "enum": COUNTS},
    "name": text("^[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}$"),
    "number": whole(0, KEPT_EXACTLY),
    "path": text("^[.]pr-cost/ledger/[0-9]{4}-(0[1-9]|1[0-2])/[0-9a-f]{32}[.]jsonl$"),
    "plain": {"type": "string"},
    "range": pair(low=FIGURE, high=FIGURE),
    "rate": either("exact", "rates"),
    "rates": pair(low=EXACT, high=EXACT),
    "release": text("^(0|[1-9][0-9]{0,8})([.](0|[1-9][0-9]{0,8})){2}$"),
    "shown": pair(
        amount=text("^(0|[1-9][0-9]{0,24})[.][0-9]{4}$"),
        under_smallest={"type": "boolean", "const": False},
    ),
    "time": whole(0, END_OF_9999),
    "under": pair(
        amount={"type": "string", "const": "0.0000"},
        under_smallest={"type": "boolean", "const": True},
    ),
}
TABLED = {
    place[1] for tables in (STORE_TABLES, BLOCK_TABLES) for place in tables.values() if place
} | {"entry"}


def rule_problems(defined: dict[str, Any]) -> list[str]:
    """Each definition of a schema that no table gives and that says other than its rule."""
    return [
        f"{name}: is not the rule that every schema gives by that name"
        for name, held in defined.items()
        if name not in TABLED and bare(held) != RULES.get(name)
    ]


def test_every_published_schema_is_of_a_format_whose_page_links_it() -> None:
    assert sorted(path.name for path in SCHEMAS.iterdir()) == sorted(PUBLISHED)
    for name, page in PUBLISHED.items():
        assert f"(schemas/{name})" in (ROOT / page).read_text(encoding="utf-8"), name


@pytest.mark.parametrize("name", PUBLISHED)
def test_a_schema_is_valid_and_keeps_to_what_every_validator_reads_alike(name: str) -> None:
    Draft202012Validator.check_schema(schema(name))
    assert problems(schema(name)) == FREE.get(name, [])


@pytest.mark.parametrize("name", PUBLISHED)
def test_a_schema_gives_each_rule_on_a_value_in_the_words_that_every_schema_does(
    name: str,
) -> None:
    assert rule_problems(schema(name)["$defs"]) == []


@pytest.mark.parametrize("name", PUBLISHED)
def test_a_schema_s_title_gives_the_version_that_its_file_s_name_does(name: str) -> None:
    [version] = re.findall("-([0-9]+)[-.]", name)
    assert re.findall("(?:version|form) ([0-9]+)", schema(name)["title"]) == [version]


def given_by(held: Any) -> Iterator[str]:
    """Each pattern of a schema, and each text of its lists and of its single values, but for
    the rule of printable text and the names of the ledger's counts, which its own table gives."""
    if isinstance(held, dict) and held.get("enum") != COUNTS:
        texts = [held.get("pattern"), held.get("const"), *held.get("enum", [])]
        yield from (text for text in texts if isinstance(text, str))
        yield from given_by([part for name, part in held.items() if name != "not"])
    if isinstance(held, list):
        for part in held:
            yield from given_by(part)


FORMS = {
    "A release": "release",
    "A name": "name",
    "A day": "day",
    "A hash": "hash",
    "A ledger file's path": "path",
    "A commit's id": "commit",
}


def test_the_ledger_s_page_gives_each_form_of_a_text_by_its_pattern() -> None:
    lines = lines_under(page_text(), "The forms of a text")
    given = dict(re.findall(r"- \*\*([^*]+):\*\* `([^`]+)`", "\n".join(lines)))
    assert given == {name: RULES[rule]["pattern"] for name, rule in FORMS.items()}


@pytest.mark.parametrize("name", PUBLISHED)
def test_the_page_of_a_format_gives_each_pattern_and_each_listed_value_of_its_schema(
    name: str,
) -> None:
    of_the_ledger = {RULES[rule]["pattern"] for rule in FORMS.values()}
    given = set(given_by(schema(name))) - of_the_ledger
    # What defines the block stands before its example, which holds some of the values too.
    page = page_text(ROOT / PUBLISHED[name]).partition("\n## An example\n")[0]
    assert [text for text in sorted(given) if f"`{text}`" not in page] == []


def test_the_reading_of_what_a_schema_gives_finds_each_pattern_and_each_value() -> None:
    found = set(given_by(schema(BLOCK)))
    assert {"^[A-Z]{3}$", "0.0000", "minute", "no-row", "speed", "not-valid"} <= found
    assert "[^ -~]" not in found
    assert set(given_by(schema(STORE))) >= {"consent", "age", RULES["path"]["pattern"]}


def test_every_rule_is_one_that_a_schema_gives() -> None:
    given = {name for held in PUBLISHED for name in schema(held)["$defs"]}
    assert given == RULES.keys() | TABLED


def test_a_rule_that_one_schema_loosens_is_named() -> None:
    defined = schema(STORE)["$defs"]
    defined["release"]["pattern"] = "^(0|[1-9][0-9]{0,9})([.](0|[1-9][0-9]{0,8})){2}$"
    defined["count"]["maximum"] += 1
    defined["anything"] = {"type": "null"}
    assert rule_problems(defined) == [
        f"{name}: is not the rule that every schema gives by that name"
        for name in ("count", "release", "anything")
    ]
