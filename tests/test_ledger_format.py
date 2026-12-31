"""The ledger file's format, as `docs/ledger-format.md` gives it and its two schemas hold it
(R156, R35, DR-376 to DR-380).

The page is where every value of the format is given, so that a person, a schema and the tests
of capture and of the report take it from one place (task 1.2). Its tables name each field, and
the schemas hold the same ones. Each scenario that judges a line of a ledger file is in `PLACED`:
its schema refuses the line, or the page lists what no schema can hold and names it, or the
scenario judges no line and `PLACED` says why. A scenario that a change adds to those
requirements is in none of them, and fails a test until it is placed.
"""

from __future__ import annotations

import json
import re
import shutil
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

import pytest
from detect_secrets.core.secrets_collection import SecretsCollection
from detect_secrets.settings import default_settings
from jsonschema import Draft202012Validator
from ledger_lines import ABSENT, call_id, entry, first_line, with_text, written
from schema_form import KEPT_EXACTLY, read
from spec_form import Requirement, read_all
from test_documentation import register_rows

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs/ledger-format.md"
SCHEMAS = ROOT / "docs/schemas"
FIRST, ENTRY = "ledger-1-first-line.json", "ledger-1-entry.json"

# The values that DR-376, DR-381 and R150 give, by their names on the page.
VALUES = {
    "The count ceiling": 1_000_000_000,
    "A ledger file's size bound": 33_554_432,
    "How deep a line nests": 1,
    "The longest name": 64,
    "The configuration's size bound": 4096,
    "The retention window": 30,
}


# The type that the page gives a field, and what its schema then says of it.
def ref(name: str) -> dict[str, Any]:
    return {"$ref": f"#/$defs/{name}"}


# What each of the formats has, whichever page gives it.
EVERYWHERE: dict[str, dict[str, Any]] = {
    "`1`": {"type": "integer", "const": 1},
    "`true` or `false`": {"type": "boolean"},
    "release": ref("release"),
    "day": ref("day"),
}
TYPES = EVERYWHERE | {name: ref(name) for name in ("count", "hash", "name")}
ALWAYS = "always"


def lines_under(page: str, heading: str) -> list[str]:
    """The lines of a page between a heading and the next one, of whatever level."""
    found = re.search(rf"^#+ {re.escape(heading)}$(.*?)(?=^#|\Z)", page, re.M | re.S)
    assert found, f"the page has no heading {heading}"
    return found[1].splitlines()


def table(page: str, heading: str) -> list[dict[str, str]]:
    """The rows of the first table under a heading, each by its columns' names."""
    rows: list[list[str]] = []
    for line in lines_under(page, heading):
        if line.startswith("|"):
            rows.append([cell.strip() for cell in line.strip("|").split("|")])
        elif rows:
            break
    assert len(rows) > 2, f"the page has no table under {heading}"
    return [dict(zip(rows[0], row, strict=True)) for row in rows[2:]]


def code(cell: str) -> str:
    """What a cell that is one code span holds."""
    assert re.fullmatch("`[^`]+`", cell), f"{cell} is not one code span"
    return cell.strip("`")


def items(page: str, heading: str) -> list[str]:
    """The bold name of each item of the list under a heading."""
    listed = [line for line in lines_under(page, heading) if line.startswith("- ")]
    found = [re.match(r"- \*\*([^*]+)\.\*\* \S", line) for line in listed]
    assert found and all(found), f"an item under {heading} opens with no bold name"
    return [item[1] for item in found if item]


def page_text(page: Path = PAGE) -> str:
    return page.read_text(encoding="utf-8")


def schema(name: str, *place: str) -> Any:
    """A published schema, or what stands at a place in it."""
    held: Any = read(SCHEMAS / name)
    for part in place:
        held = held[part]
    return held


def bare(held: Any) -> Any:
    """A schema without the descriptions in it, which judge nothing."""
    if isinstance(held, dict):
        return {name: bare(part) for name, part in held.items() if name != "description"}
    return [bare(part) for part in held] if isinstance(held, list) else held


def accepts(name: str, line: object) -> bool:
    """Whether a standard validator with its default options takes the line by a schema."""
    return bool(Draft202012Validator(schema(name)).is_valid(line))


Place = tuple[str | int, ...]


def places(held: object, place: Place = ()) -> Iterator[tuple[Place, object]]:
    """Each place inside a value, with what stands there."""
    parts: list[tuple[str | int, object]] = []
    if isinstance(held, dict):
        parts = list(held.items())
    elif isinstance(held, list):
        parts = list(enumerate(held))
    for name, part in parts:
        yield (*place, name), part
        yield from places(part, (*place, name))


def planted(whole: object, place: Place, given: object) -> Any:
    """A copy of a JSON value with what is given at one place, or without what stands there. Its
    parts are copied one by one, since a value made in Python can hold one part in two places."""
    held = made = json.loads(json.dumps(whole))
    for name in place[:-1]:
        held = held[name]
    if given is ABSENT:
        del held[place[-1]]
    else:
        held[place[-1]] = given
    return made


def test_a_value_is_planted_at_one_place_alone() -> None:
    part = {"a": 1}
    whole = {"b": part, "c": [part, {"d": part}]}
    for place, held in places(whole):
        if held == 1:
            others = [(at, text) for at, text in places(planted(whole, place, 2)) if text == 2]
            assert others == [(place, 2)]


# The page and the schemas.


def test_the_page_gives_each_value_that_the_records_and_the_specs_do() -> None:
    given = {row["Value"]: int(code(row["Number"])) for row in table(page_text(), "Values")}
    assert given == VALUES


def field_problems(
    page: str, heading: str, held: Mapping[str, Any], types: Mapping[str, dict[str, Any]] = TYPES
) -> list[str]:
    """Where the table under a heading and a schema name other fields, in another order, of
    another type, or required otherwise."""
    rows = {code(row["Field"]): row for row in table(page, heading)}
    found = []
    if list(rows) != list(held["properties"]):
        found.append(f"the fields are {list(rows)} and {list(held['properties'])}")
    for name, row in rows.items():
        given = held["properties"].get(name, {})
        if bare(given) != types[row["Type"]]:
            found.append(f"{name} is no {row['Type']} in the schema")
        if (row["Given"] == ALWAYS) != (name in held["required"]):
            found.append(f"{name} is given {row['Given']}, which the schema does not say")
    return found


@pytest.mark.parametrize(
    ("heading", "name", "line"),
    [("The first line", FIRST, first_line()), ("An entry", ENTRY, entry())],
)
def test_the_page_s_fields_are_the_schema_s_and_the_order_in_which_capture_writes_them(
    heading: str, name: str, line: dict[str, object]
) -> None:
    assert field_problems(page_text(), heading, schema(name)) == []
    assert list(line) == list(schema(name)["properties"])


def test_a_field_that_the_page_and_the_schema_give_apart_is_named() -> None:
    page = page_text()
    held = schema(FIRST)
    del held["properties"]["left_out_age"]
    held["properties"]["refused_calls"] = {"type": "boolean"}
    held["required"].remove("release")
    order, *others = field_problems(page, "The first line", held)
    assert order.startswith("the fields are ['ledger_format', ")
    assert others == [
        "release is given always, which the schema does not say",
        "refused_calls is no count in the schema",
        "left_out_age is no `true` or `false` in the schema",
    ]


def requirements(root: Path) -> dict[str, Requirement]:
    """Each requirement of the specs, by its id in the register."""
    register = register_rows((root / "docs/requirements.md").read_text(encoding="utf-8"))
    idents = {(row.capability, row.name): row.ident for row in register}
    found: dict[str, Requirement] = {}
    for (_, spec), rules in read_all(root)[0].specs.items():
        for rule in rules:
            ident = idents[(spec, rule.name)]
            assert ident not in found, f"two specs give {ident}, and this reads one text of each"
            found[ident] = rule
    return found


def requirement(ident: str) -> str:
    """The text of a requirement, on one line."""
    return requirements(ROOT)[ident].text.replace("\n", " ")


def test_the_page_gives_the_agent_and_the_activity_types_of_the_specs() -> None:
    page = page_text()
    named = re.findall(r"(?:: |, and |, )([A-Za-z ]+?) (?:for|when) ", requirement("R6"))
    given = [code(row["Activity type"]) for row in table(page, "The activity types")]
    assert given == [name.lower().replace(" ", "-") for name in named]
    given = [code(row["Agent"]) for row in table(page, "The agents")]
    assert given == re.findall(r"in this version always `([^`]+)`", requirement("R290"))


# What each scenario judges.


class Refused(NamedTuple):
    """Lines that the schema refuses."""

    schema: str
    lines: Sequence[str | dict[str, object]]


class Beyond(NamedTuple):
    """Lines that the report refuses and no schema can: the schema takes each, or no JSON reader
    gives a value of it to check. The name is that of an item of the page's list."""

    item: str
    schema: str
    lines: Sequence[str | bytes | dict[str, object]]


class Accepted(NamedTuple):
    """Lines that the report counts."""

    schema: str
    lines: Sequence[dict[str, object]]


class Aside(NamedTuple):
    """Why the scenario judges no line."""

    why: str


BEYOND = "What no schema can hold"
TWICE = "A field given twice"
PLACE = "Which line is the first"
KNOWN = "The names that the report knows"
CALENDAR = "A day that the calendar does not have"
DIGITS = "How a whole number is written"
DIFFER = "Two entries of one call that differ"
UNREAD = "A line that a JSON reader does not read"
BYTES = "The file's bytes"

COUNTS = [name for name, held in entry().items() if type(held) is int]
FLAGS = [name for name, held in first_line().items() if type(held) is bool]
MARKS = [name for name, held in entry().items() if type(held) is bool]
MARKUP = [
    "[x](https://example.com)",
    "![x](https://example.com/x.png)",
    "@octocat",
    "::error::x",
]
BOM = b"\xef\xbb\xbf"
# Python 3.15 reads 100,000 levels, and a process's stack holds no reader's calls for this many.
TOO_DEEP = "[" * 1_000_000 + "]" * 1_000_000
DEEP = "[" * 100 + "]" * 100
DIGITS_BY_THE_THOUSAND = "9" * 5000
POINTER = b"version https://git-lfs.github.com/spec/v1\n"
HIDES = "how GitHub shows a pull request's diff, whatever a line says"
PRICES = "how the price table prices a day, whatever a line says"
TEN_DIGITS = "9" * 10

Placement = Refused | Beyond | Accepted | Aside
PLACED: dict[str, list[Placement]] = {
    # R14
    "A price change applies from its date": [Aside(PRICES)],
    "Usage before any known price is named, not priced": [
        Accepted(ENTRY, [entry(utc_day="2020-01-01")]),
    ],
    "An entry from the future is refused": [
        Beyond(CALENDAR, ENTRY, [entry(utc_day="2999-12-31")]),
    ],
    "A changed combination reprices nothing earlier": [Aside(PRICES)],
    "Every price in the table has an effective date": [Aside(PRICES)],
    # R35
    "A ledger count that is not a whole number within the ceiling is refused": [
        Refused(
            ENTRY,
            [
                entry(**{name: bad})
                for name in COUNTS
                for bad in (-1, 0.5, "7", VALUES["The count ceiling"] + 1)
            ],
        ),
    ],
    "A ledger count given as `true` or `false` is refused": [
        Refused(ENTRY, [entry(**{name: flag}) for name in COUNTS for flag in (True, False)]),
    ],
    "A ledger count given as not-a-number is refused": [
        Refused(ENTRY, [with_text(entry(), input_tokens="NaN")]),
    ],
    "A ledger count too large to hold is refused": [
        Refused(ENTRY, [with_text(entry(), input_tokens="1e999")]),
        Beyond(UNREAD, ENTRY, [with_text(entry(), input_tokens=DIGITS_BY_THE_THOUSAND)]),
    ],
    "A whole number that is not written as digits alone is refused": [
        Beyond(
            DIGITS,
            ENTRY,
            [
                with_text(entry(), input_tokens=text)
                for text in ("5.0", "5e0", "-0", "4.0000000000000001")
            ],
        ),
    ],
    "A ledger flag that is not `true` or `false` is refused": [
        Refused(
            FIRST, [first_line(**{name: bad}) for name in FLAGS for bad in (1, 0, "true", None)]
        ),
        Refused(ENTRY, [entry(**{name: bad}) for name in MARKS for bad in (1, 0, "true", None)]),
    ],
    "A ledger field given as `null` is refused": [
        Refused(ENTRY, [entry(**{name: None}) for name in entry()]),
        Refused(FIRST, [first_line(**{name: None}) for name in first_line()]),
    ],
    "A ledger line that gives a field twice is refused": [
        Beyond(TWICE, ENTRY, [with_text(entry(), input_tokens='7,"input_tokens":8')]),
    ],
    "A ledger line with a field that the format does not name is refused": [
        Refused(ENTRY, [entry(session="x"), entry(Model="claude-code"), entry(**{"": 0})]),
        Refused(FIRST, [first_line(started="2026-12-31T09:00:00Z")]),
    ],
    "A ledger line nested too deeply is refused": [
        Refused(ENTRY, [entry(model=["x"]), entry(model={"name": "x"}), entry(input_tokens=[1])]),
        Refused(ENTRY, [with_text(entry(), model=DEEP)]),
        Beyond(UNREAD, ENTRY, [with_text(entry(), model=TOO_DEEP)]),
    ],
    "A ledger day that is not a date is refused": [
        Beyond(CALENDAR, ENTRY, [entry(utc_day="2026-02-30"), entry(utc_day="0000-01-01")]),
        Refused(
            ENTRY,
            [
                entry(utc_day=day)
                for day in (
                    "2026-13-01",
                    "2026-00-10",
                    "2026-01-32",
                    "2026-01-00",
                    "2026-1-01",
                    "20261231",
                    "2026-12-31T00:00:00Z",
                    "today",
                )
            ],
        ),
    ],
    # R59
    "A copied entry is counted once": [Accepted(ENTRY, [entry()])],
    "One call added twice is counted once": [Accepted(ENTRY, [entry(), entry()])],
    "Entries that differ only in how they are written are identical": [
        Accepted(ENTRY, [entry(), dict(reversed(entry().items()))]),
    ],
    "Entries of one call that disagree are refused": [
        Beyond(DIFFER, ENTRY, [entry(), entry(output_tokens=1)]),
    ],
    "A ledger file that a revert brings back is not counted again": [
        Aside("which of the files that a merge adds the report counts"),
    ],
    # R98
    "A name with markup is not shown as written": [
        Refused(ENTRY, [entry(model=text) for text in MARKUP]),
        Beyond(KNOWN, ENTRY, [entry(model="x-@octocat")]),
    ],
    "A provider with markup is not shown as written": [
        Refused(ENTRY, [entry(provider=text) for text in MARKUP]),
        Beyond(KNOWN, ENTRY, [entry(provider="x-@octocat")]),
    ],
    "An activity type that the report does not know is refused": [
        Refused(ENTRY, [entry(activity_type=text) for text in MARKUP]),
        Beyond(KNOWN, ENTRY, [entry(activity_type="planning")]),
    ],
    "An agent that the report does not know is refused": [
        Refused(ENTRY, [entry(agent=text) for text in MARKUP]),
        Beyond(KNOWN, ENTRY, [entry(agent="another-agent"), entry(agent="unknown")]),
    ],
    "A later release's agent costs an earlier report only its own lines": [
        Beyond(KNOWN, ENTRY, [entry(agent="another-agent")]),
        Accepted(ENTRY, [entry()]),
    ],
    # R102
    "An unreadable ledger line is counted and the report completes": [
        Beyond(UNREAD, ENTRY, ["{\n", "\n", b"\xff\n", written(entry())[:-2] + "\n"]),
    ],
    "A byte order mark inside a ledger file is refused with its line": [
        Beyond(UNREAD, ENTRY, [BOM + written(entry()).encode()]),
    ],
    # R158
    "A ledger file of an earlier version is read by that version's rules": [
        Aside("version 1 is the first"),
    ],
    "A ledger file of a version the report does not read is refused": [
        Refused(FIRST, [first_line(ledger_format=2), first_line(ledger_format=ABSENT), entry()]),
    ],
    "A ledger file whose first line breaks its version's rules is refused": [
        Refused(
            FIRST,
            [
                first_line(refused_calls=VALUES["The count ceiling"] + 1),
                first_line(session="x"),
                first_line(refused_calls="0"),
                first_line(release=1),
                *(first_line(**{name: ABSENT}) for name in first_line()),
            ],
        ),
        Beyond(TWICE, FIRST, [with_text(first_line(), left_out_age='true,"left_out_age":false')]),
    ],
    "A ledger file that is not plain UTF-8 is refused": [
        Beyond(
            UNREAD,
            FIRST,
            [BOM + written(first_line()).encode(), written(first_line()).encode("utf-16")],
        ),
    ],
    "A ledger file that holds only its first line is read": [
        Accepted(FIRST, [first_line(refused_calls=3), first_line(left_out_age=True)]),
    ],
    "A first line anywhere but first is refused": [
        Refused(ENTRY, [first_line()]),
        Beyond(PLACE, FIRST, [first_line()]),
    ],
    "A version is matched exactly, and chooses no code by its value": [
        Refused(
            FIRST,
            [first_line(ledger_format=bad) for bad in (True, "1", "os", 1.5, 0, -1, None)],
        ),
        Beyond(DIGITS, FIRST, [with_text(first_line(), ledger_format="1.0")]),
        Beyond(UNREAD, FIRST, [with_text(first_line(), ledger_format=DIGITS_BY_THE_THOUSAND)]),
    ],
    # R193
    "Ledger files of a later release are named, not quoted": [
        Accepted(FIRST, [first_line(release="9.9.9")]),
    ],
    "A ledger file of a later format is named too": [
        Refused(FIRST, [first_line(ledger_format=2, release="9.9.9")]),
    ],
    "A later release is told by its numbers": [
        Accepted(FIRST, [first_line(release="1.10.0"), first_line(release="1.9.0")]),
    ],
    "A release that is not in the format's form names no release": [
        Refused(
            FIRST,
            [
                first_line(release=bad)
                for bad in (
                    *("9.9", "v9.9.9", "09.9.9", "9.9.9-rc.1", 9),
                    *(f"{TEN_DIGITS}.9.9", f"9.{TEN_DIGITS}.9", f"9.9.{TEN_DIGITS}"),
                )
            ],
        ),
        Beyond(TWICE, FIRST, [with_text(first_line(), release='"1.0.0","release":"9.9.9"')]),
    ],
    # R302
    "A ledger marked as generated is named": [Aside(HIDES)],
    "A ledger with no such attribute is not named": [Aside(HIDES)],
    "An attribute set only at the pull request's head is named": [Aside(HIDES)],
    "A macro that sets `linguist-generated` is named": [Aside(HIDES)],
    "Attributes from outside the repository change nothing": [Aside(HIDES)],
    "A ledger file stored as an LFS pointer is named and refused": [
        Beyond(UNREAD, FIRST, [POINTER]),
    ],
    # R306
    "Capture on Windows writes line feeds alone": [
        Aside("what capture writes, which its own tests hold (task 2.1)"),
    ],
    "A ledger file whose lines end in CRLF is refused": [
        Beyond(BYTES, FIRST, [written(first_line())[:-1] + "\r\n"]),
    ],
    "A later line that ends in CRLF is refused alone": [
        Beyond(BYTES, ENTRY, [written(entry())[:-1] + "\r\n"]),
    ],
    "A ledger file whose lines end in a lone CR is refused": [
        Beyond(BYTES, ENTRY, [written(entry()).replace(",", ",\r", 1)]),
        Beyond(UNREAD, FIRST, [written(first_line())[:-1] + "\r" + written(entry())[:-1] + "\r"]),
    ],
    "A last line without a line feed is refused": [
        Beyond(BYTES, ENTRY, [written(entry())[:-1]]),
    ],
    "A line that holds U+2028 or U+0085 is one line": [
        Aside("where the report ends a line, not what the line may hold"),
    ],
    "The default branch's ledger files are split the same way": [
        Beyond(BYTES, ENTRY, [written(entry())[:-1] + "\r\n"]),
        Accepted(ENTRY, [entry()]),
    ],
    "The README gives every adopter the attribute line": [Aside("what the README says")],
}
# The requirements whose scenarios `PLACED` holds.
JUDGING = ("R14", "R35", "R59", "R98", "R102", "R158", "R193", "R302", "R306")


def placement_problems(root: Path, placed: Mapping[str, object]) -> list[str]:
    """Each scenario that judges a line and is placed nowhere, and each name that is no
    scenario's."""
    rules = requirements(root)
    judging = {scenario.name for ident in JUDGING for scenario in rules[ident].scenarios}
    assert judging, "the specs give no scenario that judges a line"
    return [
        *(f"{name}: is placed nowhere" for name in sorted(judging - placed.keys())),
        *(f"{name}: is no scenario" for name in sorted(placed.keys() - judging)),
    ]


def value_of(line: str | bytes | dict[str, object]) -> object:
    """What a JSON reader gives of a line, as Python's reads it from the file."""
    if isinstance(line, dict):
        line = written(line)
    return json.loads(line.decode() if isinstance(line, bytes) else line)


def test_every_scenario_that_judges_a_line_is_placed() -> None:
    assert placement_problems(ROOT, PLACED) == []


def test_a_scenario_that_is_placed_nowhere_is_named(tmp_path: Path) -> None:
    for folder in ("docs/requirements.md", "openspec"):
        source, copy = ROOT / folder, tmp_path / folder
        copy.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, copy)
        else:
            shutil.copy(source, copy)
    [spec] = tmp_path.glob("openspec/changes/*/specs/report-comment/spec.md")
    text = spec.read_text(encoding="utf-8")
    heading = "#### Scenario: A ledger day that is not a date is refused\n"
    planted = "#### Scenario: A new rule\n\n- **WHEN** a line comes\n- **THEN** it is refused\n\n"
    assert text.count(heading) == 1
    spec.write_text(text.replace(heading, planted + heading), encoding="utf-8")
    old = "A name with markup is not shown as written"
    placed = {name: held for name, held in PLACED.items() if name != old}
    assert placement_problems(tmp_path, placed | {"An old rule": []}) == [
        f"{old}: is placed nowhere",
        "A new rule: is placed nowhere",
        "An old rule: is no scenario",
    ]


@pytest.mark.parametrize("name", PLACED)
def test_each_schema_judges_a_scenario_s_lines_as_the_report_does(name: str) -> None:
    listed = items(page_text(), BEYOND)
    assert PLACED[name]
    for placement in PLACED[name]:
        if isinstance(placement, Aside):
            continue
        assert placement.lines
        for line in placement.lines:
            try:
                given = value_of(line)
            except (ValueError, RecursionError):
                assert isinstance(placement, Beyond) and placement.item == UNREAD, name
                continue
            expected = not isinstance(placement, Refused)
            assert accepts(placement.schema, given) is expected, given
            assert not (isinstance(placement, Beyond) and placement.item == UNREAD), given
        if isinstance(placement, Beyond):
            assert placement.item in listed


def test_each_item_that_no_schema_can_hold_is_what_a_scenario_decides() -> None:
    reached = {
        placement.item
        for placements in PLACED.values()
        for placement in placements
        if isinstance(placement, Beyond)
    }
    assert sorted(items(page_text(), BEYOND)) == sorted(reached)


# Every boundary of a line.


def longest() -> str:
    return "a" * VALUES["The longest name"]


def largest_entry(number: int = 0, **changes: object) -> dict[str, object]:
    """The largest entry that capture writes."""
    counts = dict.fromkeys(COUNTS, VALUES["The count ceiling"])
    names = ("provider", "model", "service_tier", "speed", "inference_region")
    held = {"call_id": call_id(f"msg_{number}"), **counts, **dict.fromkeys(names, longest())}
    return entry(**(held | changes))


def largest_first_line() -> dict[str, object]:
    return first_line(release=".".join(["9" * 9] * 3), refused_calls=VALUES["The count ceiling"])


# The fields that hold a name, which the hash and the day are not.
NAMES = [name for name, held in schema(ENTRY)["properties"].items() if bare(held) == ref("name")]


def test_each_schema_takes_a_line_at_every_boundary() -> None:
    sometimes = [name for name in entry() if name not in schema(ENTRY)["required"]]
    assert len(sometimes) == 5
    entries = [
        entry(),
        largest_entry(),
        largest_entry(agent=longest(), activity_type=longest()),
        entry(**dict.fromkeys(sometimes, ABSENT)),
        *(entry(**{name: ABSENT}) for name in sometimes),
        *(entry(**{name: count}) for name in COUNTS for count in (0, VALUES["The count ceiling"])),
        *(entry(**{name: text}) for name in NAMES for text in ("a", "9", "Z", longest())),
        entry(model="us.anthropic.claude-sonnet-4-5-20250929-v1:0"),
        entry(model="claude-haiku-4-5@20251001"),
        *(entry(**{mark: True}) for mark in MARKS),
        *(entry(utc_day=day) for day in ("2026-01-01", "2028-02-29", "2026-12-31", "2030-10-10")),
        dict(reversed(entry().items())),
    ]
    firsts = [
        first_line(),
        largest_first_line(),
        *(first_line(**{flag: True}) for flag in FLAGS),
        *(first_line(release=text) for text in ("0.0.0", "0.10.0", "10.20.30", "999999999.0.1")),
    ]
    assert [line for line in entries if not accepts(ENTRY, line)] == []
    assert [line for line in firsts if not accepts(FIRST, line)] == []


ARABIC_DIGIT, FULL_WIDTH_LETTER = chr(0x661), chr(0xFF41)


def test_each_schema_refuses_a_line_past_every_boundary() -> None:
    digest = call_id("msg_made_up")
    hashes = ["", digest[:-1], digest + "0", digest.upper(), digest + "\n", "g" + digest[1:]]
    firsts_of_a_name = [sign + "a" for sign in "._:@-"]
    names = ["", longest() + "a", "a\n", *firsts_of_a_name, "a b", "a/b", "a" + FULL_WIDTH_LETTER]
    days = ["", "2026-12-31\n", "2026-12-3" + ARABIC_DIGIT, " 2026-12-31", "2026-12-311"]
    releases = [
        *("", "1", "1.0", "1.0.0.0", "1.0.0\n", "01.0.0", "1.0.00", "1.0.0rc1", "v1.0.0"),
        *("1..0", "1.0.", "1.0.-1", "1.0." + ARABIC_DIGIT, "1.0.1234567890"),
    ]
    entries = [
        *(entry(call_id=bad) for bad in [*hashes, 1, None, digest[:-1] + ARABIC_DIGIT]),
        *(entry(**{name: bad}) for name in NAMES for bad in [*names, ARABIC_DIGIT, 1, True]),
        *(entry(utc_day=bad) for bad in [*days, 20261231]),
        *(entry(**{name: ABSENT}) for name in schema(ENTRY)["required"]),
    ]
    firsts = [first_line(release=bad) for bad in [*releases, 1.0, None]]
    whole: list[object] = [[], [entry()], 7, "x", True, False, None]
    assert [line for line in [*entries, *whole, {}] if accepts(ENTRY, line)] == []
    assert [line for line in [*firsts, *whole, {}] if accepts(FIRST, line)] == []


def test_a_line_nests_as_deep_as_the_page_says() -> None:
    def depth(held: object) -> int:
        if isinstance(held, dict):
            return 1 + max(map(depth, held.values()), default=0)
        assert not isinstance(held, list)
        return 0

    assert depth(largest_entry()) == depth(first_line()) == VALUES["How deep a line nests"]


# How large a file grows.


def smallest_entry(**changes: object) -> dict[str, object]:
    """The entry of the fewest bytes that the schema takes."""
    needed = {name: "a" for name in NAMES if name in schema(ENTRY)["required"]}
    sometimes = [name for name in entry() if name not in schema(ENTRY)["required"]]
    fewest = dict.fromkeys(COUNTS, 0) | needed | dict.fromkeys(sometimes, ABSENT)
    return entry(**(fewest | dict.fromkeys(MARKS, True) | changes))


def test_no_entry_is_smaller_than_the_smallest() -> None:
    smallest = smallest_entry()
    assert accepts(ENTRY, smallest)
    assert smallest.keys() == set(schema(ENTRY)["required"])
    texts = {name: held for name, held in smallest.items() if type(held) is str}
    assert [name for name, held in texts.items() if len(held) > 1] == ["call_id", "utc_day"]
    assert {held for held in smallest.values() if type(held) is not str} == {0, True}


def test_the_page_gives_the_size_of_a_line_and_how_many_the_size_bound_holds() -> None:
    lines = {
        "The smallest entry that the schema takes": smallest_entry(),
        "A typical entry": entry(),
        "The largest entry that capture writes": largest_entry(),
        "The largest first line": largest_first_line(),
    }
    rows = table(page_text(), "How large a file grows")
    given = {row["Line"]: (int(code(row["Bytes"])), row["In the size bound"]) for row in rows}
    bound = VALUES["A ledger file's size bound"]
    sizes = {name: len(written(line).encode()) for name, line in lines.items()}
    assert given == {
        name: (size, f"`{bound // size}`" if "entry" in name else "one for each file")
        for name, size in sizes.items()
    }


def most_counted() -> int:
    """The sum of the counts of the most entries that the size bound holds, each count at the
    ceiling."""
    line = smallest_entry(**dict.fromkeys(COUNTS, VALUES["The count ceiling"]))
    assert accepts(ENTRY, line)
    entries = VALUES["A ledger file's size bound"] // len(written(line))
    return entries * len(COUNTS) * VALUES["The count ceiling"]


def test_the_counts_of_the_largest_file_add_up_to_a_number_that_every_program_keeps() -> None:
    assert most_counted() <= KEPT_EXACTLY
    assert f"`{KEPT_EXACTLY}`" in page_text()


# What a secret scanner in an adopter's git hooks sees (T10, T43, DR-136, DR-380).


def found_secrets(file: Path, lines: Sequence[str]) -> list[tuple[str, int]]:
    """What detect-secrets, with its default plugins and filters, finds in a file."""
    file.write_text("".join(lines), encoding="utf-8")
    found = SecretsCollection()
    with default_settings():
        found.scan_file(str(file))
    return sorted((secret.type, secret.line_number) for _, secret in found)


def test_a_secret_scanner_finds_nothing_in_a_ledger_file_of_the_largest_lines(
    tmp_path: Path,
) -> None:
    lines = [
        written(largest_first_line()),
        *(written(largest_entry(number)) for number in range(200)),
        written(entry(model="us.anthropic.claude-sonnet-4-5-20250929-v1:0")),
    ]
    assert found_secrets(tmp_path / "ledger.jsonl", lines) == []


def test_the_scanner_finds_a_hash_in_a_field_whose_name_does_not_end_in_id(tmp_path: Path) -> None:
    line = written(entry()).replace('"call_id"', '"call_hash"')
    found = found_secrets(tmp_path / "ledger.jsonl", [written(first_line()), line])
    assert found == [("Hex High Entropy String", 2)]


# The configuration, whose form its own reader holds (tasks 2.1 and 4.1, DR-381).


def test_the_page_names_each_key_of_the_configuration_with_the_requirement_that_gives_it() -> None:
    keys = {code(row["Key"]): row for row in table(page_text(), "The configuration file")}
    decided = {name: row["Where it is decided"] for name, row in keys.items()}
    assert decided == {"enabled": "R171", "repository": "R296", "commit_before_push": "R320"}
    for name, ident in decided.items():
        assert f"`{name}`" in requirement(ident), f"{ident} gives no key {name}"


KEYS = {
    "enabled": ("`true` or `false`", "always"),
    "repository": (
        "`owner/name`, in the form that R296 gives",
        "where `enabled` is `true`, and held to its form wherever it is given",
    ),
    "commit_before_push": (
        "`true` or `false`",
        "where the repository turns the commit before a push off, or says that it is on",
    ),
}


def test_the_page_gives_the_values_of_each_key_of_the_configuration() -> None:
    rows = table(page_text(), "The configuration file")
    assert {code(row["Key"]): (row["Values"], row["Given"]) for row in rows} == KEYS


def test_the_page_s_examples_are_of_their_formats() -> None:
    lines, configuration = re.findall(r"^```json\n(.*?)^```$", page_text(), re.M | re.S)
    first, *entries = lines.splitlines(keepends=True)
    assert accepts(FIRST, json.loads(first))
    assert len(entries) == 2 and all(accepts(ENTRY, json.loads(line)) for line in entries)
    assert [written(json.loads(line)) for line in (first, *entries)] == [first, *entries]
    given = json.loads(configuration)
    assert given == {"enabled": True, "repository": "your-name/your-repository"}
    assert re.fullmatch("[a-z-]+/[a-z-]+", given["repository"]) and given.keys() <= KEYS.keys()
