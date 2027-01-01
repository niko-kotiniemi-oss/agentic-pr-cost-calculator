"""The block of figures that the report's comment carries for programs, form 1, as
`docs/comment-block.md` gives it and `docs/schemas/comment-block-1.json` holds it (R285,
DR-383).

A program that reads the block takes its figures for the comment's. So the block leaves out no
figure, count or warning that the comment shows (T291), writes no figure that a program could
read as another (T408), and says how the report's own comment is told from a copy (T305).
`SAID` gives each thing that a requirement has the comment say, with the fields that hold it, or
`ASIDE` says why the block has none.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any, NamedTuple

import pytest
from ledger_lines import ABSENT
from schema_form import KEPT_EXACTLY
from spec_form import Requirement
from test_documentation import register_rows
from test_ledger_format import (
    EVERYWHERE,
    Place,
    accepts,
    code,
    field_problems,
    items,
    most_counted,
    page_text,
    places,
    ref,
    requirements,
    schema,
    table,
)
from test_ledger_format import planted as planted_in

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs/comment-block.md"
BLOCK = "comment-block-1.json"
TABLES = {
    "The block": (),
    "A model": ("$defs", "model"),
    "A price": ("$defs", "price"),
    "Calls left out of the cost": ("$defs", "left_out"),
    "An attribute": ("$defs", "attribute"),
    "A token type": ("$defs", "token_type"),
    "An activity type": ("$defs", "activity_type"),
    "The CI minutes": ("$defs", "ci"),
    "A runner": ("$defs", "runner"),
    "The counts": ("$defs", "counts"),
    "The warnings": ("$defs", "warnings"),
}


def one_of(*values: str) -> dict[str, Any]:
    return {"type": "string", "enum": list(values)}


def rows_of(name: str) -> dict[str, Any]:
    return {"type": "array", "items": ref(name)}


REASONS = ("missing", "disabled", "not-valid", "another-repository")
TYPES: dict[str, dict[str, Any]] = EVERYWHERE | {
    "number": ref("number"),
    "number from 1": {"type": "integer", "minimum": 1, "maximum": KEPT_EXACTLY},
    "name": ref("name"),
    "commit's id": ref("commit"),
    "currency": ref("currency"),
    "cost": ref("cost"),
    "cost or `null`": {"anyOf": [ref("cost"), {"type": "null"}]},
    "rate": ref("rate"),
    "item": ref("item"),
    "models": rows_of("model"),
    "prices": rows_of("price"),
    "rows of calls": rows_of("left_out"),
    "attributes": rows_of("attribute"),
    "token types": rows_of("token_type"),
    "activity types": rows_of("activity_type"),
    "runners": rows_of("runner"),
    "CI minutes": ref("ci"),
    "counts": ref("counts"),
    "warnings": ref("warnings"),
    "unit": one_of("million-tokens", "request"),
    "`minute`": {"type": "string", "const": "minute"},
    "reason": one_of(
        *("unknown-model", "no-price", "no-row"),
        *("before-first-price", "unpriced-attribute", "unpriced-combination"),
    ),
    "attribute's name": one_of("service_tier", "speed", "inference_region"),
    "`false` or a reason": {"anyOf": [{"type": "boolean", "const": False}, one_of(*REASONS)]},
}
# Each thing that a requirement has the comment say or show, in words that the requirement or one
# of its scenarios gives, with the fields that hold it, each by its table's name and its own.
SAID: dict[str, dict[str, str]] = {
    "R14": {
        "left out of the cost and named": "left_out.reason",
        "the earliest and the latest day": "left_out.first_day left_out.last_day",
        "dated after the day the report runs SHALL be refused": "counts.refused_lines",
    },
    "R17": {
        "name the model, or say that it is unknown": "model.model",
        "say that its cost is missing": "left_out.reason",
    },
    "R20": {
        "the total cost": "block.total",
        "the token cost": "block.token_cost",
        "by token type": "token_type.item token_type.cost",
        "by activity type": "activity_type.activity_type activity_type.cost",
        "the CI minutes and their cost": "ci.minutes block.ci_cost",
        "runners that the price table does not list": "ci.unlisted_runner_minutes",
        "how many ledger entries it counted": "counts.entries",
        "how many entries and files it did not count": "counts.repeated_entries left_out.calls",
        "no agent usage was recorded": "warnings.no_usage_recorded",
    },
    "R23": {"refuse a path in the ledger folder": "counts.refused_files"},
    "R58": {"count only the entries of ledger files that the merge adds": "counts.entries"},
    "R59": {
        "before the merge SHALL NOT be counted": "counts.already_counted_entries",
        "counted once when they are identical": "counts.repeated_entries",
        "refused when they differ": "counts.refused_lines",
    },
    "R61": {
        "counted in tokens": "left_out.input_tokens left_out.output_tokens left_out.cached_tokens",
        "left out of the cost and named": "left_out.reason",
        "attribute whose value": "attribute.name attribute.value",
    },
    "R63": {"how many minutes ran on runners it could not price": "ci.unlisted_runner_minutes"},
    "R64": {
        "marked incomplete": "ci.complete",
        "SHALL NOT be presented as the total": "block.total_is_lower_bound",
    },
    "R65": {
        "does not come from the report's commit": "warnings.hook_not_from_the_reports_commit",
    },
    "R66": {
        "larger in total than the size bound": "counts.files_too_large",
        "too large to read": "warnings.ledger_files_too_large",
    },
    "R93": {
        "changes the configuration file": "warnings.configuration_changed",
        "the hook file": "warnings.hook_file_changed",
        "project settings files": "warnings.settings_changed",
        "any workflow file": "warnings.workflow_changed",
    },
    "R94": {
        "the price table's date": "block.price_table_day",
        "the tool's version": "block.tool_version",
    },
    "R95": {
        "calls that capture refused": "counts.refused_calls",
        "without a stop reason": "counts.calls_without_stop_reason",
        "that the token cost is a lower bound": "block.token_cost_is_lower_bound",
        "a field that capture does not know": "counts.calls_with_unknown_usage_field",
        "that the token cost may be low": "warnings.token_cost_may_be_low",
    },
    "R102": {"SHALL be counted as refused": "counts.refused_lines"},
    "R119": {
        "counted as restored": "counts.restored_files",
        "removed or changed": "counts.removed_or_changed_files",
    },
    "R157": {
        "for consent": "warnings.left_out_consent",
        "for their age": "warnings.left_out_age",
        "their repository could not be told": "warnings.left_out_unknown_repository",
        "the token cost, each of its parts": "block.token_cost_is_lower_bound",
        "the total are then lower bounds": "block.total_is_lower_bound",
    },
    "R158": {"count as a refused file": "counts.refused_files"},
    "R172": {
        "missing, disables the tool, cannot be read as a valid configuration or names another": (
            "warnings.tool_off_after_the_merge"
        ),
    },
    "R193": {"come from a later release than the report": "warnings.later_release"},
    "R202": {
        "does not run the repository's hook file": (
            "warnings.registration_does_not_run_the_hook_file"
        ),
    },
    "R283": {
        "for each model and provider": "model.model model.provider",
        "marked where taken from the table": "model.provider_from_table",
        "its input, output and cached tokens": (
            "model.input_tokens model.output_tokens model.cached_tokens"
        ),
        "cost, or that it has none": "model.cost",
        "whenever a figure is a lower bound": (
            "block.token_cost_is_lower_bound block.total_is_lower_bound"
        ),
        "anything was not counted": "warnings.something_not_counted",
        "token type's tokens, rates and cost": (
            "price.item price.count price.rate price.cost token_type.count"
        ),
        "its minutes, its rate and its cost": (
            "runner.runner runner.minutes runner.rate runner.cost"
        ),
    },
    "R284": {"the price table's currency, as its code": "block.currency"},
    "R285": {
        "its form's version": "block.form",
        "its pull request and merge commit": "block.pull_request block.merge_commit",
        "the currency in a field of its own": "block.currency",
        "beside the unit that it prices": "price.per runner.per",
    },
    "R287": {"says that it has no price": "left_out.reason"},
    "R289": {
        "say was taken from the table": "model.provider_from_table",
        "left out of the cost and named": "left_out.reason",
    },
    "R294": {
        "give as the price table's date": "block.price_table_day",
        "prices may have changed since then": "warnings.prices_may_have_changed",
    },
    "R302": {
        "may hide the ledger files": "warnings.diff_may_hide_ledger_files",
        "show a pointer in their place": "warnings.diff_may_show_pointers",
    },
    "R309": {"as after a rename or a transfer": "warnings.repository_was_renamed"},
}
# What the brief summary calls missing, as R283's scenario lists it, with the field that holds
# it, and a reason for no cost where that is what the field says.
MISSING = "The summary says what the collapsed section counts as missing"
HELD_AS = {
    "refused lines": "counts.refused_lines",
    "refused files": "counts.refused_files",
    "files over the size bound": "counts.files_too_large",
    "calls that capture refused": "counts.refused_calls",
    "calls read without a stop reason": "counts.calls_without_stop_reason",
    "calls with a usage field that capture does not know": "counts.calls_with_unknown_usage_field",
    "calls of a model that capture recorded as unknown": "left_out.reason unknown-model",
    "calls whose provider and model no row names": "left_out.reason no-row",
    "calls before their model's first price": "left_out.reason before-first-price",
    "calls with an unpriced attribute or combination": (
        "left_out.reason unpriced-attribute unpriced-combination"
    ),
    "calls of a model listed with no price": "left_out.reason no-price",
    "minutes on runners that the price table does not list": "ci.unlisted_runner_minutes",
    "a CI listing that was not complete": "ci.complete",
    "calls left out": (
        "warnings.left_out_consent warnings.left_out_age warnings.left_out_unknown_repository"
    ),
}
# The requirements that speak of the comment, or have the report say, name or count something,
# whose words are the same in every comment or show no figure, count or warning in it.
ASIDE = {
    "R21": "what the comment may hold at all",
    "R24": "with what rights the report runs",
    "R35": "what makes a line refused, which R102 counts",
    "R38": "how a person's opt-in is read",
    "R45": "which files capture reads",
    "R60": "the job summary of a push that gets no comment",
    "R62": "one sentence that every comment holds, on commits that the head no longer holds",
    "R67": "which earlier files the report reads",
    "R68": "when the report runs",
    "R69": "when a push gets no comment",
    "R70": "when a push gets no comment",
    "R96": "which comment a later run updates",
    "R97": "what the comment never quotes",
    "R122": "which forms are part of the public surface",
    "R282": "one sentence that every comment holds, on subscriptions",
    "R286": "which signs the comment does not hold",
    "R293": "how long the comment may grow",
    "R311": "which push gets a commit of the capture step's",
    "R347": "which rates a price table may hold, which the forms of a rate and a name here judge",
}
NOT_THE_TOOL = "project-standards"
SAYS = re.compile(
    r"\bcomment\b|\b(?:named|marked)\b|\breport SHALL (?:then )?(?:say|name|count|refuse)\b"
)


def figure(amount: str, *, under: bool = False) -> dict[str, object]:
    return {"amount": amount, "under_smallest": under}


def a_range(low: object, high: object) -> dict[str, object]:
    return {"low": low, "high": high}


COST, UNDER = figure("12.3450"), figure("0.0000", under=True)
WARNINGS = {
    "no_usage_recorded": False,
    "something_not_counted": False,
    "token_cost_may_be_low": False,
    "prices_may_have_changed": False,
    "ledger_files_too_large": False,
    "left_out_consent": False,
    "left_out_age": False,
    "left_out_unknown_repository": False,
    "later_release": False,
    "diff_may_hide_ledger_files": False,
    "diff_may_show_pointers": False,
    "configuration_changed": False,
    "hook_file_changed": False,
    "settings_changed": False,
    "workflow_changed": False,
    "hook_not_from_the_reports_commit": False,
    "registration_does_not_run_the_hook_file": False,
    "tool_off_after_the_merge": False,
    "repository_was_renamed": False,
}


def full() -> dict[str, Any]:
    """A block that holds every field of the form."""
    return {
        "form": 1,
        "pull_request": 7,
        "merge_commit": "0123456789abcdef0123456789abcdef01234567",
        "tool_version": "1.0.0",
        "price_table_day": "2026-12-31",
        "currency": "USD",
        "total": COST,
        "total_is_lower_bound": True,
        "token_cost": a_range(COST, figure("13.0000")),
        "token_cost_is_lower_bound": True,
        "ci_cost": UNDER,
        "models": [
            {
                "model": "claude-opus-4-1-20250805",
                "provider": "anthropic",
                "provider_from_table": True,
                "input_tokens": 5,
                "output_tokens": 6,
                "cached_tokens": 7,
                "cost": COST,
                "prices": [
                    {
                        "item": "input_tokens",
                        "count": 5,
                        "rate": "16.5",
                        "per": "million-tokens",
                        "cost": UNDER,
                    },
                    {
                        "item": "cache_write_unknown_lifetime_tokens",
                        "count": 7,
                        "rate": a_range("18.75", "30"),
                        "per": "million-tokens",
                        "cost": a_range(UNDER, COST),
                    },
                    {
                        "item": "web_search_requests",
                        "count": 1,
                        "rate": "0.01",
                        "per": "request",
                        "cost": figure("0.0100"),
                    },
                ],
                "left_out": [
                    {
                        "reason": "unpriced-attribute",
                        "calls": 2,
                        "input_tokens": 1,
                        "output_tokens": 2,
                        "cached_tokens": 3,
                        "attributes": [{"name": "speed", "value": "unknown"}],
                    },
                    {
                        "reason": "before-first-price",
                        "calls": 1,
                        "input_tokens": 1,
                        "output_tokens": 2,
                        "cached_tokens": 3,
                        "first_day": "2026-12-01",
                        "last_day": "2026-12-02",
                    },
                ],
            }
        ],
        "token_types": [{"item": "input_tokens", "count": 5, "cost": UNDER}],
        "activity_types": [{"activity_type": "code-generation", "cost": COST}],
        "ci": {
            "complete": False,
            "minutes": 9,
            "unlisted_runner_minutes": 2,
            "runners": [
                {
                    "runner": "ubuntu-latest",
                    "minutes": 7,
                    "rate": "0.006",
                    "per": "minute",
                    "cost": figure("0.0420"),
                }
            ],
        },
        "counts": {
            "entries": 3,
            "repeated_entries": 1,
            "already_counted_entries": 1,
            "refused_lines": 1,
            "refused_files": 1,
            "files_too_large": 1,
            "restored_files": 1,
            "removed_or_changed_files": 1,
            "refused_calls": 1,
            "calls_without_stop_reason": 1,
            "calls_with_unknown_usage_field": 1,
        },
        "warnings": {**WARNINGS, "tool_off_after_the_merge": "disabled"},
    }


def without_usage() -> dict[str, Any]:
    """The block of a pull request that added no ledger file."""
    nothing: dict[str, list[object]] = {"models": [], "token_types": [], "activity_types": []}
    return {
        **full(),
        **nothing,
        "token_cost": figure("0.0000"),
        "counts": dict.fromkeys(full()["counts"], 0),
        "warnings": {**WARNINGS, "no_usage_recorded": True},
    }


def planted(place: Place, given: object) -> dict[str, Any]:
    """The full block with the value given at a place, or without what stands there."""
    block: dict[str, Any] = planted_in(full(), place, given)
    return block


@pytest.mark.parametrize("heading", TABLES)
def test_the_page_names_each_field_of_the_block(heading: str) -> None:
    assert field_problems(page_text(PAGE), heading, schema(BLOCK, *TABLES[heading]), TYPES) == []


def rules() -> dict[str, Requirement]:
    """Each requirement of the tool's own specs, by its id."""
    register = register_rows((ROOT / "docs/requirements.md").read_text(encoding="utf-8"))
    others = {row.ident for row in register if row.capability == NOT_THE_TOOL}
    return {ident: rule for ident, rule in requirements(ROOT).items() if ident not in others}


def leaves(held: Any, name: str = "block") -> set[str]:
    """Each field that the block's schema reaches and that holds a value itself, not an object
    or a list that has a table of its own, by its table's name and its own."""
    part = held if name == "block" else held["$defs"][name]
    found = set()
    for field, given in part["properties"].items():
        inner = given.get("items", given).get("$ref", "").rpartition("/")[2]
        tabled = ("$defs", inner) in TABLES.values()
        found |= leaves(held, inner) if tabled else {f"{name}.{field}"}
    return found


def field_departures(said: Mapping[str, Mapping[str, str]], held: Any) -> list[str]:
    """Each field that holds what no requirement has the comment say, and each thing said whose
    field the schema does not have."""
    said_in = " ".join(fields for things in said.values() for fields in things.values())
    named = set(said_in.split())
    given = leaves(held)
    return [
        *(f"{field}: no requirement has the comment say it" for field in sorted(given - named)),
        *(f"{field}: the block has no such field" for field in sorted(named - given)),
    ]


def test_every_requirement_by_which_the_comment_says_something_is_read() -> None:
    says = {ident for ident, rule in rules().items() if SAYS.search(rule.text.replace("\n", " "))}
    assert says, "no requirement speaks of the comment"
    assert sorted(says - SAID.keys() - ASIDE.keys()) == []
    assert sorted(ASIDE.keys() - says) == []
    assert not ASIDE.keys() & SAID.keys()


@pytest.mark.parametrize("ident", SAID)
def test_a_thing_that_the_comment_says_is_in_its_requirement_s_words(ident: str) -> None:
    rule = rules()[ident]
    words = " ".join([rule.text, *(scenario.text for scenario in rule.scenarios)]).split()
    assert [thing for thing in SAID[ident] if thing not in " ".join(words)] == []


def test_each_thing_that_the_comment_says_has_its_field_and_each_field_its_thing() -> None:
    assert field_departures(SAID, schema(BLOCK)) == []


def test_a_field_that_is_taken_out_and_one_that_nothing_asks_for_are_named() -> None:
    held = schema(BLOCK)
    del held["$defs"]["warnings"]["properties"]["something_not_counted"]
    del held["$defs"]["left_out"]["properties"]["attributes"]
    held["$defs"]["runner"]["properties"]["label"] = {"$ref": "#/$defs/name"}
    assert field_departures(SAID, held) == [
        "runner.label: no requirement has the comment say it",
        "attribute.name: the block has no such field",
        "attribute.value: the block has no such field",
        "warnings.something_not_counted: the block has no such field",
    ]


def test_each_thing_that_the_summary_calls_missing_has_its_field() -> None:
    [scenario] = [held for held in rules()["R283"].scenarios if held.name == MISSING]
    text = " ".join(scenario.text.split())
    listed = re.fullmatch(r".*? section counts (.+?), or flags (.+?) - \*\*THEN\*\* .*", text)
    assert listed, text
    parts = [part.removeprefix("or ") for part in listed[1].split(", ")]
    assert [*parts, listed[2]] == list(HELD_AS)
    words = [word for held in HELD_AS.values() for word in held.split()]
    assert {word for word in words if "." in word} <= leaves(schema(BLOCK))
    assert sorted(word for word in words if "." not in word) == sorted(TYPES["reason"]["enum"])


def test_a_block_with_every_field_and_one_with_no_usage_are_of_the_form() -> None:
    assert accepts(BLOCK, full())
    assert accepts(BLOCK, without_usage())
    unpriced = planted_in(planted(("models", 0, "cost"), None), ("activity_types", 0, "cost"), None)
    assert accepts(BLOCK, unpriced)
    assert accepts(BLOCK, planted(("merge_commit",), "a" * 64))


def test_a_block_gives_every_warning_and_every_count() -> None:
    assert schema(BLOCK)["$defs"]["warnings"]["required"] == list(WARNINGS)
    for name in WARNINGS:
        reason = name == "tool_off_after_the_merge"
        for given in REASONS if reason else (True,):
            assert accepts(BLOCK, planted(("warnings", name), given))
        others: tuple[object, ...] = (0, None, "x", True) if reason else (0, None, "missing", 1)
        for other in others:
            assert not accepts(BLOCK, planted(("warnings", name), other))
        assert not accepts(BLOCK, planted(("warnings", name), ABSENT))
    for name in full()["counts"]:
        for bad in (-1, 0.5, True, "1", None, ABSENT, 2**53):
            assert not accepts(BLOCK, planted(("counts", name), bad))
        assert accepts(BLOCK, planted(("counts", name), 2**53 - 1))


COSTS = [
    *(("total",), ("token_cost",), ("ci_cost",), ("models", 0, "cost")),
    *(("models", 0, "prices", 0, "cost"), ("token_types", 0, "cost")),
    *(("activity_types", 0, "cost"), ("ci", "runners", 0, "cost")),
]
RATES = [("models", 0, "prices", 0, "rate"), ("ci", "runners", 0, "rate")]


@pytest.mark.parametrize("place", COSTS)
def test_a_cost_is_one_figure_or_a_range_of_two(place: Place) -> None:
    zero, large = figure("0.0000"), figure("999999999.9999")
    ranges = (a_range(UNDER, COST), a_range(zero, UNDER))
    assert all(accepts(BLOCK, planted(place, given)) for given in (COST, UNDER, zero, large))
    assert all(accepts(BLOCK, planted(place, given)) for given in ranges)
    others: tuple[object, ...] = (
        *(figure(text) for text in ("1.234", "1.23456", "1", ".5000", "01.0000", "1,0000")),
        *(figure(text) for text in ("-1.0000", "1.0000\n", "1e3", "", "USD 1.0000", "1.0000 ")),
        *(figure("1.0000", under=True), figure("0.0001", under=True)),
        *({"amount": 1.5, "under_smallest": False}, {"amount": "1.0000"}, "1.0000", 1, []),
        *({"low": COST}, {"high": COST}, a_range("1.0000", "2.0000"), a_range(COST, None)),
        *(a_range(COST, a_range(COST, COST)), {**COST, "low": COST, "high": COST}),
    )
    for given in others:
        assert not accepts(BLOCK, planted(place, given)), given


@pytest.mark.parametrize("place", RATES)
def test_a_rate_is_an_exact_decimal_or_a_range_of_two(place: Place) -> None:
    assert accepts(BLOCK, planted(place, a_range("18.75", "30")))
    for rate in ("0", "15", "0.30", "0.006", "3.4375"):
        assert accepts(BLOCK, planted(place, rate)), rate
    others: tuple[object, ...] = (
        *("1e-3", "1E3", ".5", "5.", "05", "-1", "+1", "1,5", "", "15\n", "$15", "NaN"),
        *(15, 0.3, None, {"low": "1"}, a_range(1, 2), a_range("1", a_range("1", "2"))),
    )
    for given in others:
        assert not accepts(BLOCK, planted(place, given)), given


def test_no_place_of_the_block_takes_a_field_that_the_page_does_not_name() -> None:
    whole = list(places(full()))
    objects = [(), *(place for place, part in whole if isinstance(part, dict))]
    assert [place for place in objects if accepts(BLOCK, planted((*place, "$schema"), "x"))] == []
    nulls = [place for place, _ in whole if accepts(BLOCK, planted(place, None))]
    assert nulls == [("models", 0, "cost"), ("activity_types", 0, "cost")]


def test_a_block_leaves_out_only_what_the_page_says_that_it_may() -> None:
    named = [place for place, _ in places(full()) if isinstance(place[-1], str)]
    optional = {place[-1] for place in named if accepts(BLOCK, planted(place, ABSENT))}
    assert optional == {"attributes", "first_day", "last_day"}


@pytest.mark.parametrize(
    ("place", "bad"),
    [
        (("form",), 2),
        (("form",), True),
        (("pull_request",), 0),
        (("pull_request",), "7"),
        (("merge_commit",), "0123456"),
        (("merge_commit",), "HEAD"),
        (("tool_version",), "v1.0.0"),
        (("price_table_day",), "2026-13-01"),
        (("currency",), "usd"),
        (("currency",), "$"),
        (("currency",), "USD\n"),
        (("models", 0, "model"), "[x](https://example.com)"),
        (("models", 0, "prices", 0, "per"), "minute"),
        (("models", 0, "prices", 0, "item"), "tokens"),
        (("models", 0, "left_out", 0, "reason"), "other"),
        (("models", 0, "left_out", 0, "attributes", 0, "name"), "colour"),
        (("ci", "runners", 0, "per"), "hour"),
        (("ci", "runners", 0, "runner"), "a runner"),
        (("ci", "complete"), 1),
    ],
)
def test_a_value_of_another_form_is_refused(place: Place, bad: object) -> None:
    assert not accepts(BLOCK, planted(place, bad))


def test_the_page_s_reasons_are_the_schema_s() -> None:
    rows = re.findall(r"^\| `([a-z-]+)` \| [^|]+ \|$", page_text(PAGE), re.M)
    assert rows == TYPES["reason"]["enum"]


def test_the_page_s_example_is_of_the_form_and_its_costs_follow_from_its_rates() -> None:
    (example,) = re.findall(r"^```json\n(.*?)^```$", page_text(PAGE), re.M | re.S)
    block = json.loads(example)
    assert accepts(BLOCK, block)
    units = {"million-tokens": 1_000_000, "request": 1, "minute": 1}
    sums = []
    for priced, count in (
        (block["models"][0]["prices"], "count"),
        (block["ci"]["runners"], "minutes"),
    ):
        costs = [Decimal(row["rate"]) * row[count] / units[row["per"]] for row in priced]
        assert [Decimal(row["cost"]["amount"]) for row in priced] == costs
        sums.append(sum(costs))
    given = [Decimal(block[name]["amount"]) for name in ("token_cost", "ci_cost", "total")]
    assert given == [*sums, sum(sums)]


# How a program finds the report's own comment.

FINDING = "How a program finds the block"


class Comment(NamedTuple):
    """A comment of a pull request, as GitHub's REST API gives it."""

    login: str
    body: str
    type: str = "Bot"


# The steps by which a program finds the block, each with what it cannot do without.
STEPS = {
    "Take the report's comments": (
        "each page of a listing that has several",
        "whose first line is exactly the marker above",
        "that the account above posted",
        "with the type `Bot`",
    ),
    "Go on with one comment alone": (
        "Where there are two or more, read none of them, and say so, whatever their blocks hold",
    ),
    "Take its block": (
        "the one code block of the comment that opens with a line of three backticks and the "
        "language above",
        "ends before the next line of three backticks alone",
        "Where there is none, or more than one, read nothing, and say so",
    ),
    "Check the block": (
        "It is JSON that gives no field twice",
        "Its `form` is one that the program knows",
        "it is of that form's schema",
        "`pull_request` is the number of the pull request that it stands on",
        "`merge_commit` is that pull request's merge commit as GitHub gives it",
        "Where one of these is not so, read nothing, and say so",
    ),
}


def test_the_page_s_steps_say_what_keeps_a_program_from_a_copy() -> None:
    """A program follows the words, and the scenario "The block's form names how a program finds
    the report's comment" (R285) asks for them, since T305 rests on nothing else."""
    steps = re.findall(r"^\d\. \*\*([^*]+)\.\*\* (\S.*)$", page_text(PAGE), re.M)
    assert [name for name, _ in steps] == list(STEPS)
    for name, text in steps:
        assert [words for words in STEPS[name] if words not in text] == [], name


def once(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    given = dict(pairs)
    if len(given) < len(pairs):
        raise ValueError("a field is given twice")
    return given


def block_in(comments: Sequence[Comment], pull_request: int, merge_commit: str) -> Any:
    """What a program that follows the page's steps reads from a pull request's comments, or the
    bold name of the step at which it stops."""
    told = {row["What"]: code(row["Value"]) for row in table(page_text(PAGE), FINDING)}
    steps = list(STEPS)
    marked = [
        comment.body
        for comment in comments
        if comment.body.splitlines()[:1] == [told["The comment's first line"]]
        and (comment.login, comment.type) == (told["Who posts the comment"], "Bot")
    ]
    if len(marked) != 1:
        return steps[1]
    fence = "```" + told["The language of the block's fence"]
    blocks = re.findall(rf"^{fence}\r?\n(.*?)^```\r?$", marked[0], re.M | re.S)
    if len(blocks) != 1:
        return steps[2]
    try:
        block = json.loads(blocks[0], object_pairs_hook=once)
    except ValueError:
        return steps[3]
    own = {"pull_request": pull_request, "merge_commit": merge_commit}
    if not (accepts(BLOCK, block) and own.items() <= block.items()):
        return steps[3]
    return block


BOT, MARKER = "github-actions[bot]", "<!-- agentic-pr-cost-calculator report -->"


def posted(block: object, login: str = BOT, first: str = MARKER, end: str = "\n") -> Comment:
    """A comment as the report writes it, with the block given."""
    lines = [first, "The summary", "", "```json", json.dumps(block), "```", "</details>"]
    return Comment(login, end.join(lines))


def test_the_page_says_how_a_program_finds_the_report_s_comment() -> None:
    rows = table(page_text(PAGE), FINDING)
    assert {row["What"]: code(row["Value"]) for row in rows} == {
        "The comment's first line": MARKER,
        "Who posts the comment": BOT,
        "The language of the block's fence": "json",
    }


def test_a_program_that_follows_the_page_s_steps_reads_the_report_s_block_alone() -> None:
    own, merge = full(), full()["merge_commit"]
    copy_of_it = own | {"total": figure("9999.0000")}
    talk = [Comment("someone", "Looks good"), Comment(BOT, ""), Comment(BOT, "Built.")]
    elsewhere = [
        posted(copy_of_it, login="someone"),
        posted(copy_of_it, first="> " + MARKER),
        posted(copy_of_it, first=""),
        posted(copy_of_it, first=MARKER + " "),
        posted(copy_of_it)._replace(type="User"),
    ]
    assert block_in([*talk, *elsewhere, posted(own)], 7, merge) == own
    assert block_in([posted(own, end="\r\n")], 7, merge) == own
    assert block_in([*talk, *elsewhere], 7, merge) == "Go on with one comment alone"


@pytest.mark.parametrize(
    "report",
    [
        full(),
        full() | {"form": 2},
        full() | {"total": figure("0.0001")},
        full() | {"pull_request": 8},
        "no block of any form",
    ],
)
def test_a_copy_beside_the_report_s_comment_is_never_read(report: object) -> None:
    """Whatever the report's own block holds, as when a later release wrote it in a later form,
    or when someone edited it, since a copy would otherwise be the only one that fits (T305)."""
    forged = posted(full() | {"total": figure("9999.0000")})
    for comments in ([posted(report), forged], [forged, posted(report)]):
        assert block_in(comments, 7, full()["merge_commit"]) == "Go on with one comment alone"


@pytest.mark.parametrize(
    ("comment", "step"),
    [
        (Comment(BOT, MARKER), "Take its block"),
        (Comment(BOT, 2 * (posted(full()).body + "\n")), "Take its block"),
        (posted(full() | {"form": 2}), "Check the block"),
        (posted(full() | {"pull_request": 8}), "Check the block"),
        (posted(full() | {"merge_commit": "a" * 40}), "Check the block"),
        (posted(full() | {"more": 1}), "Check the block"),
        (posted([]), "Check the block"),
        (Comment(BOT, posted(1).body.replace("\n1\n", "\nno JSON\n")), "Check the block"),
        (
            Comment(BOT, posted(full()).body.replace('"form": 1', '"form": 1, "form": 1')),
            "Check the block",
        ),
    ],
)
def test_a_comment_whose_block_is_not_the_pull_request_s_is_not_read(
    comment: Comment, step: str
) -> None:
    assert block_in([comment], 7, full()["merge_commit"]) == step


# What the schema does not hold, as the page lists it: blocks that the report never writes and
# that the schema takes.

MODEL, LEFT_OUT = ("models", 0), ("models", 0, "left_out")
NOT_HELD: dict[str, list[dict[str, Any] | str]] = {
    "A field given twice": [json.dumps(full())[:-1] + ', "form": 1}'],
    "How a whole number is written": [json.dumps(full()).replace('"form": 1', '"form": 1.0')],
    "Whether the figures agree": [
        planted(("total",), figure("0.0001")),
        planted(("token_cost",), a_range(figure("2.0000"), figure("1.0000"))),
        planted((*MODEL, "prices", 1, "rate"), a_range("30", "18.75")),
        planted((*LEFT_OUT, 1, "last_day"), "2026-11-30"),
    ],
    "Whether a row stands twice": [planted(("models",), full()["models"] * 2)],
    "Which names there are": [
        planted((*MODEL, "model"), "no-such-model"),
        planted(("activity_types", 0, "activity_type"), "planning"),
    ],
    "Which unit goes with an item": [planted((*MODEL, "prices", 0, "per"), "request")],
    "Which optional fields go with a reason": [
        planted((*LEFT_OUT, 0, "attributes"), ABSENT),
        planted((*LEFT_OUT, 1, "first_day"), ABSENT),
        planted((*LEFT_OUT, 1, "attributes"), [{"name": "speed", "value": "fast"}]),
    ],
    "A day that the calendar does not have": [
        planted(("price_table_day",), "2026-02-30"),
        planted((*LEFT_OUT, 1, "first_day"), "0000-01-01"),
    ],
}


def test_the_page_lists_what_the_schema_takes_and_the_report_never_writes() -> None:
    whose, *listed = items(page_text(PAGE), "What the schema does not hold")
    assert whose == "Whose comment it is"
    assert listed == list(NOT_HELD)
    for item, blocks in NOT_HELD.items():
        for block in blocks:
            assert accepts(BLOCK, json.loads(block) if isinstance(block, str) else block), item


def test_a_cost_has_room_for_the_counts_of_the_largest_ledger_files() -> None:
    """Each count, and the most minutes that the block holds, at the highest rate that it holds,
    so that no table that the checks pass (R347) gives a cost that the block cannot."""
    highest = 10**9
    assert not accepts(BLOCK, planted((*MODEL, "prices", 0, "rate"), str(highest)))
    assert (most_counted() + KEPT_EXACTLY) * highest < 10**25


def test_the_page_gives_the_most_digits_of_a_cost_and_of_a_rate() -> None:
    assert "one to 25 digits before the point and four after it" in page_text(PAGE)
    assert "up to nine digits before the point and up to 12 after it" in page_text(PAGE)
    assert f"from `0` up to `{KEPT_EXACTLY}`" in page_text(PAGE)
    for cost, fits in (("9" * 25, True), ("1" + "0" * 25, False)):
        assert accepts(BLOCK, planted(("total",), figure(f"{cost}.9999"))) is fits
    for rate, fits in (
        ("9" * 9 + "." + "9" * 12, True),
        ("1" + "0" * 9, False),
        ("0." + "0" * 12 + "1", False),
    ):
        assert accepts(BLOCK, planted((*MODEL, "prices", 0, "rate"), rate)) is fits
