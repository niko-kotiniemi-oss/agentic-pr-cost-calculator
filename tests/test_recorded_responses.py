"""Each recorded response of an API says when it was recorded (R292, DR-305, task 1.1 of
`add-pr-cost-calculator`).

A response lies as the service gave it, but for fields that were left out, so what is known of it
stands in a file beside it, `<name>.source.json`: the day in UTC on which it was recorded or
written, which of the two, the address that gives it, and whether fields were left out. Every
other data file under `tests/` stands on a short list here, so that a response without its day is
not taken for one of them.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pytest
from test_repository import tracked_files

ROOT = Path(__file__).resolve().parents[1]
BESIDE = ".source.json"
NO_RESPONSE = {
    "tests/CLAUDE.md": "rules for work on the tests",
    "tests/fixtures/transcript-shape.json": "the shape that the walking skeleton's run kept",
    "tests/spec_form_openspec.json": "what OpenSpec's own program prints, with its version",
}
# What the address of a response begins with, so that none names a page of another kind there.
PAGES = ("https://api.github.com/repos/", "https://registry.npmjs.org/", "https://pypi.org/pypi/")
FIELDS = {"utc_day": str, "recorded_or_written": str, "page": str, "fields_left_out": bool}


def page_problem(page: str) -> str:
    """What is wrong with a response's address, and nothing where it is one that a service whose
    responses the tests hold gives."""
    try:
        parts = urlsplit(page)
        host, more = parts.hostname, parts.username is not None or parts.port is not None
    except ValueError:
        return f"its page is no address: {page}"
    if host not in {urlsplit(known).hostname for known in PAGES}:
        return f"its page is on {host}, which this test does not list"
    plain = re.fullmatch(r"https://[\w./@-]+", page, re.ASCII) and ".." not in page
    if more or not plain or not page.startswith(PAGES):
        return f"its page is none that a response comes from: {page}"
    return ""


def source_problems(source: Any, today: date) -> list[str]:
    """Each way in which the file beside a response does not say where and when it came from."""
    if not isinstance(source, dict) or {k: type(v) for k, v in source.items()} != FIELDS:
        return [f"the file beside it does not give {', '.join(FIELDS)} alone"]
    problems = []
    try:
        day = date.fromisoformat(source["utc_day"])
    except ValueError:
        problems.append(f"its day is none: {source['utc_day']}")
    else:
        if day > today:
            problems.append(f"its day has not come: {day}")
        if day.isoformat() != source["utc_day"]:
            problems.append(f"its day is not written as {day}")
    if source["recorded_or_written"] not in ("recorded", "written"):
        problems.append("it says neither that it was recorded nor that it was written")
    wrong = page_problem(source["page"])
    return [*problems, wrong] if wrong else problems


def source_of(response: str) -> str:
    return response.removesuffix(".json") + BESIDE


def response_problems(root: Path, files: Iterable[str], today: date) -> list[str]:
    """What is wrong with the data files among these, each named."""
    data = {path for path in files if path.startswith("tests/") and not path.endswith(".py")}
    beside = {path for path in data if path.endswith(BESIDE)}
    responses = data - beside - NO_RESPONSE.keys()
    problems = [] if responses else ["there is no recorded response"]
    for path in sorted(responses):
        source = source_of(path)
        if [source_of(other) for other in responses].count(source) > 1:
            problems.append(f"{path}: the file beside it would be another response's too")
            continue
        if source not in beside:
            problems.append(f"{path}: no file beside it gives its day")
            continue
        try:
            given = json.loads((root / source).read_text(encoding="utf-8"))
        except ValueError:
            given = None
        problems += [f"{path}: {problem}" for problem in source_problems(given, today)]
    of_none = beside - {source_of(path) for path in responses}
    return problems + [f"{path}: lies beside no response" for path in sorted(of_none)]


def test_each_recorded_response_gives_its_day_and_its_page() -> None:
    assert response_problems(ROOT, tracked_files(), datetime.now(UTC).date()) == []
    assert NO_RESPONSE.keys() <= {*tracked_files()}


TODAY = date(2026, 12, 31)
GOOD = {
    "utc_day": "2026-12-31",
    "recorded_or_written": "recorded",
    "page": "https://pypi.org/pypi/made-up/json",
    "fields_left_out": True,
}
LISTED = "which this test does not list"
NO_PAGE = "its page is none that a response comes from"


def found(root: Path, source: object, *others: str) -> list[str]:
    folder = root / "tests"
    folder.mkdir(exist_ok=True)
    text = source if isinstance(source, str) else json.dumps(source)
    (folder / "made_up.source.json").write_text(text, encoding="utf-8")
    files = ["tests/made_up.json", "tests/made_up.source.json", "tests/test_x.py", "docs/x.json"]
    return response_problems(root, [*files, *NO_RESPONSE, *others], TODAY)


def test_a_response_whose_file_says_all_passes(tmp_path: Path) -> None:
    assert found(tmp_path, GOOD) == []
    assert found(tmp_path, {**GOOD, "recorded_or_written": "written"}) == []


@pytest.mark.parametrize(
    ("changes", "told"),
    [
        ({"utc_day": (TODAY + timedelta(days=1)).isoformat()}, "its day has not come: 2027-01-01"),
        ({"utc_day": "2026-02-30"}, "its day is none: 2026-02-30"),
        ({"utc_day": "20261231"}, "its day is not written as 2026-12-31"),
        ({"utc_day": None}, "does not give"),
        ({"fields_left_out": "yes"}, "does not give"),
        ({"more": 1}, "does not give"),
        ({"recorded_or_written": "both"}, "neither that it was recorded nor that it was written"),
        ({"page": "https://example.com/pypi/x"}, f"its page is on example.com, {LISTED}"),
        ({"page": "https://pypi.org.example.com/pypi/x"}, f"on pypi.org.example.com, {LISTED}"),
        ({"page": "https://pypi.org@example.com/pypi/x"}, f"on example.com, {LISTED}"),
        ({"page": "pypi.org/pypi/x"}, f"its page is on None, {LISTED}"),
        ({"page": "http://pypi.org/pypi/x"}, NO_PAGE),
        ({"page": "https://someone@pypi.org/pypi/x"}, NO_PAGE),
        ({"page": "https://pypi.org:444/pypi/x"}, NO_PAGE),
        ({"page": "https://pypi.org/project/x"}, NO_PAGE),
        ({"page": "https://pypi.org:x/pypi/x"}, "its page is no address"),
        ({"page": "https://pypi.org/pypi/../project/x"}, NO_PAGE),
        ({"page": "https://pypi.org/pypi/x and more"}, NO_PAGE),
        ({"page": "https://pypi.org/pypi/x](https://pypi.org/pypi/y"}, NO_PAGE),
        ({"page": "https://pypi.org/pypi/x\n"}, NO_PAGE),
    ],
)
def test_a_response_whose_file_says_it_wrong_is_named(
    changes: dict[str, object], told: str, tmp_path: Path
) -> None:
    [problem] = found(tmp_path, {**GOOD, **changes})
    assert problem.startswith("tests/made_up.json: ")
    assert told in problem


def test_a_response_without_its_file_and_a_file_without_its_response_are_named(
    tmp_path: Path,
) -> None:
    assert found(tmp_path, "made up") == [
        "tests/made_up.json: the file beside it does not give utc_day, recorded_or_written, page,"
        " fields_left_out alone"
    ]
    undated = "no file beside it gives its day"
    assert found(tmp_path, GOOD, "tests/fixtures/new.json", "tests/new.txt") == [
        f"tests/fixtures/new.json: {undated}",
        f"tests/new.txt: {undated}",
    ]
    both = "the file beside it would be another response's too"
    assert found(tmp_path, GOOD, "tests/made_up") == [
        f"tests/made_up: {both}",
        f"tests/made_up.json: {both}",
    ]
    assert found(tmp_path, GOOD, "tests/gone.source.json") == [
        "tests/gone.source.json: lies beside no response"
    ]
    assert response_problems(tmp_path, ["tests/test_x.py"], TODAY) == [
        "there is no recorded response"
    ]
