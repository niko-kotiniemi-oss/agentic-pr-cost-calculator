"""The walking skeleton's shape recorder, task 1.35 of `add-pr-cost-calculator`.

Transcripts here are written by the test, with values planted in every field. R236 in
`project-standards` and DR-247.
"""

from __future__ import annotations

import json
import string
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from test_repository import ROOT
from test_skeleton_checks import shape_problems

SHAPE = ROOT / "skeleton" / "shape.py"
IDENTIFIER = "toolu" + "_01PLANTEDIDENTIFIER"
PLANTED = [
    "planted-uuid",
    "planted-session",
    "/planted/working/directory",
    "planted-model",
    "planted-text",
    "planted-tool-input",
    "planted-tool-result",
    IDENTIFIER,
    "planted-command",
]


def planted_lines() -> list[dict[str, Any]]:
    return [
        {
            "type": "assistant",
            "uuid": "planted-uuid",
            "sessionId": "planted-session",
            "cwd": "/planted/working/directory",
            "isSidechain": False,
            "wireToolInputs": {IDENTIFIER: {"command": "planted-command"}},
            "toolUseResult": {"stdout": "planted-tool-result"},
            "message": {
                "id": "msg" + "_01PLANTEDMESSAGE",
                "model": "planted-model",
                "stop_reason": None,
                "content": [
                    {"type": "text", "text": "planted-text"},
                    {"type": "tool_use", "id": IDENTIFIER, "input": {"x": "planted-tool-input"}},
                ],
                "usage": {"input_tokens": 12345, "output_tokens": 678, "server_tool_use": {"a": 9}},
            },
        },
        {"type": "user", "message": {"role": "user", "content": "planted-text"}, "uuid": "u"},
        {"type": "summary", "summary": "planted-text", "leafUuid": "planted-uuid"},
    ]


def write_transcript(path: Path, lines: list[Any], tail: str = "") -> Path:
    path.write_text("".join(json.dumps(line) + "\n" for line in lines) + tail)
    return path


def record(*args: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SHAPE), *map(str, args)], capture_output=True, text=True
    )


def test_the_shape_holds_names_and_types_at_the_kept_levels_only(tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "main.jsonl", planted_lines(), '{"halfWritten": 1}')
    extra = write_transcript(tmp_path / "agent.jsonl", ["not an object", 3], "{not json\n")
    out = tmp_path / "transcript-shape.json"
    done = record(transcript, extra, out)
    assert done.returncode == 0, done.stderr
    assert done.stdout == ""
    text = out.read_text()
    for planted in PLANTED:
        assert planted not in text and planted not in done.stderr
    entries = json.loads(text)
    paths = {(entry["path"], entry["type"]) for entry in entries}
    assert not any(path.startswith("wireToolInputs") for path, _ in paths)
    assert "1 other top-level names left out" in done.stderr
    assert ("toolUseResult", "object") in paths
    assert ("message.content", "array") in paths
    assert ("message.content", "string") in paths
    assert ("message.stop_reason", "null") in paths
    assert ("message.usage.input_tokens", "number") in paths
    assert ("message.usage.server_tool_use", "object") in paths
    assert ("isSidechain", "boolean") in paths
    assert ("halfWritten", "number") not in paths
    assert not any(
        path.startswith(("message.content.", "wireToolInputs.", "toolUseResult."))
        for path, _ in paths
    )
    assert entries == sorted(entries, key=lambda e: (e["path"], e["type"]))
    assert shape_problems(out, "recorded shape") == []


def test_it_writes_nothing_when_its_own_check_fails(tmp_path: Path) -> None:
    lines = [
        *planted_lines(),
        {"message": {IDENTIFIER: 1}},
        {"message": {"x" * 41: 1}},
        {"message": {"usage": {"a-b": 1}}},
    ]
    for number, line in enumerate(lines[-3:]):
        transcript = write_transcript(tmp_path / f"t{number}.jsonl", [lines[0], line])
        out = tmp_path / f"shape{number}.json"
        done = record(transcript, out)
        assert done.returncode == 1
        assert not out.exists()
        assert done.stdout == "" and IDENTIFIER not in done.stderr


def test_a_shape_of_nothing_is_not_written(tmp_path: Path) -> None:
    transcript = write_transcript(tmp_path / "empty.jsonl", [])
    out = tmp_path / "shape.json"
    assert record(transcript, out).returncode == 1
    assert not out.exists()


def test_it_needs_a_transcript_and_an_output(tmp_path: Path) -> None:
    assert record(tmp_path / "only.json").returncode == 2


def test_a_transcript_given_where_the_output_goes_is_never_written(tmp_path: Path) -> None:
    """With the output left out, the last transcript would take its place and be lost."""
    first = write_transcript(tmp_path / "main.jsonl", planted_lines())
    second = write_transcript(tmp_path / "agent.jsonl", planted_lines())
    before = second.read_bytes()
    assert record(first, second).returncode == 2
    assert second.read_bytes() == before


# The values that a transcript's fields are drawn from: a string of 12 letters and digits
# after `v-`, a whole number from a million to a billion, a fraction from 7 to 8, a truth
# value, nothing, and, up to three levels deep, lists of up to three values and objects of
# up to four, whose keys are those of a transcript and `kk` with a digit.
WORD = st.text(alphabet=string.ascii_letters + string.digits, min_size=12, max_size=12)
KEYS = st.sampled_from(["message", "usage", "content"]) | st.integers(0, 9).map(
    lambda digit: f"kk{digit}"
)


def values(depth: int) -> st.SearchStrategy[Any]:
    word = WORD.map(lambda text: f"v-{text}")
    if depth >= 3:
        return word
    inner = values(depth + 1)
    return st.one_of(
        word,
        st.integers(10**6, 10**9),
        st.floats(7, 8, exclude_max=True),
        st.booleans(),
        st.none(),
        st.lists(inner, max_size=3),
        st.dictionaries(KEYS, inner, max_size=4),
    )


# A transcript of one to six lines, each an object with `message` and `kk`, or any value.
TRANSCRIPTS = st.lists(
    st.fixed_dictionaries({"message": values(0), "kk": values(1)}) | values(0),
    min_size=1,
    max_size=6,
)


def all_values(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [v for item in value.values() for v in all_values(item)]
    if isinstance(value, list):
        return [v for item in value for v in all_values(item)]
    return (
        [str(value)] if isinstance(value, str | int | float) and not isinstance(value, bool) else []
    )


@settings(max_examples=40, deadline=None)
@given(lines=TRANSCRIPTS)
def test_no_value_of_any_transcript_reaches_the_shape(
    tmp_path_factory: pytest.TempPathFactory, lines: list[Any]
) -> None:
    folder = tmp_path_factory.mktemp("drawn")
    transcript = write_transcript(folder / "transcript.jsonl", lines)
    out = folder / "shape.json"
    done = record(transcript, out)
    if done.returncode == 1:
        assert not out.exists()
        return
    text = out.read_text()
    for value in all_values(lines):
        assert value not in text, value
    assert shape_problems(out, "drawn") == []
