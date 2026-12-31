"""The block of figures that the report's comment carries for programs, form 1, as
`docs/comment-block.md` gives it and `docs/schemas/comment-block-1.json` holds it (R285,
DR-382).

A program that reads the block takes its figures for the comment's. So the block leaves out no
figure, count or warning that the comment shows (T291), writes no figure that a program could
read as another (T407), and says how the report's own comment is told from a copy (T305). Each
requirement that has the comment say something is cited on the page beside the field that holds
it, or `ASIDE` says why the block has none.
"""

from __future__ import annotations

import copy
import json
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ledger_lines import ABSENT
from schema_form import problems
from spec_form import read_all
from test_documentation import register_rows
from test_ledger_format import COUNTS, accepts, code, field_problems, schema, table
from test_store_format import places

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


def ref(name: str) -> dict[str, Any]:
    return {"$ref": f"#/$defs/{name}"}


def one_of(*values: str) -> dict[str, Any]:
    return {"type": "string", "enum": list(values)}


def rows_of(name: str) -> dict[str, Any]:
    return {"type": "array", "items": ref(name)}


REASONS = ("missing", "disabled", "not-valid", "another-repository")
TYPES: dict[str, dict[str, Any]] = {
    "`1`": {"type": "integer", "const": 1},
    "`true` or `false`": {"type": "boolean"},
    "number": ref("number"),
    "number from 1": {"type": "integer", "minimum": 1, "maximum": 2**53 - 1},
    "name": ref("name"),
    "commit's id": ref("commit"),
    "release": ref("release"),
    "day": ref("day"),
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
# The requirements that speak of the comment, or have the report say, name or count something,
# whose words are the same in every comment or show no figure, count or warning in it.
ASIDE = {
    "R21": "what the comment may hold at all",
    "R24": "with what rights the report runs",
    "R35": "what makes a line refused, which R102 counts",
    "R38": "how a person's opt-in is read",
    "R60": "the job summary of a push that gets no comment",
    "R62": "one sentence that every comment holds, on commits that the head no longer holds",
    "R68": "when the report runs",
    "R69": "when a push gets no comment",
    "R70": "when a push gets no comment",
    "R97": "what the comment never quotes",
    "R122": "which forms are part of the public surface",
    "R282": "one sentence that every comment holds, on subscriptions",
    "R286": "which signs the comment does not hold",
    "R293": "how long the comment may grow",
    "R311": "which push gets a commit of the capture step's",
}
NOT_THE_TOOL = "project-standards"
SAYS = re.compile(
    r"\bcomment\b|\b(?:named|marked)\b|\breport SHALL (?:then )?(?:say|name|count|refuse)\b"
)


def page_text() -> str:
    return PAGE.read_text(encoding="utf-8")


def figure(amount: str, *, under: bool = False) -> dict[str, object]:
    return {"amount": amount, "under_smallest": under}


def a_range(low: object, high: object) -> dict[str, object]:
    return {"low": low, "high": high}


COST, UNDER = figure("12.3450"), figure("0.0000", under=True)
WARNINGS = {
    "no_usage_recorded": False,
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


def planted(place: tuple[str | int, ...], given: object) -> dict[str, Any]:
    """The full block with the value given at a place, or without what stands there."""
    block = copy.deepcopy(full())
    held: Any = block
    for name in place[:-1]:
        held = held[name]
    if given is ABSENT:
        del held[place[-1]]
    else:
        held[place[-1]] = given
    return block


def held_at(place: tuple[str, ...]) -> Any:
    held = schema(BLOCK)
    for name in place:
        held = held[name]
    return held


def test_the_schema_is_valid_and_keeps_to_what_every_validator_reads_alike() -> None:
    Draft202012Validator.check_schema(schema(BLOCK))
    assert problems(schema(BLOCK)) == []


@pytest.mark.parametrize("heading", TABLES)
def test_the_page_names_each_field_of_the_block(heading: str) -> None:
    assert field_problems(page_text(), heading, held_at(TABLES[heading]), TYPES) == []


def test_every_object_of_the_block_has_its_table() -> None:
    objects = {
        name for name, part in schema(BLOCK)["$defs"].items() if part.get("type") == "object"
    }
    figures = {"shown", "under", "range", "rates"}
    assert objects - figures == {place[1] for place in TABLES.values() if place}


def test_the_items_are_the_ledger_s_counts() -> None:
    assert schema(BLOCK)["$defs"]["item"]["enum"] == COUNTS


def test_each_thing_that_the_comment_says_has_its_field_or_a_reason_for_none() -> None:
    register = register_rows((ROOT / "docs/requirements.md").read_text(encoding="utf-8"))
    idents = {(row.capability, row.name): row.ident for row in register}
    says = {
        idents[(spec, rule.name)]
        for (_, spec), rules in read_all(ROOT)[0].specs.items()
        for rule in rules
        if spec != NOT_THE_TOOL and SAYS.search(rule.text.replace("\n", " "))
    }
    assert says, "no requirement speaks of the comment"
    rows = [row for heading in TABLES for row in table(page_text(), heading)]
    cited = {ident for row in rows for ident in re.findall(r"R\d+", row["Where it is decided"])}
    cited |= set(re.findall(r"R\d+", page_text().split("\n## The block\n")[0]))
    assert sorted(says - cited - ASIDE.keys()) == []
    assert sorted(ASIDE.keys() - says) == []
    assert sorted(ASIDE.keys() & cited) == []


def test_a_block_with_every_field_and_one_with_no_usage_are_of_the_form() -> None:
    assert accepts(BLOCK, full())
    assert accepts(BLOCK, without_usage())
    assert accepts(BLOCK, planted(("models", 0, "cost"), None))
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
def test_a_cost_is_one_figure_or_a_range_of_two(place: tuple[str | int, ...]) -> None:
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
def test_a_rate_is_an_exact_decimal_or_a_range_of_two(place: tuple[str | int, ...]) -> None:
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
    assert nulls == [("models", 0, "cost")]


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
def test_a_value_of_another_form_is_refused(place: tuple[str | int, ...], bad: object) -> None:
    assert not accepts(BLOCK, planted(place, bad))


def test_the_page_s_reasons_are_the_schema_s() -> None:
    rows = re.findall(r"^\| `([a-z-]+)` \| [^|]+ \|$", page_text(), re.M)
    assert rows == TYPES["reason"]["enum"]


def test_the_page_s_example_is_of_the_form_and_its_costs_follow_from_its_rates() -> None:
    (example,) = re.findall(r"^```json\n(.*?)^```$", page_text(), re.M | re.S)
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


def test_the_page_says_how_a_program_finds_the_report_s_comment() -> None:
    rows = table(page_text(), "How a program finds the block")
    assert {row["What"]: code(row["Value"]) for row in rows} == {
        "The comment's first line": "<!-- agentic-pr-cost-calculator report -->",
        "Who posts the comment": "github-actions[bot]",
        "The language of the block's fence": "json",
    }
