"""Every published schema of `docs/schemas/`, whichever format it is of (R156, DR-378).

A person who checks a file with a schema trusts each rule of it, and a rule that was loosened
by mistake looks as one that was not (T118, T408). So each file of the folder is of a format
whose page links it and whose test reads it, keeps to the language that `scripts/schema_form.py`
describes, and gives each rule on one value in the words below, the same in each schema that
gives it. `tests/test_ledger_format.py`, `tests/test_store_format.py` and
`tests/test_comment_block.py` hold the objects to their pages.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from schema_form import KEPT_EXACTLY, PRINTABLE_ALONE, problems
from test_comment_block import BLOCK
from test_comment_block import TABLES as BLOCK_TABLES
from test_ledger_format import COUNTS, ENTRY, FIRST, SCHEMAS, VALUES, schema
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
# page lists: a transcript's path and a worktree's name.
FREE = {STORE: ["$defs/plain: holds its text by no pattern, list or value"]}


def text(pattern: str) -> dict[str, Any]:
    return {"type": "string", "pattern": pattern, "not": PRINTABLE_ALONE}


def whole(least: int, most: int) -> dict[str, Any]:
    return {"type": "integer", "minimum": least, "maximum": most}


def either(*names: str) -> dict[str, Any]:
    return {"anyOf": [{"$ref": f"#/$defs/{name}"} for name in names]}


def pair(**properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


FIGURE, EXACT = {"$ref": "#/$defs/figure"}, {"$ref": "#/$defs/exact"}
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
        amount=text("^(0|[1-9][0-9]{0,11})[.][0-9]{4}$"),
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


def bare(held: Any) -> Any:
    """A schema without the descriptions in it, which judge nothing."""
    if isinstance(held, dict):
        return {name: bare(part) for name, part in held.items() if name != "description"}
    return [bare(part) for part in held] if isinstance(held, list) else held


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
