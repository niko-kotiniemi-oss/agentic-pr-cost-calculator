"""The sample sessions of `tests/sessions.py`, before any code reads one (task 1.1 of
`add-pr-cost-calculator`).

A sample that differs from what Claude Code writes, without saying so, lets every test of capture
pass while real calls are left out (T414), and a line copied from a real session would be public
(T417). So each line fits the shape that the walking skeleton's run kept, or its sample names the
path, the scenario that it departs for and what its form rests on (R292, DR-305); each text says
that it is made up, is a place that a test makes, or stands on the short list below; and a sample
of which the step is to make nothing has a twin that differs in the named part alone, of which it
is to make something, so that no test passes because nothing was read.
"""

from __future__ import annotations

import io
import json
import re
import string
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import datetime, timedelta
from functools import cache
from pathlib import Path
from typing import Any

import pytest
import sessions
from private_references import found_in
from sessions import (
    ABSENT,
    FIXTURES,
    GUESS,
    PLANTED,
    WHOLE,
    Append,
    Change,
    Fixture,
    Git,
    Hook,
    Places,
    Put,
    Sample,
    Step,
    happen,
    lay_out,
    places_in,
    store_of,
    transcripts_of,
)
from shape import entries_of, type_name
from test_ledger_format import accepts, requirement
from test_repository import tracked_files
from test_store_format import STORE
from test_store_format import full as full_store
from test_threat_model import index

ROOT = Path(__file__).resolve().parents[1]
SHAPE = {
    (entry["path"], entry["type"])
    for entry in json.loads((ROOT / "tests/fixtures/transcript-shape.json").read_text())
}
USAGE = "message.usage"
PAGE = re.compile(
    r"https://(?:code|platform)\.claude\.com/docs/en/[a-z0-9/-]+, read 20\d\d-\d\d-\d\d"
)
RESTS_ON = re.compile(re.escape(GUESS) + r"A(\d+)")
ASSUMPTION = re.compile(r"^## A(\d+)\. ", re.M)

# Every text of a sample that neither says that it is made up nor is a place: the words of a
# line's and a hook's form, the tools' names, the model and the prices' words that a price table
# will list, and the few commands that hold no text of a person's.
PLAIN = frozenset(
    """
    assistant user system attachment message text tool_use tool_result compact_boundary auto
    compaction advisor_message fallback_message end_turn standard global external default
    claude-opus-4-1-20250805 claude-haiku-4-5-20251001 amazon-bedrock web-fetch resume compact
    Agent Bash Edit Glob Grep NotebookEdit PowerShell Read Task WebFetch WebSearch Write
    SessionStart SessionEnd PreToolUse PostToolUse PostToolUseFailure Stop StopFailure
    SubagentStop startup other rate_limit
    CLAUDE_CODE_USE_BEDROCK 1
    """.split()
) | {"git status", ""}
# The texts that a hostile sample plants in place of a count or a time, which could not say so.
PLAIN |= {"230", "9999-12-31T23:59:59.999Z", "2026-12-31T12:00:20.000"}
TIME = re.compile(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?(?:Z|[+-]\d\d:\d\d)")


@cache
def known_usage() -> tuple[frozenset[str], dict[str, frozenset[str]]]:
    """The names under `message.usage` that R349 gives: those at its top, and those of each block
    that the step reads into."""
    words = requirement("R349")
    blocks = {
        block: frozenset(names)
        for block, *names in re.findall(r"`(\w+)`'s `(\w+)` and `(\w+)`", words)
    }
    nested = frozenset().union(*blocks.values())
    top = {name for name in re.findall(r"`(\w+)`", words) if name not in nested}
    return frozenset(top - {"message"}), blocks


def departing(line: object) -> set[str]:
    """Each path of a line at which the kept shape gives nothing of its type, and each name below
    `message.usage` that `usage-capture` does not give."""
    if not isinstance(line, dict):
        return {WHOLE}
    unnamed: set[str] = set()
    given = entries_of(line, unnamed)
    top, blocks = known_usage()
    paths = unnamed | {path for path, kind in given if (path, kind) not in SHAPE}
    message = line.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    for name, held in usage.items() if isinstance(usage, dict) else ():
        if name not in top:
            paths.add(f"{USAGE}.{name}")
        for below, value in held.items() if name in blocks and isinstance(held, dict) else ():
            if below not in blocks[name] or type_name(value) != "number":
                paths.add(f"{USAGE}.{name}.{below}")
    return paths


def read(line: bytes) -> object:
    """What a reader of JSON reads from a line, and None, which departs as a whole, from one that
    it does not read."""
    try:
        return json.loads(line)
    except (ValueError, RecursionError):
        return None


@cache
def scenarios() -> frozenset[str]:
    found = index(ROOT).scenarios
    return frozenset(f"{spec}: {title}" for spec, titles in found.items() for title in titles)


@cache
def assumptions() -> frozenset[str]:
    pages = (ROOT / "docs/assumptions").glob("*.md")
    return frozenset(ident for page in pages for ident in ASSUMPTION.findall(page.read_text()))


def basis_problems(basis: str, plants: str) -> list[str]:
    if PAGE.fullmatch(basis) or (basis == PLANTED and plants):
        return []
    guess = RESTS_ON.fullmatch(basis)
    if guess and guess[1] in assumptions():
        return []
    return [f"rests on {basis!r}, which is no page with its day and no assumption"]


def fit_problems(fixture: Fixture, steps: Iterable[Step]) -> list[str]:
    """Each way in which a sample's lines leave the kept shape unsaid, and each departure that it
    names for nothing (R292)."""
    problems, met = [], set()
    for lines in transcripts_of(steps).values():
        for number, line in enumerate(lines.split(b"\n"), start=1):
            paths = departing(read(line)) if line else set()
            met |= paths
            problems += [
                f"line {number} departs at {path}" for path in sorted(paths - {*fixture.departs})
            ]
        if not lines.endswith(b"\n"):
            problems.append("a transcript that ends within a line")
    for path, departure in fixture.departs.items():
        if path not in met:
            problems.append(f"no line departs at {path}")
        if departure.scenario not in scenarios():
            problems.append(f"{path} names no scenario: {departure.scenario}")
        problems += [f"{path} {told}" for told in basis_problems(departure.basis, fixture.plants)]
    if fixture.rests_on:
        problems += [f"its form {told}" for told in basis_problems(fixture.rests_on, "")]
    return [f"{fixture.name}: {problem}" for problem in problems]


def texts(held: object) -> Iterator[str]:
    """Each text of a value, at any depth, but for the names of fields."""
    if isinstance(held, str):
        yield held
    elif isinstance(held, Mapping):
        for value in held.values():
            yield from texts(value)
    elif isinstance(held, list | tuple):
        for value in held:
            yield from texts(value)


def is_made_up(text: str, places: Places) -> bool:
    if "made up" in re.sub("[-_./]", " ", text.lower()) or text in PLAIN:
        return True
    return text.startswith((str(places.above), str(places.home))) or bool(TIME.fullmatch(text))


def value_problems(fixture: Fixture, steps: Iterable[Step], places: Places) -> list[str]:
    """Each text that could be one of a real session, and each private reference (T417)."""
    problems = []
    for step in steps:
        if isinstance(step, Append):
            held = step.line if isinstance(step.line, Mapping) else read(step.line)
            lines = [step.data.decode("utf-8", "backslashreplace")]
        elif isinstance(step, Hook):
            held = {**step.given, **step.environment}
            lines = [json.dumps(held, default=str)]
        else:
            held, lines = None, [step.shown()]
        found = list(texts(held))
        problems += [f"not made up: {text!r}" for text in found if not is_made_up(text, places)]
        problems += [
            f"a private reference in {text!r}" for text in [*found, *lines] if found_in(text)
        ]
        addresses = re.findall(r"[\w.+-]+@[\w.-]+", " ".join([*found, *lines]))
        problems += [
            f"an address: {address}"
            for address in addresses
            if not address.endswith("@example.com")
        ]
    return [f"{fixture.name}: {problem}" for problem in problems]


def parts(held: object, place: str = "") -> Iterator[tuple[str, object]]:
    """Each value of a step by its path, which a list adds nothing to."""
    if isinstance(held, Mapping) and held:
        for name, value in held.items():
            yield from parts(value, f"{place}.{name}" if place else str(name))
    elif isinstance(held, list | tuple) and held:
        for value in held:
            yield from parts(value, place)
    else:
        yield place, held


def without(steps: Sequence[Step], apart: Iterable[str]) -> list[tuple[str, object]]:
    """Every value of the steps, but for the steps and the paths named, with all below a path."""
    left = [step for step in steps if step.mark not in apart]
    found = [
        (type(step).__name__, *part)
        for step in left
        for part in [("happens", True), *parts(step.held())]
    ]
    named = tuple(apart)
    below = tuple(f"{path}." for path in named)
    return [
        (f"{kind} {path}", value)
        for kind, path, value in found
        if path not in named and not path.startswith(below)
    ]


def twin_problems(
    fixture: Fixture, registry: Mapping[str, Fixture], steps_of: Callable[[Fixture], list[Step]]
) -> list[str]:
    """Each way in which a sample of which nothing is to be made could pass whatever the step does
    (T414): it has no twin of which something is made, or differs from it in more or less than it
    names."""
    if not fixture.never:
        return [f"{fixture.name}: has a twin for nothing"] if fixture.twin or fixture.apart else []
    twin = registry.get(fixture.twin)
    if twin is None or twin.never:
        return [f"{fixture.name}: has no twin of which something is made"]
    ours, theirs = steps_of(fixture), steps_of(replace(twin, name=fixture.name))
    problems = []
    if without(ours, fixture.apart) != without(theirs, fixture.apart):
        problems.append(f"{fixture.name}: differs from {twin.name} in more than it names")
    for part in fixture.apart:
        others = [other for other in fixture.apart if other != part]
        if without(ours, others) == without(theirs, others):
            problems.append(f"{fixture.name}: does not differ from {twin.name} in {part}")
    return problems


def registry_problems(registry: Mapping[str, Fixture]) -> list[str]:
    problems = [] if registry else ["there is no sample"]
    for name, fixture in registry.items():
        if fixture.name != name or not re.fullmatch("[a-z][a-z0-9_]*", name):
            problems.append(f"{name}: is no name of its own")
        if not fixture.purpose or not fixture.purpose.endswith("."):
            problems.append(f"{name}: says in no sentence what it is for")
        if name.startswith("hostile_") != bool(fixture.plants):
            problems.append(f"{name}: is hostile in its name or in what it plants, not in both")
    return problems


def built(fixture: Fixture, places: Places) -> list[Step]:
    return fixture.steps(places)


PLACES = places_in(Path("/made_up"))
ALL = list(FIXTURES.values())
NAMES = list(FIXTURES)


def test_the_registry_names_each_sample_and_what_it_is_for() -> None:
    assert registry_problems(FIXTURES) == []


@pytest.mark.parametrize("fixture", ALL, ids=NAMES)
def test_a_sample_holds_lines_that_fit_the_kept_shape_and_made_up_values(fixture: Fixture) -> None:
    steps = built(fixture, PLACES)
    assert any(transcripts_of(steps).values()), "the sample holds no line"
    assert any(isinstance(step, Hook) for step in steps), "no run reads the sample"
    assert fit_problems(fixture, steps) == []
    assert value_problems(fixture, steps, PLACES) == []


@pytest.mark.parametrize("fixture", ALL, ids=NAMES)
def test_a_sample_of_which_nothing_is_made_has_a_twin(fixture: Fixture) -> None:
    assert twin_problems(fixture, FIXTURES, lambda one: built(one, PLACES)) == []


def times(fixture: Fixture, places: Places) -> list[datetime]:
    """The time of each run of a sample and of each line that gives one, but for a planted one."""
    found = []
    for step in built(fixture, places):
        if isinstance(step, Hook):
            found.append(step.at)
        elif isinstance(step, Append) and isinstance(step.line, Mapping):
            given = step.line.get("timestamp")
            if isinstance(given, str) and fixture.plants != "timestamp":
                found.append(datetime.fromisoformat(given))
    return found


def test_a_sample_s_times_follow_the_time_at_which_its_session_starts() -> None:
    """So that a test can give a run's own time, and no call is left out for its age alone."""
    passed = timedelta(days=400, minutes=7)
    later = places_in(Path("/made_up"), PLACES.now + passed)
    for fixture in ALL:
        assert times(fixture, later) == [time + passed for time in times(fixture, PLACES)]
    given = {"timestamp": "2026-12-31T12:00:00.000Z"}
    fixed = Fixture("fixed", "A planted defect.", lambda s: s.prompt(given))
    assert times(fixed, later) == times(fixed, PLACES)


def shared_ids(steps: Iterable[Step]) -> list[str]:
    """Each id of a line that another line has, and each of a call in a second transcript."""
    lines: list[str] = []
    calls: list[str] = []
    for data in transcripts_of(steps).values():
        given = [line for line in map(read, data.split(b"\n")) if isinstance(line, dict)]
        lines += [str(line["uuid"]) for line in given if "uuid" in line]
        calls += {str(line["requestId"]) for line in given if "requestId" in line}
    return [ident for held in (lines, calls) for ident in held if held.count(ident) > 1]


def test_no_two_lines_and_no_two_calls_of_a_sample_share_an_id() -> None:
    for fixture in ALL:
        assert shared_ids(built(fixture, PLACES)) == [], fixture.name
    line = line_with()
    other = Append(PLACES.transcripts / "made_up_too.jsonl", {**line, "uuid": "made up"})
    _, twice = sample_of(line, line)
    _, once = sample_of(line)
    assert shared_ids(twice) == [str(line["uuid"])] * 2
    assert shared_ids([*once, other]) == [str(line["requestId"])] * 2


def test_only_a_sample_of_a_wrong_clock_has_a_run_before_what_it_reads() -> None:
    backwards = {
        fixture.name
        for fixture in ALL
        if any(isinstance(step, Hook) for step in built(fixture, PLACES))
        and times(fixture, PLACES) != sorted(times(fixture, PLACES))
    }
    assert backwards == {
        "clock_set_back",
        "line_dated_ahead_of_the_clock",
        "lines_out_of_order",
        "parent_written_after",
    }


# The steps of each sample that change a folder. The stand-in for a run leaves a store that holds
# every field where a run would have left its own, for the steps that change one.
PLAYED = [
    fixture
    for fixture in ALL
    if any(not isinstance(step, Append | Hook) for step in built(fixture, PLACES))
]


@pytest.mark.parametrize("fixture", PLAYED, ids=[fixture.name for fixture in PLAYED])
def test_a_sample_s_steps_can_happen(
    fixture: Fixture, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(places_in(tmp_path).home))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    places = lay_out(tmp_path)

    def run(hook: Hook) -> None:
        store = store_of(places, hook.user)
        if not store.parent.exists():
            store.parent.mkdir(mode=0o700)
            store.write_text(json.dumps(full_store()), encoding="utf-8")

    for step in built(fixture, places):
        happen(step, run)


def test_git_tells_the_places_of_a_sample_apart_as_the_specs_take_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(places_in(tmp_path).home))
    places = lay_out(tmp_path)

    def git(folder: Path, asked: str) -> Path:
        command = ["git", "-C", str(folder), "rev-parse", "--path-format=absolute", asked]
        said = subprocess.run(command, capture_output=True, text=True, check=True)
        return Path(said.stdout.rstrip("\n")).resolve()

    within = places.inside / "made_up_folder"
    within.mkdir()
    common = git(places.repository, "--git-common-dir")
    assert {git(at, "--git-common-dir") for at in (within, places.outside)} == {common}
    assert git(places.nested, "--git-common-dir") == (places.nested / ".git").resolve() != common
    assert places.nested.is_relative_to(places.repository)
    assert git(within, "--show-toplevel") == places.inside.resolve()
    assert places.inside.is_relative_to(places.repository)


@pytest.mark.parametrize(
    "fixture",
    [fixture for fixture in ALL if fixture.plants.startswith("the store")],
    ids=lambda fixture: fixture.name,
)
def test_a_store_with_a_planted_value_was_of_the_format_before(fixture: Fixture) -> None:
    [change] = [step for step in built(fixture, PLACES) if isinstance(step, Change)]
    assert accepts(STORE, full_store())
    assert not accepts(STORE, json.loads(change.to(json.dumps(full_store()).encode())))


def test_no_transcript_lies_beside_the_samples() -> None:
    """A transcript kept as a file is read by none of these tests, so it could be a real one."""
    kept = [path for path in tracked_files() if path.startswith("tests/")]
    assert len(kept) > 1
    assert [path for path in kept if path.endswith(".jsonl")] == []


def test_the_printed_form_of_every_sample_is_printable_ascii() -> None:
    for name in NAMES:
        out = io.StringIO()
        with redirect_stdout(out):
            assert sessions.main([name]) == 0
        printed = out.getvalue()
        assert set(printed) <= set(string.printable) - set("\x0b\x0c\r"), name
        assert len(printed) < 200_000, name


def test_a_sample_is_printed_from_a_shell_in_isolated_mode() -> None:
    command = [sys.executable, "-I", str(ROOT / "tests/sessions.py")]
    shown = subprocess.run([*command, "plain_reply"], capture_output=True, text=True, check=True)
    assert "msg_made_up_plain_reply_1" in shown.stdout
    listed = subprocess.run(command, capture_output=True, text=True)
    assert listed.returncode == 2
    assert "plain_reply" in listed.stderr


# What each check above finds in a sample that is wrong in one way.


def sample_of(*lines: object, **fields: Any) -> tuple[Fixture, list[Step]]:
    given: dict[str, Any] = {"name": "planted", "purpose": "A planted defect.", **fields}
    fixture = Fixture(build=lambda s: None, **given)
    steps: list[Step] = []
    for line in lines:
        held = line if isinstance(line, bytes | dict) else json.dumps(line).encode() + b"\n"
        steps.append(Append(PLACES.transcripts / "made_up.jsonl", held))
    return fixture, steps


def line_with(changes: Mapping[str, object] | None = None) -> dict[str, object]:
    """One line of a reply, with the changes given."""
    s = Sample(PLACES, "planted")
    s.prompt()
    s.reply(changes)
    line = s.steps[-1]
    assert isinstance(line, Append) and isinstance(line.line, dict)
    return line.line


UNKNOWN = "usage-capture: A usage field the step does not know is counted"


def departs(path: str, scenario: str = UNKNOWN, basis: str = GUESS + "A2") -> dict[str, Any]:
    return {"departs": {path: sessions.Departure(scenario, basis)}}


@pytest.mark.parametrize(
    ("changes", "path"),
    [
        ({"made_up": 1}, "made_up"),
        ({"message.made_up": 1}, "message.made_up"),
        ({"message.id": 7}, "message.id"),
        ({"message.stop_reason": None}, "message.stop_reason"),
        ({"message.usage.made_up": 1}, "message.usage.made_up"),
        ({"message.usage.input_tokens": "7"}, "message.usage.input_tokens"),
        (
            {"message.usage.server_tool_use.made_up": 1},
            "message.usage.server_tool_use.made_up",
        ),
        (
            {"message.usage.cache_creation.ephemeral_5m_input_tokens": "7"},
            "message.usage.cache_creation.ephemeral_5m_input_tokens",
        ),
    ],
)
def test_a_line_that_departs_from_the_shape_is_named_unless_its_sample_says_so(
    changes: dict[str, object], path: str
) -> None:
    line = line_with(changes)
    assert fit_problems(*sample_of(line)) == [f"planted: line 1 departs at {path}"]
    assert fit_problems(*sample_of(line, **departs(path))) == []


def test_a_line_that_no_reader_reads_departs_as_a_whole() -> None:
    for line in (b"made up\n", b'"made up"\n', b"\xff\n", b"[" * 200_000 + b"\n"):
        assert fit_problems(*sample_of(line)) == [f"planted: line 1 departs at {WHOLE}"]
        assert fit_problems(*sample_of(line, **departs(WHOLE))) == []
    torn = sample_of(json.dumps(line_with()).encode())
    assert fit_problems(*torn) == ["planted: a transcript that ends within a line"]


def test_a_departure_that_nothing_needs_or_that_rests_on_nothing_is_named() -> None:
    path = "message.usage.made_up"
    line = line_with({path: 1})
    unneeded = fit_problems(*sample_of(line_with(), **departs(path)))
    assert unneeded == [f"planted: no line departs at {path}"]
    other = "usage-capture: A scenario that no spec holds"
    found = fit_problems(*sample_of(line, **departs(path, scenario=other)))
    assert found == [f"planted: {path} names no scenario: {other}"]
    page = "https://code.claude.com/docs/en/hooks"
    for basis in (PLANTED, "", "guess", GUESS + "A9999", page, f"{page}, read today"):
        [problem] = fit_problems(*sample_of(line, **departs(path, basis=basis)))
        assert "which is no page with its day and no assumption" in problem
        assert fit_problems(*sample_of(line, **departs(path), rests_on=basis)) or not basis
    dated = f"{page}, read 2027-01-01"
    assert fit_problems(*sample_of(line, **departs(path, basis=dated), rests_on=dated)) == []
    planted = departs(path, basis=PLANTED)
    assert fit_problems(*sample_of(line, **planted, plants=path)) == []


@pytest.mark.parametrize(
    ("changes", "told"),
    [
        ({"message.content": "Please mend the build"}, "not made up: 'Please mend the build'"),
        ({"cwd": "/home/someone/work"}, "not made up: '/home/someone/work'"),
        ({"message.model": "claude-of-someone"}, "not made up: 'claude-of-someone'"),
        ({"message.id": "made up " + "msg" + "_01abcdefgh"}, "a private reference in"),
        ({"uuid": "made up " + "-".join(["0" * 8, *["0" * 4] * 3, "0" * 12])}, "a private ref"),
        ({"message.content": "made up, to someone@made-up.org"}, "an address: someone@"),
        ({"made up " + "toolu" + "_01abcdefgh": 1}, "a private reference in"),
    ],
)
def test_a_value_that_could_be_real_is_named(changes: dict[str, object], told: str) -> None:
    fixture, steps = sample_of(line_with(changes))
    found = value_problems(fixture, steps, PLACES)
    assert found and all(problem.startswith("planted: ") for problem in found)
    assert any(told in problem for problem in found)
    assert value_problems(*sample_of(line_with()), PLACES) == []


def test_a_hook_s_input_and_a_file_are_read_for_real_values_too() -> None:
    fixture, _ = sample_of()
    given = {"cwd": "/home/someone"}
    hook = Hook(PLACES.now, given, PLACES.repository)
    assert value_problems(fixture, [hook], PLACES) == ["planted: not made up: '/home/someone'"]
    put = Put(PLACES.home / "made_up", b"someone@made-up.org")
    assert value_problems(fixture, [put], PLACES) == ["planted: an address: someone@made-up.org"]


def twins(**fields: Any) -> dict[str, Fixture]:
    """A sample of which nothing is made, and its twin, which gives a working directory."""

    def made(s: Sample) -> None:
        s.prompt()
        s.reply()

    def unmade(s: Sample) -> None:
        s.prompt()
        s.reply({"cwd": ABSENT})

    given: dict[str, Any] = {"never": "recorded", "twin": "made", "apart": ("cwd",), **fields}
    return {
        "made": Fixture("made", "A twin.", made),
        "unmade": Fixture("unmade", "A planted defect.", unmade, **given),
    }


@pytest.mark.parametrize(
    ("fields", "told"),
    [
        ({}, []),
        ({"twin": ""}, ["unmade: has no twin of which something is made"]),
        ({"twin": "unmade"}, ["unmade: has no twin of which something is made"]),
        ({"apart": ()}, ["unmade: differs from made in more than it names"]),
        ({"apart": ("cwd", "type")}, ["unmade: does not differ from made in type"]),
        ({"never": ""}, ["unmade: has a twin for nothing"]),
    ],
)
def test_a_sample_that_could_pass_whatever_the_step_does_is_named(
    fields: dict[str, Any], told: list[str]
) -> None:
    registry = twins(**fields)
    found = twin_problems(registry["unmade"], registry, lambda one: built(one, PLACES))
    assert found == told


def test_a_step_that_only_one_twin_has_is_named_by_its_mark() -> None:
    extra = Git(PLACES.repository, ("status",), mark="the planted step")
    assert without([extra], ["the planted step"]) == []
    assert without([extra], ["words"]) != []


def test_a_registry_that_names_a_sample_badly_is_named() -> None:
    assert registry_problems({}) == ["there is no sample"]
    fixture, _ = sample_of()
    assert registry_problems({"planted": fixture}) == []
    wrong: dict[str, dict[str, Any]] = {
        "another": {},
        "Planted": {"name": "Planted"},
        "hostile_planted": {"name": "hostile_planted"},
        "planted": {"plants": "message.id"},
        "unsaid": {"name": "unsaid", "purpose": ""},
    }
    for name, fields in wrong.items():
        assert len(registry_problems({name: replace(fixture, **fields)})) == 1, name


def test_the_usage_fields_are_read_from_their_requirement() -> None:
    top, blocks = known_usage()
    kept = {path.removeprefix(USAGE + ".") for path, _ in SHAPE if path.startswith(USAGE + ".")}
    assert top == kept
    assert set(blocks) == {"cache_creation", "server_tool_use"}
    assert all(len(names) == 2 for names in blocks.values())
