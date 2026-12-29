"""Every action that a workflow uses is a commit that a release tag of a listed repository
names, and no workflow uses a container image (R34, DR-359, DR-360).

These tests run `scripts/pinned_actions.py` against local repositories, never the network,
as `tests/test_vendor_sync.py` runs the vendoring script against a local upstream: each
repository under a source folder of the test's own, by its owner and name, holds commits that
lightweight and annotated tags name, a moving major tag, a commit that no tag names and a
branch named like a release tag. They call the script in their own process, where alone
mutmut switches a mutant of it on (R330), and run it once as CI's step does.
"""

from __future__ import annotations

import os
import runpy
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from typing import Any

import pinned_actions
import pytest
import yaml
from pinned_actions import (
    ALLOWED,
    Pin,
    UnreachableError,
    connection_environment,
    main,
    pins_in,
    problems_of,
    read_tags,
    value_problem,
    workflow_files,
)
from test_decisions import AUTHOR
from test_repository import load_workflow, workflows
from test_roadmap import isolated_environment

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "pinned_actions.py"
WORKFLOWS = ROOT / ".github" / "workflows"
PINS_RUN = "python3 -I scripts/pinned_actions.py"
CHECKOUT = {
    "uses": "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
    "with": {"persist-credentials": False},
}


def git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        env={**isolated_environment(root), **AUTHOR},
    )
    return done.stdout.decode().strip()


@dataclass
class Upstream:
    """A source folder that holds `actions/checkout` as a bare repository, with its commits."""

    source: Path
    light: str  # what v1.0.0, a lightweight tag, names
    annotated: str  # what v1.1.0, an annotated tag, names once peeled, and v1 today
    untagged: str  # what no tag names, and the branch v9.9.9 does


@pytest.fixture
def upstream(tmp_path: Path) -> Upstream:
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q", "-b", "main")
    commits = []
    for number in range(3):
        (work / "action.yml").write_text(f"name: a{number}\n", encoding="utf-8")
        git(work, "add", "action.yml")
        git(work, "commit", "-q", "-m", f"Release {number}")
        commits.append(git(work, "rev-parse", "HEAD"))
    git(work, "tag", "v1.0.0", commits[0])
    git(work, "tag", "-a", "-m", "v1.1.0", "v1.1.0", commits[1])
    git(work, "tag", "v1", commits[1])
    git(work, "branch", "v9.9.9", commits[2])
    source = tmp_path / "source"
    (source / "actions").mkdir(parents=True)
    git(tmp_path, "clone", "-q", "--bare", str(work), str(source / "actions" / "checkout"))
    return Upstream(source, commits[0], commits[1], commits[2])


def workflow(*uses: str) -> str:
    steps = "".join(f"      - uses: {line}\n" for line in uses)
    return f"on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n{steps}"


def check(upstream: Upstream, text: str) -> tuple[list[str], str]:
    files = [("ci.yml", text)]
    return problems_of(files, lambda repo: read_tags(repo, str(upstream.source), {}))


def test_a_pin_whose_comment_names_its_lightweight_release_tag_passes(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v1.0.0")
    assert check(upstream, text) == ([], "1 pins of 1 repositories")


def test_a_pin_whose_comment_names_its_annotated_release_tag_passes(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.annotated} # v1.1.0")
    assert check(upstream, text) == ([], "1 pins of 1 repositories")


def test_an_action_pinned_to_an_untagged_commit_fails(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.untagged} # v1.1.0")
    assert check(upstream, text)[0] == [
        f"ci.yml:6: actions/checkout's tag v1.1.0 names {upstream.annotated},"
        f" not the pin {upstream.untagged}"
    ]


def test_a_branch_named_like_a_release_tag_does_not_stand_for_one(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.untagged} # v9.9.9")
    assert check(upstream, text)[0] == ["ci.yml:6: actions/checkout has no tag v9.9.9"]


def test_a_comment_that_names_another_commit_s_tag_fails(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v1.1.0")
    assert check(upstream, text)[0] == [
        f"ci.yml:6: actions/checkout's tag v1.1.0 names {upstream.annotated},"
        f" not the pin {upstream.light}"
    ]


def test_a_comment_that_names_no_tag_of_the_repository_fails(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v2.0.0")
    assert check(upstream, text)[0] == ["ci.yml:6: actions/checkout has no tag v2.0.0"]


@pytest.mark.parametrize("tag", ["v1", "1", "v1.1", "1.1"])
def test_a_comment_that_names_a_moving_tag_fails_and_asks_for_the_release_tag(
    upstream: Upstream, tag: str
) -> None:
    text = workflow(f"actions/checkout@{upstream.annotated} # {tag}")
    assert check(upstream, text) == (
        [
            f"ci.yml:6: pins actions/checkout@{upstream.annotated} with the comment {tag}, a"
            " moving tag: name the full release tag, such as v1.2.3, that names the commit"
        ],
        "0 pins of 0 repositories",
    )


@pytest.mark.parametrize("tag", ["main", "v1.1.0-rc.1", "release-1.1.0"])
def test_a_comment_that_names_no_release_tag_fails(upstream: Upstream, tag: str) -> None:
    text = workflow(f"actions/checkout@{upstream.annotated} # {tag}")
    assert check(upstream, text)[0] == [
        f"ci.yml:6: pins actions/checkout@{upstream.annotated} with the comment {tag},"
        " not a release tag"
    ]


def test_a_pin_with_no_comment_fails(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.annotated}")
    assert check(upstream, text)[0] == [
        f"ci.yml:6: pins actions/checkout@{upstream.annotated} with no comment that names its"
        " release tag"
    ]


@pytest.mark.parametrize(
    "pin",
    ["v1.1.0", "0123456", "0" * 39, "0" * 41, "A" * 40, f"{'0' * 40}#v1.1.0", f"{'0' * 40}#"],
)
def test_a_pin_that_is_no_full_commit_fails(upstream: Upstream, pin: str) -> None:
    text = workflow(f"actions/checkout@{pin} # v1.1.0")
    assert check(upstream, text)[0] == [
        f"ci.yml:6: uses actions/checkout@{pin}, which is not pinned to a full commit"
    ]


@pytest.mark.parametrize(
    "action", ["actions/checkouts", "action/checkout", "someone/checkout", "checkout/actions"]
)
def test_an_action_from_a_repository_that_the_list_does_not_name_fails(
    upstream: Upstream, action: str
) -> None:
    text = workflow(f"{action}@{upstream.annotated} # v1.1.0")
    assert check(upstream, text)[0] == [
        f"ci.yml:6: uses {action}@{upstream.annotated}, whose repository is not on the list"
    ]


def test_the_list_names_each_repository_that_the_workflows_use() -> None:
    used = set()
    for path in workflows():
        for pin in pins_in(path.name, path.read_text(encoding="utf-8"))[0]:
            used.add(pin.repo)
    assert used, "no workflow uses an action"
    assert used <= set(ALLOWED), sorted(used - set(ALLOWED))


def test_a_pull_request_that_only_adds_a_repository_to_the_list_passes(
    monkeypatch: pytest.MonkeyPatch, upstream: Upstream
) -> None:
    """The first of the two pull requests that bring a new action's repository (T378, DR-359):
    one whose list names a repository that no workflow uses yet passes the check and its tests."""
    monkeypatch.setattr(pinned_actions, "ALLOWED", (*ALLOWED, "someone/new-action"))
    test_the_list_names_each_repository_that_the_workflows_use()
    assert check(upstream, workflow(f"actions/checkout@{upstream.light} # v1.0.0")) == (
        [],
        "1 pins of 1 repositories",
    )


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("    container: python:3", "gives a `container` image"),
        ("    services:", "gives a `services` image"),
        ("    - container:", "gives a `container` image"),
    ],
)
def test_a_container_image_fails(upstream: Upstream, line: str, expected: str) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v1.0.0").replace(
        "    steps:\n", f"{line}\n    steps:\n"
    )
    assert check(upstream, text)[0] == [
        f"ci.yml:5: {expected}, and the check of images is not built"
    ]


def test_an_action_that_runs_an_image_fails(upstream: Upstream) -> None:
    text = workflow("docker://alpine@sha256:" + "0" * 64)
    assert check(upstream, text) == (
        [f"ci.yml:6: uses docker://alpine@sha256:{'0' * 64}, and the check of images is not built"],
        "0 pins of 0 repositories",
    )


@pytest.mark.parametrize("value", ["actions", "actions/checkout", "owner@v1"])
def test_a_use_that_names_no_repository_and_pin_fails(upstream: Upstream, value: str) -> None:
    assert check(upstream, workflow(value))[0] == [
        f"ci.yml:6: uses {value}, which names no repository and pin"
    ]


def test_each_line_after_one_that_fails_is_read(upstream: Upstream) -> None:
    good = f"actions/checkout@{upstream.light} # v1.0.0"
    text = workflow("./.github/actions/x", good, "docker://alpine", good, "actions", good)
    text = text.replace("    steps:\n", "    container: x\n    steps:\n")
    problems, checked = check(upstream, text)
    assert checked == "3 pins of 1 repositories"
    assert problems == [
        "ci.yml:5: gives a `container` image, and the check of images is not built",
        f"ci.yml:7: {LOCAL.format('./.github/actions/x')}",
        "ci.yml:9: uses docker://alpine, and the check of images is not built",
        "ci.yml:11: uses actions, which names no repository and pin",
    ]


def test_what_is_wrong_in_each_workflow_is_named(upstream: Upstream) -> None:
    files = [("a.yml", workflow("actions")), ("b.yml", workflow("actions"))]
    problems, _ = problems_of(files, lambda repo: read_tags(repo, str(upstream.source), {}))
    assert problems == [
        "a.yml:6: uses actions, which names no repository and pin",
        "b.yml:6: uses actions, which names no repository and pin",
    ]


def test_a_git_that_cannot_be_run_counts_as_github_out_of_reach(
    upstream: Upstream, tmp_path: Path
) -> None:
    empty = tmp_path / "no-git"
    empty.mkdir()
    with pytest.raises(
        UnreachableError, match="cannot run git to read the tags of actions/checkout"
    ):
        read_tags("actions/checkout", str(upstream.source), {"PATH": str(empty)})


def test_the_command_reads_tags_with_the_environment_that_it_is_given(
    tmp_path: Path, upstream: Upstream, capsys: pytest.CaptureFixture[str]
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    empty = tmp_path / "no-git"
    empty.mkdir()
    assert main(["--source", str(upstream.source)], {"PATH": str(empty)}, root) == 1
    assert "cannot run git" in capsys.readouterr().err


LOCAL = "uses {}, an action or a workflow of this repository's own, whose check is not built"


@pytest.mark.parametrize("value", ["./.github/actions/x", "./.github/workflows/x.yml", "./"])
def test_a_local_action_or_workflow_fails(upstream: Upstream, value: str) -> None:
    """A local action's own `uses:` would go unread, so a local one is refused (TA2)."""
    text = workflow(value, f"actions/checkout@{upstream.light} # v1.0.0")
    assert check(upstream, text) == (
        [f"ci.yml:6: {LOCAL.format(value)}"],
        "1 pins of 1 repositories",
    )


UNREAD = (
    "is written in a form of YAML that this check does not read: give each key plain, on a"
    " line of its own, with its value on that line, and only printable ASCII"
)


@pytest.mark.parametrize(
    "line",
    [
        "      - {uses: someone/thing@main}",
        '      - "uses": someone/thing@main',
        "      - 'uses': someone/thing@main",
        "      - uses :  someone/thing@main",
        "      - uses:",
        "      - uses: # v1.0.0",
        "      - name: x\n        uses:\n          someone/thing@main",
        "    steps: [{uses: someone/thing@main}]",
        "  b: {runs-on: x, container: alpine, steps: [{run: echo}]}",
        '    "container": alpine',
        "    'services': {db: {image: x}}",
        "    container : alpine",
        "      - ? uses\n        : someone/thing@main",
        '      - "u\\x73es": someone/thing@main',
        "      - !!str uses: someone/thing@main",
        "      - &a {uses: someone/thing@main}",
        '      - {name: "a #", uses: someone/thing@main}',
        '      - {"uses":"someone/thing@main"}',
        "      - {'uses':'someone/thing@main'}",
        '      - {name: x,"uses":someone/thing@main}',
        '    "container":"alpine"',
        '      - "uses" :someone/thing@main',
        "      - *k : someone/thing@main",
        "      - name: &k uses",
        "      - <<: *step",
        "      - |\n        uses: someone/thing@main",
        "      - run: a\n          b",
        "      - run: 'a\n        b'",
        "      - run: echo a: b",
        "---",
        "\tuses: someone/thing@main",
        # What the narrow review of the reader found a YAML reader still reads as a use (NR1): a
        # mapping of one pair inside a flow sequence.
        "    steps: [uses: someone/thing@main]",
        '    steps: ["uses":"someone/thing@main"]',
        "    steps: [run: x, uses: someone/thing@main]",
        "    steps: ['uses' : someone/thing@main]",
        '      - uses: "actions/checkout/\\x2e\\x2e/x@main"',
    ],
)
def test_a_use_or_an_image_in_a_form_that_the_check_does_not_read_fails(
    upstream: Upstream, line: str
) -> None:
    """A YAML reader finds each of these, and the line reader would pass it by (TA1, TA2, TB2):
    so the check fails on each, in the base's copy as in the pull request's."""
    text = workflow(f"actions/checkout@{upstream.light} # v1.0.0") + line + "\n"
    problems, _ = check(upstream, text)
    assert problems, line
    assert problems[0].endswith(UNREAD), problems
    assert problems[0].startswith(("ci.yml:7: ", "ci.yml:8: ")), problems


def test_the_lines_of_a_block_scalar_are_not_read_as_keys(upstream: Upstream) -> None:
    """A script after `run: |` may hold any text, `uses:` and braces among it; the lines after it
    that are no more indented than its key are read again (V1, CR1)."""
    good = f"actions/checkout@{upstream.light} # v1.0.0"
    text = (
        workflow(good)
        + "      - run: |\n"
        + "          uses: someone/thing@main\n"
        + "\n"
        + '          echo {a: *b} & "uses":x\n'
        + "      - run: >-\n"
        + "          folded\n"
        + f"      - uses: {good}\n"
        + "        with:\n"
        + "          script: |2\n"
        + "            {x}\n"
        + "      - uses: someone/thing@main\n"
    )
    problems, checked = check(upstream, text)
    assert checked == "2 pins of 1 repositories"
    assert problems == ["ci.yml:17: uses someone/thing@main, whose repository is not on the list"]


@pytest.mark.parametrize(
    "value",
    [
        f"actions/checkout/../../someone/x@{'0' * 40}",
        f"actions/checkout/./a@{'0' * 40}",
        f"actions/checkout/..@{'0' * 40}",
        f"actions/checkout/.@{'0' * 40}",
        f"actions/checkout@x/..@{'0' * 40}",
    ],
)
def test_a_path_that_leaves_its_repository_fails(upstream: Upstream, value: str) -> None:
    """A listed repository's action named by a path that leads out of it (CR3)."""
    assert check(upstream, workflow(f"{value} # v1.0.0"))[0] == [
        f"ci.yml:6: uses {value}, whose path leaves its repository"
    ]


@pytest.mark.parametrize("sign", ["|", ">", ">-", "|2-", "| # v1.0.0"])
def test_a_use_whose_value_is_a_block_scalar_fails(sign: str) -> None:
    """A YAML reader takes the next line as the action (found by the look back at #140)."""
    text = workflow(sign) + "          someone/thing@main\n"
    assert pins_in("ci.yml", text) == ([], [f"ci.yml:6: {UNREAD}"])


@pytest.mark.parametrize("key", ["container", "services"])
def test_an_image_whose_value_is_a_block_scalar_fails(key: str) -> None:
    text = workflow() + f"      - run: a\n    {key}: >-\n      alpine\n"
    assert pins_in("ci.yml", text)[1] == [
        f"ci.yml:7: gives a `{key}` image, and the check of images is not built"
    ]


@pytest.mark.parametrize(
    "line",
    [f"# a{sign}run: |" for sign in "\r\x85\u2028\u2029\x0b\x0c\x1c\u00a0\t"]
    + ["- run: |\n          a\tb", "- run: a\tb"],
)
def test_a_line_with_a_sign_beyond_printable_ascii_fails(line: str) -> None:
    """YAML readers differ on which signs end a line. Where one did for this check alone, a
    comment could hold a `run: |` that hid the uses after it."""
    text = workflow() + f"      {line}\n"
    problems = pins_in("ci.yml", text + "      - run: b\n")[1]
    assert problems == [f"ci.yml:{text.count(chr(10))}: {UNREAD}"]


@pytest.mark.parametrize("line", ["a: [" + "b , " * 24 + ":]", "a: [b" + " " * 32_000 + ":]"])
def test_a_line_that_a_pattern_could_match_in_many_ways_is_read_in_time(line: str) -> None:
    """A pull request's one short line could hold the job until its limit (T376)."""
    started = time.perf_counter()
    assert pins_in("ci.yml", line)[1] == [f"ci.yml:1: {UNREAD}"]
    assert time.perf_counter() - started < 1


def test_a_workflow_whose_lines_end_as_on_windows_passes(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v1.0.0") + "      - run: |\n          a\n"
    windows = text.replace("\n", "\r\n")
    assert check(upstream, windows) == ([], "1 pins of 1 repositories")


# The parts of a line that gives a use or an image, each in the forms that YAML lets it take,
# the ones that the check reads and the ones that it must fail on.
NAMES = ("uses", "container", "services")
SPELLINGS: tuple[Callable[[str], str], ...] = (
    str,
    lambda name: f'"{name}"',
    lambda name: f"'{name}'",
    lambda name: f'"\\x{ord(name[0]):02x}{name[1:]}"',
    lambda name: f"&k {name}",
    lambda name: f"!!str {name}",
    lambda name: f"? {name}\n        ",
)
COLONS = (":", ": ", " : ", ":  ")
VALUES = (
    "{}",
    '"{}"',
    "'{}'",
    "&v {}",
    "!!str {}",
    "{} # v1.0.0",
    "\n            {}",
    "# v1.0.0\n            {}",
    "|\n            {}",
    ">-\n            {}",
    "|2-\n          {}",
    "[{}]",
    "{{image: {}}}",
)
PLACES = (
    "      - {}",
    "      - name: x\n        {}",
    "      -\n        {}",
    "      - - {}",
    "      - {{{}}}",
    "      - {{name: x, {}}}",
    "      - {{name: x,\n        {}}}",
    "      - [{}]",
    "      - [name, {}]",
)


def gives_a_use_or_an_image(given: object) -> bool:
    if isinstance(given, dict):
        return any(
            (key in NAMES and "someone/thing@main" in str(given[key]))
            or gives_a_use_or_an_image(given[key])
            for key in given
        )
    return isinstance(given, list) and any(gives_a_use_or_an_image(item) for item in given)


def test_the_check_fails_on_each_use_that_a_yaml_reader_finds() -> None:
    """The check reads YAML by itself, so PyYAML says what it must not pass over: of every
    combination of the parts above that PyYAML reads as an unlisted action or an image, the
    check passes none. Reviews found such forms by hand in three versions of the check, and
    the look back at #140 one more in the version that they left (T376)."""
    passed, taken = [], set()
    for name, spell, colon, value, place in product(NAMES, SPELLINGS, COLONS, VALUES, PLACES):
        line = place.format(spell(name) + colon + value.format("someone/thing@main"))
        text = f"on: push\njobs:\n  a:\n    steps:\n{line}\n"
        try:
            given = yaml.safe_load(text)
        except yaml.YAMLError:
            continue
        if gives_a_use_or_an_image(given):
            taken |= {name, spell, colon, value, place}
            if not pins_in("ci.yml", text)[1]:
                passed.append(line)
    assert passed == []
    # Each part stood in a line that PyYAML read, so none of them is there for nothing.
    assert taken == {*NAMES, *SPELLINGS, *COLONS, *VALUES, *PLACES}


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("# note: a comment alone", False),
        ("'a' b", True),
        ("'a: b'", False),
        ("[a] b", True),
        ("[a, b]", False),
        ('"a" b', True),
        ("a:", True),
        ("a: b", True),
        ("a:b", False),
        ("15 # note: a comment after a value", False),
        ("15 # limits:", False),
        ("a:   # c", True),
        ("a: b # c", True),
        ("a: # c", True),
        ("a#b: c", True),
        ("*alias", True),
        ("", False),
        (None, False),
    ],
)
def test_a_value_is_read_only_in_the_forms_of_plain_block_yaml(
    value: str | None, expected: bool
) -> None:
    assert value_problem(value) is expected


def test_each_line_after_a_line_of_each_kind_is_read(upstream: Upstream) -> None:
    """Each kind of line that the reader passes over, or fails on, leaves the next line read."""
    bad = "      - uses: someone/thing@main"
    lines = [
        "# a comment at the top",
        "",
        "x: |",
        "  {not read}",
        "on: push",
        "jobs:",
        "  a:",
        "    steps:",
        "      - {unread: x}",
        bad,
        "      - uses:",
        bad,
        f"      - uses: actions/checkout/../x@{upstream.light} # v1.0.0",
        bad,
        "      - ./not-a-key",
        "      - main",
        bad,
        "      - run: |",
        "          {not read}",
        "        shell: {read: again}",
        bad,
        "      # a\ttab",
        bad,
        "      - uses: |",
        "          someone/thing@main",
        bad,
    ]
    problems, _ = check(upstream, "\n".join(lines) + "\n")
    named = [problem.split(":")[1] for problem in problems]
    assert named == ["9", "10", "11", "12", "13", "14", "17", "20", "21", "22", "23", "24", "26"], (
        problems
    )


@pytest.mark.parametrize(
    "line",
    [
        "      - run: echo uses some time",
        "      # uses: someone/thing@main, in a comment",
        "      - name: Says what it uses",
        "        id: reuses",
        '        with:\n          python-version: ["3.11", "3.x"]',
        "        env:\n          SERVICES: x",
        '      - run: echo "${{ github.event.pull_request.head.sha }}"',
        "      - if: \"!cancelled() && x == 'main'\"",
        "        with:\n          a: 'it''s'\n          b: [\"3.11\", '3.x', main]",
        "      -\n        run: x",
        "      - - nested",
        "        run: plain:colon",
        # Sound flow sequences that the reader refused (NR5): quoted items hold any character.
        "        branches: ['**']",
        "        paths: ['!docs/**', \"a, b: [c]\"]",
        '        runs-on: [self-hosted, "${{ matrix.os }}"]',
        "        types: [ opened , edited, ]",
        "        types: []",
    ],
)
def test_a_line_that_gives_no_such_key_passes(upstream: Upstream, line: str) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v1.0.0") + line + "\n"
    assert check(upstream, text) == ([], "1 pins of 1 repositories")


def pins_job_problems(doc: dict[str, Any]) -> list[str]:
    """What keeps CI's job `pins` from running the pin check as written, on a checkout that
    keeps no credential: another command, a step after it, or a condition or a pass on failure,
    of the job or the step."""
    job = (doc.get("jobs") or {}).get("pins")
    if not isinstance(job, dict):
        return ["ci.yml has no job `pins`"]
    steps = job.get("steps") or []
    first = steps[0] if steps else {}
    problems = []
    if not (
        str(first.get("uses", "")).startswith("actions/checkout@")
        and (first.get("with") or {}).get("persist-credentials") is False
    ):
        problems.append(
            "the job `pins` does not check out the repository first, keeping no credential"
        )
    rest = steps[1:] if str(first.get("uses", "")).startswith("actions/checkout@") else steps
    if rest != [{"run": PINS_RUN}] or {"if", "continue-on-error"} & set(job):
        problems.append(f"the job `pins` runs other than `{PINS_RUN}`")
    return problems


def test_the_job_pins_runs_the_pin_check_over_its_own_checkout() -> None:
    """CI's job `pins` runs the check as written, on a checkout that keeps no credential (TA6):
    a test fails where its command is any other."""
    assert (
        pins_job_problems(load_workflow((WORKFLOWS / "ci.yml").read_text(encoding="utf-8"))) == []
    )


@pytest.mark.parametrize(
    ("steps", "problem"),
    [
        (
            [CHECKOUT, {"run": "echo skipped"}],
            "runs other than `python3 -I scripts/pinned_actions.py`",
        ),
        (
            [CHECKOUT, {"run": f"{PINS_RUN} || true"}],
            "runs other than `python3 -I scripts/pinned_actions.py`",
        ),
        (
            [CHECKOUT, {"run": PINS_RUN, "if": "false"}],
            "runs other than `python3 -I scripts/pinned_actions.py`",
        ),
        (
            [CHECKOUT, {"run": PINS_RUN, "continue-on-error": True}],
            "runs other than `python3 -I scripts/pinned_actions.py`",
        ),
        ([{"run": PINS_RUN}], "does not check out the repository first, keeping no credential"),
        (
            [{**CHECKOUT, "with": {}}, {"run": PINS_RUN}],
            "does not check out the repository first, keeping no credential",
        ),
        (
            [CHECKOUT, {"run": PINS_RUN}, {"run": "x"}],
            "runs other than `python3 -I scripts/pinned_actions.py`",
        ),
    ],
)
def test_a_job_pins_that_runs_another_command_is_named(steps: list[Any], problem: str) -> None:
    doc = {"jobs": {"pins": {"runs-on": "ubuntu-latest", "steps": steps}}}
    assert pins_job_problems(doc) == [f"the job `pins` {problem}"]


def test_a_workflow_with_no_job_pins_is_named() -> None:
    assert pins_job_problems({"jobs": {}}) == ["ci.yml has no job `pins`"]
    assert pins_job_problems(
        {"jobs": {"pins": {"continue-on-error": True, "steps": [CHECKOUT, {"run": PINS_RUN}]}}}
    ) == ["the job `pins` runs other than `python3 -I scripts/pinned_actions.py`"]


@pytest.mark.parametrize(
    "line",
    [
        "uses: 'actions/checkout@{c}' # v1.0.0",
        'uses: "actions/checkout@{c}" # v1.0.0',
        "uses: actions/checkout@{c}   #   v1.0.0  ",
        "uses: actions/checkout/sub/path@{c} # v1.0.0",
    ],
)
def test_each_form_of_a_pin_is_read(upstream: Upstream, line: str) -> None:
    text = f"jobs:\n  a:\n    steps:\n      - {line.format(c=upstream.light)}\n"
    assert check(upstream, text) == ([], "1 pins of 1 repositories")


def test_a_reusable_workflow_s_pin_is_read(upstream: Upstream) -> None:
    text = f"jobs:\n  a:\n    uses: actions/checkout/.github/workflows/x.yml@{upstream.light}\n"
    assert check(upstream, text)[0] == [
        f"ci.yml:3: pins actions/checkout/.github/workflows/x.yml@{upstream.light} with no"
        " comment that names its release tag"
    ]


def test_the_line_reader_finds_each_use_that_the_yaml_reader_finds() -> None:
    """A form of `uses:` that the line reader misses would pass unchecked (T63)."""
    for path in workflows():
        text = path.read_text(encoding="utf-8")
        doc = load_workflow(text)
        by_yaml = sorted(
            str(holder["uses"])
            for job in (doc.get("jobs") or {}).values()
            for holder in [job, *(job.get("steps") or [])]
            if "uses" in holder
        )
        pins, problems = pins_in(path.name, text)
        assert problems == []
        assert sorted(f"{pin.repo}@{pin.commit}" for pin in pins) == by_yaml, path.name


def test_no_workflow_gives_the_tests_source() -> None:
    for path in workflows():
        assert "--source" not in path.read_text(encoding="utf-8"), path.name


def no_tags(repo: str) -> dict[str, str]:
    return {}


def test_a_workflow_that_uses_no_action_fails() -> None:
    assert problems_of([("ci.yml", "jobs:\n  a:\n    steps:\n      - run: x\n")], no_tags) == (
        ["no workflow uses an action, so nothing was checked"],
        "",
    )
    assert problems_of([], no_tags)[0] == ["no workflow uses an action, so nothing was checked"]


def test_a_source_that_cannot_be_reached_fails_and_says_so(upstream: Upstream) -> None:
    text = workflow(f"actions/checkout@{upstream.light} # v1.0.0")
    files = [("ci.yml", text)]
    missing = str(upstream.source / "nowhere")
    problems, _ = problems_of(files, lambda repo: read_tags(repo, missing, {}))
    assert len(problems) == 1
    assert problems[0].startswith(
        "GitHub could not be reached: cannot read the tags of actions/checkout: "
    )


def test_a_read_that_takes_too_long_fails_and_says_so(upstream: Upstream) -> None:
    with pytest.raises(
        UnreachableError, match=r"reading the tags of actions/checkout took over 1e-06 s"
    ):
        read_tags("actions/checkout", str(upstream.source), {}, timeout=0.000001)


def test_a_failure_with_no_message_says_how_git_exited(
    upstream: Upstream, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess([], 128, "", "")

    monkeypatch.setattr(subprocess, "run", failing)
    with pytest.raises(
        UnreachableError, match="cannot read the tags of actions/checkout: git exited 128"
    ):
        read_tags("actions/checkout", str(upstream.source), {})


def test_github_is_read_over_https_alone_and_the_tests_source_as_files(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[list[str]] = []

    def recording(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(subprocess, "run", recording)
    read_tags("actions/checkout", None, {})
    read_tags("actions/checkout", "/s", {})
    assert seen[0] == [
        "git", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
        "ls-remote", "--tags", "--end-of-options", "https://github.com/actions/checkout",
    ]  # fmt: skip
    assert seen[1][:7] == [
        "git", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
        "-c", "protocol.file.allow=always",
    ]  # fmt: skip
    assert seen[1][-1] == str(Path("/s") / "actions/checkout")


def test_the_pin_check_follows_no_git_configuration(upstream: Upstream, tmp_path: Path) -> None:
    """A rewrite of the address that the environment or the clone gives git is not read (T385)."""
    false = tmp_path / "false"
    git(
        tmp_path, "clone", "-q", "--bare", str(upstream.source / "actions" / "checkout"), str(false)
    )
    git(false, "tag", "-f", "v1.0.0", upstream.untagged)
    rewrite = {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.{false}.insteadOf",
        "GIT_CONFIG_VALUE_0": str(upstream.source / "actions" / "checkout"),
        "GIT_DIR": str(false),
        "HOME": str(tmp_path),
        "PATH": os.environ["PATH"],
    }
    (tmp_path / ".gitconfig").write_text(
        f'[url "{false}"]\n\tinsteadOf = {upstream.source / "actions" / "checkout"}\n',
        encoding="utf-8",
    )
    tags = read_tags("actions/checkout", str(upstream.source), rewrite)
    assert tags["v1.0.0"] == upstream.light


def test_the_pin_check_reads_no_configuration_of_its_process_or_its_folder(
    upstream: Upstream, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neither the variables of the process that runs the check nor the clone that it runs in
    send its read elsewhere (T385)."""
    false = tmp_path / "false"
    real = str(upstream.source / "actions" / "checkout")
    git(tmp_path, "clone", "-q", "--bare", real, str(false))
    git(false, "tag", "-f", "v1.0.0", upstream.untagged)
    clone = tmp_path / "clone"
    clone.mkdir()
    git(clone, "init", "-q")
    git(clone, "config", f"url.{false}.insteadOf", real)
    monkeypatch.chdir(clone)
    for name, value in {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.{false}.insteadOf",
        "GIT_CONFIG_VALUE_0": real,
    }.items():
        monkeypatch.setenv(name, value)
    tags = read_tags("actions/checkout", str(upstream.source), {"PATH": os.environ["PATH"]})
    assert tags["v1.0.0"] == upstream.light


def test_the_pin_check_reads_no_repository_around_its_temporary_folder(
    upstream: Upstream, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Where the temporary folder lies in a repository, git reads none of its configuration
    (TB1 of the threat review of the build, T385)."""
    false = tmp_path / "false"
    real = str(upstream.source / "actions" / "checkout")
    git(tmp_path, "clone", "-q", "--bare", real, str(false))
    git(false, "tag", "-f", "v1.0.0", upstream.untagged)
    around = tmp_path / "around"
    around.mkdir()
    git(around, "init", "-q")
    git(around, "config", f"url.{false}.insteadOf", real)
    inside = around / "temporary"
    inside.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(inside))
    tags = read_tags("actions/checkout", str(upstream.source), {"PATH": os.environ["PATH"]})
    assert tags["v1.0.0"] == upstream.light


def test_the_connection_s_environment_keeps_only_what_a_connection_needs() -> None:
    environ = {
        "PATH": "/bin",
        "HTTPS_PROXY": "http://p:1",
        "https_proxy": "http://p:2",
        "NO_PROXY": "x",
        "SSL_CERT_FILE": "/c",
        "GIT_CONFIG_COUNT": "1",
        "GIT_DIR": "/d",
        "GIT_ASKPASS": "/a",
        "HOME": "/home/person",
        "XDG_CONFIG_HOME": "/x",
    }
    assert connection_environment(environ, "/empty") == {
        "PATH": "/bin",
        "SSL_CERT_FILE": "/c",
        "HTTPS_PROXY": "http://p:1",
        "https_proxy": "http://p:2",
        "NO_PROXY": "x",
        "HOME": "/empty",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CEILING_DIRECTORIES": str(Path("/empty").parent),
    }


def test_a_peeled_tag_wins_over_its_tag_object_whatever_their_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tag_object, commit = "1" * 40, "2" * 40
    for lines in (
        [f"{tag_object}\trefs/tags/v1.0.0", f"{commit}\trefs/tags/v1.0.0^{{}}"],
        [f"{commit}\trefs/tags/v1.0.0^{{}}", f"{tag_object}\trefs/tags/v1.0.0"],
    ):
        listing = "\n".join([*lines, f"{'3' * 40}\trefs/heads/v2.0.0", "junk"]) + "\n"

        def listed(
            *args: object, out: str = listing, **kwargs: object
        ) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess([], 0, out, "")

        monkeypatch.setattr(subprocess, "run", listed)
        assert read_tags("actions/checkout", None, {}) == {"v1.0.0": commit}


def test_each_repository_s_tags_are_read_once(upstream: Upstream) -> None:
    reads: list[str] = []

    def tags_of(repo: str) -> dict[str, str]:
        reads.append(repo)
        return read_tags(repo, str(upstream.source), {})

    text = workflow(
        f"actions/checkout@{upstream.light} # v1.0.0",
        f"actions/checkout@{upstream.annotated} # v1.1.0",
    )
    assert problems_of([("a.yml", text), ("b.yml", text)], tags_of) == (
        [],
        "4 pins of 1 repositories",
    )
    assert reads == ["actions/checkout"]


def test_pins_of_a_repository_that_cannot_be_read_are_named_once(upstream: Upstream) -> None:
    def unreachable(repo: str) -> dict[str, str]:
        raise UnreachableError(f"cannot read the tags of {repo}: down")

    text = workflow(
        f"actions/checkout@{upstream.light} # v1.0.0",
        f"actions/setup-node@{upstream.light} # v1.0.0",
    )
    assert problems_of([("ci.yml", text)], unreachable) == (
        [
            "GitHub could not be reached: cannot read the tags of actions/checkout: down",
            "GitHub could not be reached: cannot read the tags of actions/setup-node: down",
        ],
        "2 pins of 2 repositories",
    )


def test_each_pin_is_named_where_it_stands(upstream: Upstream) -> None:
    pins, _ = pins_in("ci.yml", workflow(f"actions/checkout@{upstream.light} # v1.0.0"))
    assert pins == [Pin("ci.yml:6", "actions/checkout", upstream.light, "v1.0.0")]


# The command, over a repository's workflows.


def repository(tmp_path: Path, upstream: Upstream, *uses: str) -> Path:
    root = tmp_path / "repo"
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / ".github" / "workflows" / "ci.yml").write_text(workflow(*uses), encoding="utf-8")
    (root / ".github" / "workflows" / "notes.txt").write_text("not a workflow\n", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", ".github")
    git(root, "commit", "-q", "-m", "Workflows")
    return root


Run = Callable[..., tuple[int, str, str]]


@pytest.fixture
def run(capsys: pytest.CaptureFixture[str]) -> Run:
    def running(root: Path, *argv: str) -> tuple[int, str, str]:
        status = main(list(argv), {"PATH": os.environ["PATH"]}, root)
        out = capsys.readouterr()
        return status, out.out, out.err

    return running


def test_the_command_passes_the_working_tree_s_pins_and_says_what_it_checked(
    tmp_path: Path, upstream: Upstream, run: Run
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    (root / ".github" / "workflows" / "b.yaml").write_text(
        workflow(f"actions/checkout@{upstream.annotated} # v1.1.0"), encoding="utf-8"
    )
    (root / ".github" / "workflows" / "folder.yml").mkdir()
    assert run(root, "--source", str(upstream.source)) == (
        0,
        "pinned_actions: 2 pins of 1 repositories, each a commit that its comment's release tag"
        " names\n",
        "",
    )


def test_the_command_fails_and_names_each_wrong_pin(
    tmp_path: Path, upstream: Upstream, run: Run
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.untagged} # v1.0.0")
    status, out, err = run(root, "--source", str(upstream.source))
    assert (status, out) == (1, "")
    assert err == (
        f"pinned_actions: ci.yml:6: actions/checkout's tag v1.0.0 names {upstream.light},"
        f" not the pin {upstream.untagged}\n"
    )


def test_the_command_reads_a_commit_s_workflows_from_git_s_objects(
    tmp_path: Path, upstream: Upstream, run: Run
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.untagged} # v1.0.0")
    commit = git(root, "rev-parse", "HEAD")
    good = workflow(f"actions/checkout@{upstream.light} # v1.0.0")
    (root / ".github" / "workflows" / "ci.yml").write_text(good, encoding="utf-8")
    assert run(root, "--source", str(upstream.source))[0] == 0
    status, _, err = run(root, "--commit", commit, "--source", str(upstream.source))
    assert status == 1
    assert "not the pin" in err


def test_a_commit_s_link_and_its_other_files_are_not_read_as_workflows(
    tmp_path: Path, upstream: Upstream
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    (root / ".github" / "workflows" / "link.yml").symlink_to("ci.yml")
    (root / ".github" / "workflows" / "b.yaml").write_text("b\n", encoding="utf-8")
    (root / ".github" / "workflows" / "tab\tname.yml").write_text("t\n", encoding="utf-8")
    (root / ".github" / "workflows" / "sub.yml").mkdir()
    (root / ".github" / "workflows" / "sub.yml" / "x.yml").write_text("s\n", encoding="utf-8")
    git(root, "add", ".github")
    git(root, "commit", "-q", "-m", "A link")
    commit = git(root, "rev-parse", "HEAD")
    assert workflow_files(root, commit) == [
        ("b.yaml", "b\n"),
        ("ci.yml", workflow(f"actions/checkout@{upstream.light} # v1.0.0")),
        ("tab\tname.yml", "t\n"),
    ]


def test_the_command_fails_on_a_commit_that_it_cannot_read(
    tmp_path: Path, upstream: Upstream, run: Run
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    status, out, err = run(root, "--commit", "0" * 40)
    assert (status, out) == (1, "")
    assert err.startswith(f"pinned_actions: cannot list the workflows of {'0' * 40}: ")


def test_the_command_fails_on_a_workflow_that_git_cannot_read(
    tmp_path: Path, upstream: Upstream, run: Run
) -> None:
    """A workflow whose object the clone lacks is no empty one, which would pass unread."""
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    (root / ".github" / "workflows" / "b.yml").write_text(workflow("a/b@main"), encoding="utf-8")
    git(root, "add", ".github")
    git(root, "commit", "-q", "-m", "Another")
    commit = git(root, "rev-parse", "HEAD")
    lost = git(root, "rev-parse", "HEAD:.github/workflows/b.yml")
    (root / ".git" / "objects" / lost[:2] / lost[2:]).unlink()
    status, out, err = run(root, "--commit", commit, "--source", str(upstream.source))
    assert (status, out, err) == (1, "", f"pinned_actions: git cannot give b.yml of {commit}\n")


def test_the_command_fails_on_a_workflow_that_is_not_utf_8(
    tmp_path: Path, upstream: Upstream, run: Run
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    (root / ".github" / "workflows" / "ci.yml").write_bytes(b"\xff\n")
    status, _, err = run(root)
    assert status == 1
    assert err.startswith("pinned_actions: ")


@pytest.mark.parametrize(
    "argv",
    [
        ["--other"],
        ["--commit"],
        ["--source"],
        ["--source", "a", "--source", "b"],
        ["x"],
    ],
)
def test_the_command_takes_only_its_options(tmp_path: Path, argv: list[str], run: Run) -> None:
    assert run(tmp_path, *argv) == (
        2,
        "",
        "pinned_actions: usage: python3 -I scripts/pinned_actions.py [--commit <id>]"
        " [--source <folder>]\n",
    )


def test_the_command_refuses_a_commit_that_is_no_full_id(tmp_path: Path, run: Run) -> None:
    assert run(tmp_path, "--commit", "HEAD") == (
        2,
        "",
        "pinned_actions: --commit is not a full commit ID: 'HEAD'\n",
    )


def test_the_command_reads_its_arguments_and_the_environment_where_none_are_given(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    upstream: Upstream,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.light} # v1.0.0")
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--source", str(upstream.source)])
    monkeypatch.setattr(pinned_actions, "ROOT", root)
    assert main(root=root) == 0
    assert "1 pins of 1 repositories" in capsys.readouterr().out


def test_the_command_runs_as_ci_s_step_runs_it(tmp_path: Path, upstream: Upstream) -> None:
    root = repository(tmp_path, upstream, f"actions/checkout@{upstream.untagged} # v1.0.0")
    copy = root / "scripts" / "pinned_actions.py"
    copy.parent.mkdir()
    copy.write_bytes(SCRIPT.read_bytes())
    done = subprocess.run(
        [sys.executable, "-I", str(copy), "--source", str(upstream.source)],
        capture_output=True,
        text=True,
        check=False,
        env={"PATH": os.environ["PATH"]},
    )
    assert done.returncode == 1, done.stderr
    assert "not the pin" in done.stderr


def test_the_script_s_entry_point_exits_with_main_s_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--other"])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert stopped.value.code == 2
