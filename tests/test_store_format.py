"""The store's format, version 1, as `docs/ledger-format.md` gives it field by field and
`docs/schemas/store-1.json` holds it (R149, R192, R365, DR-396).

The store lies on the person's own machine, so what it may hold is a promise to them: the
hashes of ids and paths, but for the few plain values that a take-back needs, and no field that
the page does not name (R149, R170, DR-398). The tests plant each departure in a store that
holds every field.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

import pytest
from ledger_lines import ABSENT, call_id, entry
from schema_form import KEPT_EXACTLY
from test_ledger_format import (
    ENTRY,
    EVERYWHERE,
    VALUES,
    Place,
    accepts,
    bare,
    code,
    field_problems,
    items,
    page_text,
    places,
    ref,
    requirement,
    schema,
    table,
)
from test_ledger_format import planted as planted_in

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
# The fields that hold a plain text of the person's machine, and no other does (DR-398).
PLAIN = {"staged.worktree_name", "staged.transcript", "taken_back.worktree_name"}
# What R170 lets the notes of a staged file and of a take-back hold, in its words, by field.
NOTED = {
    "staged": {
        "path": "the file's path",
        "worktree_name": "its worktree's name",
        "branch": "hashes of its branch, session, agent and command's `tool_use_id`",
        "session": "hashes of its branch, session, agent and command's `tool_use_id`",
        "agent": "hashes of its branch, session, agent and command's `tool_use_id`",
        "tool_use_id": "hashes of its branch, session, agent and command's `tool_use_id`",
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


FALSE = {"type": "boolean", "const": False}
TYPES: dict[str, dict[str, Any]] = EVERYWHERE | {
    "`true`, `false` or time": {"anyOf": [{"type": "boolean"}, ref("time")]},
    "`true`, `false` or `clock`": {
        "anyOf": [{"type": "boolean"}, {"type": "string", "const": "clock"}]
    },
    "`consent` or `age`": {"type": "string", "enum": ["consent", "age"]},
    "hash": ref("hash"),
    "hash or `false`": {"anyOf": [ref("hash"), FALSE]},
    "plain text": ref("plain"),
    "plain text or `false`": {"anyOf": [ref("plain"), FALSE]},
    "ledger file's path": ref("path"),
    "commit's id": ref("commit"),
    "release or `false`": {"anyOf": [ref("release"), FALSE]},
    "time": ref("time"),
    "time or `false`": {"anyOf": [ref("time"), FALSE]},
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
TRANSCRIPT = ("sessions", SESSION, "transcripts", call_id("made up name.jsonl"))
INTERVAL = ("sessions", SESSION, "intervals", 0)
MISSED = ("sessions", SESSION, "missed")


def full() -> dict[str, Any]:
    """A store that holds every field of the format."""
    flag = {"reason": "consent", **PLACE, "day": "2026-12-31"}
    refused = {**PLACE, "call": CALL, "day": "2026-12-31"}
    return {
        "version": 1,
        "fingerprint": call_id("made up fingerprint"),
        "sessions": {
            SESSION: {
                "intervals": [
                    {
                        "release": "1.10.0",
                        "began": NOON - 200_000,
                        "last_run": NOON - 130_000,
                        "ended": False,
                        "unread": NOON - 65_000,
                    }
                ],
                "transcripts": {
                    call_id("made up name.jsonl"): {
                        "read_to": 2048,
                        "read_before": call_id("made up lines"),
                        "open_from": 1024,
                        "latest_line": NOON - 1,
                        "decided_to": NOON - 2,
                        "not_over": call_id("msg_made_up_later"),
                        "long_lines": [{"begins": 0, "ends": 1024}],
                    }
                },
                "unknown_repository": True,
                "latest_time": NOON,
                "release": "1.10.0",
                "missed": NOON,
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
                "agent": call_id("made up agent"),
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


def planted(place: Place, given: object) -> dict[str, Any]:
    """The full store with the value given at a place, or without what stands there."""
    store: dict[str, Any] = planted_in(full(), place, given)
    return store


@pytest.mark.parametrize("heading", TABLES)
def test_the_page_names_each_field_of_the_store_with_why_it_is_kept(heading: str) -> None:
    assert field_problems(page_text(), heading, schema(STORE, *TABLES[heading]), TYPES) == []
    for row in table(page_text(), heading):
        assert row["Why"], f"{row['Field']} gives no reason"
        assert heading not in ALREADY or row["How long it is kept"], f"{row['Field']} has no end"


def test_a_waiting_call_is_an_entry_of_the_ledger_s_format() -> None:
    ledger, entry_here = schema(ENTRY), schema(STORE, "$defs", "entry")
    judging = ledger.keys() - {"$schema", "$defs", "title", "description"}
    assert bare(entry_here) == {name: bare(ledger[name]) for name in judging}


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
    named = [place for place, _ in places(full()) if isinstance(place[-1], str)]
    by_hash = [place for place in named if place[-1] in (SESSION, CALL, TRANSCRIPT[-1])]
    optional = {place for place in named if accepts(STORE, planted(place, ABSENT))}
    of_the_ledger = {place for place in optional if "entry" in place[:-1] or "calls" in place}
    refused = [("refused", 0), ("staged", 0, "refused", 0)]
    assert optional - of_the_ledger - {*by_hash} == {
        *((*place, name) for place in refused for name in ("worktree", "branch", "call")),
        (*TRANSCRIPT, "long_lines", 0, "ends"),
        ("staged", 0, "commit"),
    }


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
    lines: list[Place] = [(*TRANSCRIPT, "latest_line"), (*TRANSCRIPT, "decided_to")]
    times: list[Place] = [(*INTERVAL, "unread"), *lines]
    other: list[Place] = [(*TRANSCRIPT, "not_over"), ("staged", 0, "agent")]
    other += [("refused", 0, "worktree")]
    for place in [*main, *none, *other, ("refused", 0, "branch"), *times]:
        assert accepts(STORE, planted(place, False)), place
        others: tuple[object, ...] = (True, [], {})
        for given in others if place in times else (*others, 0):
            assert not accepts(STORE, planted(place, given)), place
    for place in (("waiting", 0, "session"), (*TRANSCRIPT, "read_before")):
        assert not accepts(STORE, planted(place, False)), place


def test_a_missed_run_is_none_or_one_or_the_time_of_the_second() -> None:
    for given in (False, True, NOON):
        assert accepts(STORE, planted(MISSED, given))
    others: tuple[object, ...] = (-1, 1.5, "1", [], {}, None)
    for other in others:
        assert not accepts(STORE, planted(MISSED, other))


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
    for place, most in (
        (("staged", 0, "noted"), END_OF_9999),
        (("sessions", SESSION, "last_run"), END_OF_9999),
        ((*TRANSCRIPT, "latest_line"), END_OF_9999),
        ((*TRANSCRIPT, "read_to"), KEPT_EXACTLY),
    ):
        assert accepts(STORE, planted(place, 0))
        assert accepts(STORE, planted(place, most))
        for given in (-1, 0.5, "0", True, most + 1):
            assert not accepts(STORE, planted(place, given)), place


def with_all(*given: tuple[Place, object]) -> dict[str, Any]:
    """The full store with each of these values at its place."""
    store = full()
    for place, value in given:
        store = planted_in(store, place, value)
    return store


NONE_MISSED = (MISSED, False)
RELEASE = ("sessions", SESSION, "release")
LONG_LINE = (*TRANSCRIPT, "long_lines", 0)
TWICE_OPEN = full()["sessions"][SESSION]["intervals"] * 2
# A store for each pair of values that contradict each other, which breaks that one alone.
CONTRADICTING: list[tuple[str, dict[str, Any]]] = [
    ("last_run before began", with_all(((*INTERVAL, "began"), NOON - 129_999))),
    ("open_from after read_to", with_all(((*TRANSCRIPT, "open_from"), 4096))),
    ("decided_to after latest_line", with_all(((*TRANSCRIPT, "latest_line"), False))),
    ("decided_to after latest_line", with_all(((*TRANSCRIPT, "decided_to"), NOON))),
    ("latest_line after latest_time", with_all(((*TRANSCRIPT, "latest_line"), NOON + 1))),
    (
        "last_run after latest_time",
        with_all(((*INTERVAL, "last_run"), NOON + 1), ((*INTERVAL, "unread"), False), NONE_MISSED),
    ),
    ("unread after latest_time", with_all(((*INTERVAL, "unread"), NOON + 1))),
    ("missed after latest_time", with_all((MISSED, NOON + 1))),
    ("two open intervals of one release", with_all((INTERVAL[:-1], TWICE_OPEN))),
    ("release without its interval", with_all((RELEASE, "1.9.0"), NONE_MISSED)),
    ("release without its interval", with_all((INTERVAL[:-1], []), NONE_MISSED)),
    ("interval without a release", with_all((RELEASE, False), NONE_MISSED)),
    ("missed without a release", with_all((INTERVAL[:-1], []), (RELEASE, False), (MISSED, True))),
    ("missed too soon after last_run", with_all((MISSED, NOON - 70_000))),
    ("unread too soon after last_run", with_all(((*INTERVAL, "unread"), NOON - 70_000))),
    ("unread in an ended interval", with_all(((*INTERVAL, "ended"), True))),
    ("unread in an ended interval", with_all(((*INTERVAL, "ended"), "clock"))),
    ("line that ends before it begins", with_all((LONG_LINE, {"begins": 1024, "ends": 0}))),
    ("line that begins after read_to", with_all((LONG_LINE, {"begins": 2049}))),
    ("line that begins after read_to", with_all((LONG_LINE, {"begins": 2049, "ends": 4096}))),
    ("call that waits twice", with_all((("waiting",), full()["waiting"] * 2))),
]

# What the store's schema cannot hold, as the page lists it.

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
    "Values that contradict each other": [store for _, store in CONTRADICTING],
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


def later(one: int, other: int, by: int = 0) -> bool:
    """Whether a time is later than another by more than this. Where one is `false`, it is not
    given, and so no later than any."""
    return one is not False and (other is False or one > other + by)


def relations(store: dict[str, Any]) -> Iterator[tuple[str, bool]]:
    """Each pair of values that the page has contradict each other, and whether they do here."""
    minute = VALUES["The time that a run may take"] * 1000
    ids = [one["entry"]["call_id"] for one in store["waiting"]]
    yield "call that waits twice", len(ids) > len({*ids})
    for session in store["sessions"].values():
        latest, intervals, release = (
            session[name] for name in ("latest_time", "intervals", "release")
        )
        still_open = [one["release"] for one in intervals if not one["ended"]]
        own = [one["last_run"] for one in intervals if one["release"] == release]
        missed = session["missed"] if type(session["missed"]) is int else False
        yield "two open intervals of one release", len(still_open) > len({*still_open})
        yield "release without its interval", release is not False and not own
        yield "interval without a release", release is False and bool(intervals)
        yield "missed without a release", release is False and session["missed"] is not False
        yield "missed after latest_time", later(missed, latest)
        soon = bool(own) and not later(missed, own[-1], minute)
        yield "missed too soon after last_run", missed is not False and soon
        for one in intervals:
            unread, last_run = one["unread"], one["last_run"]
            yield "last_run before began", one["began"] > last_run
            yield "last_run after latest_time", later(last_run, latest)
            yield "unread after latest_time", later(unread, latest)
            soon = not later(unread, last_run, minute)
            yield "unread too soon after last_run", unread is not False and soon
            yield "unread in an ended interval", unread is not False and bool(one["ended"])
        for one in session["transcripts"].values():
            yield "open_from after read_to", one["open_from"] > one["read_to"]
            yield "latest_line after latest_time", later(one["latest_line"], latest)
            yield "decided_to after latest_line", later(one["decided_to"], one["latest_line"])
            for line in one["long_lines"]:
                ends = line.get("ends", line["begins"])
                yield "line that ends before it begins", ends < line["begins"]
                yield "line that begins after read_to", line["begins"] > one["read_to"]


def contradictions(store: dict[str, Any]) -> list[str]:
    return [name for name, contradicts in relations(store) if contradicts]


def test_each_store_that_contradicts_itself_is_told_from_one_that_runs_leave() -> None:
    """So that the check which reads what runs leave, in the tests of the sample sessions, finds
    a store that the capture step would treat as removed (R153)."""
    assert contradictions(full()) == []
    for name, store in CONTRADICTING:
        assert contradictions(store) == [name]
    assert {name for name, _ in relations(full())} == {name for name, _ in CONTRADICTING}


def test_the_page_gives_the_store_s_folder_its_lock_and_its_modes() -> None:
    """The values stand here until the capture step has them, which task 2.1 builds, and the
    surface manifest, of task 6.1, which a test then reads them from."""
    given = {row["What"]: code(row["Value"]) for row in table(page_text(), "Where the store lies")}
    assert given == {
        "Its folder, where the system numbers users": "pr-cost-<uid>",
        "Its folder elsewhere": "pr-cost",
        "Its file": "store.json",
        "Its lock": "store.lock",
        "How the lock is held, where the system has it": "flock",
        "How the lock is held on Windows": "msvcrt.locking",
        "The folder's mode": "0700",
        "The files' mode": "0600",
    }


def test_the_retention_window_is_the_one_that_the_specs_give() -> None:
    [days] = re.findall(r"retention window of ([0-9]+) days", requirement("R150"))
    assert int(days) == VALUES["The retention window"]


def test_what_it_takes_to_take_a_session_over_is_what_the_specs_give() -> None:
    """A copy of an earlier release holds these two for the later ones, so a release that changes
    either writes another version of the store (R363, R364)."""
    words = requirement("R363")
    assert "Once two are counted" in words and "over a minute after the second" in words
    [missed] = [
        row["What it holds"]
        for row in table(page_text(), "A session")
        if row["Field"] == "`missed`"
    ]
    assert "where it has missed two the time of the run that showed the second" in missed
    assert VALUES["The runs that a later release misses"] == 2
    assert VALUES["The time that a run may take"] == 60
    assert "a timeout below one minute" in requirement("R362")


def test_the_page_says_of_which_bytes_each_hash_is_taken() -> None:
    """Two releases share a store, and find each other's notes by these hashes alone (R192)."""
    hashed = {row["What"] for row in table(page_text(), "What each hash is taken of")}
    assert hashed == {
        "A session's id, an agent's id, a message's id and a `tool_use_id`",
        "A transcript's file name",
        "What stands before a place in a transcript",
        "A worktree's name",
        "A branch's name",
        "The fingerprint",
    }
    in_the_store = {
        place[-1]
        for place, held in places(full())
        if isinstance(held, str) and re.fullmatch("[0-9a-f]{64}", held)
    }
    assert in_the_store - {"commit", "call_id"} == {
        *("fingerprint", "session", "agent", "worktree", "branch", "call", "tool_use_id"),
        "read_before",
        "not_over",
    }
