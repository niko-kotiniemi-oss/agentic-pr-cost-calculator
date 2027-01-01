"""The small language that each published JSON Schema keeps to, and where one departs from it.

Someone who checks a file with a schema of `docs/schemas/` runs a validator of their own, in a
language of their own, and those differ. So a schema uses only the keywords and the form of
pattern given here, wherever in it they stand, lets no field in that it does not name, holds every
text and every whole number at both ends, and names no address to fetch (R156, DR-379, T118,
T409). `tests/test_schema_form.py` describes the language and holds it, and
`tests/test_schemas.py` holds every published schema to it, and lists the texts left free and
the objects whose keys are: no keyword of the language holds a key to a form.
Like the tool, this runs on Python 3.11 and later with the standard library alone.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

DRAFT = "https://json-schema.org/draft/2020-12/schema"
DEFINITION = "#/$defs/"
# The name of a field or of a definition, which a reference can give in one way alone: another
# could be written with escapes. JavaScript gives every object a few names of its own, such as
# `toString`, which a validator there can take for a field that is given, and only `constructor`
# of those is of this form.
NAME = re.compile("(?!constructor$)[a-z][a-z0-9_]*")
# The largest whole number up to which a program that reads JSON's numbers as binary floating
# point, as JavaScript does, keeps each one.
KEPT_EXACTLY = 2**53 - 1
# What stands beside each pattern, and refuses a text that holds anything but printable ASCII.
# Go and JavaScript let `$` match only at a text's end, Python before a last line feed too, Java
# before a carriage return and three other characters as well, and Ruby at the end of any line.
PRINTABLE_ALONE = {"pattern": "[^ -~]"}
NO_OBJECT = "takes every value or none, since it is no object"

ROOT = frozenset({"$schema", "$defs"})
WORDS = frozenset({"title", "description"})
# What a schema gives exactly one of: the type of its value, or where another gives it.
KINDS = ("type", "$ref", "anyOf")
# The types, each with the keywords that judge its values. `number` is none of them, since
# languages read a fraction apart, and a keyword beside another type judges nothing, so that a
# reader would take it for a rule that holds.
TYPES = {
    "object": frozenset({"properties", "required", "additionalProperties"}),
    "array": frozenset({"items"}),
    "string": frozenset({"enum", "const", "pattern", "not"}),
    "integer": frozenset({"const", "minimum", "maximum"}),
    "boolean": frozenset({"const"}),
    "null": frozenset[str](),
}
# The keywords whose value is a text of any form, or holds other schemas or names, each with its
# kind. What stands in one of another kind is read by no rule below, an address among it.
KINDS_OF_PART = {
    "title": str,
    "description": str,
    "properties": dict,
    "required": list,
    "anyOf": list,
}
OTHER_KIND = "is not of the kind that the draft gives it"
NO_PLAIN_NAME = (
    "has a name that does not begin with `a` to `z`, holds something else than those, digits and "
    "`_`, or is one that JavaScript gives every object"
)
KEYWORDS = ROOT | WORDS | frozenset(KINDS) | frozenset[str]().union(*TYPES.values())

# A pattern, between `^` and `$`: characters, classes in brackets and groups, each of them
# taken once, or repeated by `?`, `{m}` or `{m,n}`. It holds no backslash, no `.` outside a
# class and no class of what it leaves out, whose alphabets differ. It holds no class that
# begins and ends with a colon or with a dot either, which PCRE takes for one of POSIX's and
# refuses, and no repeat above 100, those inside it counted with it: Go and PCRE refuse one that
# grows too large, and no format needs one so long.
REPEATS = "(?:0|[1-9][0-9]?|100)"
REPEATED = rf"(?:\?|\{{{REPEATS}(?:,{REPEATS})?\}})?"
OF_POSIX = r"(?!:[^\]]*:\]|[.][^\]]*[.]\])"
CLASS = rf"\[{OF_POSIX}(?:[0-9]-[0-9]|[A-Z]-[A-Z]|[a-z]-[a-z]|[A-Za-z0-9._:@/])+-?\]"
PIECE = rf"(?:[A-Za-z0-9_:/-]|{CLASS}){REPEATED}"
# A group that holds no other, each of its alternatives with something in it.
GROUP = re.compile(rf"\(((?:{PIECE})+(?:\|(?:{PIECE})+)*)\)({REPEATED})")
WHOLE = re.compile(rf"\^(?:{PIECE})+\$")
MOST = re.compile(r"([0-9]+)\}")


def problems(schema: object) -> list[str]:
    """Each place where the schema departs from the language, with what is wrong there."""
    return [f"{'/'.join(place) or 'the root'}: {text}" for place, text in departures(schema)]


def departures(schema: object) -> Iterator[tuple[tuple[str, ...], str]]:
    """Each departure of a whole schema, whose root alone names its draft and its definitions."""
    if not isinstance(schema, dict):
        yield (), NO_OBJECT
        return
    defined = schema.get("$defs", {})
    if not isinstance(defined, dict):
        yield ("$defs",), OTHER_KIND
        return
    if schema.get("$schema") != DRAFT:
        yield ("$schema",), f"is not `{DRAFT}`"
    if schema.get("type") != "object":
        yield ("type",), "is not `object` at the root"
    rest = {keyword: value for keyword, value in schema.items() if keyword not in ROOT}
    yield from departures_of(rest, (), frozenset(defined))
    endless = that_lead_back(defined)
    for name, definition in defined.items():
        if not NAME.fullmatch(name):
            yield ("$defs", name), NO_PLAIN_NAME
        if name in endless:
            yield ("$defs", name), "leads back to itself"
        yield from departures_of(definition, ("$defs", name), frozenset(defined))


def that_lead_back(defined: dict[str, object]) -> frozenset[str]:
    """The definitions that refer to themselves, or to one that does, through any number of
    others. Validators bound such a schema apart, and no format here needs one."""
    left = {name: set(references(definition)) for name, definition in defined.items()}
    while ended := [name for name, others in left.items() if not others & left.keys()]:
        for name in ended:
            del left[name]
    return frozenset(left)


def references(schema: object) -> Iterator[str]:
    """The name of each definition that a schema refers to, wherever in it."""
    if isinstance(schema, dict):
        address = schema.get("$ref")
        if isinstance(address, str):
            yield address.removeprefix(DEFINITION)
        schema = list(schema.values())
    if isinstance(schema, list):
        for part in schema:
            yield from references(part)


def departures_of(
    schema: object, place: tuple[str, ...], defined: frozenset[str]
) -> Iterator[tuple[tuple[str, ...], str]]:
    """Each departure of a schema at a place inside the whole one, and of those inside it."""
    if not isinstance(schema, dict):
        yield place, NO_OBJECT
        return
    kinds = [kind for kind in KINDS if kind in schema]
    if len(kinds) != 1:
        yield place, "does not give exactly one of `type`, `$ref` and `anyOf`"
        return
    kind = schema.get("type")
    if "type" in schema and not (isinstance(kind, str) and kind in TYPES):
        yield (*place, "type"), "is not a type that the language has"
        return
    here = WORDS | {*kinds} | (TYPES[kind] if kind else frozenset())
    for keyword in schema:
        if keyword not in here:
            yield (*place, keyword), "is not a keyword that the language has here"
    parts = [part for part in KINDS_OF_PART if part in schema]
    if odd := [part for part in parts if not isinstance(schema[part], KINDS_OF_PART[part])]:
        yield from (((*place, part), OTHER_KIND) for part in odd)
        return
    if "$ref" in schema and schema["$ref"] not in [DEFINITION + name for name in defined]:
        yield (*place, "$ref"), "names none of the schema's own `$defs`"
    if schema.get("anyOf") == []:
        yield (*place, "anyOf"), "gives nothing to choose from"
    for number, option in enumerate(schema.get("anyOf", [])):
        yield from departures_of(option, (*place, "anyOf", str(number)), defined)
    fields = schema.get("properties", {})
    for name, value in fields.items():
        if not NAME.fullmatch(name):
            yield (*place, "properties", name), NO_PLAIN_NAME
        yield from departures_of(value, (*place, "properties", name), defined)
    required = schema.get("required", [])
    if any(name not in [*fields] for name in required):
        yield (*place, "required"), "names what is no field of the object"
    elif len(set(required)) < len(required):
        yield (*place, "required"), "names a field twice"
    if kind == "object":
        others = schema.get("additionalProperties")
        if isinstance(others, dict) and "properties" not in schema:
            yield (*place, "additionalProperties"), "holds the keys of what it holds to no form"
            yield from departures_of(others, (*place, "additionalProperties"), defined)
        elif others is not False:
            yield (*place, "additionalProperties"), "lets other fields in"
    if kind == "array":
        yield from departures_of(schema.get("items"), (*place, "items"), defined)
    if kind == "string":
        yield from departures_of_a_text(schema, place)
    if kind == "integer":
        given = [name for name in ("const", "minimum", "maximum") if name in schema]
        kept = all(
            type(schema[name]) is int and abs(schema[name]) <= KEPT_EXACTLY for name in given
        )
        if not kept or given in ([], ["minimum"], ["maximum"]):
            yield place, "gives neither one value nor two ends that every program keeps"
    if kind == "boolean" and "const" in schema and type(schema["const"]) is not bool:
        yield (*place, "const"), "is neither `true` nor `false`"


def departures_of_a_text(
    schema: dict[str, Any], place: tuple[str, ...]
) -> Iterator[tuple[tuple[str, ...], str]]:
    """Each departure of a schema whose type is `string`."""
    if not schema.keys() & {"enum", "const", "pattern"}:
        yield place, "holds its text by no pattern, list or value"
    elif schema.keys() & {"pattern", "not"} and schema.get("not") != PRINTABLE_ALONE:
        yield (*place, "not"), 'is not {"pattern": "[^ -~]"}, which refuses a line\'s end'
    for keyword in [name for name in ("enum", "const") if name in schema]:
        texts = schema[keyword] if keyword == "enum" else [schema[keyword]]
        if not (isinstance(texts, list) and texts and all(is_printable(text) for text in texts)):
            yield (*place, keyword), "gives no text, or one that is not printable ASCII alone"
    if "pattern" in schema and not is_read_alike(schema["pattern"]):
        yield (*place, "pattern"), "is not a pattern of the form that a schema keeps to"


def is_printable(text: object) -> bool:
    """Whether a value is a text of printable ASCII alone."""
    return isinstance(text, str) and text.isascii() and text.isprintable()


def is_read_alike(pattern: object) -> bool:
    """Whether the pattern is of the form above, meant to be read alike everywhere, and compiles."""
    if not isinstance(pattern, str):
        return False
    rest = pattern
    while GROUP.search(rest):
        rest = GROUP.sub(flattened, rest)
    if not WHOLE.fullmatch(rest):
        return False
    try:
        re.compile(pattern)
    except re.error:
        return False
    return True


def flattened(group: re.Match[str]) -> str:
    """A character that stands for a group, repeated as often as the group and what it holds
    are together."""
    return f"x{{{most(group[1]) * most(group[2])}}}"


def most(text: str) -> int:
    """The most times that one repeat in the text takes its piece, and never less than once."""
    return max([1, *map(int, MOST.findall(text))])


def read(path: Path) -> object:
    """The schema in a file. One that gives a key twice is refused, since validators differ on
    which of the two they take."""

    def once(pairs: list[tuple[str, object]]) -> dict[str, object]:
        given: dict[str, object] = {}
        for key, value in pairs:
            if key in given:
                raise ValueError(f"{path.name} gives `{key}` twice in one object")
            given[key] = value
        return given

    return json.loads(path.read_bytes().decode(), object_pairs_hook=once)
