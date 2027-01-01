"""The small language that each published JSON Schema keeps to, which `scripts/schema_form.py`
reads (R156, DR-379).

Someone who checks a file with a published schema runs a validator of their own, not the one
that these tests run, and a keyword that no test reads can loosen a schema while every test
passes (T118, T409). So `problems` names each departure from the language with its place, and
the tests below plant one of each kind. `tests/test_schemas.py` holds this repository's own
schemas to it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from schema_form import DRAFT, KEYWORDS, problems, read

PRINTABLE_ALONE = {"pattern": "[^ -~]"}
DAY = {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}$", "not": PRINTABLE_ALONE}
MISPLACED = "is not a keyword that the language has here"
OPEN = "takes every value or none, since it is no object"
OTHER_FIELDS = "lets other fields in"
ANY_KEY = "holds the keys of what it holds to no form"
NO_PLAIN_NAME = (
    "has a name that does not begin with `a` to `z`, holds something else than those, digits and "
    "`_`, or is one that JavaScript gives every object"
)
NOT_ALIKE = "is not a pattern of the form that a schema keeps to"


def schema(**properties: Any) -> dict[str, Any]:
    """A schema that keeps to the language, with the properties given."""
    return {
        "$schema": DRAFT,
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }


def every_keyword() -> dict[str, Any]:
    """A schema that uses each keyword of the language, and properties that bear their names."""
    return {
        "$schema": DRAFT,
        "title": "A title",
        "description": "What it holds",
        "type": "object",
        "properties": {
            "pattern": DAY,
            "type": {"type": "string", "enum": ["a", "b"]},
            "not": {"type": "string", "const": "a"},
            "form": {"type": "integer", "const": 1},
            "count": {"type": "integer", "minimum": 0, "maximum": 5},
            "nothing": {"type": "null"},
            "days": {"type": "array", "items": {"$ref": "#/$defs/day", "description": "A day"}},
            "by_name": {"type": "object", "additionalProperties": {"$ref": "#/$defs/day"}},
            "day_or_none": {
                "anyOf": [{"$ref": "#/$defs/day"}, {"type": "boolean", "const": False}],
                "title": "Either",
            },
        },
        "required": ["form"],
        "additionalProperties": False,
        "$defs": {"day": DAY, "days": {"type": "array", "items": {"$ref": "#/$defs/day"}}},
    }


def test_a_schema_that_uses_every_keyword_of_the_language_passes_but_for_its_free_keys() -> None:
    whole = every_keyword()
    assert problems(whole) == [f"properties/by_name/additionalProperties: {ANY_KEY}"]
    Draft202012Validator.check_schema(whole)
    assert used_in(whole) == KEYWORDS


def used_in(schema: Any) -> set[str]:
    """Each keyword of a schema and of those inside it, where a property's name is none."""
    inside = [*schema.get("$defs", {}).values(), *schema.get("properties", {}).values()]
    inside += [*schema.get("anyOf", []), schema.get("items"), schema.get("additionalProperties")]
    return set(schema).union(*(used_in(part) for part in inside if isinstance(part, dict)))


@pytest.mark.parametrize("keyword", ["patternProperties", "default", "format", "maxLength", "$id"])
@pytest.mark.parametrize(
    ("place", "planted"),
    [
        ("", lambda odd: schema() | odd),
        ("properties/day/", lambda odd: schema(day=DAY | odd)),
        ("$defs/day/", lambda odd: schema() | {"$defs": {"day": DAY | odd}}),
        ("properties/days/items/", lambda odd: schema(days={"type": "array", "items": DAY | odd})),
        ("properties/day/anyOf/1/", lambda odd: schema(day={"anyOf": [DAY, DAY | odd]})),
    ],
)
def test_a_keyword_that_the_language_lacks_is_named_wherever_it_stands(
    keyword: str, place: str, planted: Any
) -> None:
    assert problems(planted({keyword: "x"})) == [f"{place}{keyword}: {MISPLACED}"]


@pytest.mark.parametrize("value", [DAY, {"$ref": "#/$defs/day"}])
def test_an_object_that_gives_one_form_for_whatever_it_holds_is_named_for_its_keys(
    value: dict[str, Any],
) -> None:
    field = {"type": "object", "additionalProperties": value}
    place = "properties/field/additionalProperties"
    planted = schema(field=field) | {"$defs": {"day": DAY}}
    assert problems(planted) == [f"{place}: {ANY_KEY}"]
    field["additionalProperties"] = value | {"default": "x"}
    assert problems(planted) == [f"{place}: {ANY_KEY}", f"{place}/default: {MISPLACED}"]


@pytest.mark.parametrize(
    ("value", "keyword"),
    [
        ({"type": "integer", "minimum": 0, "maximum": 1, "pattern": "^a$"}, "pattern"),
        ({"type": "boolean", "enum": [True]}, "enum"),
        ({"type": "null", "const": None}, "const"),
        (DAY | {"minimum": 0}, "minimum"),
        ({"type": "array", "items": DAY, "required": []}, "required"),
        ({"type": "object", "additionalProperties": False, "items": DAY}, "items"),
        ({"anyOf": [DAY], "const": "a"}, "const"),
        (DAY | {"$schema": DRAFT}, "$schema"),
        (DAY | {"$defs": {}}, "$defs"),
    ],
)
def test_a_keyword_that_judges_no_value_of_the_type_beside_it_is_named(
    value: dict[str, Any], keyword: str
) -> None:
    assert problems(schema(field=value)) == [f"properties/field/{keyword}: {MISPLACED}"]


@pytest.mark.parametrize("root", [True, [], "x", None])
def test_a_root_that_is_no_object_is_named(root: object) -> None:
    assert problems(root) == [f"the root: {OPEN}"]


@pytest.mark.parametrize(
    "root",
    [
        {"$schema": DRAFT, "type": "array", "items": DAY},
        {"$schema": DRAFT, "anyOf": [DAY]},
        {"$schema": DRAFT, "$ref": "#/$defs/day", "$defs": {"day": DAY}},
    ],
)
def test_a_root_that_takes_what_is_no_object_is_named(root: dict[str, Any]) -> None:
    assert problems(root) == ["type: is not `object` at the root"]


@pytest.mark.parametrize("draft", ["http://json-schema.org/draft-07/schema#", None])
def test_a_schema_of_another_draft_is_named(draft: str | None) -> None:
    planted = schema() | {"$schema": draft}
    if draft is None:
        del planted["$schema"]
    assert problems(planted) == [f"$schema: is not `{DRAFT}`"]


@pytest.mark.parametrize(
    "value", [{}, {"description": "Anything"}, {"type": "null", "$ref": "#/$defs/day"}]
)
def test_a_schema_that_gives_not_one_kind_of_value_is_named(value: dict[str, Any]) -> None:
    planted = schema(field=value) | {"$defs": {"day": DAY}}
    expected = "properties/field: does not give exactly one of `type`, `$ref` and `anyOf`"
    assert problems(planted) == [expected]


@pytest.mark.parametrize("kind", ["number", ["string", "null"], "text"])
def test_a_type_that_the_language_lacks_is_named(kind: object) -> None:
    expected = "properties/field/type: is not a type that the language has"
    assert problems(schema(field={"type": kind})) == [expected]


@pytest.mark.parametrize("value", [True, False, [DAY], "x"])
@pytest.mark.parametrize(
    ("place", "planted"),
    [
        ("properties/field", lambda value: schema(field=value)),
        ("properties/field/items", lambda value: schema(field={"type": "array", "items": value})),
        ("properties/field/anyOf/0", lambda value: schema(field={"anyOf": [value]})),
        ("$defs/field", lambda value: schema() | {"$defs": {"field": value}}),
    ],
)
def test_a_schema_that_is_no_object_is_named(value: object, place: str, planted: Any) -> None:
    assert problems(planted(value)) == [f"{place}: {OPEN}"]


def test_an_array_that_does_not_say_what_it_holds_is_named() -> None:
    assert problems(schema(field={"type": "array"})) == [f"properties/field/items: {OPEN}"]


@pytest.mark.parametrize("given", [{}, {"additionalProperties": True}, {"additionalProperties": 0}])
def test_an_object_that_lets_other_fields_in_is_named(given: dict[str, Any]) -> None:
    root = schema()
    del root["additionalProperties"]
    assert problems(root | given) == [f"additionalProperties: {OTHER_FIELDS}"]
    nested = schema(field={"type": "object"} | given)
    assert problems(nested) == [f"properties/field/additionalProperties: {OTHER_FIELDS}"]


def test_an_object_that_names_its_fields_and_takes_others_of_a_form_is_named() -> None:
    root = schema(day=DAY) | {"additionalProperties": DAY}
    assert problems(root) == [f"additionalProperties: {OTHER_FIELDS}"]
    empty = schema() | {"additionalProperties": DAY}
    assert problems(empty) == [f"additionalProperties: {OTHER_FIELDS}"]
    assert problems(schema(field=root)) == [
        f"properties/field/$schema: {MISPLACED}",
        f"properties/field/additionalProperties: {OTHER_FIELDS}",
    ]


@pytest.mark.parametrize(
    ("keyword", "given"),
    [
        ("title", {"$ref": "https://example.com/x.json"}),
        ("description", ["What it holds"]),
        ("properties", [DAY]),
        ("required", {"$ref": "https://example.com/x.json"}),
        ("required", "day"),
        ("anyOf", 5),
        ("anyOf", {"day": DAY}),
        ("$defs", [DAY]),
    ],
)
def test_a_part_of_another_kind_than_the_draft_gives_it_is_named(
    keyword: str, given: object
) -> None:
    kinds = {"anyOf": {"anyOf": given}}
    field = kinds.get(keyword, {"type": "object", "additionalProperties": False, keyword: given})
    said = "is not of the kind that the draft gives it"
    if keyword == "$defs":
        assert problems(schema() | {keyword: given}) == [f"{keyword}: {said}"]
    else:
        assert problems(schema(field=field)) == [f"properties/field/{keyword}: {said}"]


ODD_NAMES = [
    *("toString", "hasOwnProperty", "__proto__", "constructor", "Day", "_day", "2nd", ""),
    *("a day", "a-day", "a/b", "a~b", "a%62", "day\n", "caf" + chr(0xE9)),
]


@pytest.mark.parametrize("name", ODD_NAMES)
def test_a_field_whose_name_a_program_could_take_for_something_else_is_named(name: str) -> None:
    assert problems(schema(**{name: DAY})) == [f"properties/{name}: {NO_PLAIN_NAME}"]


@pytest.mark.parametrize("name", ["a", "day_2", "constructors", "a_constructor", "to_string"])
def test_a_field_and_a_definition_of_a_plain_name_pass(name: str) -> None:
    planted = schema(**{name: {"$ref": f"#/$defs/{name}"}}) | {"$defs": {name: DAY}}
    assert problems(planted) == []


def test_a_field_that_is_required_twice_is_named() -> None:
    planted = schema(day=DAY, month=DAY) | {"required": ["day", "month", "day"]}
    assert problems(planted) == ["required: names a field twice"]
    with pytest.raises(SchemaError):
        Draft202012Validator.check_schema(planted)


def test_a_choice_of_nothing_is_named() -> None:
    planted = schema(field={"anyOf": []})
    assert problems(planted) == ["properties/field/anyOf: gives nothing to choose from"]
    with pytest.raises(SchemaError):
        Draft202012Validator.check_schema(planted)


@pytest.mark.parametrize("name", ["month", {"$ref": "https://example.com/x.json"}, 1])
def test_a_field_that_is_required_and_that_the_object_does_not_have_is_named(name: object) -> None:
    expected = "required: names what is no field of the object"
    assert problems(schema(day=DAY) | {"required": ["day", name]}) == [expected]
    assert problems(schema(day=DAY) | {"required": ["day"]}) == []


@pytest.mark.parametrize(
    "address",
    [
        "#/$defs/month",
        "#/$defs/",
        "#",
        "day",
        "#/properties/field",
        "other.json#/$defs/day",
        "https://example.com/#/$defs/day",
        7,
        ["#/$defs/day"],
    ],
)
def test_a_reference_to_what_the_schema_does_not_define_is_named(address: object) -> None:
    planted = schema(field={"$ref": address}) | {"$defs": {"day": DAY}}
    assert problems(planted) == ["properties/field/$ref: names none of the schema's own `$defs`"]


def test_a_reference_in_a_schema_with_no_definitions_is_named() -> None:
    planted = schema(field={"$ref": "#/$defs/day"})
    assert problems(planted) == ["properties/field/$ref: names none of the schema's own `$defs`"]


@pytest.mark.parametrize("beside", [{}, {"not": PRINTABLE_ALONE}])
def test_a_text_that_nothing_holds_is_named(beside: dict[str, Any]) -> None:
    expected = "properties/field: holds its text by no pattern, list or value"
    assert problems(schema(field={"type": "string"} | beside)) == [expected]


@pytest.mark.parametrize(
    "given",
    [
        {},
        {"minimum": 0},
        {"maximum": 5},
        {"minimum": 0, "maximum": 5.5},
        {"minimum": False, "maximum": 5},
        {"minimum": 0, "maximum": 2**53},
        {"minimum": -(2**53), "maximum": 0},
        {"const": True},
        {"const": "1"},
        {"const": 1.5},
        {"const": 2**53},
        {"const": 1, "maximum": 2**53},
        {"const": 1, "minimum": "0"},
    ],
)
def test_a_whole_number_without_ends_that_every_program_keeps_is_named(
    given: dict[str, Any],
) -> None:
    expected = "properties/field: gives neither one value nor two ends that every program keeps"
    assert problems(schema(field={"type": "integer"} | given)) == [expected]


@pytest.mark.parametrize(
    "given",
    [
        {"const": 2**53 - 1},
        {"const": 1 - 2**53},
        {"minimum": 1 - 2**53, "maximum": 2**53 - 1},
        {"const": 1, "maximum": 5},
    ],
)
def test_the_largest_whole_numbers_that_every_program_keeps_pass(given: dict[str, Any]) -> None:
    assert problems(schema(field={"type": "integer"} | given)) == []


@pytest.mark.parametrize(
    "given",
    [
        {"enum": []},
        {"enum": "ab"},
        {"enum": ["a", 1]},
        {"enum": ["a", "caf" + chr(0xE9)]},
        {"enum": ["a\n"]},
        {"enum": [], **{name: held for name, held in DAY.items() if name != "type"}},
        {"enum": [7], "const": "a"},
        {"const": 7},
        {"const": None},
        {"const": "a\tb"},
        {"const": 7, "enum": ["a"]},
    ],
)
def test_a_list_or_a_value_that_is_no_printable_text_is_named(given: dict[str, Any]) -> None:
    keyword = next(iter(given))
    said = "gives no text, or one that is not printable ASCII alone"
    found = problems(schema(field={"type": "string"} | given))
    assert found == [f"properties/field/{keyword}: {said}"]


@pytest.mark.parametrize("given", [0, "false", None, []])
def test_a_flag_held_to_what_is_no_flag_is_named(given: object) -> None:
    expected = "properties/field/const: is neither `true` nor `false`"
    assert problems(schema(field={"type": "boolean", "const": given})) == [expected]


@pytest.mark.parametrize("name", ODD_NAMES)
def test_a_definition_that_a_reference_could_name_in_more_than_one_way_is_named(name: str) -> None:
    planted = schema(field={"$ref": f"#/$defs/{name}"}) | {"$defs": {name: DAY}}
    assert problems(planted) == [f"$defs/{name}: {NO_PLAIN_NAME}"]


@pytest.mark.parametrize(
    ("definitions", "named"),
    [
        ({"a": {"$ref": "#/$defs/a"}}, ["a"]),
        ({"a": {"$ref": "#/$defs/b"}, "b": {"$ref": "#/$defs/a"}, "day": DAY}, ["a", "b"]),
        ({"a": {"anyOf": [DAY, {"type": "array", "items": {"$ref": "#/$defs/a"}}]}}, ["a"]),
        ({"day": DAY, "a": {"$ref": "#/$defs/b"}, "b": {"$ref": "#/$defs/day"}}, []),
    ],
)
def test_a_definition_that_leads_back_to_itself_is_named(
    definitions: dict[str, Any], named: list[str]
) -> None:
    planted = schema(field={"$ref": "#/$defs/a"}) | {"$defs": definitions}
    assert problems(planted) == [f"$defs/{name}: leads back to itself" for name in named]


@pytest.mark.parametrize(
    "value",
    [
        {"type": "string", "pattern": "^a$"},
        {"type": "string", "pattern": "^a$", "not": {"pattern": "\n"}},
        {"type": "string", "pattern": "^a$", "not": PRINTABLE_ALONE | {"enum": ["a"]}},
        {"type": "string", "enum": ["a"], "not": {"const": "a"}},
    ],
)
def test_a_pattern_without_the_rule_of_printable_text_is_named(value: dict[str, Any]) -> None:
    expected = 'properties/field/not: is not {"pattern": "[^ -~]"}, which refuses a line\'s end'
    assert problems(schema(field=value)) == [expected]


ALIKE = [
    "^a$",
    "^[0-9]{4}-[0-9]{2}$",
    "^[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}$",
    "^(0|[1-9][0-9]{0,8})([.](0|[1-9][0-9]{0,8})){2}$",
    "^[.]pr-cost/ledger/[0-9]{4}-(0[1-9]|1[0-2])/[0-9a-f]{32}[.]jsonl$",
    "^ab?c$",
    "^(a|b)?$",
    "^((a|b)c){100}$",
    "^(a{10}){10}$",
    "^(a{0,10}b?){0,10}$",
    "^((a)?)?$",
    "^(a|b|c)$",
    "^a{0}$",
    "^a:b_c$",
    "^[.]$",
    "^[:]$",
    "^[:a.]$",
    "^[a:]$",
    "^[:a:-]$",
]
APART = [
    # Not held at both ends, or held on one side of an alternative alone.
    "a$",
    "^a",
    "^a|b$",
    "^a$\n",
    "^$",
    # What one engine lacks, or reads by another alphabet.
    r"^\d$",
    r"^\w$",
    r"^\s$",
    r"^\.$",
    "^.$",
    "^(?=a)a$",
    "^(?:a)$",
    "^[^a]$",
    "^[[a]$",
    "^[a&&b]$",
    r"^[\d]$",
    "^\u0660$",
    "^[\u0660-\u0669]$",
    # A repeat with no end, one that takes as few as it can, two on one place, or too many.
    "^a*$",
    "^a+$",
    "^a{1,}$",
    "^a??$",
    "^a{2}?$",
    "^a{2}{2}$",
    "^(a){2}{2}$",
    "^(a){2}?$",
    "^(a)*$",
    "^(a)+$",
    "^(a)??$",
    "^(a){2}{3}$",
    "^a{101}$",
    "^a{1000}$",
    "^(a{10}){11}$",
    "^((a{10}){10}b){2}$",
    "^((a{0}b){100}c){2}$",
    "^(a{0,10}){11}$",
    "^a{02}$",
    # A class that some engines take for one of POSIX's, such as `[:digit:]`.
    "^[:digit:]$",
    "^[:a:]$",
    "^[::]$",
    "^[..]$",
    "^[.a.]$",
    "^[.0-9.]$",
    "^a[:b:]$",
    # An alternative, a group or a class that holds nothing, which some engines take and no
    # format needs: a group that may be left out is written with `?`.
    "^(a|)$",
    "^(|a)$",
    "^(a||b)$",
    "^(|)$",
    "^(||a)$",
    "^()$",
    "^[]$",
]
# What Python does not compile either.
BROKEN = ["^[z-a]$", "^[a-Z]$", "^a{3,2}$", "^(a$", "^a)$", "^?$", "^{2}$"]


@pytest.mark.parametrize("pattern", ALIKE)
def test_a_pattern_that_every_validator_reads_alike_passes(pattern: str) -> None:
    held = {"type": "string", "pattern": pattern, "not": PRINTABLE_ALONE}
    assert problems(schema(field=held)) == []
    re.compile(pattern)


@pytest.mark.parametrize("pattern", BROKEN)
def test_a_pattern_listed_as_broken_does_not_compile(pattern: str) -> None:
    with pytest.raises(re.error):
        re.compile(pattern)


@pytest.mark.parametrize("pattern", [*APART, *BROKEN, 7])
def test_a_pattern_that_validators_could_read_apart_is_named(pattern: object) -> None:
    held = {"type": "string", "pattern": pattern, "not": PRINTABLE_ALONE}
    assert problems(schema(field=held)) == [f"properties/field/pattern: {NOT_ALIKE}"]


def test_every_problem_of_a_schema_is_named_in_the_order_of_the_schema() -> None:
    planted = schema(first={"type": "string"}, second={"type": "number"}) | {"$defs": {"x": True}}
    planted["default"] = {}
    assert problems(planted) == [
        f"default: {MISPLACED}",
        "properties/first: holds its text by no pattern, list or value",
        "properties/second/type: is not a type that the language has",
        f"$defs/x: {OPEN}",
    ]


def test_a_schema_is_read_from_its_file(tmp_path: Path) -> None:
    file = tmp_path / "schema.json"
    file.write_text(json.dumps(every_keyword()), encoding="utf-8")
    assert read(file) == every_keyword()


@pytest.mark.parametrize(
    "text", ['{"type": "object", "type": "null"}', '{"properties": {"type": 1, "type": 2}}']
)
def test_a_schema_that_gives_a_key_twice_is_refused(tmp_path: Path, text: str) -> None:
    file = tmp_path / "schema.json"
    file.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=r"^schema\.json gives `type` twice in one object$"):
        read(file)
