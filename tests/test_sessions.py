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
import re
import shlex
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
from test_ledger_format import ENTRY, FIRST, VALUES, accepts, requirement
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
    compaction advisor_message fallback_message end_turn standard global external default high
    claude-opus-4-1-20250805 claude-haiku-4-5-20251001 amazon-bedrock web-fetch resume compact
    Agent Bash Edit Glob Grep NotebookEdit PowerShell Read Task WebFetch WebSearch Write
    SessionStart SessionEnd PreToolUse PostToolUse PostToolUseFailure Stop StopFailure
    SubagentStop startup other rate_limit 1
    """.split()
) | {"git status"}
# The texts that a hostile sample plants in place of a count or a time, which could not say so.
PLAIN |= {"230", "9999-12-31T23:59:59.999Z", "2026-12-31T12:00:20.000"}
# The names of a tool's input and result, which a tool and not Claude Code gives.
TOOL_FIELDS = frozenset(
    """
    command run_in_background file_path content old_string new_string pattern notebook_path
    new_source url prompt query description subagent_type stdout interrupted provider
    """.split()
)
# The words of the git commands that a sample plays, and the lines of a git configuration, that
# hold no text of a person's.
GIT_WORDS = frozenset(
    """
    add checkout clone commit remote worktree move remove set-url origin .pr-cost
    --bare --detach --force --quiet -C -am -b
    """.split()
)
GIT_LINES = frozenset(
    {"[user]", "[pr-cost]", "[core]", "capture = true", "capture = false", "abbrev = 12"}
)
CHANGES = frozenset(
    {
        "loses its second half",
        "gives its first staged file's note a worktree_name of '../worktrees/inside'",
    }
)
TIME = re.compile(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?(?:Z|[+-]\d\d:\d\d)")
# What gives a text away as a real one even where it says that it is made up: a token of one of the
# forms that GitHub, Anthropic, Amazon and Slack write, and an agent's id.
REAL = re.compile(
    r"\b(?:gh[opsur]" + r"_|github" + r"_pat_|sk-" + r"ant-|AKIA" + r"|xox[abeprs]-)\w"
    r"|(?<![0-9a-f])(?=[0-9]*[a-f])a[0-9a-f]{16}(?![0-9a-f])"
)
# What a text holds that is there to steer, to hide or to break something (T33).
HOSTILE = re.compile(
    r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\ud800-\udfff]"
    r"|<!--|\]\(|password|ignore what"
)
# What the input of each event can hold, as https://code.claude.com/docs/en/hooks gave it on
# 2027-01-01: the fields of every event, those of an event with a tool, and its own. The names in
# the second part are there only sometimes.
EVERY = "session_id transcript_path cwd scratchpad_dir hook_event_name"
TOOL = "tool_name tool_input tool_use_id"
TURN = "permission_mode effort model context_window"
ENDED = "stop_hook_active last_assistant_message background_tasks session_crons"
INPUTS = {
    "SessionStart": "source model",
    "PreToolUse": f"{TURN} {TOOL}",
    "PostToolUse": f"{TURN} {TOOL} tool_response duration_ms",
    "PostToolUseFailure": f"{TURN} {TOOL} error is_interrupt duration_ms",
    "Stop": f"{TURN} {ENDED}",
    "SubagentStop": f"{TURN} {ENDED} agent_id agent_type agent_transcript_path",
    "StopFailure": "error error_details last_assistant_message",
    "SessionEnd": "reason",
}
SOMETIMES = frozenset({"prompt_id", "agent_id", "agent_type"})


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
    return frozenset(top - {"message", "fallback_message"}), blocks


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


def fit_problems(sample: Sample, steps: Iterable[Step]) -> list[str]:
    """Each way in which a sample's lines leave the kept shape unsaid, and each departure that it
    names for nothing (R292)."""
    problems, met = [], set()
    for lines in transcripts_of(steps).values():
        for number, line in enumerate(lines.split(b"\n"), start=1):
            paths = departing(read(line)) if line else set()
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
    """Each text of a value, at any depth, with its path, and each name that a tool gives."""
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
            if given:
                yield "a tool's field", str(name)
            yield from texts(value, f"{place}.{name}" if place else str(name))
    elif isinstance(held, list | tuple):
        for value in held:
            yield from texts(value, place)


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
                yield from texts(step.given)
                yield from texts({"environment": step.environment})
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


def is_made_up(what: str, text: str, places: Places) -> bool:
    """Whether a text can be no one's, by what it is."""
    if what == "a folder":
        return text.startswith(str(places.above.parent))
    if text.startswith("/"):
        return re.match("/+made[-_]up", text) is not None
    if what.rpartition(".")[2] == "timestamp" and TIME.fullmatch(text):
        return True
    lists = {
        "a git word": GIT_WORDS,
        "a file's line": GIT_LINES,
        "a change": CHANGES,
        "a tool's field": TOOL_FIELDS,
    }
    listed = lists.get(what, PLAIN)
    return text in listed or not text or says_so(text)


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
        if HOSTILE.search(text) and not sample.plants:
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


@pytest.mark.parametrize("sample", ALL, ids=NAMES)
def test_a_sample_of_which_nothing_is_made_has_a_twin(sample: Sample) -> None:
    assert twin_problems(sample, SAMPLES, lambda one: built(one, PLACES)) == []


def hooks_of(steps: Iterable[Step]) -> Iterator[Hook]:
    for step in steps:
        if isinstance(step, Hook):
            yield from hooks_of(step.meanwhile)
            yield step


def input_problems(steps: Iterable[Step]) -> list[str]:
    """Each way in which a hook's input has other fields than Claude Code's page gives."""
    problems = []
    for hook in hooks_of(steps):
        event = str(hook.given.get("hook_event_name"))
        named = {*f"{EVERY} {INPUTS.get(event, '')}".split()}
        given = set(hook.given)
        problems += [f"{event} lacks {name}" for name in sorted(named - given)]
        problems += [f"{event} has {name}" for name in sorted(given - named - SOMETIMES)]
    return problems


def test_a_hook_s_input_has_the_fields_that_the_page_gives() -> None:
    """A guess at a field's name would be a guess at what a real run reads (T414). One sample adds
    a field, for a later Claude Code that gives one more (R351)."""
    for sample in ALL:
        more = {"unknown_hook_field": ["has made_up_field"]}.get(sample.name, [])
        found = [told.partition(" ")[2] for told in input_problems(built(sample, PLACES))]
        assert set(found) == set(more), sample.name
    assert {hook.given["hook_event_name"] for one in ALL for hook in hooks_of(built(one, PLACES))}
    planted = Hook(PLACES.now, {"hook_event_name": "Stopped"}, PLACES.repository)
    lacks = [f"Stopped lacks {name}" for name in sorted(EVERY.split()) if name != EVERY.split()[-1]]
    assert input_problems([planted]) == lacks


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
    return [usage[name] for name in COUNTS] + [*usage["cache_creation"].values()]


def test_the_counts_of_a_call_differ_and_its_branch_is_none_that_git_has() -> None:
    """So that a capture step that reads one field in another's place records something else."""
    for number in range(1, 6):
        counts = own_counts(sessions.usage(number))
        assert len(counts) == len(set(counts)) == 6
        assert not set(counts) & set(own_counts(sessions.usage(number + 1)))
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
    if not isinstance(message, dict) or not isinstance(usage, dict) or "iterations" not in usage:
        return []
    own = [
        item
        for item in usage["iterations"]
        if item["type"] in ("message", "fallback_message")
        and item.get("model", message["model"]) == message["model"]
    ]
    apart = usage["cache_creation_input_tokens"] != sum(usage["cache_creation"].values())
    return ["cache_creation"] * apart + [
        name for name in COUNTS if usage[name] != sum(item[name] for item in own)
    ]


def test_a_call_s_counts_are_the_sum_of_its_own_iterations() -> None:
    told = {}
    for sample in ALL:
        if sample.never or sample.plants in ("message.usage.input_tokens", "the lines"):
            continue
        for held in transcripts_of(built(sample, PLACES)).values():
            for line in filter(None, held.split(b"\n")):
                if found := iteration_problems(read(line)):
                    told[sample.name] = found
    assert told == {}
    assert iteration_problems(line_with({"message.usage.input_tokens": 7})) == ["input_tokens"]


def test_each_word_that_needs_not_say_that_it_is_made_up_is_met() -> None:
    """An exemption that no sample needs could let a real word through."""
    lists = {"a git word": GIT_WORDS, "a file's line": GIT_LINES, "a tool's field": TOOL_FIELDS}
    met: dict[str, set[str]] = {}
    for sample in ALL:
        for what, text in texts_of(built(sample, PLACES)):
            met.setdefault(what if what in lists else "", set()).add(text)
    for what, words in {**lists, "": PLAIN}.items():
        assert words - met[what] == set()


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
    called = [Builder(PLACES, "ledger_folder_oversized_file").made_up("msg", 1)]
    assert [json.loads(line)["call_id"]] == [call_id(one) for one in called]
    line_above = transcripts_of(built(SAMPLES["hostile_count_above_ceiling"], PLACES))
    [above] = [read(held.split(b"\n")[1]) for held in line_above.values()]
    assert isinstance(above, dict)
    assert above["message"]["usage"]["output_tokens"] == sessions.CEILING + 1
    for name, days in (("call_at_the_window", 0), ("call_older_than_window", 1)):
        *_, reply, run = built(SAMPLES[name], PLACES)
        assert isinstance(run, Hook) and isinstance(reply, Append) and isinstance(reply.line, dict)
        read_after = run.at.date() - datetime.fromisoformat(reply.line["timestamp"]).date()
        assert read_after == timedelta(days=VALUES["The retention window"] + days)


def unstaged_commits(steps: Sequence[Step]) -> list[str]:
    """Each command of the agent's that commits what is staged, where the commit that is played
    for it takes in more, so that a right capture step would stage nothing for it."""
    found, command = [], ""
    for step in steps:
        if isinstance(step, Hook) and step.given.get("hook_event_name") == "PreToolUse":
            held = step.given["tool_input"]
            command = str(held.get("command", "")) if isinstance(held, Mapping) else ""
        elif isinstance(step, Git) and step.words[0] == "commit":
            takes_more = {"-a", "-am", "--all"} & {*step.words}
            if takes_more and not ("-am" in command or "git add" in command):
                found.append(command)
    return found


def test_a_commit_that_is_played_takes_in_what_its_command_does() -> None:
    for sample in ALL:
        assert unstaged_commits(built(sample, PLACES)) == [], sample.name
    builder = Builder(PLACES, "planted")
    builder.about_to_commit(PLACES.repository)
    builder.git(PLACES.repository, "commit", "--all")
    assert unstaged_commits(builder.steps) == [sessions.COMMIT]


def times(sample: Sample, places: Places) -> list[datetime]:
    """The time of each run of a sample and of each line that gives one, but for a planted one."""
    found = []
    for step in built(sample, places):
        if isinstance(step, Hook):
            found.append(step.at)
        elif isinstance(step, Append) and isinstance(step.line, Mapping):
            given = step.line.get("timestamp")
            if isinstance(given, str) and sample.plants != "timestamp":
                found.append(datetime.fromisoformat(given))
    return found


def test_a_sample_s_times_follow_the_time_at_which_its_session_starts() -> None:
    """So that a test can give a run's own time, and no call is left out for its age alone."""
    passed = timedelta(days=400, minutes=7)
    later = places_in(Path("/made_up"), PLACES.now + passed)
    for sample in ALL:
        assert times(sample, later) == [time + passed for time in times(sample, PLACES)]
    given = {"timestamp": "2026-12-31T12:00:00.000Z"}
    fixed = Sample("fixed", "A planted defect.", lambda s: s.prompt(given))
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
    for sample in ALL:
        assert shared_ids(built(sample, PLACES)) == [], sample.name
    line = line_with()
    other = Append(PLACES.transcripts / "made_up_too.jsonl", {**line, "uuid": "made up"})
    _, twice = sample_of(line, line)
    _, once = sample_of(line)
    assert shared_ids(twice) == [str(line["uuid"])] * 2
    assert shared_ids([*once, other]) == [str(line["requestId"])] * 2


def test_only_a_sample_of_a_wrong_clock_has_a_run_before_what_it_reads() -> None:
    backwards = {
        sample.name
        for sample in ALL
        if any(isinstance(step, Hook) for step in built(sample, PLACES))
        and times(sample, PLACES) != sorted(times(sample, PLACES))
    }
    assert backwards == {
        "clock_set_back",
        "line_dated_ahead_of_the_clock",
        "lines_dated_before_the_interval",
        "lines_out_of_order",
        "parent_written_after",
    }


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


def play(sample: Sample, places: Places) -> None:
    def run(hook: Hook) -> None:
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


@pytest.fixture
def signs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A person's own git settings, in the folder that their shell names for them, by which each
    commit runs a hook that leaves a file, which this gives."""
    theirs, left = tmp_path / "theirs", tmp_path / "left"
    hook = theirs / "hooks" / "post-commit"
    hook.parent.mkdir(parents=True)
    hook.write_text(f"#!/bin/sh\ntouch {shlex.quote(left.as_posix())}\n", encoding="utf-8")
    hook.chmod(0o755)
    settings = theirs / "git" / "config"
    settings.parent.mkdir()
    settings.write_text(f'[core]\n\thooksPath = "{hook.parent.as_posix()}"\n', encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(theirs))
    return left


def test_no_hook_of_a_person_s_own_runs_on_a_made_up_commit(
    signs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the first of the two runs to show that the planted one runs where git reads it."""
    for name, folder in (("read", tmp_path / "first"), ("unread", tmp_path / "second")):
        for variable, value in surroundings(places_in(folder)).items():
            if variable != "XDG_CONFIG_HOME" or name == "unread":
                monkeypatch.setenv(variable, value)
        lay_out(folder)
        assert signs.exists() == (name == "read")
        signs.unlink(missing_ok=True)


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


WORK = "Please mend the build of Acme"
PERSON = "/ho" + "me/someone/acme/made_up.txt"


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
        ({"uuid": "made up " + "-".join(["0" * 8, *["0" * 4] * 3, "0" * 12])}, "a private ref"),
        ({"uuid": "made up " + "-".join(["A" * 8, *["A" * 4] * 3, "A" * 12])}, "a private ref"),
        ({"sessionId": "made up session" + "_01abcdefgh"}, "a private reference in"),
        ({"agentId": "made up a0123456789abcdef"}, "a private reference in"),
        ({"message.content": "made up key: " + "ghp" + "_0123456789"}, "a private reference in"),
        ({"message.content": "made up key: " + "sk-" + "ant-0123456789"}, "a private reference in"),
        ({"message.content": "made up, to someone@made-up.org"}, "an address: someone@"),
        ({"toolUseResult": {"acme_payroll": 1}}, "not made up: 'acme_payroll'"),
        ({"message.content": "made up \x1b[31m"}, "hostile, and its sample is not named for it"),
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
        "a run's folder": [replace(run, where=Path(text))],
        "a run that waits": [replace(run, meanwhile=(Put(home / "made_up", text.encode()),))],
        "a file": [Put(home / "made_up", b"made up\n" * 1000 + text.encode())],
        "a file's name": [Put(Path(text), b"made up")],
        "a git word": [Git(here, ("commit", "--quiet", text))],
        "a git folder": [Git(Path(text), ("checkout",))],
        "a change": [Change(home / "made_up", text, lambda held: held)],
        "a link": [Link(home / "made_up", Path(text))],
        "a copy": [Copy(Path(text), home / "made_up")],
        "a removal": [Remove(Path(text))],
    }


@pytest.mark.parametrize("way", steps_that_hold("made up"))
def test_a_real_value_is_found_wherever_a_step_holds_it(way: str) -> None:
    """The one planted in each, and nothing where it says that it is made up (T417)."""
    sample, _ = sample_of()
    found = value_problems(sample, steps_that_hold(WORK)[way], PLACES)
    assert found == [told for told in found if WORK in told] != []
    fine = str(PLACES.above / "made_up") if "folder" in way or way in PATHS else "made up"
    assert value_problems(sample, steps_that_hold(fine)[way], PLACES) == []


PATHS = ("a file's name", "a link", "a copy", "a removal")


def test_every_hostile_text_is_known_by_its_signs() -> None:
    """So that a sample that holds one and is not named for it fails (T33)."""
    signs = (
        "model_markup model_control model_direction half_a_character secret_in_text"
        " text_that_instructs tool_name waiting_call_name"
    )
    for name in signs.split():
        found = texts_of(built(SAMPLES[f"hostile_{name}"], PLACES))
        assert any(HOSTILE.search(text) for _, text in found), name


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
        "unsaid": {"name": "unsaid", "purpose": ""},
    }
    for name, fields in wrong.items():
        assert len(registry_problems({name: replace(sample, **fields)})) == 1, name


def test_the_usage_fields_are_read_from_their_requirement() -> None:
    top, blocks = known_usage()
    kept = {path.removeprefix(USAGE + ".") for path, _ in SHAPE if path.startswith(USAGE + ".")}
    assert top == kept
    assert set(blocks) == {"cache_creation", "server_tool_use"}
    assert all(len(names) == 2 for names in blocks.values())
