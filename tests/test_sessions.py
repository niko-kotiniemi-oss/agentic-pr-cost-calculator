"""The sample sessions of `tests/sessions.py`, before any code reads one (task 1.1 of
`add-pr-cost-calculator`).

A sample that differs from what Claude Code writes, without saying so, lets every test of capture
pass while real calls are left out (T414), and a line copied from a real session would be public
(T417). So each line fits the shape that the walking skeleton's run kept, or its sample names the
path, the scenario that it departs for and what its form rests on (R292, DR-305). Each text of
each step says that it is made up, is a place that a test makes, or stands on a short list below,
and none holds a person's folder, a token or an id of a real form, whatever it says (R353). And a
sample of which the capture step is to make nothing has a twin that differs in the named part
alone, of which it is to make something, so that no test passes because nothing was read. That it
does make something, only a test that runs the capture step can show.
"""

from __future__ import annotations

import io
import json
import os
import re
import shlex
import string
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import redirect_stdout
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from functools import cache
from itertools import groupby, pairwise
from pathlib import Path
from typing import Any

import pytest
import sessions
from ledger_lines import call_id
from private_references import found_in
from sessions import (
    ABSENT,
    GUESS,
    PLANTED,
    SAMPLES,
    WHOLE,
    Append,
    Builder,
    Change,
    Copy,
    Git,
    Hook,
    Link,
    Move,
    Places,
    Put,
    Remove,
    Sample,
    Step,
    happen,
    lay_out,
    places_in,
    store_of,
    surroundings,
    transcripts_of,
)
from shape import entries_of, type_name
from test_assumptions import HOME_PATH, SESSION_ID
from test_ledger_format import ENTRY, FIRST, VALUES, accepts, requirement, requirements
from test_repository import tracked_files
from test_store_format import STORE, contradictions
from test_store_format import full as full_store
from test_threat_model import index

ROOT = Path(__file__).resolve().parents[1]
SHAPE = {
    (entry["path"], entry["type"])
    for entry in json.loads((ROOT / "tests/fixtures/transcript-shape.json").read_text())
}
USAGE = "message.usage"
NAME = re.compile(r"`(\w+)`")
PAGE = re.compile(
    r"https://(?:code|platform)\.claude\.com/docs/en/[a-z0-9/-]+, read 20\d\d-\d\d-\d\d"
)
RESTS_ON = re.compile(re.escape(GUESS) + r"A(\d+)")
ASSUMPTION = re.compile(r"^## A(\d+)\. ", re.M)
# More lists, one in another, than some of the Pythons that run these tests read and others do not.
LISTS = re.compile(rb"(?<!\[)\[{1000,}+\]{1000,}")

# Every text of a sample that neither says that it is made up nor is a place: the words of a
# line's and a hook's form, the tools' names, the model and the prices' words that a price table
# will list, and the few commands that hold no text of a person's.
PLAIN = frozenset(
    """
    assistant user system attachment message text tool_use tool_result compact_boundary auto
    compaction advisor_message fallback_message end_turn standard global external default high
    claude-opus-4-1-20250805 claude-haiku-4-5-20251001 amazon-bedrock web-fetch resume compact
    fork clear
    Agent Bash Edit Glob Grep NotebookEdit PowerShell Read Task WebFetch WebSearch Write
    SessionStart SessionEnd PreToolUse PostToolUse PostToolUseFailure Stop StopFailure
    SubagentStop PreCompact startup other rate_limit 1
    EnterWorktree ExitWorktree HEAD running shell monitor subagent workflow teammate
    """.split()
) | {"git status", "git checkout main", "MCP task", "cloud session"}
# The texts that a hostile sample plants in place of a count or a time, which could not say so.
PLAIN |= {"230", "9999-12-31T23:59:59.999Z", "2026-12-31T12:00:20.000"}
# The names of a tool's input and result, which a tool and not Claude Code gives.
TOOL_FIELDS = frozenset(
    """
    command run_in_background file_path content old_string new_string pattern notebook_path
    new_source url prompt query description subagent_type stdout stderr interrupted isImage provider
    path
    """.split()
)
# The other names that a line, a hook's input or its environment gives, which neither the kept
# shape, nor the specs, nor the lists of a hook's input below hold.
NAMES_GIVEN = frozenset(
    """
    name input is_error text level context_window_size provider endpoint host
    isCompactSummary subtype compactMetadata preTokens status server tool command
    description
    CLAUDE_PROJECT_DIR CLAUDE_CODE_USE_BEDROCK GIT_DIR GIT_CONFIG_GLOBAL
    """.split()
)
# The parts of the paths that a sample, a repository or the step makes, and no person named.
PARTS = frozenset(
    """
    above repository inside outside nested other home .claude worktrees projects subagents .git
    .pr-cost ledger 2026-12 store.json .pr-cost.json .gitignore .gitconfig
    0123456789abcdef0123456789abcdef.jsonl
    """.split()
)
PART = re.compile(r"(?:[\w.-]*[_.-])?made[-_]up(?:[_.-][\w.-]*)?|pr-cost(?:-\d+)?", re.ASCII)
# The words of the git commands that a sample plays, and the lines of a git configuration, that
# hold no text of a person's.
GIT_WORDS = frozenset(
    """
    add checkout clone commit init remote worktree move remove set-url origin .pr-cost
    --all --bare --detach --force --initial-branch=main --quiet -C -am -b main .pr-cost.json
    """.split()
)
GIT_LINES = frozenset(
    {"[user]", "[pr-cost]", "[core]", "capture = true", "capture = false", "abbrev = 12"}
)
CHANGES = frozenset(
    {
        "loses its first 4 lines",
        "loses its last line",
        "loses its second half",
        "loses what stood before its last line",
        "gives its first staged file's note a worktree_name of '../worktrees/inside'",
    }
)
TIME = re.compile(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?(?:Z|[+-]\d\d:\d\d)")
# What gives a text away as a real one even where it says that it is made up: a token of one of the
# forms that GitHub, Anthropic, Amazon and Slack write, and an agent's id.
REAL = re.compile(
    r"(?<![0-9A-Za-z])(?:gh[opsur]"
    + r"_|github"
    + r"_pat_|sk-"
    + r"ant-|AKIA"
    + r"|xox[abeprs]-)\w"
    r"|(?<![0-9a-f])(?=[0-9]*[a-f])a[0-9a-f]{16}(?![0-9a-f])"
    r"|(?<![0-9A-Za-z])(?:msg|req|srvtoolu|toolu)" + r"_(?=[A-Za-z]*[0-9])[0-9A-Za-z]{8,}"
)
# What a text holds that is there to steer, to hide or to break something (T33). A command alone
# may hold a line break, as one with a here-document does.
HOSTILE = re.compile(
    r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\ud800-\udfff]"
    r"|<!--|\]\(|password|ignore what"
)
# What the input of each event holds, as https://code.claude.com/docs/en/hooks gave it on
# 2027-01-01: the fields that it always has, and those that the page calls optional, or gives for
# some versions, models, sessions or agents alone. The page gives an MCP tool's runs a field more,
# `mcp_server`, but the step is registered for the runs around a Bash command alone.
EVERY = ("session_id transcript_path cwd hook_event_name", "prompt_id scratchpad_dir")
AGENT = "agent_id agent_type"
RESUMED = (
    "seconds_since_last_response context_tokens prompt_cache_likely_expired"
    " estimated_cache_write_usd"
)
TOOL = "permission_mode tool_name tool_input tool_use_id"
TURN = "effort model context_window"
ENDED = "permission_mode stop_hook_active last_assistant_message"
TASKS = "background_tasks session_crons"
INPUTS = {
    "SessionStart": ("source", f"model session_title {RESUMED}"),
    "PreToolUse": (TOOL, f"{TURN} {AGENT}"),
    "PostToolUse": (f"{TOOL} tool_response", f"{TURN} {AGENT} duration_ms"),
    "PostToolUseFailure": (f"{TOOL} error", f"{TURN} {AGENT} is_interrupt duration_ms"),
    "Stop": (ENDED, f"{TURN} {TASKS}"),
    "SubagentStop": (f"{ENDED} {AGENT} agent_transcript_path", f"{TURN} {TASKS}"),
    "StopFailure": ("error", "error_details last_assistant_message"),
    "PreCompact": ("trigger custom_instructions", AGENT),
    "SessionEnd": ("reason", ""),
}
SOURCES = {"startup", "resume", "clear", "compact", "fork"}


@cache
def known_usage() -> dict[str, frozenset[str]]:
    """The names that `usage-capture` gives below `message.usage` and below each block there: those
    that the step reads (R349), and those that it knows and does not read (R354)."""
    read = requirement("R349").partition(" Any other field")[0]
    known = requirement("R354").partition(" An item of another type")[0]
    of_a_block = r"`(\w+)`'s (`\w+` and `\w+`)"
    below = {name: {*NAME.findall(held)} for name, held in re.findall(of_a_block, read)}
    top = {*NAME.findall(re.sub(of_a_block, r"`\1`", read))}
    for clause in known.split(";"):
        name, *held = NAME.findall(clause)
        top.add(name)
        below |= {name: {*held}} if held else {}
    return {block: frozenset(names) for block, names in {"usage": top, **below}.items()}


def of_the_call(item: Mapping[str, Any], message: Mapping[str, Any]) -> bool:
    """Whether the call's own counts hold an item of its `iterations`."""
    own = item.get("type") in ("message", "fallback_message")
    return own and item.get("model", message["model"]) == message["model"]


def unknown_usage(held: Mapping[str, object], block: str, place: str) -> Iterator[str]:
    """Each path of a usage block that the step does not know, at any depth."""
    for name, value in held.items():
        path = f"{place}.{name}"
        if name not in known_usage()[block]:
            yield path
        elif name in known_usage():
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, Mapping):
                    yield from unknown_usage(item, name, path)
        elif block != "usage" and name not in ("type", "model") and type_name(value) != "number":
            yield path


def departing(line: object) -> set[str]:
    """Each path of a line at which the kept shape gives nothing of its type, and each below
    `message.usage` that `usage-capture` does not give, an item of `iterations` that the call's own
    counts leave out among them."""
    if not isinstance(line, dict):
        return {WHOLE}
    unnamed: set[str] = set()
    given = entries_of(line, unnamed)
    paths = unnamed | {path for path, kind in given if (path, kind) not in SHAPE}
    message = line.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if isinstance(message, dict) and isinstance(usage, dict):
        paths |= {*unknown_usage(usage, "usage", USAGE)}
        if not all(of_the_call(item, message) for item in usage.get("iterations") or ()):
            paths.add(f"{USAGE}.iterations")
    return paths


def read(line: bytes) -> object:
    """What a reader of JSON reads from a line, and None, which departs as a whole, from one that
    it does not read. A value of many nested lists is read as a text, so that a sample says the
    same on each Python."""
    try:
        return json.loads(LISTS.sub(b'"made up lists"', line))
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


def fit_problems(sample: Sample, steps: Iterable[Step]) -> list[str]:
    """Each way in which a sample's lines leave the kept shape unsaid, and each departure that it
    names for nothing (R292)."""
    problems, met = [], set()
    for lines in transcripts_of(steps).values():
        for number, line in enumerate(lines.removesuffix(b"\n").split(b"\n"), start=1):
            paths = departing(read(line))
            met |= paths
            problems += [
                f"line {number} departs at {path}" for path in sorted(paths - {*sample.departs})
            ]
        if not lines.endswith(b"\n"):
            problems.append("a transcript that ends within a line")
    for path, departure in sample.departs.items():
        if path not in met:
            problems.append(f"no line departs at {path}")
        if departure.scenario not in scenarios():
            problems.append(f"{path} names no scenario: {departure.scenario}")
        problems += [f"{path} {told}" for told in basis_problems(departure.basis, sample.plants)]
    if sample.rests_on:
        problems += [f"its form {told}" for told in basis_problems(sample.rests_on, "")]
    return [f"{sample.name}: {problem}" for problem in problems]


def texts(held: object, place: str = "") -> Iterator[tuple[str, str]]:
    """Each text of a value, at any depth, with its path, and each name in it, by whether a tool
    gives it."""
    waiting = [(held, place)]
    while waiting:
        held, place = waiting.pop()
        if isinstance(held, str):
            yield place, held
        elif isinstance(held, Mapping):
            given = place.rpartition(".")[2] in (
                "input",
                "tool_input",
                "toolUseResult",
                "tool_response",
            )
            for name, value in held.items():
                yield "a tool's field" if given else "a name", str(name)
                waiting.append((value, f"{place}.{name}" if place else str(name)))
        elif isinstance(held, list | tuple):
            waiting.extend((value, place) for value in held)


def says_so(text: str) -> bool:
    return "made up" in re.sub("[-_./]", " ", text.lower())


def texts_of(steps: Iterable[Step]) -> Iterator[tuple[str, str]]:
    """Each text of the steps, in every form that one has, with what it is: a transcript's lines as
    the steps leave them, so that a line that two steps add is read as one (T417)."""
    steps = list(steps)
    for transcript, held in transcripts_of(steps).items():
        yield "a folder", str(transcript)
        for data in held.split(b"\n"):
            line = read(data)
            if isinstance(line, dict | list):
                yield from texts(line)
            elif re.search(rb"[0-9A-Za-z]", data):
                yield "a line", data.decode("utf-8", "backslashreplace")
    for step in steps:
        match step:
            case Append():
                pass
            case Hook():
                yield "a folder", str(step.where)
                yield "a release", step.release
                yield from texts(step.given)
                yield from texts(step.environment, "environment")
                yield from texts_of(step.meanwhile)
            case Git():
                yield "a folder", str(step.where)
                yield from (("a git word", word) for word in step.words)
            case Put():
                yield "a folder", str(step.path)
                for data in step.content.split(b"\n"):
                    line = re.sub(rb" {9,}", b" ", data).decode("utf-8", "backslashreplace").strip()
                    if line and not any(accepts(part, read(data)) for part in (FIRST, ENTRY)):
                        yield "a file's line", line
            case Change():
                yield "a folder", str(step.path)
                yield "a change", step.what
            case _:
                folders = (held for name, held in vars(step).items() if name in ("path", "to"))
                yield from (("a folder", str(held)) for held in folders)


@cache
def names_known() -> frozenset[str]:
    """The names that Claude Code gives in a line and in a hook's input, by the kept shape, the
    specs and the page on hooks."""
    shape = {name for path, _ in SHAPE for name in path.split(".")}
    inputs = {name for held in (EVERY, *INPUTS.values()) for part in held for name in part.split()}
    return frozenset().union(shape, inputs, *known_usage().values())


def is_made_up(what: str, text: str, places: Places) -> bool:
    """Whether a text can be no one's, by what it is: of a path, each part has to be one that the
    sample makes."""
    root = places.above.parent
    if what == "a folder" and not Path(text).is_relative_to(root):
        return False
    if what == "a folder" or text.startswith("/"):
        parts = re.split(r"[/\\\x00\n]", text.removeprefix(str(root)))
        return all(not part or part in PARTS or PART.fullmatch(part) for part in parts)
    if what.rpartition(".")[2] == "timestamp" and TIME.fullmatch(text):
        return True
    lists = {
        "a git word": GIT_WORDS,
        "a file's line": GIT_LINES,
        "a change": CHANGES,
        "a release": {sessions.EARLIEST, sessions.EARLIER, sessions.LATER, sessions.MAJOR},
        "a tool's field": TOOL_FIELDS,
        "a name": names_known() | NAMES_GIVEN,
    }
    listed = lists.get(what, PLAIN)
    return text in listed or not text or says_so(text)


def is_hostile(what: str, text: str) -> bool:
    given = text.replace("\n", "") if what.rpartition(".")[2] == "command" else text
    return HOSTILE.search(given) is not None


def value_problems(sample: Sample, steps: Iterable[Step], places: Places) -> list[str]:
    """Each text that could be one of a real session (R353, T417), and each that is hostile in a
    sample that is not named for it (T33)."""
    problems = []
    for what, text in texts_of(steps):
        told = f"{text[:200]!r} ({what})"
        if not is_made_up(what, text, places):
            problems.append(f"not made up: {told}")
        if found_in(text) or REAL.search(text) or SESSION_ID.search(text):
            problems.append(f"a private reference in {told}")
        if HOME_PATH.search(text):
            problems.append(f"a folder of a person in {told}")
        for address in re.findall(r"[\w.+-]+@[\w.-]+", text):
            if not address.endswith("@example.com"):
                problems.append(f"an address: {address}")
        if is_hostile(what, text) and not sample.plants:
            problems.append(f"hostile, and its sample is not named for it: {told}")
    return [f"{sample.name}: {problem}" for problem in problems]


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
    sample: Sample, registry: Mapping[str, Sample], steps_of: Callable[[Sample], list[Step]]
) -> list[str]:
    """Each way in which a sample of which nothing is to be made could pass whatever the step does
    (T414): it has no twin of which something is made, or differs from it in more or less than it
    names."""
    if not sample.never:
        return [f"{sample.name}: has a twin for nothing"] if sample.twin or sample.apart else []
    twin = registry.get(sample.twin)
    if twin is None or twin.never:
        return [f"{sample.name}: has no twin of which something is made"]
    ours, theirs = steps_of(sample), steps_of(replace(twin, name=sample.name))
    problems = []
    if without(ours, sample.apart) != without(theirs, sample.apart):
        problems.append(f"{sample.name}: differs from {twin.name} in more than it names")
    for part in sample.apart:
        others = [other for other in sample.apart if other != part]
        if without(ours, others) == without(theirs, others):
            problems.append(f"{sample.name}: does not differ from {twin.name} in {part}")
    return problems


def registry_problems(registry: Mapping[str, Sample]) -> list[str]:
    problems = [] if registry else ["there is no sample"]
    for name, sample in registry.items():
        if sample.name != name or not re.fullmatch("[a-z][a-z0-9_]*", name):
            problems.append(f"{name}: is no name of its own")
        if not sample.purpose or not sample.purpose.endswith("."):
            problems.append(f"{name}: says in no sentence what it is for")
        if name.startswith("hostile_") != bool(sample.plants):
            problems.append(f"{name}: is hostile in its name or in what it plants, not in both")
        if sample.plays and sample.plays not in scenarios():
            problems.append(f"{name}: is played for no scenario: {sample.plays}")
    return problems


def built(sample: Sample, places: Places) -> list[Step]:
    return sample.steps(places)


PLACES = places_in(Path("/made_up"))
ALL = list(SAMPLES.values())
NAMES = list(SAMPLES)


def test_the_registry_names_each_sample_and_what_it_is_for() -> None:
    assert registry_problems(SAMPLES) == []


@pytest.mark.parametrize("sample", ALL, ids=NAMES)
def test_a_sample_holds_lines_that_fit_the_kept_shape_and_made_up_values(sample: Sample) -> None:
    steps = built(sample, PLACES)
    assert any(transcripts_of(steps).values()), "the sample holds no line"
    assert any(isinstance(step, Hook) for step in steps), "no run reads the sample"
    assert fit_problems(sample, steps) == []
    assert value_problems(sample, steps, PLACES) == []


def test_what_is_there_before_a_sample_holds_made_up_values() -> None:
    sample, _ = sample_of()
    assert value_problems(sample, sessions.ground(PLACES), PLACES) == []


@pytest.mark.parametrize("sample", ALL, ids=NAMES)
def test_a_sample_of_which_nothing_is_made_has_a_twin(sample: Sample) -> None:
    assert twin_problems(sample, SAMPLES, lambda one: built(one, PLACES)) == []


def hooks_of(steps: Iterable[Step]) -> Iterator[Hook]:
    for step in steps:
        if isinstance(step, Hook):
            yield from hooks_of(step.meanwhile)
            yield step


def fields_of(event: str) -> tuple[set[str], set[str]]:
    """The fields that an event's input always has, and those that it has sometimes."""
    always, sometimes = zip(EVERY, INPUTS.get(event, ("", "")), strict=True)
    return {*" ".join(always).split()}, {*" ".join(sometimes).split()}


def input_problems(steps: Iterable[Step]) -> list[str]:
    """Each way in which a hook's input has other fields than Claude Code's page gives, or is that
    of a run that the step is not registered for."""
    problems = []
    for hook in hooks_of(steps):
        event, given = str(hook.given.get("hook_event_name")), set(hook.given)
        always, sometimes = fields_of(event)
        problems += [f"{event} lacks {name}" for name in sorted(always - given)]
        problems += [f"{event} has {name}" for name in sorted(given - always - sometimes)]
        source = hook.given.get("source", "startup")
        if source not in SOURCES:
            problems.append(f"{event} has the source {source}")
        if source not in ("resume", "fork") and given & {*RESUMED.split()}:
            problems.append(f"{event} has fields of a resumed session")
        command = hook.given.get("tool_input", {})
        if "tool_name" in given and not (
            hook.given["tool_name"] == "Bash"
            and isinstance(command, Mapping)
            and re.search(r"(?<![\w-])git ", str(command.get("command")))
        ):
            problems.append(f"{event} comes for no Bash command that runs git")
    return problems


def test_a_hook_s_input_has_the_fields_that_the_page_gives() -> None:
    """A guess at a field's name would be a guess at what a real run reads (T414). One sample adds
    a field, for a later Claude Code that gives one more (R351)."""
    for sample in ALL:
        more = {"unknown_hook_field": ["has made_up_field"]}.get(sample.name, [])
        found = [told.partition(" ")[2] for told in input_problems(built(sample, PLACES))]
        assert set(found) == set(more), sample.name


def test_each_field_that_a_hook_s_input_has_sometimes_is_given_and_left_out() -> None:
    """So that a step that needs one of them, or fails on one, fails on a sample (T414)."""
    runs: dict[str, list[Mapping[str, object]]] = {}
    for sample in ALL:
        for hook in hooks_of(built(sample, PLACES)):
            runs.setdefault(str(hook.given["hook_event_name"]), []).append(hook.given)
    assert runs.keys() == INPUTS.keys()
    for event, given in runs.items():
        own = {*INPUTS[event][1].split()}
        sometimes = own | {*EVERY[1].split()}
        assert {name for name in sometimes if all(name in one for one in given)} == set(), event
        assert {name for name in own if not any(name in one for one in given)} == set(), event
    every = [one for given in runs.values() for one in given]
    for name in EVERY[1].split():
        assert any(name in one for one in every), name
    assert {one["source"] for one in runs["SessionStart"]} == SOURCES
    assert "" in {one["agent_type"] for one in runs["SubagentStop"]}


def run_with(event: str, **given: object) -> Hook:
    """A run of this event, with the fields that the page always gives it, and those given."""
    fields = dict.fromkeys(sorted(fields_of(event)[0]), "made up")
    tool = {"tool_name": "Bash", "tool_input": {"command": "git status"}}
    own = {name: value for name, value in tool.items() if name in fields}
    source = {"source": "startup"} if event == "SessionStart" else {}
    return Hook(
        PLACES.now,
        {**fields, **own, **source, "hook_event_name": event, **given},
        PLACES.repository,
    )


@pytest.mark.parametrize("event", INPUTS)
def test_an_input_of_the_fields_that_the_page_always_gives_passes(event: str) -> None:
    assert input_problems([run_with(event)]) == []


def test_an_input_that_the_page_does_not_give_is_named() -> None:
    resumed = dict.fromkeys(RESUMED.split(), 1)
    fine = run_with("SessionStart", source="resume", model="made up", **resumed)
    assert input_problems([fine]) == []
    stopped = Hook(PLACES.now, {"hook_event_name": "Stopped"}, PLACES.repository)
    always = sorted({*EVERY[0].split()} - {"hook_event_name"})
    assert input_problems([stopped]) == [f"Stopped lacks {name}" for name in always]
    for run, told in (
        (run_with("Stop", context_tokens=1), "has context_tokens"),
        (run_with("SessionStart", **resumed), "has fields of a resumed session"),
        (run_with("SessionStart", source="made up"), "has the source made up"),
        (run_with("PreToolUse", tool_name="Write"), "comes for no Bash command that runs git"),
        (run_with("PreToolUse", tool_input={"command": "ls .git"}), "comes for no Bash command"),
    ):
        found = input_problems([run])
        assert any(told in problem for problem in found), told


def test_the_lines_that_the_samples_build_on_give_each_field_of_the_shape() -> None:
    """So that no sample leaves one out unsaid. Of the fields that a reply does not give, each
    stands on a line of another kind, but for a tool's result that is a list."""
    builder = Builder(PLACES, "planted")
    builder.prompt()
    builder.reply()
    reply = builder.steps[-1]
    assert isinstance(reply, Append) and isinstance(reply.line, dict)
    given = entries_of(reply.line, set())
    other = {"agentId", "isMeta", "leafUuid", "toolUseResult"}
    assert {path for path, _ in SHAPE} - {path for path, _ in given} == other
    lines = [
        read(line)
        for one in ALL
        for held in transcripts_of(built(one, PLACES)).values()
        for line in held.split(b"\n")
        if line
    ]
    met = {entry for line in lines if isinstance(line, dict) for entry in entries_of(line, set())}
    assert SHAPE - met == {("toolUseResult", "array")}


COUNTS = (
    "input_tokens",
    "output_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
)


def own_counts(usage: Mapping[str, Any]) -> list[int]:
    """Each count of a call, without those that are `null` or left out."""
    counts = [usage.get(name) for name in COUNTS] + [*(usage["cache_creation"] or {}).values()]
    return [count for count in counts if count is not None]


def equal_counts(line: object) -> bool:
    """Whether two of a call's own counts are equal, on a line that gives their two parts."""
    message = line.get("message") if isinstance(line, dict) else None
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict) or not isinstance(usage.get("cache_creation"), dict):
        return False
    return len(set(own_counts(usage))) < len(own_counts(usage))


def lines_of(sample: Sample) -> Iterator[object]:
    for held in transcripts_of(built(sample, PLACES)).values():
        yield from map(read, held.removesuffix(b"\n").split(b"\n"))


def test_the_counts_of_a_call_differ_and_its_branch_is_none_that_git_has() -> None:
    """So that a capture step that reads one field in another's place records something else."""
    for sample in ALL:
        assert not any(map(equal_counts, lines_of(sample))), sample.name
    assert equal_counts(line_with({"message.usage.cache_read_input_tokens": 11}))
    counts = [count for number in range(1, 100) for count in own_counts(sessions.usage(number))]
    assert len(counts) == len(set(counts)) == 6 * 99
    line = line_with()
    named = {
        word for step in sessions.ground(PLACES) if isinstance(step, Git) for word in step.words
    }
    assert str(line["gitBranch"]) not in named
    assert {"made_up_inside", "made_up_outside", "--initial-branch=main"} <= named


def iteration_problems(line: object) -> list[str]:
    """Each count at the top of a usage block that is not the sum of its `iterations` of the call's
    own model, which the provider's pages say that it is, and the count of what was written to the
    cache where it is not the sum of its two parts."""
    message = line.get("message") if isinstance(line, dict) else None
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(message, dict) or not isinstance(usage, dict):
        return []
    # A `null` counts as zero, and one for the block gives no part to add up (R361).
    parts = usage["cache_creation"]
    apart = parts and (usage["cache_creation_input_tokens"] or 0) != sum(
        part or 0 for part in parts.values()
    )
    problems = ["cache_creation"] if apart else []
    if usage.get("iterations"):
        own = [item for item in usage["iterations"] if of_the_call(item, message)]
        problems += [name for name in COUNTS if usage[name] != sum(item[name] for item in own)]
    return problems


def test_a_call_s_counts_are_the_sum_of_its_own_iterations() -> None:
    told = {}
    for sample in ALL:
        if sample.never or sample.plants == "message.usage.input_tokens":
            continue
        for line in lines_of(sample):
            if found := iteration_problems(line):
                told[sample.name] = found
    assert told == {}
    for path, problem in (
        ("input_tokens", "input_tokens"),
        ("cache_creation.ephemeral_5m_input_tokens", "cache_creation"),
    ):
        planted = {f"{USAGE}.{path}": 7}
        assert iteration_problems(line_with(planted)) == [problem]
    alone = {**planted, f"{USAGE}.iterations": ABSENT}
    assert iteration_problems(line_with(alone)) == ["cache_creation"]


def test_each_word_that_needs_not_say_that_it_is_made_up_is_met() -> None:
    """An exemption that no sample needs could let a real word through."""
    lists = {
        "a git word": GIT_WORDS,
        "a file's line": GIT_LINES,
        "a tool's field": TOOL_FIELDS,
        "a change": CHANGES,
        "a name": NAMES_GIVEN,
    }
    met: dict[str, set[str]] = {}
    for steps in (sessions.ground(PLACES), *(built(sample, PLACES) for sample in ALL)):
        for what, text in texts_of(steps):
            met.setdefault(what if what in lists else "", set()).add(text)
            if what == "a folder" or text.startswith("/"):
                met.setdefault("a part", set()).update(re.split(r"[/\n\x00]", text))
    for what, words in {**lists, "": PLAIN, "a part": PARTS}.items():
        assert words - met[what] == set(), what
    assert NAMES_GIVEN & names_known() == set()


def test_a_sample_s_bounds_are_those_of_the_ledger_s_page() -> None:
    def content(name: str) -> bytes:
        [put] = [
            step
            for step in built(SAMPLES[name], PLACES)
            if isinstance(step, Put) and len(step.content) > 10_000
        ]
        return put.content

    assert sessions.SIZE_BOUND == VALUES["A ledger file's size bound"]
    assert sessions.CEILING == VALUES["The count ceiling"]
    assert len(content("ledger_folder_oversized_file")) > sessions.SIZE_BOUND
    head, line, end = content("ledger_folder_oversized_file").split(b"\n")
    assert accepts(FIRST, read(head)) and accepts(ENTRY, read(line)) and not end
    called = Builder(PLACES, "ledger_folder_oversized_file").made_up("msg", 1)
    entry, [call, *_] = json.loads(line), calls_of(SAMPLES["ledger_folder_oversized_file"])
    assert entry["call_id"] == call_id(called) == call_id(call["id"])
    assert [entry[name] for name in ("input_tokens", "output_tokens", "cache_read_tokens")] == [
        call["usage"][name] for name in ("input_tokens", "output_tokens", "cache_read_input_tokens")
    ]
    line_above = transcripts_of(built(SAMPLES["hostile_count_above_ceiling"], PLACES))
    [above] = [read(held.split(b"\n")[1]) for held in line_above.values()]
    assert isinstance(above, dict)
    assert above["message"]["usage"]["output_tokens"] == sessions.CEILING + 1
    for name, days in (("call_at_the_window", 0), ("call_older_than_window", 1)):
        *_, reply, run = built(SAMPLES[name], PLACES)
        assert isinstance(run, Hook) and isinstance(reply, Append) and isinstance(reply.line, dict)
        read_after = run.at.date() - datetime.fromisoformat(reply.line["timestamp"]).date()
        assert read_after == timedelta(days=VALUES["The retention window"] + days)


def takes_every_change(words: Iterable[str]) -> bool:
    """Whether the words of a commit have it take in what is not staged."""
    return any(word == "--all" or re.match("-[qvs]*a", word) for word in words)


def stages(command: str) -> bool:
    """Whether a shell command takes in what was not staged before it: by a `git add`, or by a
    `git commit` of every change."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    for _, part in groupby(lexer, key=lambda word: word[0] in ";&|"):
        words = [*part]
        if "git" in words:
            words = words[words.index("git") + 1 :]
            if "add" in words[:1] or ("commit" in words[:1] and takes_every_change(words[1:])):
                return True
    return False


def unstaged_commits(steps: Sequence[Step]) -> list[str]:
    """Each command of the agent's that commits what is staged, where the commit that is played
    for it takes in more, so that a right capture step would stage nothing for it."""
    found, command = [], ""
    for step in steps:
        if isinstance(step, Hook) and step.given.get("hook_event_name") == "PreToolUse":
            held = step.given["tool_input"]
            command = str(held.get("command", "")) if isinstance(held, Mapping) else ""
        elif isinstance(step, Git) and step.words[0] == "commit":
            if takes_every_change(step.words[1:]) and not stages(command):
                found.append(command)
    return found


def test_a_commit_that_is_played_takes_in_what_its_command_does() -> None:
    for sample in ALL:
        assert unstaged_commits(built(sample, PLACES)) == [], sample.name
    for command, *words in (
        (sessions.COMMIT, "--all"),
        (sessions.COMMIT, "-qa"),
        ("git commit --amend --no-edit", "--all"),
        ("git commit -m 'made up' # see git add", "-a"),
        ("git commit -m 'made up: git add'", "-am", "made up"),
    ):
        before = run_with("PreToolUse", tool_input={"command": command})
        for played, told in ((words, [command]), (["--quiet"], [])):
            commit = Git(PLACES.repository, ("commit", *played))
            assert unstaged_commits([before, commit]) == told


def time_given(given: object) -> datetime | None:
    """The time that a line gives, in any form that a sample plants one in, and none where it gives
    none, or the one that is far ahead of any clock."""
    if isinstance(given, int):
        return datetime.fromtimestamp(given / 1000, UTC)
    try:
        time = datetime.fromisoformat(str(given))
    except ValueError:
        return None
    return None if time.year == 9999 else time.replace(tzinfo=time.tzinfo or UTC)


def times(sample: Sample, places: Places) -> list[datetime | None]:
    """The time of each run of a sample and of each line, in the order in which they come."""
    found: list[datetime | None] = []
    for step in built(sample, places):
        if isinstance(step, Hook):
            found.append(step.at)
        elif isinstance(step, Append) and isinstance(step.line, Mapping):
            found.append(time_given(step.line.get("timestamp")))
    return found


TIMELESS = {
    "bookkeeping_line_without_a_time",
    "hostile_prompt_time_as_words",
    "hostile_time_absent",
    "hostile_time_as_words",
    "hostile_time_far_ahead",
    "hostile_time_of_no_day",
}


def test_a_sample_s_times_follow_the_time_at_which_its_session_starts() -> None:
    """So that a test can give a run's own time, and no call is left out for its age alone."""
    passed = timedelta(days=400, minutes=7)
    later = places_in(Path("/made_up"), PLACES.now + passed)
    assert {sample.name for sample in ALL if None in times(sample, PLACES)} == TIMELESS
    for sample in ALL:
        moved = [time and time + passed for time in times(sample, PLACES)]
        assert times(sample, later) == moved, sample.name
    given = {"timestamp": "2026-12-31T12:00:00.000Z"}
    fixed = Sample("fixed", "A planted defect.", lambda s: s.prompt(given))
    assert times(fixed, later) == times(fixed, PLACES)
    for places in (PLACES, later):
        [put] = [
            step
            for step in built(SAMPLES["ledger_folder_oversized_file"], places)
            if isinstance(step, Put) and step.path.suffix == ".jsonl"
        ]
        day = json.loads(put.content.split(b"\n")[1])["utc_day"]
        assert day == places.now.date().isoformat()
        assert put.path.parent.name == day[:7]


def calls_of(sample: Sample) -> list[dict[str, Any]]:
    """The message of each reply of a sample, in turn."""
    return [
        line["message"]
        for line in lines_of(sample)
        if isinstance(line, dict) and line.get("type") == "assistant"
    ]


def shared_ids(steps: Iterable[Step]) -> list[str]:
    """Each id of a line that another line has, and each of a call in a second transcript."""
    lines: list[str] = []
    calls: list[str] = []
    for data in transcripts_of(steps).values():
        given = [line for line in map(read, data.split(b"\n")) if isinstance(line, dict)]
        lines += [str(line["uuid"]) for line in given if "uuid" in line]
        calls += {str(line["requestId"]) for line in given if "requestId" in line}
    return [ident for held in (lines, calls) for ident in held if held.count(ident) > 1]


def test_a_line_that_cannot_be_read_stands_between_two_calls_that_can() -> None:
    """So that a step which loses the one before it, or the one after it, fails (R355)."""
    between = {sessions.NO_JSON, sessions.BLANK}
    found = {
        sample.name: cited
        for sample in ALL
        if (cited := between & {departure.scenario for departure in sample.departs.values()})
    }
    assert set().union(*found.values()) == between
    for sample in map(SAMPLES.__getitem__, found):
        kinds = [line.get("type") if isinstance(line, dict) else "" for line in lines_of(sample)]
        assert kinds == ["user", "assistant", "", "user", "assistant"], sample.name


def test_no_two_lines_and_no_two_calls_of_a_sample_share_an_id() -> None:
    """But for the call that a branched session's transcript holds a copy of."""
    copied = {"branched_session": ["req_made_up_branched_session_1"] * 2}
    for sample in ALL:
        assert shared_ids(built(sample, PLACES)) == copied.get(sample.name, []), sample.name
    line = line_with()
    other = Append(PLACES.transcripts / "made_up_too.jsonl", {**line, "uuid": "made up"})
    _, twice = sample_of(line, line)
    _, once = sample_of(line)
    assert shared_ids(twice) == [str(line["uuid"])] * 2
    assert shared_ids([*once, other]) == [str(line["requestId"])] * 2


# The samples of which a line is dated before something that stands before it: by a wrong clock or
# an order of the file's own, as it is written only after the run that it came before, and as it is
# a copy of an earlier one.
WRONG_ORDER = {
    "clock_set_back",
    "line_dated_ahead_of_the_clock",
    "line_without_an_id_before_the_interval",
    "lines_dated_before_the_interval",
    "lines_out_of_order",
    "parent_written_after",
    "unknown_line_kind_with_usage_before_the_interval",
}
LAGS = {
    "reply_written_after_the_run_before_its_command",
    "reply_written_after_the_stop",
    "unknown_line_kind_before_its_call",
}
COPIES = {"branched_session"}


def test_only_a_sample_named_for_it_has_a_line_dated_before_what_comes_before_it() -> None:
    def moments(sample: Sample) -> list[datetime]:
        return [time for time in times(sample, PLACES) if time]

    backwards = {sample.name for sample in ALL if moments(sample) != sorted(moments(sample))}
    assert backwards == WRONG_ORDER | LAGS | COPIES


@pytest.mark.parametrize("name", sorted(LAGS))
def test_a_line_that_lags_is_dated_inside_the_interval_and_read_by_a_later_run(name: str) -> None:
    """The page on hooks says that a transcript can lag behind the run that it came before."""
    steps = built(SAMPLES[name], PLACES)
    runs = [(at, step.at) for at, step in enumerate(steps) if isinstance(step, Hook)]
    late = [
        (at, time)
        for at, step in enumerate(steps)
        if isinstance(step, Append)
        and isinstance(step.line, dict)
        and (time := time_given(step.line["timestamp"]))
        and any(before < at and ran > time for before, ran in runs)
    ]
    [(at, time)] = late
    assert runs[0][1] < time
    assert any(after > at for after, _ in runs)


def at_each_run(steps: Iterable[Step]) -> Iterator[tuple[Hook, dict[Path, bytes]]]:
    """Each run of a sample, with what stands at each transcript's path as it comes."""
    held: dict[Path, bytes] = {}
    for step in steps:
        match step:
            case Append():
                held[step.transcript] = held.get(step.transcript, b"") + step.data
            case Move() if step.path in held:
                held[step.to] = held.pop(step.path)
            case Change() if step.path in held:
                held[step.path] = step.to(held[step.path])
            case Hook():
                yield step, dict(held)


def astray(sample: Sample) -> set[str]:
    """Each transcript that a run is told to read where it does not stand, though it stands in
    another folder."""
    found = set()
    for hook, held in at_each_run(built(sample, PLACES)):
        for name in ("transcript_path", "agent_transcript_path"):
            path = Path(str(hook.given.get(name)))
            if path not in held and path.name in {one.name for one in held}:
                found.add(path.name)
    return found


def test_a_run_is_given_the_path_at_which_its_transcript_stands() -> None:
    """But in the samples of a run that comes late, with the path that a move has left (R359)."""
    found = {sample.name for sample in ALL if astray(sample)}
    assert found == {"run_given_the_path_that_a_move_left", "subagent_s_transcript_begins_anew"}


def moved(sample: Sample) -> list[str]:
    """The folder of the session's own transcript at each run, where it is not the run before's."""
    session = Builder(PLACES, sample.name).transcript.name
    told = [
        path.parent.name
        for hook, held in at_each_run(built(sample, PLACES))
        if (path := Path(str(hook.given["transcript_path"]))) in held and path.name == session
    ]
    return [name for name, _ in groupby(told)]


def test_a_transcript_moves_only_in_a_sample_named_for_it() -> None:
    first, inside = PLACES.transcripts.name, f"{PLACES.transcripts.name}-inside"
    found = {sample.name: told for sample in ALL if len(told := moved(sample)) > 1}
    assert found == {
        "transcript_moves_and_comes_back": [first, inside, first],
        "run_given_the_path_that_a_move_left": [first, inside],
        "subagent_s_transcript_moves_too": [first, inside],
        "subagent_s_transcript_begins_anew": [first, inside],
        "subagent_s_transcript_stays": [first, inside],
    }


def changed_since_read(sample: Sample) -> set[str]:
    """How a transcript that a run had read no longer holds what was read as the next run comes:
    it ends before the place where that run stopped, or it has grown past that place again."""
    found, read_before = set(), dict[str, bytes]()
    for hook, held in at_each_run(built(sample, PLACES)):
        if hook.given["hook_event_name"] == "SessionStart":
            continue
        # Of two of one name, the one in the folder that the session has now came last.
        for name, data in {path.name: data for path, data in held.items()}.items():
            before = read_before.get(name, b"")
            if not data.startswith(before):
                found.add("shorter" if len(data) < len(before) else "grown")
            read_before[name] = data
    return found


def test_a_transcript_loses_what_a_run_had_read_only_in_a_sample_named_for_it() -> None:
    """A run that read on from the same byte would skip or split a line there (R359, R360)."""
    found = {sample.name: told for sample in ALL if (told := changed_since_read(sample))}
    assert found == {
        "transcript_trimmed_and_still_short": {"shorter"},
        "transcript_trimmed_and_grown_again": {"grown"},
        "compaction_that_trims_the_transcript": {"shorter"},
        "last_line_cut_off": {"grown"},
        "last_line_cut_off_and_one_as_long": {"grown"},
        "answer_cut_off_after_its_first_line": {"grown"},
        "marker_on_each_line": {"grown"},
        "last_call_before_a_compaction": {"shorter"},
        "left_out_calls_before_a_cut": {"grown"},
        "second_reading_over_several_runs": {"grown"},
        "unreadable_line_before_a_cut": {"grown"},
        "subagent_s_transcript_begins_anew": {"grown"},
    }


def test_the_lines_of_the_answer_that_is_cut_off_are_of_one_call() -> None:
    """Of two calls, the first would be over, and a capture step that forgets which call it left
    as not over yet would record it all the same (R360)."""
    messages = calls_of(SAMPLES["answer_cut_off_after_its_first_line"])
    ids = [one["id"] for one in messages]
    assert ids == [ids[0], ids[0], *ids[2:]] and len({*ids}) == len(ids) - 1


def test_no_two_lines_of_the_sample_of_markers_hold_one_text() -> None:
    """So that a store that holds a text of any line is told from one that holds none (R365)."""
    sample = SAMPLES["marker_on_each_line"]
    lines = [
        json.dumps(step.line, sort_keys=True)
        for step in built(sample, PLACES)
        if isinstance(step, Append)
    ]
    markers = [{*re.findall(r"made up marker [0-9]+\.", line)} for line in lines]
    assert lines and all(len(held) == 1 for held in markers)
    assert len(set().union(*markers)) == len(lines)


@pytest.mark.parametrize("name", ["model", "provider", "attribute"])
def test_a_waiting_call_s_name_of_a_later_release_is_one_that_capture_could_write(
    name: str,
) -> None:
    """In another form, the entry is dropped, as the hostile samples have it (R4, R77), and under
    the name that a plain call gives, it is no later release's."""
    [change] = [
        step
        for step in built(SAMPLES[f"waiting_call_of_{name}_of_a_later_release"], PLACES)
        if isinstance(step, Change)
    ]
    before, after = full_store(), json.loads(change.to(json.dumps(full_store()).encode()))
    assert accepts(STORE, after)
    was, now = (store["waiting"][0]["entry"] for store in (before, after))
    [value] = [now[field] for field in now if now[field] != was.get(field)]
    assert json.dumps(value) not in json.dumps(calls_of(SAMPLES["plain_reply"]))


def told(step: Step) -> str:
    """A letter for what a step does that the order of a sample's steps turns on."""
    match step:
        case Append(line=bytes()):
            return "b"
        case Append() if len(step.data) > 100_000:
            return "L"
        case Append(line=dict() as line) if line["type"] == "assistant":
            ends = line["message"].get("stop_reason")
            return "N" if line["cwd"] == str(PLACES.nested) else "a" if ends else "h"
        case Hook() if step.given.get("tool_input") == {"command": sessions.COMMIT}:
            return "c"
        case Hook():
            return {"SessionStart": "", "SubagentStop": "z"}.get(
                str(step.given["hook_event_name"]), "r"
            )
        case Put() if step.path == PLACES.home / ".gitconfig":
            return "+" if step.content == sessions.person(capture=True) else "-"
        case Change():
            return "!"
        case Move():
            return ">"
        case Remove() if step.path == PLACES.nested / ".git":
            return "x"
    return ""


# Two lines of one answer that uses two tools at once, a call that answers the second one's result
# alone, the run that leaves them out, a commit, and the removal of the nested `.git` folder.
LEFT_OUT = "NNNraccx"


@pytest.mark.parametrize(
    ("name", "order"),
    [
        ("left_out_calls_read_again", f"-ar\\+ar{LEFT_OUT}rac.*"),
        ("left_out_calls_before_a_cut", f"-ar\\+ar{LEFT_OUT}hr!aac.*"),
        ("second_reading_over_several_runs", f"aLarrr{LEFT_OUT}hr!arrrac.*"),
        ("unreadable_line_before_a_cut", "aabc.*hr!aac.*"),
        ("last_line_cut_off", "arhr!abarac.*"),
        ("last_line_cut_off_and_one_as_long", "arhr!ararac.*"),
        ("answer_cut_off_after_its_first_line", "hhr!arac.*"),
        ("transcript_moves_and_comes_back", "aba.*>.*c.*>.*c.*"),
        ("run_given_the_path_that_a_move_left", "baac>rr.*rac.*"),
        ("subagent_s_final_line_after_the_turn_s_end", "ahar" + "az" + "ac.*"),
        ("commit_of_a_subagent_still_at_work", "aaaac" + "r" + "c.*z.*"),
    ],
)
def test_the_steps_of_a_sample_come_in_the_order_that_its_scenario_turns_on(
    name: str, order: str
) -> None:
    """Without it, a capture step that breaks the scenario gives what it asks for all the same."""
    found = "".join(told(step) for step in built(SAMPLES[name], PLACES))
    assert re.fullmatch(order, found), found


def test_what_a_cut_leaves_and_what_follows_it_hide_the_line_that_cannot_be_read() -> None:
    """A run that read on from the same byte would begin behind that line (R359)."""
    sample = SAMPLES["last_line_cut_off"]
    read = [
        held[Builder(PLACES, sample.name).transcript]
        for hook, held in at_each_run(built(sample, PLACES))
        if hook.given["hook_event_name"] != "SessionStart"
    ]
    [(before, after)] = [pair for pair in pairwise(read) if not pair[1].startswith(pair[0])]
    assert after.index(b"\n" + sessions.NO_LINE) < len(before) < len(after)


def test_a_line_as_long_as_the_one_cut_off_is_told_by_the_bytes_that_the_store_keeps() -> None:
    """A run that looked at one byte, at the line break or at the file's length would read on
    behind that line (R359)."""
    sample = SAMPLES["last_line_cut_off_and_one_as_long"]
    read = [
        held[Builder(PLACES, sample.name).transcript]
        for hook, held in at_each_run(built(sample, PLACES))
        if hook.given["hook_event_name"] != "SessionStart"
    ]
    [(before, after)] = [pair for pair in pairwise(read) if not pair[1].startswith(pair[0])]
    assert len(before) == len(after) and before[-1:] == after[-1:] == b"\n"
    unlike = [at for at, pair in enumerate(zip(before, after, strict=True)) if len({*pair}) > 1]
    nearest, kept = len(before) - unlike[-1], VALUES["The bytes that tell a place in a transcript"]
    assert 1 < nearest <= kept


def story(sample: Sample) -> str:
    """A word for each step of a sample that the scenarios on a stopped agent turn on: each line of
    a call, `s` for the session's own agent's and `h` for a subagent's, with the call's number and
    `?` where it gives no stop reason; each run, with the subagent that its input names and the
    tasks that it is told of; and what is removed, committed and checked out."""
    words = []
    for step in built(sample, PLACES):
        match step:
            case Append(line=dict() as line) if line["type"] == "assistant":
                message, who = line["message"], "h" if line["isSidechain"] else "s"
                over = "" if message.get("stop_reason") else "?"
                words.append(f"{who}{message['id'].rpartition('_')[2]}{over}")
            case Hook():
                word = str(step.given["hook_event_name"]) + "@h" * ("agent_id" in step.given)
                tasks = step.given.get("background_tasks")
                if word == "Stop":
                    kinds = (
                        [one["type"] for one in tasks] if isinstance(tasks, list) else ["no list"]
                    )
                    word += f"({', '.join(kinds)})"
                words.append(word)
            case Change():
                words.append("cut")
            case Git(words=("checkout", *_, name)):
                words.append(f"checkout-{name}")
            case Git() if step.words == sessions.COMMITS:
                words.append("commit")
    return " ".join(words)


# What happens in each sample of these requirements, as the scenario that it is played for has it.
TOLD_OF = ("R87", "R356", "R357")
STORIES = {
    "web_fetch_subagent_without_stop_hook": "SessionStart s1 h1? h2? s2 Stop()",
    "unreported_subagent_beside_other_tasks": (
        "SessionStart s1 h1? h2? s2 Stop(shell, monitor, MCP task, cloud session)"
    ),
    "subagent_may_still_work_subagent": "SessionStart s1 h1? h2? s2 Stop(subagent) SessionEnd",
    "subagent_may_still_work_workflow": (
        "SessionStart s1 h1? h2? s2 Stop(shell, workflow) SessionEnd"
    ),
    "subagent_may_still_work_teammate": "SessionStart s1 h1? h2? s2 Stop(teammate) SessionEnd",
    "subagent_may_still_work_unknown_task": (
        "SessionStart s1 h1? h2? s2 Stop(made up task) SessionEnd"
    ),
    "subagent_may_still_work_no_list": "SessionStart s1 h1? h2? s2 Stop(no list) SessionEnd",
    "subagent_s_final_line_after_the_turn_s_end": (
        "SessionStart s1 h1? s2 Stop() h1 SubagentStop@h s3 PreToolUse commit PostToolUse"
    ),
    "final_line_after_another_branch_is_checked_out": (
        "checkout-made_up_other checkout-main SessionStart s1 h1? s2 Stop() "
        "checkout-made_up_other h1 SubagentStop@h s3 PreToolUse commit PostToolUse "
        "checkout-main s4 PreToolUse commit PostToolUse"
    ),
    "commit_of_a_subagent_that_is_interrupted": "SessionStart s1 h1 h2 PreToolUse@h s2 Stop()",
    "commit_of_a_subagent_still_at_work": (
        "SessionStart s1 h1 s2 h2 PreToolUse@h Stop(subagent) commit PostToolUse@h h3 "
        "SubagentStop@h SessionEnd"
    ),
    "last_call_before_a_compaction": (
        "SessionStart s1 s2? PreCompact cut SessionStart s3 PreToolUse commit PostToolUse"
    ),
    "subagent_compacted_while_its_session_makes_a_call": (
        "SessionStart s1 h1 s2? PreCompact@h s2 Stop(subagent) h2 SubagentStop@h SessionEnd"
    ),
}


def test_a_sample_of_a_stopped_agent_tells_what_its_scenario_says() -> None:
    """A subagent's run as it finishes that should not come, a stop reason too many or a task of
    another type would leave its scenario unplayed, and the sample would pass whatever a capture
    step does."""
    rules = requirements(ROOT)
    asked = {scenario.name for ident in TOLD_OF for scenario in rules[ident].scenarios}
    played = {one.name: story(one) for one in ALL if one.plays.partition(": ")[2] in asked}
    assert played == STORIES


# The fields of its usage that each line of a call gives as `null`, but for one that the samples
# give so everywhere, in each sample of R361's scenarios.
NOTHING = set[str]()
EMPTY = {
    "empty_counts": [
        {
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
            "cache_creation.ephemeral_5m_input_tokens",
            "cache_creation.ephemeral_1h_input_tokens",
            "server_tool_use.web_search_requests",
            "server_tool_use.web_fetch_requests",
        }
    ],
    "empty_blocks_and_attributes": [
        {
            *("cache_creation", "server_tool_use", "service_tier", "speed", "inference_geo"),
            *("output_tokens_details", "iterations"),
        }
    ],
    "empty_count_beside_zero": [{"cache_read_input_tokens"}, NOTHING],
    "empty_count_beside_none": [{"cache_read_input_tokens"}, NOTHING],
    "hostile_input_count_null": [{"input_tokens"}],
    "hostile_output_count_null": [{"output_tokens"}],
    "hostile_empty_count_beside_its_part": [{"cache_creation_input_tokens"}],
}


def test_a_sample_of_empty_values_gives_those_that_its_scenario_names() -> None:
    rules = requirements(ROOT)
    asked = {scenario.name for scenario in rules["R361"].scenarios}
    found: dict[str, list[set[str]]] = {}
    for sample in ALL:
        named = {one.scenario for one in sample.departs.values()} | {sample.plays}
        if not asked & {one.partition(": ")[2] for one in named}:
            continue
        for message in calls_of(sample):
            assert message["stop_reason"], sample.name
            held = message["usage"]
            blocks = [(f"{name}.", part) for name, part in held.items() if isinstance(part, dict)]
            empty = {
                f"{of}{name}"
                for of, part in [("", held), *blocks]
                for name in part
                if part[name] is None
            }
            found.setdefault(sample.name, []).append(empty - {"fallback_credit"})
    assert found == EMPTY


# The samples in which the chain of parents from a call's first line leads to no line of the same
# transcript that it answers, so that no run can place the call (R144).
UNPLACED = {"chain_reaches_no_prompt", "hostile_prompt_of_many_digits"}


def unplaced(sample: Sample) -> bool:
    """Whether a run reads a call of which that holds, in a transcript that lost no line."""
    for _, held in at_each_run(built(sample, PLACES)):
        for data in held.values():
            lines = [line for line in map(read, data.splitlines()) if isinstance(line, dict)]
            by_id = {line.get("uuid"): line for line in lines if isinstance(line.get("uuid"), str)}
            for line in [line for line in lines if line.get("type") == "assistant"]:
                while line and line.get("type") != "user":
                    parent = line.get("parentUuid")
                    line = by_id.get(parent, {}) if isinstance(parent, str) else {}
                if not line:
                    return True
    return False


def test_a_call_answers_a_line_of_its_own_transcript_but_in_a_sample_named_for_it() -> None:
    assert {sample.name for sample in ALL if unplaced(sample)} == UNPLACED


def task_types(sample: Sample) -> list[frozenset[str] | None]:
    """The types of the tasks that each run as Claude finishes responding is told of."""
    return [
        None if tasks is None else frozenset(task["type"] for task in tasks)
        for step in built(sample, PLACES)
        if isinstance(step, Hook) and step.given["hook_event_name"] == "Stop"
        for tasks in [step.given.get("background_tasks")]
        if tasks is None or isinstance(tasks, list)
    ]


def test_the_tasks_that_a_run_is_told_of_are_those_that_the_scenarios_name() -> None:
    """R356 gives the types that are no subagent; a list with any other, or none, tells nothing."""
    known = frozenset(re.findall(r"`([^`]+)`", requirement("R356")))
    told: dict[str, set[frozenset[str] | None]] = {}
    for sample in ALL:
        told.setdefault(sample.plays, set()).update(task_types(sample))
    assert told[sessions.NONE_AT_WORK] == {frozenset(), known}
    others = told[sessions.STILL_AT_WORK]
    assert None in others
    unlike = [kinds - known for kinds in others if kinds is not None]
    assert all(unlike) and {"subagent"} in unlike
    assert any("made up" in kind for kinds in unlike for kind in kinds)


def test_each_field_of_a_call_s_usage_is_given_as_empty() -> None:
    """R361 gives what each such `null` counts as."""
    given: set[str] = set()
    for sample in ALL:
        for message in calls_of(sample):
            held = message["usage"] if isinstance(message, dict) else None
            for name, value in held.items() if isinstance(held, dict) else ():
                given |= {name} if value is None else set()
                if name in known_usage() and isinstance(value, dict):
                    given |= {f"{name}.{part}" for part in value if value[part] is None}
    known = known_usage()
    blocks = ("cache_creation", "server_tool_use")
    assert given == known["usage"] | {
        f"{block}.{name}" for block in blocks for name in known[block]
    }


def number(release: str) -> tuple[int, ...]:
    return tuple(int(part) for part in release.split("."))


def valid_to(held: bytes, release: str) -> bool:
    """Whether this release knows each key of this configuration file that only some know."""
    keys = json.loads(held).keys() & sessions.KNOWN_BY.keys()
    return all(release in sessions.KNOWN_BY[key] for key in keys)


@dataclass(frozen=True)
class Rule:
    """R191, R363, R368 and R369, by the values of the ledger format's page, or a rule that they
    are not: how many runs the later release misses, how long after its last run one counts, how
    long after the second the session is handed over, from which missed run that is counted, and to
    whom; whether a run of the later release that cannot read the configuration file clears the
    count; whether each release has intervals of its own, and begins another where a release noted
    that it could not read the file; and whether an interval that it begins goes on from the
    session's last run, where that is the last of another's open one, never or always."""

    missed: int = VALUES["The runs that a later release misses"]
    late: float = VALUES["The time that a run may take"]
    wait: float = VALUES["The time that a run may take"]
    counted_from: int = -1
    to: str = "the latest that still runs"
    unread_clears: bool = False
    of_its_own: bool = True
    goes_on: bool | str = "its last"
    notes_unread: bool = True


@dataclass
class Interval:
    release: str
    began: datetime
    last_run: datetime
    ended: bool | str = False
    unread: datetime | None = None

    def ends(self, why: bool | str = True) -> None:
        self.ended, self.unread = why, None

    def holds(self, answered: datetime, first: datetime) -> bool:
        """Whether a call is inside, by the line that it answers and its first line (R144), which
        none is that is read once a clock has ended the interval (R166)."""
        return self.ended != "clock" and self.began <= answered <= first <= self.last_run


def milliseconds(at: datetime | None) -> int | bool:
    """A time as the store writes it, or `false` for none."""
    return int(at.timestamp() * 1000) if at else False


class Copies:
    """What the store holds of a session in which copies of several releases run, by a rule."""

    def __init__(self, rule: Rule) -> None:
        self.rule = rule
        self.release = ""
        self.missed: list[datetime] = []
        self.intervals: list[Interval] = []
        self.last_run: datetime | None = None
        self.latest = datetime.min.replace(tzinfo=UTC)
        self.left_by = ""
        self.noted = datetime.min.replace(tzinfo=UTC)

    def acts(self, release: str, at: datetime, held: bytes) -> bool:
        """Whether this run records, with this configuration file, and what it leaves noted."""
        mine, last_run = release if self.rule.of_its_own else "", self.last_run
        clock_back, self.latest = at < self.latest, max(at, self.latest)
        for one in self.intervals if clock_back else ():
            one.ends("clock")
        still_open = [one for one in self.intervals if not one.ended]
        own = next((one for one in still_open if one.release == mine), None)
        self.last_run = at
        if not valid_to(held, release):
            if own and self.rule.of_its_own:
                own.ends()
            for one in still_open:
                if one.release != mine and one.unread is None and self.late(at, one.last_run):
                    one.unread = at if self.rule.notes_unread else None
            if self.rule.unread_clears and release == self.release:
                self.missed = []
            return False
        if not json.loads(held).get("enabled", True):
            for one in still_open:
                one.ends()
            return False
        if clock_back:
            self.missed = [] if release == self.release else self.missed
            return number(release) >= number(self.release or release)
        if own and own.unread and self.late(at, own.unread):
            own.ends()
            own = None
        if own:
            own.last_run, own.unread = at, None
        else:
            before = [one.last_run for one in still_open if one.release != mine]
            on = last_run in before if self.rule.goes_on == "its last" else self.rule.goes_on
            self.intervals.append(Interval(mine, last_run if on and last_run else at, at))
        return self.has_the_session(release, at)

    def late(self, at: datetime, since: datetime) -> bool:
        return (at - since).total_seconds() > self.rule.late

    def has_the_session(self, release: str, at: datetime) -> bool:
        """What a run that finds both switches on counts, and to whom it hands the session."""
        before, self.left_by = self.left_by or release, release
        if number(release) >= number(self.release or release):
            self.release, self.missed, self.noted = release, [], at
            return True
        if len(self.missed) < self.rule.missed:
            if self.late(at, self.noted):
                self.missed.append(at)
            return False
        if (at - self.missed[self.rule.counted_from]).total_seconds() <= self.rule.wait:
            return False
        earlier = [
            one
            for one in self.intervals
            if one.release and number(one.release) < number(self.release)
        ]
        running = [
            one.release for one in earlier if not one.ended and self.late(one.last_run, self.noted)
        ]
        self.release = {
            "the latest that still runs": max(running, key=number, default=release),
            "the latest that ever ran": max(
                [one.release for one in earlier], key=number, default=release
            ),
            "the one that ran last before": before,
            "the one whose run it is": release,
        }[self.rule.to]
        self.missed = []
        self.noted = max(
            one.last_run for one in self.intervals if one.release in ("", self.release)
        )
        return release == self.release

    def store(self) -> dict[str, Any]:
        """The session as the last run left it in the store, with no transcript."""
        missed = [False, True, milliseconds(self.missed[-1] if self.missed else None)]
        intervals = [
            {
                "release": one.release,
                "began": milliseconds(one.began),
                "last_run": milliseconds(one.last_run),
                "ended": one.ended,
                "unread": milliseconds(one.unread),
            }
            for one in self.intervals
        ]
        return {
            "intervals": intervals,
            "transcripts": {},
            "unknown_repository": False,
            "latest_time": milliseconds(self.latest),
            "release": self.release or False,
            "missed": missed[len(self.missed)],
            "last_run": milliseconds(self.last_run),
        }


@dataclass(frozen=True)
class Made:
    """A call of a sample: its number, the times of the line that it answers and of its first
    line, and the configuration file that lay there then."""

    number: str
    answered: datetime
    first: datetime
    held: bytes


@dataclass(frozen=True)
class Taken:
    """What a commit's ledger file holds, or nothing where no release stages one: the release that
    wrote it, its calls, and whether it says that calls were left out for consent."""

    release: str
    calls: tuple[Made, ...]
    left_out: bool

    def __str__(self) -> str:
        said = ["left out"] * self.left_out
        return " ".join([self.release, *(call.number for call in self.calls), *said])


def taken_by(sample: Sample, rule: Rule, left: list[dict[str, Any]] | None = None) -> list[Taken]:
    """What each commit of a sample of several releases takes by this rule, where each of its
    calls gives its stop reason, and in `left` the session as each run leaves it in the store,
    which holds none until a run finds both switches on."""
    branches, branch, copies = {"main": b"{}"}, "main", Copies(rule)
    lines: dict[str, dict[str, Any]] = {}
    unread: dict[str, Made] = {}
    waiting: dict[str, list[Made]] = {}
    left_out: set[str] = set()
    found: dict[str, Taken] = {}
    for step in built(sample, PLACES):
        match step:
            case Put() if step.path == PLACES.repository / ".pr-cost.json":
                branches[branch] = step.content
            case Git(words=("checkout", *_, name)) if step.where == PLACES.repository:
                branches.setdefault(name, branches[branch])
                branch = name
            case Append(line=dict() as line):
                lines[line["uuid"]] = answers = line
                while answers["type"] != "user":
                    answers = lines[answers["parentUuid"]]
                if line["type"] == "assistant":
                    assert line["message"]["stop_reason"]
                    ident = line["message"]["id"]
                    at = [datetime.fromisoformat(one["timestamp"]) for one in (answers, line)]
                    made = Made(ident.rpartition("_")[2], at[0], at[1], branches[branch])
                    unread.setdefault(ident, made)
            case Hook() if step.release:
                acts = copies.acts(step.release, step.at, branches[branch])
                if left is not None and copies.intervals:
                    left.append(copies.store())
                for call in unread.values() if acts else ():
                    if any(one.holds(call.answered, call.first) for one in copies.intervals):
                        waiting.setdefault(branch, []).append(call)
                    else:
                        left_out.add(branch)
                unread = {} if acts else unread
                if step.given["hook_event_name"] == "PreToolUse" and (
                    step.given["tool_input"] == {"command": sessions.COMMIT}
                ):
                    ident = str(step.given["tool_use_id"])
                    if acts and not (ident in found and found[ident].release):
                        calls = tuple(waiting.pop(branch, ()))
                        found[ident] = Taken(step.release, calls, branch in left_out)
                        left_out -= {branch}
                    found.setdefault(ident, Taken("", (), False))
    return list(found.values())


# What each commit of a sample of several releases takes: who writes its ledger file, and the
# calls in it by their numbers.
WRITERS = {
    "older_branch_s_copy_records_again": ["1.9.0 3 4 5 6 7"],
    "own_branch_s_copy_records_again": ["1.9.0 1 2 4 5 6 7 8"],
    "commit_before_the_session_is_taken_over": ["", "1.9.0 3 4 5 6 7 8 9"],
    "copies_of_two_releases_side_by_side": ["1.10.0 1 2", "1.10.0 3"],
    "key_that_an_earlier_copy_does_not_know": ["1.10.0 1 2 3"],
    "key_that_a_later_copy_no_longer_knows": ["1.9.0 1 2 3"],
    "of_two_earlier_copies": ["1.9.0 3 4 5 6"],
    "of_two_earlier_copies_one_cannot_read": ["1.9.0 3 4 5 6"],
    "tool_off_on_an_older_branch": ["1.10.0 1 2 5 6 left out"],
    "tool_off_on_an_older_branch_left_from_a_terminal": ["1.10.0 1 2 6 7 left out"],
    "tool_off_on_an_older_branch_then_taken_over": ["1.9.0 5 6 7 8 9 left out"],
    "configuration_that_an_older_branch_s_copy_cannot_read": ["1.9.0 5 6 7 8 9 left out"],
    "earliest_copy_after_another_has_stopped": ["1.8.0 3 4 7 8 9 10 left out"],
    "later_copy_that_cannot_read_the_file_after_a_checkout": ["1.9.0 3 4 5 6"],
    "checked_out_from_a_terminal_to_a_later_release": ["1.10.0 3 4 5"],
    "checked_out_from_a_terminal_to_an_earlier_release": ["1.9.0 3 4 5 6 7 8"],
    "configuration_that_no_copy_on_its_branch_can_read": ["1.10.0 1 2 7 8 left out"],
}


def test_each_commit_of_several_releases_takes_what_the_specs_give() -> None:
    taken = {
        sample.name: taken_by(sample, Rule())
        for sample in ALL
        if any(isinstance(step, Hook) and step.release for step in built(sample, PLACES))
    }
    assert {name: [str(one) for one in commits] for name, commits in taken.items()} == WRITERS
    for name, commits in taken.items():
        for commit in commits:
            for call in commit.calls:
                on = json.loads(call.held).get("enabled", True)
                assert on and valid_to(call.held, commit.release), (name, call)


@pytest.mark.parametrize(
    ("rule", "shown"),
    [
        (Rule(missed=1), "commit_before_the_session_is_taken_over"),
        (Rule(wait=0), "copies_of_two_releases_side_by_side"),
        (Rule(late=0), "copies_of_two_releases_side_by_side"),
        (Rule(late=0, counted_from=0), "copies_of_two_releases_side_by_side"),
        (Rule(wait=0), "commit_before_the_session_is_taken_over"),
        (Rule(missed=1000), "older_branch_s_copy_records_again"),
        (Rule(to="the one whose run it is"), "of_two_earlier_copies"),
        (Rule(to="the one that ran last before"), "of_two_earlier_copies"),
        (Rule(to="the latest that ever ran"), "earliest_copy_after_another_has_stopped"),
        (Rule(unread_clears=True), "later_copy_that_cannot_read_the_file_after_a_checkout"),
        (Rule(of_its_own=False), "earliest_copy_after_another_has_stopped"),
        (Rule(of_its_own=False), "configuration_that_an_older_branch_s_copy_cannot_read"),
        (Rule(goes_on=False), "checked_out_from_a_terminal_to_a_later_release"),
        (Rule(goes_on=False), "checked_out_from_a_terminal_to_an_earlier_release"),
        (Rule(goes_on=True), "tool_off_on_an_older_branch_left_from_a_terminal"),
        (Rule(notes_unread=False), "configuration_that_no_copy_on_its_branch_can_read"),
    ],
    ids=str,
)
def test_a_rule_that_the_specs_do_not_give_fails_on_a_sample(rule: Rule, shown: str) -> None:
    """So that a capture step which follows that rule writes another ledger file there (T429)."""
    assert [str(one) for one in taken_by(SAMPLES[shown], rule)] != WRITERS[shown]


def refused_stores(left: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Those of these sessions with which the store is not of its form."""
    stores = [full_store() | {"sessions": {call_id("made up session"): one}} for one in left]
    return [one for one in stores if contradictions(one) or not accepts(STORE, one)]


def test_no_run_of_several_releases_leaves_a_store_that_the_page_says_contradicts_itself() -> None:
    """The next run would treat it as removed, with the calls and notes of every session (R153)."""
    left: list[dict[str, Any]] = []
    for name in WRITERS:
        taken_by(SAMPLES[name], Rule(), left)
    assert left and refused_stores(left) == []


ON, OFF = sessions.switch(enabled=True), sessions.switch(enabled=False)


def at(seconds: int) -> datetime:
    return datetime(2026, 12, 31, 12, tzinfo=UTC) + timedelta(seconds=seconds)


def left_by(copies: Copies, *runs: tuple[str, int, bytes]) -> list[dict[str, Any]]:
    """The session as each of these runs leaves it, by its release, its second and the file."""
    left = []
    for release, seconds, held in runs:
        copies.acts(release, at(seconds), held)
        left.append(copies.store())
    assert left and refused_stores(left) == []
    return left


@pytest.mark.parametrize("then", ["1.8.0", "1.9.0", "1.10.0"])
def test_a_clock_set_back_leaves_a_store_that_the_next_run_reads(then: str) -> None:
    """A later release's first run among them, which begins no interval then, and so notes no
    release (R166, R191)."""
    runs = [
        *(("1.9.0", 0), ("1.9.0", 100), (then, 50), ("1.9.0", 60), (then, 99)),
        *((then, 200), ("1.9.0", 201), ("1.9.0", 300), ("1.9.0", 320), ("1.9.0", 400)),
    ]
    left = left_by(Copies(Rule()), *((release, seconds, ON) for release, seconds in runs))
    ended = [[one["ended"] for one in session["intervals"]] for session in left]
    assert ended[1:5] == [[False], ["clock"], ["clock"], ["clock"]]
    assert ended[5] == ["clock", False]
    assert {session["release"] for session in left[:5]} == {"1.9.0"}


def test_a_clock_set_back_ends_every_interval_for_each_call_that_is_read_later() -> None:
    """One that had ended before, and one with the time at which another release could not read
    the file, among them (R166)."""
    copies = Copies(Rule())
    runs = (("1.9.0", 0, ON), ("1.9.0", 10, ON), ("1.9.0", 20, OFF), ("1.10.0", 30, ON))
    *_, before = left_by(copies, *runs, ("1.9.0", 100, sessions.with_key("made_up_key_of_one")))
    assert [one["ended"] for one in before["intervals"]] == [True, False]
    assert before["intervals"][1]["unread"] and copies.intervals[0].holds(at(5), at(6))
    [after] = left_by(copies, ("1.10.0", 40, ON))
    assert [one["ended"] for one in after["intervals"]] == ["clock", "clock"]
    assert not copies.intervals[0].holds(at(5), at(6))


def test_a_first_run_whose_clock_is_behind_a_line_that_it_reads_notes_no_release() -> None:
    """It begins no interval, and the next run has to know from when one may begin (R166)."""
    copies = Copies(Rule())
    copies.latest = at(3600)
    first, still_behind, past = left_by(
        copies, ("1.10.0", 0, ON), ("1.9.0", 10, ON), ("1.9.0", 3601, ON)
    )
    for session in (first, still_behind):
        assert (session["intervals"], session["release"]) == ([], False)
    assert (len(past["intervals"]), past["release"]) == (1, "1.9.0")


def test_a_later_release_s_run_clears_the_count_though_its_clock_was_set_back() -> None:
    """Else the earlier release takes the session while the later one runs beside it (R363)."""
    runs = (("1.10.0", 0), ("1.9.0", 61), ("1.9.0", 62), ("1.9.0", 30), ("1.10.0", 31))
    copies = Copies(Rule())
    left = left_by(copies, *((release, seconds, ON) for release, seconds in runs))
    assert left[3]["missed"] and left[4]["missed"] is False
    [last] = left_by(copies, ("1.9.0", 123, ON))
    assert last["release"] == "1.10.0"


def test_a_run_whose_clock_is_behind_counts_no_missed_run() -> None:
    """The later release's runs carry on no interval then, so a run of the earlier one that comes
    right after them is long after that interval's last run all the same (R166, R363)."""
    both = ("1.10.0", "1.9.0")
    copies = Copies(Rule())
    left_by(copies, *((release, 0, ON) for release in both))
    copies.latest = at(600)
    behind = [(release, 540 + after, ON) for after in (0, 3) for release in both]
    past = [(release, 660 + after, ON) for after in (0, 3) for release in both[::-1]]
    left = left_by(copies, *behind, *past)
    assert {session["missed"] for session in left[:4]} == {False}
    assert {session["release"] for session in left} == {"1.10.0"}


@pytest.mark.parametrize(
    "name", ["key_that_an_earlier_copy_does_not_know", "key_that_a_later_copy_no_longer_knows"]
)
def test_a_copy_that_cannot_read_the_file_runs_between_a_prompt_and_its_call_s_first_run(
    name: str,
) -> None:
    """So that a copy which ends the other's interval there costs the call (R368)."""
    [held] = [
        step.content
        for step in built(SAMPLES[name], PLACES)
        if isinstance(step, Put) and step.path == PLACES.repository / ".pr-cost.json"
    ]
    order = ""
    for step in built(SAMPLES[name], PLACES):
        match step:
            case Hook():
                order += "r" if valid_to(held, step.release) else "x"
            case Append(line=dict() as line):
                order += "c" if line["type"] == "assistant" else "p"
    assert "pcxr" in order and "pcrx" in order


# The requirements that the owner's answers of 2027-01-01 brought or changed, each of whose
# scenarios a played session can show, and those of whose scenarios a session shows these.
PLAYED_WHOLE = ("R356", "R357", "R358", "R359", "R360", "R361", "R363", "R368", "R369")
# Those that no list of steps can play, with what shows them instead.
NOT_PLAYED = {
    "On Windows, a run keeps no transcript from being moved": "what happens inside a run, which the"
    " capture step's own tests show on Windows (task 2.1)",
}
PLAYED_ALONE = {
    "R7": (
        "A compaction that shortens the transcript loses no call",
        "An interrupted turn's calls are recorded by a later run",
    ),
    "R4": ("A waiting call whose model only a later release lists is kept",),
    "R75": ("A subagent at work while its session's transcript moves",),
    "R78": ("A call whose line names another branch goes to the branch checked out",),
    "R87": (
        "A turn's end takes back what a stopped subagent left staged",
        "A turn's end leaves what a working subagent has staged",
    ),
    "R165": ("A call that was left out is not decided again when its lines are read again",),
    "R191": ("An earlier copy ends the interval where the tool is off",),
    "R365": ("The store holds no text of a transcript",),
}


def test_each_scenario_that_a_session_can_show_has_a_sample() -> None:
    rules = requirements(ROOT)
    asked = {scenario.name for ident in PLAYED_WHOLE for scenario in rules[ident].scenarios}
    assert {*NOT_PLAYED} <= asked
    asked -= {*NOT_PLAYED}
    for ident, named in PLAYED_ALONE.items():
        assert {*named} <= {scenario.name for scenario in rules[ident].scenarios}, ident
        asked |= {*named}
    shown = {sample.plays for sample in ALL}
    shown |= {departure.scenario for sample in ALL for departure in sample.departs.values()}
    assert asked and asked - {cited.partition(": ")[2] for cited in shown} == set()


def test_a_value_of_many_nested_lists_stands_in_its_line() -> None:
    """Python's own writer gives up on it, so a text that says how many stands in its place."""
    [nested] = (
        step
        for step in sample_of(line_with({"message.content": sessions.nested(5000)}))[1]
        if isinstance(step, Append)
    )
    assert b'"content":' + b"[" * 5000 + b"]" * 5000 + b"," in nested.data
    found = {
        len(lists)
        for sample in ALL
        if sample.plays.startswith("usage-capture: A call whose line nests deeply")
        for held in transcripts_of(built(sample, PLACES)).values()
        for lists in re.findall(rb"\[{1000,}", held)
    }
    assert found == {5000, 100_000}


# The steps of each sample that change a folder. The stand-in for a run leaves a store that holds
# every field where a run would have left its own, for the steps that change one.
PLAYED = [
    sample
    for sample in ALL
    if any(not isinstance(step, Append | Hook) for step in built(sample, PLACES))
]


@pytest.fixture
def places(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Places:
    """The folders of a sample, laid out, where git reads none of the person's own settings."""
    for name, value in surroundings(places_in(tmp_path)).items():
        monkeypatch.setenv(name, value)
    return lay_out(tmp_path)


def play(sample: Sample, places: Places, seen: Callable[[Hook], None] = lambda hook: None) -> None:
    def run(hook: Hook) -> None:
        seen(hook)
        for step in hook.meanwhile:
            happen(step, run)
        store = store_of(places, hook.user)
        if not store.parent.exists():
            store.parent.mkdir(mode=0o700)
            store.write_text(json.dumps(full_store()), encoding="utf-8")

    for step in built(sample, places):
        happen(step, run)


@pytest.mark.parametrize("sample", PLAYED, ids=[sample.name for sample in PLAYED])
def test_a_sample_s_steps_can_happen(sample: Sample, places: Places) -> None:
    play(sample, places)


@pytest.mark.parametrize("name", ["lines_name_another_branch", "lines_name_head"])
def test_a_line_names_a_branch_that_is_not_checked_out_as_a_run_reads_it(
    name: str, places: Places
) -> None:
    """So that a step which takes the line's word records for that branch, whose own commit then
    takes the call (R78)."""
    sample = SAMPLES[name]
    checked_out: list[str] = []

    def seen(hook: Hook) -> None:
        asked = ["git", "-C", str(places.repository), "branch", "--show-current"]
        said = subprocess.run(asked, capture_output=True, text=True, check=True)
        if Path(str(hook.given["transcript_path"])).exists():
            checked_out.append(said.stdout.strip())

    play(sample, places, seen)
    named = {line["gitBranch"] for line in lines_of(sample) if isinstance(line, dict)}
    first, *_ = checked_out
    assert first == "main" and named == {"HEAD" if name == "lines_name_head" else "made_up_other"}
    assert checked_out[-1] == "made_up_other"


# Each variable by which a person's own git settings are found, with where they lie below what it
# names, and the variable of `surroundings` that keeps git from them.
SETTINGS = {
    "HOME": (".gitconfig", "HOME"),
    "XDG_CONFIG_HOME": ("git/config", "XDG_CONFIG_HOME"),
    "GIT_CONFIG_SYSTEM": ("", "GIT_CONFIG_NOSYSTEM"),
}


@pytest.fixture
def signs(way: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A person's own git settings, found by this variable, by which each commit runs a hook that
    leaves a file, which this gives."""
    theirs, left = tmp_path / "theirs", tmp_path / "left"
    hook = theirs / "hooks" / "post-commit"
    hook.parent.mkdir(parents=True)
    hook.write_text(f"#!/bin/sh\ntouch {shlex.quote(left.as_posix())}\n", encoding="utf-8")
    hook.chmod(0o755)
    named = theirs / "settings"
    settings = named / SETTINGS[way][0]
    settings.parent.mkdir(parents=True, exist_ok=True)
    hooks = f'[core]\n\thooksPath = "{hook.parent.as_posix()}"\n'
    settings.write_text("[user]\n\tname = A\n\temail = a@example.com\n" + hooks, encoding="utf-8")
    monkeypatch.setenv(way, str(named))
    return left


@pytest.mark.parametrize("way", SETTINGS)
def test_no_hook_of_a_person_s_own_runs_on_a_made_up_commit(
    way: str, signs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the first of the two runs to show that the planted one runs where git reads it."""
    for name, folder in (("read", tmp_path / "first"), ("unread", tmp_path / "second")):
        for variable, value in surroundings(places_in(folder)).items():
            if variable != SETTINGS[way][1] or name == "unread":
                monkeypatch.setenv(variable, value)
        lay_out(folder)
        assert signs.exists() == (name == "read")
        signs.unlink(missing_ok=True)


def test_a_file_that_is_read_only_is_removed_where_the_system_refuses_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As Windows does, and git writes its objects read-only: no test here runs there yet."""
    planted = tmp_path / "made_up" / "made_up.txt"
    planted.parent.mkdir()
    planted.write_bytes(b"made up\n")
    planted.chmod(0o444)
    removed = os.unlink

    def refusing(path: str, *, dir_fd: int | None = None) -> None:
        if not os.stat(path, dir_fd=dir_fd, follow_symlinks=False).st_mode & 0o200:
            raise PermissionError(path)
        removed(path, dir_fd=dir_fd)

    monkeypatch.setattr(os, "unlink", refusing)
    happen(Remove(planted.parent), run=lambda hook: None)
    assert not planted.parent.exists()


@pytest.mark.parametrize(
    "sample",
    [sample for sample in ALL if sample.plants == "the store's note of a staged file"],
    ids=lambda sample: sample.name,
)
def test_the_file_that_a_planted_note_names_is_there(sample: Sample, places: Places) -> None:
    """So that a take-back that acts on the note leaves a trace (T414)."""
    play(sample, places)
    [note] = json.loads(store_of(places).read_text(encoding="utf-8"))["staged"]
    if isinstance(note["worktree_name"], str) and "/" in note["worktree_name"]:
        folder = places.repository / ".git" / "worktrees" / note["worktree_name"]
        assert folder.is_dir()
    else:
        assert (places.repository / note["path"]).is_file()


def test_git_tells_the_places_of_a_sample_apart_as_the_specs_take_them(places: Places) -> None:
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
    "sample",
    [sample for sample in ALL if sample.plants.startswith("the store")],
    ids=lambda sample: sample.name,
)
def test_a_store_with_a_planted_value_was_of_the_format_before(sample: Sample) -> None:
    [change] = [step for step in built(sample, PLACES) if isinstance(step, Change)]
    planted = json.loads(change.to(json.dumps(full_store()).encode()))
    assert accepts(STORE, full_store())
    # A schema cannot tell a path from a worktree's name, so this one only the step can refuse.
    assert accepts(STORE, planted) == (sample.name == "hostile_note_of_worktree_by_path")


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


def sample_of(*lines: object, **fields: Any) -> tuple[Sample, list[Step]]:
    given: dict[str, Any] = {"name": "planted", "purpose": "A planted defect.", **fields}
    sample = Sample(build=lambda s: None, **given)
    steps: list[Step] = []
    for line in lines:
        held = line if isinstance(line, bytes | dict) else json.dumps(line).encode() + b"\n"
        steps.append(Append(PLACES.transcripts / "made_up.jsonl", held))
    return sample, steps


def line_with(changes: Mapping[str, object] | None = None) -> dict[str, object]:
    """One line of a reply, with the changes given."""
    s = Builder(PLACES, "planted")
    s.prompt()
    s.reply(changes)
    line = s.steps[-1]
    assert isinstance(line, Append) and isinstance(line.line, dict)
    return line.line


def departs(
    path: str, scenario: str = sessions.UNKNOWN_USAGE, basis: str = sessions.TRANSCRIPT_FORM
) -> dict[str, Any]:
    return {"departs": sessions.departs(path, scenario, basis)}


ITEMS = f"{USAGE}.iterations"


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
        (
            {"message.usage.output_tokens_details.made_up": 1},
            "message.usage.output_tokens_details.made_up",
        ),
        ({"message.usage.iterations": [{"type": "message", "made_up": 1}]}, f"{ITEMS}.made_up"),
        (
            {"message.usage.iterations": [{"type": "message", "input_tokens": "7"}]},
            f"{ITEMS}.input_tokens",
        ),
        (
            {"message.usage.iterations": [{"type": "message", "cache_creation": {"made_up": 1}}]},
            f"{ITEMS}.cache_creation.made_up",
        ),
        ({"message.usage.iterations": [{"type": "made up"}]}, ITEMS),
        ({"message.usage.iterations": [{"type": "message", "model": "made up"}]}, ITEMS),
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
    for at, lines in enumerate(((b"\n", line_with()), (line_with(), b"\n")), start=1):
        assert fit_problems(*sample_of(*lines)) == [f"planted: line {at} departs at {WHOLE}"]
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


WORK = "Please mend the build of Acme"
PERSON = "/ho" + "me/someone/acme/made_up.txt"
REAL_ID = "-".join(["0" * 8, *["0" * 4] * 3, "0" * 12])


@pytest.mark.parametrize(
    ("changes", "told"),
    [
        ({"message.content": WORK}, f"not made up: {WORK!r}"),
        ({"cwd": "/srv/work"}, "not made up: '/srv/work'"),
        ({"cwd": "/srv/made_up"}, "not made up: '/srv/made_up'"),
        ({"cwd": PERSON}, "a folder of a person in"),
        ({"message.content": f"made up: see {PERSON}"}, "a folder of a person in"),
        ({"message.model": "claude-of-someone"}, "not made up: 'claude-of-someone'"),
        ({"message.content": "2026-11-20T14:03:22.123Z"}, "not made up: '2026-11-20T14"),
        ({"message.id": "made up " + "msg" + "_01abcdefgh"}, "a private reference in"),
        ({"uuid": "made up " + REAL_ID}, "a private reference in"),
        ({"uuid": f"uuid_made_up_{REAL_ID}"}, "a private reference in"),
        ({"uuid": f"made_up{REAL_ID}_later"}, "a private reference in"),
        ({"message.id": "made_up_" + "msg" + "_01abcdefgh"}, "a private reference in"),
        ({"requestId": "made_up_" + "req" + "_01abcdefgh"}, "a private reference in"),
        ({"message.id": "made_up_" + "toolu" + "_01abcdefgh"}, "a private reference in"),
        ({"uuid": "made up " + "-".join(["A" * 8, *["A" * 4] * 3, "A" * 12])}, "a private ref"),
        ({"sessionId": "made up session" + "_01abcdefgh"}, "a private reference in"),
        ({"agentId": "made up a0123456789abcdef"}, "a private reference in"),
        ({"message.content": "made up key: " + "ghp" + "_0123456789"}, "a private reference in"),
        ({"message.content": "made up key: " + "sk-" + "ant-0123456789"}, "a private reference in"),
        ({"message.content": "made_up_" + "ghp" + "_0123456789"}, "a private reference in"),
        ({"message.content": "made_up_" + "sk-" + "ant-0123456789"}, "a private reference in"),
        ({"message.content": "made_up_" + "AKIA" + "0123456789"}, "a private reference in"),
        ({"message.content": "made_up_" + "xoxb" + "-0123456789"}, "a private reference in"),
        ({"message.content": "made up, to someone@made-up.org"}, "an address: someone@"),
        ({"toolUseResult": {"acme_payroll": 1}}, "not made up: 'acme_payroll'"),
        ({"cwd": f"/made_up/{WORK}"}, f"not made up: '/made_up/{WORK}'"),
        ({"cwd": f"/made_up {WORK}"}, "not made up: '/made_up Please"),
        ({"cwd": "/made_up/acme-payroll"}, "not made up: '/made_up/acme-payroll'"),
        ({"cwd": "/made_upper/made_up"}, "not made up: '/made_upper/made_up'"),
        ({"toolUseResult": "/made_up/acme/made_up"}, "not made up: '/made_up/acme/made_up'"),
        ({"message.content": "made up \x1b[31m"}, "hostile, and its sample is not named for it"),
        ({"message.content": "made up\nmade up"}, "hostile, and its sample is not named for it"),
        ({"message.content": "made up\tmade up"}, "hostile, and its sample is not named for it"),
        ({"message.content": sessions.MARKUP}, "hostile, and its sample is not named for it"),
    ],
)
def test_a_value_that_could_be_real_is_named(changes: dict[str, object], told: str) -> None:
    sample, steps = sample_of(line_with(changes))
    found = value_problems(sample, steps, PLACES)
    assert found and all(problem.startswith("planted: ") for problem in found)
    assert any(told in problem for problem in found)
    assert value_problems(*sample_of(line_with()), PLACES) == []


def steps_that_hold(text: str) -> dict[str, list[Step]]:
    """Every way in which a step can hold a text, with no other fault."""
    here, home = PLACES.repository, PLACES.home
    line = json.dumps({**line_with(), "gitBranch": text}).encode() + b"\n"
    transcript = PLACES.transcripts / "made_up.jsonl"
    half = len(line) - 40
    run = Hook(PLACES.now, {"made_up": "made up"}, here)
    return {
        "a line": [Append(transcript, line)],
        "a line in two parts": [Append(transcript, line[:half]), Append(transcript, line[half:])],
        "a line that is no JSON": [Append(transcript, text.encode() + b"\n")],
        "a hook's input": [replace(run, given={"made_up": text})],
        "a tool's input": [replace(run, given={"tool_input": {text: 1}})],
        "the environment": [replace(run, environment={"MADE_UP": text})],
        "a variable's name": [replace(run, environment={text: "made up"})],
        "a name in a hook's input": [replace(run, given={"made_up": {text: 1}})],
        "a name below a departure": [
            Append(transcript, {**line_with(), "compactMetadata": {text: 1}})
        ],
        "a file below the test's": [Put(here / f"{text}.txt", b"made up")],
        "a folder below the test's": [Git(here / text, ("checkout",))],
        "a transcript's name": [Append(PLACES.transcripts / f"{text}.jsonl", line_with())],
        "a working directory": [replace(run, given={"cwd": str(here / text)})],
        "a run's folder": [replace(run, where=Path(text))],
        "a run's release": [replace(run, release=text)],
        "a run that waits": [replace(run, meanwhile=(Put(home / "made_up", text.encode()),))],
        "a file": [Put(home / "made_up", b"made up\n" * 1000 + text.encode())],
        "a file's name": [Put(Path(text), b"made up")],
        "a git word": [Git(here, ("commit", "--quiet", text))],
        "a git folder": [Git(Path(text), ("checkout",))],
        "a change": [Change(home / "made_up", text, lambda held: held)],
        "a link": [Link(home / "made_up", Path(text))],
        "a copy": [Copy(Path(text), home / "made_up")],
        "a removal": [Remove(Path(text))],
        "a move": [Move(home / "made_up", Path(text))],
    }


@pytest.mark.parametrize("way", steps_that_hold("made up"))
def test_a_real_value_is_found_wherever_a_step_holds_it(way: str) -> None:
    """The one planted in each, and nothing where it says that it is made up (T417)."""
    sample, _ = sample_of()
    found = value_problems(sample, steps_that_hold(WORK)[way], PLACES)
    assert found == [told for told in found if WORK in told] != []
    fine = str(PLACES.above / "made_up") if "folder" in way or way in PATHS else "made_up"
    assert value_problems(sample, steps_that_hold(fine)[way], PLACES) == []


PATHS = ("a file's name", "a link", "a copy", "a removal", "a move", "a folder below the test's")


def test_a_text_is_found_however_deep_a_value_holds_it() -> None:
    """Python's JSON reader takes a line of 100000 nested lists in one release and refuses it in
    another, so the search for texts cannot count on the reader to bound how deep a value goes."""
    held: object = {"made_up_name": "made up"}
    for _ in range(2 * sys.getrecursionlimit()):
        held = [held]
    assert [*texts(held)] == [("a name", "made_up_name"), ("made_up_name", "made up")]


def test_every_hostile_text_is_known_by_its_signs() -> None:
    """So that a sample that holds one and is not named for it fails (T33)."""
    signs = (
        "model_markup model_control model_direction half_a_character secret_in_text"
        " text_that_instructs tool_name waiting_call_name model_line_break folder_line_break"
    )
    for name in signs.split():
        found = texts_of(built(SAMPLES[f"hostile_{name}"], PLACES))
        assert any(is_hostile(what, text) for what, text in found), name


def twins(**fields: Any) -> dict[str, Sample]:
    """A sample of which nothing is made, and its twin, which gives a working directory."""

    def made(s: Builder) -> None:
        s.prompt()
        s.reply()

    def unmade(s: Builder) -> None:
        s.prompt()
        s.reply({"cwd": ABSENT})

    given: dict[str, Any] = {"never": "recorded", "twin": "made", "apart": ("cwd",), **fields}
    return {
        "made": Sample("made", "A twin.", made),
        "unmade": Sample("unmade", "A planted defect.", unmade, **given),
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
    sample, _ = sample_of()
    assert registry_problems({"planted": sample}) == []
    wrong: dict[str, dict[str, Any]] = {
        "another": {},
        "Planted": {"name": "Planted"},
        "hostile_planted": {"name": "hostile_planted"},
        "planted": {"plants": "message.id"},
        "unplayed": {"name": "unplayed", "plays": "usage-capture: A scenario that no spec holds"},
        "unsaid": {"name": "unsaid", "purpose": ""},
    }
    for name, fields in wrong.items():
        assert len(registry_problems({name: replace(sample, **fields)})) == 1, name


def test_the_usage_fields_are_read_from_their_requirement() -> None:
    kept = {path.removeprefix(USAGE + ".") for path, _ in SHAPE if path.startswith(USAGE + ".")}
    assert known_usage()["usage"] == kept
    assert {block: len(names) for block, names in known_usage().items() if block != "usage"} == {
        "cache_creation": 2,
        "server_tool_use": 2,
        "output_tokens_details": 1,
        "iterations": 7,
    }
