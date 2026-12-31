"""The store's format, version 1, as `docs/ledger-format.md` gives it field by field and
`docs/schemas/store-1.json` holds it (R149, R192, DR-381).

The store lies on the person's own machine, so what it may hold is a promise to them: the
hashes of ids and paths, but for the few plain values that a take-back needs, and no field that
the page does not name (R149, R170, DR-174). The tests plant each departure in a store that
holds every field.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Iterator
from typing import Any

import pytest
from ledger_lines import ABSENT, call_id, entry
from schema_form import KEPT_EXACTLY
from test_ledger_format import (
    ENTRY,
    accepts,
    code,
    field_problems,
    items,
    page_text,
    requirement,
    schema,
    table,
    value,
)

STORE = "store-1.json"
# Each object of the store: the heading of its table on the page, and where its schema stands.
TABLES = {
    "The store": (),
    "A session": ("$defs", "session"),
    "An interval": ("$defs", "interval"),
    "A transcript": ("$defs", "transcript"),
    "A line too long to read": ("$defs", "long_line"),
    "A waiting call": ("$defs", "waiting"),
    "A flag due": ("$defs", "flag"),
    "A refused call due": ("$defs", "refused"),
    "A staged file": ("$defs", "staged"),
    "A take-back": ("$defs", "taken_back"),
}
ALREADY = ("The store", "A session")
# The fields that hold a plain text of the person's machine, and no other does (DR-174).
PLAIN = {"staged.worktree_name", "staged.transcript", "taken_back.worktree_name"}
# What R170 lets the notes of a staged file and of a take-back hold, in its words, by field.
NOTED = {
    "staged": {
        "path": "the file's path",
        "worktree_name": "its worktree's name",
        "branch": "hashes of its branch, session and command's `tool_use_id`",
        "session": "hashes of its branch, session and command's `tool_use_id`",
        "tool_use_id": "hashes of its branch, session and command's `tool_use_id`",
        "transcript": "its transcript's path",
        "flags": "its flags, refused calls and calls",
        "unknown_repository": "its flags, refused calls and calls",
        "refused": "its flags, refused calls and calls",
        "calls": "its flags, refused calls and calls",
        "noted": "SHALL hold only its time",
        "commit": "the step's own commit of it",
    },
    "taken_back": {
        "path": "that path and name",
        "worktree_name": "that path and name",
        "commit": "the commit found",
        "removed_from_index": "what it removed",
        "removed_from_working_tree": "what it removed",
        "noted": "a take-back's note only its time",
    },
}


def ref(name: str) -> dict[str, Any]:
    return {"$ref": f"#/$defs/{name}"}


FALSE = {"type": "boolean", "const": False}
TYPES: dict[str, dict[str, Any]] = {
    "`1`": {"type": "integer", "const": 1},
    "`true` or `false`": {"type": "boolean"},
    "`consent` or `age`": {"type": "string", "enum": ["consent", "age"]},
    "hash": ref("hash"),
    "hash or `false`": {"anyOf": [ref("hash"), FALSE]},
    "plain text": ref("plain"),
    "plain text or `false`": {"anyOf": [ref("plain"), FALSE]},
    "ledger file's path": ref("path"),
    "commit's id": ref("commit"),
    "release": ref("release"),
    "day": ref("day"),
    "time": ref("time"),
    "byte": ref("byte"),
    "entry": ref("entry"),
    "sessions, by their hashes": {"type": "object", "additionalProperties": ref("session")},
    "transcripts, by their hashes": {"type": "object", "additionalProperties": ref("transcript")},
    "days, by their calls' hashes": {"type": "object", "additionalProperties": ref("day")},
    "intervals": {"type": "array", "items": ref("interval")},
    "lines too long to read": {"type": "array", "items": ref("long_line")},
    "waiting calls": {"type": "array", "items": ref("waiting")},
    "flags due": {"type": "array", "items": ref("flag")},
    "refused calls due": {"type": "array", "items": ref("refused")},
    "staged files": {"type": "array", "items": ref("staged")},
    "take-backs": {"type": "array", "items": ref("taken_back")},
    "entries": {"type": "array", "items": ref("entry")},
}

SESSION, WORKTREE, BRANCH = (call_id(f"made up {kind}") for kind in ("session", "tree", "branch"))
TOOL_USE, CALL = call_id("made up tool use"), call_id("msg_made_up")
PATH = ".pr-cost/ledger/2026-12/" + "0123456789abcdef" * 2 + ".jsonl"
NOON = 1_798_718_400_000
# The last millisecond that a calendar of four-digit years gives, as Python's does.
END_OF_9999 = 253_402_300_799_999
PLACE = {"session": SESSION, "worktree": WORKTREE, "branch": BRANCH}


def full() -> dict[str, Any]:
    """A store that holds every field of the format."""
    flag = {"reason": "consent", **PLACE, "day": "2026-12-31"}
    refused = {**PLACE, "call": CALL, "day": "2026-12-31"}
    return {
        "version": 1,
        "fingerprint": call_id("made up fingerprint"),
        "sessions": {
            SESSION: {
                "intervals": [{"began": NOON, "last_run": NOON + 1, "ended": False}],
                "transcripts": {
                    call_id("made up path"): {
                        "read_to": 2048,
                        "open_from": 1024,
                        "long_lines": [{"begins": 0, "ends": 1024}],
                    }
                },
                "unknown_repository": True,
                "latest_time": NOON,
                "latest_release": "1.0.0",
                "last_run": NOON,
            }
        },
        "waiting": [{"entry": entry(), **PLACE}],
        "flags": [flag],
        "refused": [refused],
        "taken": {CALL: "2026-12-31"},
        "staged": [
            {
                "path": PATH,
                "worktree_name": "a worktree",
                "branch": BRANCH,
                "session": SESSION,
                "tool_use_id": TOOL_USE,
                "transcript": "/home/someone/.claude/projects/x/y.jsonl",
                "flags": [flag],
                "unknown_repository": False,
                "refused": [refused],
                "calls": [entry()],
                "noted": NOON,
                "commit": "0123456789abcdef0123456789abcdef01234567",
            }
        ],
        "taken_back": [
            {
                "path": PATH,
                "worktree_name": "a worktree",
                "commit": "0" * 64,
                "removed_from_index": True,
                "removed_from_working_tree": False,
                "noted": NOON,
            }
        ],
    }


def empty() -> dict[str, Any]:
    """A store that waits for nothing, as the first run that finds both switches on leaves it."""
    lists: dict[str, object] = {
        name: [] for name in ("waiting", "flags", "refused", "staged", "taken_back")
    }
    return {"version": 1, "fingerprint": "0" * 64, "sessions": {}, "taken": {}, **lists}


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


def planted(place: Place, given: object) -> dict[str, Any]:
    """The full store with the value given at a place, or without what stands there."""
    store = copy.deepcopy(full())
    held: Any = store
    for name in place[:-1]:
        held = held[name]
    if given is ABSENT:
        del held[place[-1]]
    else:
        held[place[-1]] = given
    return store


def held_at(place: tuple[str, ...]) -> Any:
    """The schema of the store at a place in its schema."""
    held = schema(STORE)
    for name in place:
        held = held[name]
    return held


@pytest.mark.parametrize("heading", TABLES)
def test_the_page_names_each_field_of_the_store_with_why_it_is_kept(heading: str) -> None:
    assert field_problems(page_text(), heading, held_at(TABLES[heading]), TYPES) == []
    for row in table(page_text(), heading):
        assert row["Why"], f"{row['Field']} gives no reason"
        assert heading not in ALREADY or row["How long it is kept"], f"{row['Field']} has no end"


def test_every_object_of_the_store_has_its_table() -> None:
    assert objects().keys() == {place[1] for place in TABLES.values() if place} | {"store", "entry"}


def test_a_waiting_call_is_an_entry_of_the_ledger_s_format() -> None:
    ledger, store = schema(ENTRY), schema(STORE)
    whole = {"$schema", "$defs", "title", "description"}
    assert {name: part for name, part in store["$defs"]["entry"].items() if name not in whole} == {
        name: part for name, part in ledger.items() if name not in whole
    }
    assert {name: store["$defs"][name] for name in ledger["$defs"]} == ledger["$defs"]


def test_a_store_that_holds_every_field_and_one_that_holds_none_are_of_the_format() -> None:
    assert accepts(STORE, full())
    assert accepts(STORE, empty())
    assert set(empty()) == set(full())


def objects() -> dict[str, Any]:
    """Each object of the store's schema, by its name."""
    held = schema(STORE)
    parts = {name: part for name, part in held["$defs"].items() if part["type"] == "object"}
    return {"store": held} | parts


def test_only_the_fields_that_a_take_back_needs_hold_a_plain_text() -> None:
    plain = {
        f"{name}.{field}"
        for name, part in objects().items()
        for field, given in part["properties"].items()
        if json.dumps(ref("plain"))[1:-1] in json.dumps(given)
    }
    assert plain == PLAIN


@pytest.mark.parametrize("note", NOTED)
def test_the_note_of_a_file_holds_only_what_its_requirement_lists(note: str) -> None:
    assert list(schema(STORE)["$defs"][note]["properties"]) == list(NOTED[note])
    words = requirement("R170")
    assert [thing for thing in NOTED[note].values() if thing not in words] == []


def test_the_full_store_holds_each_object_with_every_field() -> None:
    """So that a field which joins the format is read by each test that plants a fault in it."""
    given = [full(), *(part for _, part in places(full()) if isinstance(part, dict))]
    fields = [set(part) for part in given]
    lacking = [name for name, part in objects().items() if set(part["properties"]) not in fields]
    assert lacking == []


def test_a_store_leaves_out_only_what_the_page_says_that_it_may() -> None:
    parts = [place for place, _ in places(full()) if isinstance(place[-1], str)]
    by_hash = [place for place in parts if place[-1] in (SESSION, CALL, call_id("made up path"))]
    optional = {place for place in parts if accepts(STORE, planted(place, ABSENT))}
    inside_an_entry = {place for place in optional if "entry" in place[:-1] or "calls" in place}
    assert {place[-1] for place in optional - inside_an_entry - {*by_hash}} == {
        *("worktree", "branch", "call", "ends", "commit"),
    }
    assert not accepts(STORE, planted(("waiting", 0, "worktree"), ABSENT))
    assert not accepts(STORE, planted(("flags", 0, "branch"), ABSENT))


def test_no_place_of_the_store_takes_null_or_a_field_that_the_page_does_not_name() -> None:
    whole = list(places(full()))
    assert [place for place, _ in whole if accepts(STORE, planted(place, None))] == []
    places_of_objects = [place for place, part in whole if isinstance(part, dict)]
    maps = [("sessions",), ("sessions", SESSION, "transcripts"), ("taken",)]
    named = [place for place in places_of_objects if place not in maps]
    assert len(places_of_objects) - len(named) == len(maps)
    assert [place for place in named if accepts(STORE, planted((*place, "text"), "x"))] == []
    assert not accepts(STORE, full() | {"text": "x"})


def test_no_hash_of_the_store_takes_plain_text() -> None:
    digests = [
        place
        for place, part in places(full())
        if isinstance(part, str) and re.fullmatch("[0-9a-f]{64}", part) and place[-1] != "commit"
    ]
    assert len(digests) > 10
    for text in ("feature/x", "", "x" * 64, SESSION[:-1], SESSION + "\n", SESSION.upper()):
        assert [place for place in digests if accepts(STORE, planted(place, text))] == []


def test_false_says_that_there_is_none() -> None:
    main = [("waiting", 0, "worktree"), ("staged", 0, "worktree_name"), ("flags", 0, "worktree")]
    none = [("waiting", 0, "branch"), ("staged", 0, "branch"), ("taken_back", 0, "worktree_name")]
    for place in [*main, *none, ("refused", 0, "worktree"), ("refused", 0, "branch")]:
        assert accepts(STORE, planted(place, False)), place
        others: tuple[object, ...] = (True, 0, [], {})
        for given in others:
            assert not accepts(STORE, planted(place, given)), place
    assert not accepts(STORE, planted(("waiting", 0, "session"), False))


@pytest.mark.parametrize(
    "path",
    [
        PATH + "\n",
        "/" + PATH,
        "./" + PATH,
        PATH.replace("/", "\\"),
        PATH.replace(".pr-cost", "xpr-cost"),
        PATH.replace("2026-12/", "2026-12/../2026-12/"),
        PATH.replace("2026-12", "2026-13"),
        PATH.replace("0123", "012", 1),
        PATH.replace("abcdef", "ABCDEF", 1),
        PATH.replace(".jsonl", ".json"),
        ".git/config",
        "",
    ],
)
def test_a_path_that_the_step_would_not_write_is_not_of_the_format(path: str) -> None:
    for place in (("staged", 0, "path"), ("taken_back", 0, "path")):
        assert accepts(STORE, planted(place, PATH))
        assert not accepts(STORE, planted(place, path))


@pytest.mark.parametrize("commit", ["", "0" * 39, "0" * 41, "0" * 65, "HEAD", "0" * 40 + "\n"])
def test_a_commit_is_named_by_its_whole_id(commit: str) -> None:
    assert not accepts(STORE, planted(("staged", 0, "commit"), commit))
    assert accepts(STORE, planted(("staged", 0, "commit"), "a" * 64))


def test_a_time_and_a_byte_are_whole_numbers_that_every_program_keeps() -> None:
    in_a_transcript = ("sessions", SESSION, "transcripts", call_id("made up path"), "read_to")
    for place, most in (
        (("staged", 0, "noted"), END_OF_9999),
        (("sessions", SESSION, "last_run"), END_OF_9999),
        (in_a_transcript, KEPT_EXACTLY),
    ):
        assert accepts(STORE, planted(place, 0))
        assert accepts(STORE, planted(place, most))
        for given in (-1, 0.5, "0", True, most + 1):
            assert not accepts(STORE, planted(place, given)), place


# What the store's schema cannot hold, as the page lists it.

TRANSCRIPT = ("sessions", SESSION, "transcripts", call_id("made up path"))
NOT_HELD: dict[str, list[dict[str, Any] | str]] = {
    "The keys of an object by hashes": [planted(("taken", "feature/x"), "2026-12-31")],
    "A worktree without its branch": [
        planted(("refused", 0, "branch"), ABSENT),
        planted(("refused", 0, "worktree"), ABSENT),
    ],
    "A day that the calendar does not have": [
        planted(("flags", 0, "day"), "2026-02-30"),
        planted(("taken", CALL), "0000-01-01"),
    ],
    "Values that contradict each other": [
        planted(("sessions", SESSION, "intervals", 0, "last_run"), NOON - 1),
        planted((*TRANSCRIPT, "open_from"), 4096),
        planted((*TRANSCRIPT, "long_lines", 0), {"begins": 1024, "ends": 0}),
        planted(("waiting",), full()["waiting"] * 2),
    ],
    "A field given twice, and how a whole number is written": [
        json.dumps(full()).replace('"version": 1', '"version": 2, "version": 1'),
        json.dumps(full()).replace('"version": 1', '"version": 1.0'),
    ],
    "A transcript's path and a worktree's name": [
        planted(("staged", 0, "transcript"), chr(0xE9) + "\n"),
        planted(("taken_back", 0, "worktree_name"), ""),
    ],
}


def test_the_page_lists_what_the_schema_takes_and_the_step_never_writes() -> None:
    assert items(page_text(), "What the store's schema cannot hold") == list(NOT_HELD)
    for item, stores in NOT_HELD.items():
        for store in stores:
            assert accepts(STORE, json.loads(store) if isinstance(store, str) else store), item


def test_the_page_gives_the_store_s_folder_its_lock_and_its_modes() -> None:
    given = {row["What"]: code(row["Value"]) for row in table(page_text(), "Where the store lies")}
    assert given == {
        "Its folder, where the system numbers users": "pr-cost-<uid>",
        "Its folder elsewhere": "pr-cost",
        "Its file": "store.json",
        "Its lock": "store.lock",
        "The folder's mode": "0700",
        "The files' mode": "0600",
    }


def test_the_retention_window_is_the_one_that_the_specs_give() -> None:
    [days] = re.findall(r"retention window of ([0-9]+) days", requirement("R150"))
    assert int(days) == value("The retention window")
