"""The mutation gate's script: `scripts/mutation_gate.py`, which runs mutmut and decides.

R330 in `project-standards`, design decision 28 of `add-pr-cost-calculator`, DR-334 and DR-335
give what these tests hold. In most of them a stand-in takes the places of mutmut and pytest in
this process, where mutmut can change the gate's own code in its turn. The last ones run the
gate with the real ones, in processes of their own, over a planted project that holds this
repository's settings of mutmut's and its `tests/conftest.py`.
"""

from __future__ import annotations

import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path

import mutation_gate
import pytest
from packaging.markers import Marker
from test_lock import MARKERS
from test_mutation import DESELECTED
from test_repository import ROOT, environment_without
from test_roadmap import isolated_environment
from test_spec_form import planted, tree

A = "scripts/a.py"
MUTANT = "scripts.a.x_one__mutmut_1"
# A project whose settings give mutmut the folder `scripts/`, with one function in it, whose
# code is on its second line, a file beside it that is no Python, and a page.
FILES = {
    "pyproject.toml": (
        '[tool.mutmut]\nsource_paths = ["scripts"]\ntimeout_constant = 1\ntimeout_multiplier = 15\n'
    ),
    "README.md": "A page.\n",
    A: "def one():\n    return 1\n",
    "scripts/b.sh": "echo b\n",
}
RUNS = "mutmut runs over scripts/a.py, which can take minutes"
PASSES = "a test caught each mutant"
# The test that catches a mutant, and what the gate says before one such test runs again.
TEST = "tests/test_a.py::test_one"
AGAIN = "tests that caught a mutant: 1, which run again with no mutant on"


def project(root: Path, files: Mapping[str, str] = FILES) -> Path:
    """A repository of git's at root that tracks these files."""
    tree(root, files)
    for arguments in (["init", "-q"], ["add", "--", *files]):
        subprocess.run(["git", *arguments], cwd=root, check=True, env=isolated_environment(root))
    return root


@dataclass
class StandIn:
    """What takes mutmut's place, and pytest's. As mutmut, it copies the project into `mutants/`,
    writes there what became of each mutant and its line, for each file, and the test that
    caught each, which is TEST unless `caught_by` gives another, or None for no test's name.
    `then` changes that copy as a mutant's test could, and `took` is how many seconds the tests of
    each mutant took. `shows` is called as it shows a mutant's change. As pytest, it ends as
    `ends` gives for the tests that it is given. It keeps what it was asked, by which tests in
    place of all of them, and where pytest ran."""

    results: Mapping[str, Mapping[str, tuple[int | None, int]]]
    status: int = 0
    prints: str = ""
    took: float = 31.25
    shows: Callable[[], object] = lambda: None
    then: Callable[[Path], object] = lambda copy: None
    caught_by: Mapping[str, str | None] = field(default_factory=dict)
    ends: Callable[[Sequence[str]], tuple[int, str]] = lambda tests: (0, "passed\n")
    asked: list[list[str]] = field(default_factory=list)
    named: list[list[str]] = field(default_factory=list)
    ran: list[tuple[list[str], Path]] = field(default_factory=list)

    def __call__(
        self, arguments: Sequence[str], root: Path, tests: Sequence[str]
    ) -> tuple[int, str]:
        self.asked.append([*arguments])
        self.named.append([*tests])
        if arguments[0] == "show":
            self.shows()
            return 0, f"# {arguments[1]}\n-    return 1\n+    return 2\n"
        # Like mutmut's own copy of a file, this fails nothing where the copy is there already,
        # so the assertion does: the gate leaves it only the folder of the tests' names.
        copy = root / "mutants"
        assert [*copy.rglob("*")] == [copy / "caught-by"], "an earlier run's copy is there"
        shutil.copytree(
            root, copy, ignore=shutil.ignore_patterns(".git", "mutants"), dirs_exist_ok=True
        )
        for name, mutants in self.results.items():
            caught = {mutant: TEST for mutant, (status, _) in mutants.items() if status == 1}
            for mutant, test in {**caught, **self.caught_by}.items():
                if test is not None:
                    tree(copy, {f"caught-by/{mutant}": test})
            tree(copy, {f"{name}.meta": written(mutants, self.took)})
        self.then(copy)
        return self.status, self.prints

    def pytest(self, tests: Sequence[str], copy: Path) -> tuple[int, str]:
        self.ran.append(([*tests], copy))
        return self.ends(tests)


def written(mutants: Mapping[str, tuple[int | None, int]], took: float = 1) -> str:
    """What mutmut writes of a file's mutants, each given by its status and its line, and by how
    many seconds its tests took, where mutmut expected half of one, so that its time limit, by
    the settings of FILES, was 22.5."""
    return json.dumps(
        {
            "exit_code_by_key": {name: status for name, (status, _) in mutants.items()},
            "durations_by_key": dict.fromkeys(mutants, took),
            "estimated_durations_by_key": dict.fromkeys(mutants, 0.5),
            "source_span_by_key": {
                name: [line, 4, line, 12] for name, (_, line) in mutants.items()
            },
        }
    )


CAUGHT = {A: {MUTANT: (1, 2)}}
Gate = Callable[..., tuple[int, list[str]]]
# This system, and whether the lock installs mutmut on it, read before a test names another.
SYSTEM = sys.platform
INSTALLED = Marker(MARKERS["mutmut"]).evaluate()


@pytest.fixture(autouse=True)
def on_linux(monkeypatch: pytest.MonkeyPatch) -> None:
    """The gate stops where the lock installs no mutmut, and these tests of it run there too, as
    on a Mac with an Intel processor, but for the ones that run the real mutmut (DR-334). They are
    skipped on Windows, whose Python lacks the lock by which the gate holds a clone (DR-353)."""
    pytest.importorskip("fcntl", reason="Windows has no such lock, and the gate does not run there")
    monkeypatch.setattr(sys, "platform", "linux")


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Gate:
    """The gate's exit status and the lines that it prints, run in this process at a project's
    root with a stand-in for mutmut and pytest."""

    def run(root: Path, stand_in: StandIn, *given: str) -> tuple[int, list[str]]:
        monkeypatch.chdir(root)
        status = mutation_gate.main(given, stand_in, stand_in.pytest)
        printed = capsys.readouterr()
        assert printed.err == ""
        return status, printed.out.splitlines()

    return run


def said(*lines: str) -> list[str]:
    return [f"mutation-gate: {line}" for line in lines]


def run_of(*modules: str) -> list[str]:
    """What the gate asks mutmut to run every mutant of these modules by: the start of the name
    that mutmut gives a function, `x_`, and a method, `x` with the letter U+01C1."""
    return ["run", *(f"{module}.x[_\u01c1]*" for module in modules)]


# --- What became of each mutant -----------------------------------------------------------


def test_the_gate_passes_where_a_test_caught_each_mutant(tmp_path: Path, gate: Gate) -> None:
    stand_in = StandIn(CAUGHT)
    assert gate(project(tmp_path), stand_in) == (
        0,
        said(RUNS, f"mutants of {A}: 1", AGAIN, PASSES),
    )
    assert stand_in.asked == [run_of("scripts.a")]


@pytest.mark.parametrize(
    ("status", "became"),
    [
        (0, "survived the tests that ran over it"),
        (None, "was left unchecked"),
        (2, "was interrupted"),
        (3, "ended with pytest's internal error"),
        (5, "was reached by no test that ran"),
        (33, "was reached by no test that ran"),
        (34, "was skipped"),
        (35, "was found suspicious by mutmut"),
        (37, "was caught by a type check"),
        (-9, "was stopped by signal 9"),
        (-11, "was stopped by signal 11"),
        (-1, "was stopped by signal 1"),
        (4, "ended with 4, a result that the gate does not know"),
        (24, "ended with 24, a result that the gate does not know"),
        (255, "ended with 255, a result that the gate does not know"),
    ],
)
def test_a_mutant_that_no_test_caught_fails_the_gate_which_names_it_and_shows_its_change(
    tmp_path: Path, gate: Gate, status: int | None, became: str
) -> None:
    stand_in = StandIn({A: {MUTANT: (status, 2), "scripts.a.x_one__mutmut_2": (1, 2)}})
    assert gate(project(tmp_path), stand_in) == (
        1,
        [
            *said(RUNS, f"mutants of {A}: 2", AGAIN, f"{MUTANT} {became}"),
            f"# {MUTANT}",
            "-    return 1",
            "+    return 2",
            "",
        ],
    )
    assert stand_in.asked == [run_of("scripts.a"), ["show", MUTANT]]


STOPPED = {A: {MUTANT: (-24, 2)}}


@pytest.mark.parametrize("took", [21.5, 22.5, 32.5])
def test_a_mutant_that_the_time_limit_stopped_is_named_with_it_and_passes(
    tmp_path: Path, gate: Gate, took: float
) -> None:
    """mutmut sends the signal once the limit has passed, by a clock that it read just before the
    one by which it times the mutant's tests, and a busy machine takes a while to end them."""
    assert gate(project(tmp_path), StandIn(STOPPED, took=took)) == (
        0,
        said(
            RUNS,
            f"mutants of {A}: 1",
            f"{MUTANT} was stopped by mutmut's time limit, 22.5 s, after {took} s",
            PASSES,
        ),
    )


def test_a_mutant_that_the_memory_bound_stopped_is_named_and_passes(
    tmp_path: Path, gate: Gate
) -> None:
    stand_in = StandIn(STOPPED, took=2.5, caught_by={f"{MUTANT}.memory": ""})
    assert gate(project(tmp_path), stand_in) == (
        0,
        said(
            RUNS,
            f"mutants of {A}: 1",
            f"{MUTANT} was stopped by the tests' memory bound",
            PASSES,
        ),
    )


@pytest.mark.parametrize("took", [0.5, 21.25, 32.75])
def test_a_mutant_that_the_limits_signal_stopped_too_early_or_too_late_fails_the_gate(
    tmp_path: Path, gate: Gate, took: float
) -> None:
    """mutmut keeps the time limit of a process that has ended, and sends the signal to the one
    that has its number by then, which may run the tests of a mutant that none of them catches.
    And it reads the time from the system's clock, which goes on while the whole run stands
    still. A test that a session of its own failed there is no answer for the mutant."""
    stand_in = StandIn(STOPPED, took=took, caught_by={MUTANT: TEST})
    assert gate(project(tmp_path), stand_in) == (
        1,
        [
            *said(
                RUNS,
                f"mutants of {A}: 1",
                f"{MUTANT} was stopped by the signal of mutmut's time limit, but not as that limit"
                " passed: mutmut can send it to another process than the one that it is meant for,"
                " and counts the time in which the run was paused, or the machine asleep, as time"
                " that the tests took. So no test may have caught this mutant: run the gate again",
            ),
            f"# {MUTANT}",
            "-    return 1",
            "+    return 2",
            "",
        ],
    )


def test_the_changes_of_the_mutants_that_no_test_caught_are_read_all_at_once(
    tmp_path: Path, gate: Gate
) -> None:
    """mutmut starts a Python to show each, and hundreds can wait for a test."""
    names = [f"scripts.a.x_one__mutmut_{number}" for number in (1, 2, 3)]
    together = threading.Barrier(len(names), timeout=10)
    stand_in = StandIn({A: dict.fromkeys(names, (0, 2))}, shows=together.wait)
    status, lines = gate(project(tmp_path), stand_in)
    assert (status, [line for line in lines if " survived " in line]) == (
        1,
        said(*(f"{name} survived the tests that ran over it" for name in names)),
    )


# --- The tests that caught them -----------------------------------------------------------

# Two more mutants and the tests that caught them, the second by a name that holds a space.
THREE = {
    A: {MUTANT: (1, 2), "scripts.a.x_one__mutmut_2": (1, 2), "scripts.a.x_one__mutmut_3": (1, 2)}
}
SECOND = "tests/test_b.py::test_two[a b]"


def test_each_test_that_caught_a_mutant_runs_again_in_the_copy_once_in_each_order(
    tmp_path: Path, gate: Gate, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Twice for each processor, once in the order of their names and once in the reverse."""
    monkeypatch.setattr(mutation_gate, "cpu_count", lambda: 3)
    root = project(tmp_path)
    stand_in = StandIn(THREE, caught_by={MUTANT: SECOND})
    status, lines = gate(root, stand_in)
    assert (status, lines[2:]) == (
        0,
        said("tests that caught a mutant: 2, which run again with no mutant on", PASSES),
    )
    ways = [([TEST, SECOND], root / "mutants"), ([SECOND, TEST], root / "mutants")]
    assert sorted(stand_in.ran) == sorted(ways * 3)


def test_the_tests_run_again_all_at_once(
    tmp_path: Path, gate: Gate, monkeypatch: pytest.MonkeyPatch
) -> None:
    """More of them than the processes that a pool starts by itself, which is 32 at most."""
    monkeypatch.setattr(mutation_gate, "cpu_count", lambda: 17)
    together = threading.Barrier(34, timeout=10)

    def ends(tests: Sequence[str]) -> tuple[int, str]:
        together.wait()
        return 0, ""

    stand_in = StandIn(CAUGHT, ends=ends)
    assert gate(project(tmp_path), stand_in)[0] == 0
    assert len(stand_in.ran) == 34


@pytest.mark.parametrize("ended", [1, 2, 3, 4, 5, -9])
def test_a_test_that_fails_with_no_mutant_on_fails_the_gate_which_shows_pytest_s_words(
    tmp_path: Path, gate: Gate, monkeypatch: pytest.MonkeyPatch, ended: int
) -> None:
    """One that fails only after another here, so that half of the runs show it."""
    monkeypatch.setattr(mutation_gate, "cpu_count", lambda: 2)
    prints = f"FAILED {SECOND}\n1 failed, 1 passed"

    def ends(tests: Sequence[str]) -> tuple[int, str]:
        return (ended, prints) if tests[0] == TEST else (0, "2 passed")

    stand_in = StandIn(THREE, caught_by={MUTANT: SECOND}, ends=ends)
    status, lines = gate(project(tmp_path), stand_in)
    assert (status, lines[3:]) == (
        1,
        [
            "mutation-gate: a test that caught a mutant also fails with no mutant on, in 2 of 4"
            " runs, so what it caught may have survived. What pytest printed in the first of them:",
            f"FAILED {SECOND}",
            "1 failed, 1 passed",
        ],
    )


@pytest.mark.parametrize("test", [None, ""], ids=["no name", "an empty name"])
def test_a_caught_mutant_whose_test_is_not_named_fails_the_gate(
    tmp_path: Path, gate: Gate, test: str | None
) -> None:
    """The gate would run no test again for it, or, given an empty name, every test."""
    stand_in = StandIn(THREE, caught_by={MUTANT: test, "scripts.a.x_one__mutmut_2": SECOND})
    status, lines = gate(project(tmp_path), stand_in)
    assert (status, lines[3:]) == (
        1,
        said(
            f"{MUTANT} was caught by a test that tests/conftest.py did not name, so the gate cannot"
            " tell whether that test also fails with no mutant on"
        ),
    )
    assert {tuple(sorted(tests)) for tests, _ in stand_in.ran} == {(TEST, SECOND)}


@pytest.mark.parametrize("status", [0, 3, 35, -24, None])
def test_no_test_runs_again_where_none_caught_a_mutant_by_failing(
    tmp_path: Path, gate: Gate, status: int | None
) -> None:
    """pytest given no test would run every one. Such a mutant's process can have named one, as a
    session of pytest's own that a test starts does for a test that is meant to fail."""
    stand_in = StandIn({A: {MUTANT: (status, 2)}}, caught_by={MUTANT: TEST})
    lines = gate(project(tmp_path), stand_in)[1]
    assert "run again" not in "\n".join(lines)
    assert stand_in.ran == []


# --- What it prints -----------------------------------------------------------------------


def test_what_the_gate_prints_holds_printable_ascii_alone(tmp_path: Path, gate: Gate) -> None:
    status, lines = gate(project(tmp_path), StandIn({A: {"scripts.a.\u202ex\u01c1": (0, 2)}}))
    assert status == 1
    assert "scripts.a.U+202ExU+01C1 survived the tests that ran over it" in lines[2]
    assert all(line.isascii() and line.isprintable() for line in lines)


def test_the_gate_s_words_reach_the_log_before_mutmut_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A job that is stopped in the middle of a run has said which files it ran."""
    log = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    monkeypatch.chdir(project(tmp_path))
    monkeypatch.setattr(sys, "stdout", log)
    before = []

    def call(arguments: Sequence[str], root: Path, tests: Sequence[str]) -> tuple[int, str]:
        before.append(log.buffer.getvalue())
        return 1, ""

    assert mutation_gate.main([], call) == 1
    assert before == [f"mutation-gate: {RUNS}\n".encode()]


# --- The files that it holds --------------------------------------------------------------

TWO = {**FILES, "scripts/sub/c.py": "def two():\n    return 2\n"}
CAUGHT_TWO = {**CAUGHT, "scripts/sub/c.py": {"scripts.sub.c.x_two__mutmut_1": (1, 2)}}


def test_the_gate_runs_every_python_file_of_the_folders_that_mutmut_changes(
    tmp_path: Path, gate: Gate
) -> None:
    stand_in = StandIn(CAUGHT_TWO)
    status, lines = gate(project(tmp_path, TWO), stand_in)
    assert (status, lines[1:]) == (
        0,
        said(f"mutants of {A}: 1", "mutants of scripts/sub/c.py: 1", AGAIN, PASSES),
    )
    assert stand_in.asked == [run_of("scripts.a", "scripts.sub.c")]


@pytest.mark.parametrize("survivor", CAUGHT_TWO)
def test_a_mutant_that_no_test_caught_in_one_file_fails_the_gate_whichever_file_it_is(
    tmp_path: Path, gate: Gate, survivor: str
) -> None:
    (name,) = CAUGHT_TWO[survivor]
    stand_in = StandIn({**CAUGHT_TWO, survivor: {name: (0, 2)}})
    status, lines = gate(project(tmp_path, TWO), stand_in)
    assert (status, lines[4]) == (1, f"mutation-gate: {name} survived the tests that ran over it")


def test_the_gate_runs_only_the_files_that_it_is_given(tmp_path: Path, gate: Gate) -> None:
    stand_in = StandIn(CAUGHT_TWO)
    status, lines = gate(project(tmp_path, TWO), stand_in, "scripts/sub/c.py")
    assert status == 0
    assert f"mutants of {A}" not in "\n".join(lines)
    assert stand_in.asked == [run_of("scripts.sub.c")]


@pytest.mark.parametrize("given", ["scripts/none.py", "scripts/b.sh", "README.md", "--help"])
def test_a_given_file_that_mutmut_does_not_change_is_refused(
    tmp_path: Path, gate: Gate, given: str
) -> None:
    stand_in = StandIn(CAUGHT)
    assert gate(project(tmp_path), stand_in, A, given) == (
        1,
        said(f"mutmut changes no file {given}"),
    )
    assert stand_in.asked == []


def test_the_gate_fails_where_it_holds_no_file(tmp_path: Path, gate: Gate) -> None:
    files = {path: text for path, text in FILES.items() if path != A}
    stand_in = StandIn({})
    status, lines = gate(project(tmp_path, files), stand_in)
    assert (status, lines[-1]) == (1, "mutation-gate: the gate holds no file")
    assert stand_in.asked == []


# --- The tests that a person names --------------------------------------------------------

OF_A = "tests/test_a.py"
WITH_TESTS = {**FILES, OF_A: "", "tests/test_b.py": "", "tests/conftest.py": ""}


def test_the_gate_has_mutmut_run_the_named_tests_and_a_pass_says_that_they_are_not_all(
    tmp_path: Path, gate: Gate
) -> None:
    stand_in = StandIn(CAUGHT)
    root = project(tmp_path, WITH_TESTS)
    tests = [OF_A, SECOND, "tests/test_b.py::TestThree::test_three"]
    assert gate(root, stand_in, A, "--tests", *tests) == (
        0,
        said(
            RUNS,
            f"mutants of {A}: 1",
            AGAIN,
            f"these tests caught each mutant: {', '.join(tests)}. This pass does not stand in for"
            " CI's gate, which runs every test",
        ),
    )
    assert (stand_in.asked, stand_in.named) == ([run_of("scripts.a")], [tests])
    assert stand_in.ran[:3] == [(["--collect-only", test], root) for test in tests]


def test_a_mutant_that_the_named_tests_miss_fails_the_gate_as_it_does_with_every_test(
    tmp_path: Path, gate: Gate
) -> None:
    missed = StandIn({A: {MUTANT: (0, 2)}}), StandIn({A: {MUTANT: (0, 2)}})
    with_every_test = gate(project(tmp_path, WITH_TESTS), missed[0])
    assert gate(tmp_path, missed[1], A, "--tests", OF_A) == with_every_test
    assert with_every_test[0] == 1
    assert (missed[0].named, missed[1].named) == ([[], []], [[OF_A], []])


NO_SCRIPT = (
    "--tests names tests for no script: give the scripts that you changed before it, since each"
    " fault of the others that only another test catches would be named too"
)
ASKS_FOR_TESTS = (
    "test files, or single tests as tests/test_a.py::test_one, by their paths from the"
    " repository's root, once git tracks the file"
)


def not_run(test: str) -> list[str]:
    """What the gate prints above pytest's words on a named test that it would not run."""
    return said(
        f"pytest does not find {test}, cannot read its file, or leaves it out by the settings in"
        " pyproject.toml:"
    )


@pytest.mark.parametrize(
    ("given", "problem"),
    [
        (["--tests", OF_A], NO_SCRIPT),
        (["--tests"], NO_SCRIPT),
        ([A, "--tests"], f"--tests names no test: give it {ASKS_FOR_TESTS}"),
        *(
            (
                [A, "--tests", OF_A, test],
                f"--tests names {test}, which is in no test file that git tracks: give it"
                f" {ASKS_FOR_TESTS}",
            )
            for test in (
                A,
                "tests/conftest.py",
                "tests/test_new.py",
                "tests/test_new.py::test_one",
                "tests/test_none.py",
                "tests",
                f"./{OF_A}",
                "test_one",
                "--tests",
                "-k",
            )
        ),
    ],
)
def test_named_tests_that_the_gate_cannot_run_stop_it_before_mutmut_runs(
    tmp_path: Path, gate: Gate, given: list[str], problem: str
) -> None:
    root = project(tmp_path, WITH_TESTS)
    # Git does not track this one yet.
    tree(root, {"tests/test_new.py": ""})
    stand_in = StandIn(CAUGHT)
    assert gate(root, stand_in, *given) == (1, said(problem))
    assert stand_in.asked == []


def test_a_named_test_that_pytest_does_not_find_stops_the_gate_before_mutmut_runs(
    tmp_path: Path, gate: Gate
) -> None:
    stand_in = StandIn(
        CAUGHT, ends=lambda tests: (4 * ("::" in tests[-1]), f"ERROR: not found: {tests[-1]}\n")
    )
    status, lines = gate(
        project(tmp_path, WITH_TESTS), stand_in, A, "--tests", OF_A, f"{OF_A}::test_none"
    )
    assert (status, lines) == (
        1,
        [
            *not_run(f"{OF_A}::test_none"),
            f"ERROR: not found: {OF_A}::test_none",
            "",
        ],
    )
    assert stand_in.asked == []


@pytest.mark.parametrize("beside", [[], [OF_A]], ids=["alone", "beside another"])
def test_a_named_test_that_mutmut_s_settings_leave_out_stops_the_gate_before_mutmut_runs(
    tmp_path: Path, gate: Gate, beside: list[str]
) -> None:
    left_out = ["-o", "x=y", "--deselect", SECOND]
    given = f"pytest_add_cli_args = {json.dumps(left_out)}\n"
    files = {**WITH_TESTS, "pyproject.toml": FILES["pyproject.toml"] + given}
    stand_in = StandIn(CAUGHT, ends=lambda tests: (5 * (tests[-1] == SECOND), "1 deselected\n"))
    status, lines = gate(project(tmp_path, files), stand_in, A, "--tests", *beside, SECOND)
    assert (status, lines) == (1, [*not_run(SECOND), "1 deselected", ""])
    named = [*beside, SECOND]
    assert [ran for ran, _ in stand_in.ran] == [
        ["--collect-only", *left_out, test] for test in named
    ]
    assert stand_in.asked == []


# --- Its results --------------------------------------------------------------------------


def test_a_file_with_no_results_fails_the_gate_which_names_it(tmp_path: Path, gate: Gate) -> None:
    assert gate(project(tmp_path, TWO), StandIn(CAUGHT)) == (
        1,
        said(
            "mutmut runs over scripts/a.py, scripts/sub/c.py, which can take minutes",
            f"mutants of {A}: 1",
            AGAIN,
            "mutmut wrote no results for scripts/sub/c.py",
        ),
    )


def test_results_that_hold_no_mutant_pass_for_a_file_with_no_function(
    tmp_path: Path, gate: Gate
) -> None:
    files = {**FILES, "scripts/c.py": "C = 1\n"}
    status, lines = gate(project(tmp_path, files), StandIn({**CAUGHT, "scripts/c.py": {}}))
    assert (status, lines[2:]) == (0, said("mutants of scripts/c.py: 0", AGAIN, PASSES))


C = "scripts/c.py"
RUNS_C = "mutmut runs over scripts/c.py, which can take minutes"


@pytest.mark.parametrize(
    ("source", "problems"),
    [
        ("C = 1\n", []),
        (
            "def two():\n    return len('')\n",
            [
                f"{C}:1: mutmut makes no mutant of two, and its def line gives no reason as"
                " '# pragma: no mutate - REASON'"
            ],
        ),
    ],
    ids=["no function", "a function that mutmut leaves out"],
)
def test_a_file_with_no_mutant_that_is_given_alone_is_judged_as_beside_another(
    tmp_path: Path, gate: Gate, source: str, problems: list[str]
) -> None:
    """mutmut stops with an error there, once it has written that the file has no mutant."""
    stand_in = StandIn({C: {}}, status=1, prints="AssertionError: nothing matches")
    assert gate(project(tmp_path, {**FILES, C: source}), stand_in, C) == (
        1 if problems else 0,
        said(RUNS_C, f"mutants of {C}: 0", *(problems or [PASSES])),
    )


@pytest.mark.parametrize(
    "results",
    [{}, {C: {}}, {C: {}, A: {MUTANT: (None, 2)}}],
    ids=["no results", "none for one file", "a mutant in one file"],
)
def test_mutmut_s_error_fails_the_gate_unless_no_file_that_it_runs_has_a_mutant(
    tmp_path: Path, gate: Gate, results: dict[str, dict[str, tuple[int | None, int]]]
) -> None:
    stand_in = StandIn(results, status=1, prints="planted")
    root = project(tmp_path, {**FILES, C: "C = 1\n"})
    assert gate(root, stand_in, C, A) == (
        1,
        [
            *said(
                "mutmut runs over scripts/c.py, scripts/a.py, which can take minutes",
                "mutmut stopped with 1 before it had results:",
            ),
            "planted",
        ],
    )


def test_the_mutants_of_a_package_s_own_file_run_and_no_other_of_the_package(
    tmp_path: Path, gate: Gate
) -> None:
    """mutmut leaves `.__init__` out of their names."""
    own = "scripts/sub/__init__.py"
    stand_in = StandIn({own: {"scripts.sub.x_two__mutmut_1": (1, 2)}})
    root = project(tmp_path, {**TWO, own: "def two():\n    return 2\n"})
    assert gate(root, stand_in, own)[0] == 0
    assert stand_in.asked == [run_of("scripts.sub")]
    (_, pattern) = stand_in.asked[0]
    names = ["scripts.sub.x_two__mutmut_1", "scripts.sub.x\u01c1Two\u01c1two__mutmut_1"]
    others = ["scripts.sub.c.x_two__mutmut_1", "scripts.a.x_one__mutmut_1"]
    assert [name for name in [*names, *others] if fnmatch(name, pattern)] == names


def test_the_gate_fails_where_mutmut_stops_and_gives_its_words_without_its_progress(
    tmp_path: Path, gate: Gate
) -> None:
    prints = (
        "\r1 Generating mutants\r2 Generating mutants\n\r1 Running stats\r2 Running stats\n"
        "E   assert 1 == 2\nfailed to collect stats"
    )
    assert gate(project(tmp_path), StandIn(CAUGHT, status=1, prints=prints)) == (
        1,
        [
            *said(RUNS, "mutmut stopped with 1 before it had results:"),
            "2 Generating mutants",
            "2 Running stats",
            "E   assert 1 == 2",
            "failed to collect stats",
        ],
    )


# --- Its copy -----------------------------------------------------------------------------


def test_the_gate_removes_an_earlier_run_s_copy_before_mutmut_runs(
    tmp_path: Path, gate: Gate
) -> None:
    root = project(tmp_path)
    tree(root, {"mutants/scripts/a.py.meta": written(CAUGHT[A]), "mutants/tests/test_a.py": ""})
    # The stand-in asserts that no copy is there when it starts.
    assert gate(root, StandIn({A: {MUTANT: (0, 2)}}))[0] == 1


@pytest.mark.parametrize(
    "stand_in",
    [StandIn(CAUGHT), StandIn({A: {MUTANT: (0, 2)}}), StandIn({}), StandIn(CAUGHT, status=1)],
    ids=["passes", "fails", "no results", "mutmut stops"],
)
def test_the_gate_leaves_no_copy_behind(tmp_path: Path, gate: Gate, stand_in: StandIn) -> None:
    root = project(tmp_path)
    gate(root, stand_in)
    assert stand_in.asked
    assert not (root / "mutants").exists()


def test_a_run_that_is_interrupted_leaves_no_copy_behind(tmp_path: Path, gate: Gate) -> None:
    def interrupted(copy: Path) -> None:
        assert copy.is_dir()
        raise KeyboardInterrupt

    root = project(tmp_path)
    with pytest.raises(KeyboardInterrupt):
        gate(root, StandIn(CAUGHT, then=interrupted))
    assert not (root / "mutants").exists()


def test_a_link_in_the_place_of_the_copy_goes_and_what_it_names_stays(
    tmp_path: Path, gate: Gate
) -> None:
    root = project(tmp_path / "project")
    elsewhere = tree(tmp_path / "elsewhere", {"kept.md": "Kept.\n"})
    (root / "mutants").symlink_to(elsewhere)
    assert gate(root, StandIn(CAUGHT))[0] == 0
    assert not (root / "mutants").is_symlink()
    assert (elsewhere / "kept.md").read_text(encoding="utf-8") == "Kept.\n"
    assert [path.name for path in elsewhere.iterdir()] == ["kept.md"]


def test_a_file_in_the_place_of_the_copy_goes(tmp_path: Path, gate: Gate) -> None:
    root = tree(project(tmp_path), {"mutants": "A file.\n"})
    assert gate(root, StandIn(CAUGHT))[0] == 0


def deleted(path: str) -> Callable[[Path], object]:
    return lambda copy: (copy / path).unlink()


def rewritten(path: str) -> Callable[[Path], object]:
    return lambda copy: tree(copy, {path: "Rewritten.\n"})


@pytest.mark.parametrize("then", [rewritten, deleted])
@pytest.mark.parametrize("path", ["README.md", "scripts/b.sh"])
def test_a_tracked_file_that_a_mutant_changed_in_the_copy_fails_the_gate(
    tmp_path: Path, gate: Gate, path: str, then: Callable[[str], Callable[[Path], object]]
) -> None:
    assert gate(project(tmp_path), StandIn(CAUGHT, then=then(path))) == (
        1,
        said(
            RUNS,
            f"mutants of {A}: 1",
            AGAIN,
            f"{path} differs in mutmut's copy from the repository's own: a test or a mutant wrote"
            " there, which can change what every later mutant's tests read, or the repository's own"
            " changed while the gate ran",
        ),
    )


def edited(path: str, text: str | None) -> Callable[[Path], object]:
    """What a person does to a script in their own clone while mutmut runs."""

    def edit(copy: Path) -> None:
        script = copy.parent / path
        if text is None:
            script.unlink()
        else:
            script.write_text(text, encoding="utf-8")

    return edit


@pytest.mark.parametrize("path", CAUGHT_TWO, ids=["the one that it runs", "another"])
@pytest.mark.parametrize(
    "text", ["def one():\n    return 3\n", "def one(:\n", None], ids=["edited", "broken", "removed"]
)
def test_a_script_that_changed_while_the_gate_ran_fails_the_gate(
    tmp_path: Path, gate: Gate, path: str, text: str | None
) -> None:
    stand_in = StandIn(CAUGHT, then=edited(path, text))
    assert gate(project(tmp_path, TWO), stand_in, A) == (
        1,
        said(
            RUNS,
            f"mutants of {A}: 1",
            AGAIN,
            f"{path} changed while the gate ran, so the results are those of another text: run the"
            " gate again",
        ),
    )


@pytest.mark.parametrize("path", [A, "notes.md"], ids=["mutmut rewrites it", "git tracks it not"])
def test_a_file_that_mutmut_changes_or_that_git_does_not_track_may_differ_in_the_copy(
    tmp_path: Path, gate: Gate, path: str
) -> None:
    root = tree(project(tmp_path), {"notes.md": "Notes.\n"})
    assert gate(root, StandIn(CAUGHT, then=rewritten(path)))[0] == 0


# --- The functions that mutmut leaves out -------------------------------------------------

ONE = "def one():\n    return 1\n"
TWO_FUNCTIONS = ONE + "def two():\n    return 2\n"
NESTED = "def outer():\n    def inner():\n        return 1\n    return inner() + 1\n"
REASON = "  # pragma: no mutate - why"


@pytest.mark.parametrize(
    ("source", "lines", "left_out"),
    [
        (ONE, [], [(1, "one")]),
        (ONE, [1], []),
        (ONE, [2], []),
        (ONE, [3], [(1, "one")]),
        (TWO_FUNCTIONS, [], [(1, "one"), (3, "two")]),
        (TWO_FUNCTIONS, [2], [(3, "two")]),
        (TWO_FUNCTIONS, [3], [(1, "one")]),
        (TWO_FUNCTIONS, [2, 4], []),
        ("async " + ONE, [], [(1, "one")]),
        ("@cache\n" + ONE, [1], [(2, "one")]),
        ("class A:\n    def one(self):\n        return 1\n", [1], [(2, "one")]),
        ("if A:\n    def one():\n        return 1\n", [1], [(2, "one")]),
        ("A = 1\n", [], []),
        # A function inside another is named where the other has a mutant, and not where the
        # other is named, or gives its reason, for all that it holds.
        (NESTED, [4], [(2, "inner")]),
        (NESTED, [3], []),
        (NESTED, [], [(1, "outer")]),
        (NESTED.replace("outer():", f"outer():{REASON}"), [], []),
        (NESTED.replace("inner():\n", f"inner():{REASON}\n"), [4], []),
        (ONE.replace(":", f":{REASON}"), [], []),
        (ONE.replace(":", ":  # pragma: no mutate"), [], [(1, "one")]),
        (ONE.replace(":", ":  # pragma: no mutate - "), [], [(1, "one")]),
        (ONE.replace(" 1", f" 1{REASON}"), [], [(1, "one")]),
        ("A = 1" + REASON + "\n" + ONE, [], [(2, "one")]),
    ],
)
def test_the_functions_on_whose_lines_mutmut_made_no_mutant_are_found(
    source: str, lines: list[int], left_out: list[tuple[int, str]]
) -> None:
    assert mutation_gate.untouched(source, lines) == left_out


def test_a_function_that_mutmut_left_out_with_no_reason_fails_the_gate(
    tmp_path: Path, gate: Gate
) -> None:
    files = {**FILES, A: "def one():\n    return 1\n\n\ndef two():\n    return len('')\n"}
    assert gate(project(tmp_path, files), StandIn(CAUGHT)) == (
        1,
        said(
            RUNS,
            f"mutants of {A}: 1",
            AGAIN,
            f"{A}:5: mutmut makes no mutant of two, and its def line gives no reason as"
            " '# pragma: no mutate - REASON'",
        ),
    )


# --- Where it runs ------------------------------------------------------------------------

SYSTEMS = [
    ("linux", "x86_64", True),
    ("linux", "aarch64", True),
    ("darwin", "arm64", True),
    ("darwin", "x86_64", False),
    ("win32", "AMD64", False),
    ("win32", "arm64", False),
]


@pytest.mark.parametrize(("system", "machine", "runs"), SYSTEMS)
def test_the_gate_runs_where_the_lock_installs_mutmut(
    tmp_path: Path,
    gate: Gate,
    monkeypatch: pytest.MonkeyPatch,
    system: str,
    machine: str,
    runs: bool,
) -> None:
    marker = Marker(MARKERS["mutmut"])
    assert marker.evaluate({"sys_platform": system, "platform_machine": machine}) is runs
    root = project(tmp_path)
    monkeypatch.setattr(sys, "platform", system)
    monkeypatch.setattr(platform, "machine", lambda: machine)
    stand_in = StandIn(CAUGHT)
    status, lines = gate(root, stand_in)
    if runs:
        assert (status, lines[-1]) == (0, f"mutation-gate: {PASSES}")
    else:
        assert (status, lines) == (1, said(mutation_gate.NOT_HERE))
        assert stand_in.asked == []


def run_elsewhere(elsewhere: str, *tests: Callable[..., None]) -> str:
    """What pytest prints of these tests of this file, in a Python that these lines change first."""
    code = (
        f"{elsewhere}\n"
        "import sys, pytest\n"
        "sys.exit(pytest.main(['-p', 'no:cacheprovider', '--color=no', *sys.argv[1:]]))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, *(f"{__file__}::{test.__name__}" for test in tests)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return done.stdout + done.stderr


def test_the_tests_of_the_gate_run_where_the_lock_installs_no_mutmut() -> None:
    """As on a Mac with an Intel processor, where only the tests that run the real mutmut are
    skipped (DR-334)."""
    # Two of Python's own modules load what they need by the system's name, so they do so first.
    mac = (
        "import platform, sys, sysconfig, urllib.request\n"
        "sysconfig.get_config_vars()\n"
        "sys.platform = 'darwin'\n"
        "platform.machine = lambda: 'x86_64'"
    )
    assert "3 passed, 1 skipped" in run_elsewhere(
        mac,
        test_the_gate_passes_where_a_test_caught_each_mutant,
        test_the_gate_s_words_reach_the_log_before_mutmut_runs,
        test_the_gate_reads_the_repository_that_it_is_given_wherever_it_runs,
        test_the_gate_passes_once_a_test_checks_what_the_function_returns,
    )


def test_the_tests_of_the_gate_are_skipped_where_python_has_no_lock_for_a_clone() -> None:
    """As on Windows, where the gate does not run (DR-353)."""
    assert "3 skipped" in run_elsewhere(
        "import sys\nsys.modules['fcntl'] = None",
        test_the_gate_passes_where_a_test_caught_each_mutant,
        test_the_gate_s_words_reach_the_log_before_mutmut_runs,
        test_a_run_is_refused_while_another_uses_the_clone_and_leaves_the_other_s_copy,
    )


def test_the_gate_says_that_it_does_not_run_on_windows_whose_python_has_no_fcntl(
    tmp_path: Path,
) -> None:
    code = (
        "import sys\n"
        "sys.modules['fcntl'] = None\n"
        "import mutation_gate\n"
        "sys.platform = 'win32'\n"
        "sys.exit(mutation_gate.main([]))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=project(tmp_path),
        env={**os.environ, "PYTHONPATH": str(ROOT / "scripts")},
        capture_output=True,
        text=True,
    )
    assert (done.returncode, done.stdout.splitlines(), done.stderr) == (
        1,
        said(mutation_gate.NOT_HERE),
        "",
    )


def test_the_gate_says_why_it_does_not_run_somewhere_and_what_to_do() -> None:
    assert "does not run on Windows or on a Mac with an Intel processor" in mutation_gate.NOT_HERE
    assert "the lock installs no mutmut there" in mutation_gate.NOT_HERE
    assert "CI runs it on Linux" in mutation_gate.NOT_HERE
    assert "do not install mutmut another way" in mutation_gate.NOT_HERE


def test_the_gate_says_that_the_lock_installs_mutmut_where_none_stands_beside_this_python(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(project(tmp_path / "project"))
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python"))
    assert mutation_gate.main([]) == 1
    printed = capsys.readouterr()
    assert (printed.out.splitlines(), printed.err) == (
        said(RUNS, mutation_gate.NOT_INSTALLED),
        "",
    )
    assert "--require-hashes --only-binary :all: -r requirements-dev.txt" in printed.out
    assert "do not install mutmut another way" in printed.out


@pytest.mark.parametrize("dot_git", ["gitdir: elsewhere/.git/worktrees/a\n", None])
def test_the_gate_refuses_a_linked_worktree_and_a_folder_that_is_no_repository_s_root(
    tmp_path: Path, gate: Gate, dot_git: str | None
) -> None:
    root = tree(tmp_path, FILES if dot_git is None else {**FILES, ".git": dot_git})
    stand_in = StandIn(CAUGHT)
    assert gate(root, stand_in) == (
        1,
        said(
            "the gate runs at the root of a clone alone, where .git is a folder: in a linked"
            " worktree, mutmut's copy of .git would share the worktree's index and branch"
        ),
    )
    assert stand_in.asked == []


def test_the_gate_fails_before_mutmut_runs_where_git_cannot_list_its_files(
    tmp_path: Path, gate: Gate
) -> None:
    root = tree(tmp_path, {**FILES, ".git/HEAD": "nothing\n"})
    stand_in = StandIn(CAUGHT)
    status, lines = gate(root, stand_in)
    assert (status, len(lines)) == (1, 1)
    assert lines[0].startswith("mutation-gate: git ls-files failed: ")
    assert stand_in.asked == []


@contextmanager
def held(root: Path) -> Iterator[None]:
    """Hold a clone by the lock that others can share, or raise BlockingIOError where a run of the
    gate holds it. The gate's own lock keeps out this one too, and so another run of the gate."""
    fcntl = pytest.importorskip("fcntl")
    clone = os.open(root / ".git", os.O_RDONLY)
    try:
        fcntl.flock(clone, fcntl.LOCK_SH | fcntl.LOCK_NB)
        yield
    finally:
        os.close(clone)


def test_a_run_is_refused_while_another_uses_the_clone_and_leaves_the_other_s_copy(
    tmp_path: Path, gate: Gate
) -> None:
    root = tree(project(tmp_path), {"mutants/README.md": "The other's.\n"})
    stand_in = StandIn(CAUGHT)
    with held(root):
        assert gate(root, stand_in) == (
            1,
            said(
                "another run of the gate uses this clone, and each would remove the other's copy,"
                " mutants/: run it again once the other has ended, with every script that you"
                " changed in one command"
            ),
        )
    assert stand_in.asked == []
    assert (root / "mutants" / "README.md").read_text(encoding="utf-8") == "The other's.\n"


def test_a_run_holds_the_clone_until_it_ends_and_no_longer(tmp_path: Path, gate: Gate) -> None:
    root = project(tmp_path)
    refused = []

    def another(_: object) -> tuple[int, str]:
        with pytest.raises(BlockingIOError), held(root):
            pass
        refused.append(True)
        return 0, ""

    stand_in = StandIn(CAUGHT, then=another, ends=another)
    for _ in range(2):
        assert gate(root, stand_in)[0] == 0
    assert len(refused) == 2 + len(stand_in.ran) > 2
    with held(root):
        pass


def test_a_run_that_a_signal_stops_leaves_the_clone_free_for_the_next(tmp_path: Path) -> None:
    root = project(tmp_path)
    code = (
        "import sys, time\n"
        "import mutation_gate\n\n\n"
        "def call(arguments, root, tests):\n"
        "    print('mutmut runs', flush=True)\n"
        "    time.sleep(60)\n\n\n"
        "sys.platform = 'linux'\n"
        "mutation_gate.main([], call)\n"
    )
    with subprocess.Popen(
        [sys.executable, "-c", code],
        cwd=root,
        env={**os.environ, "PYTHONPATH": str(ROOT / "scripts")},
        stdout=subprocess.PIPE,
    ) as run:
        assert run.stdout is not None
        assert b"mutmut runs\n" in run.stdout
        with pytest.raises(BlockingIOError), held(root):
            pass
        run.kill()
    with held(root):
        pass


def test_an_error_of_the_lock_s_kind_while_the_gate_runs_is_not_taken_for_another_run(
    tmp_path: Path, gate: Gate
) -> None:
    """Python raises it too where the system starts no further process."""

    def full(_: Path) -> None:
        raise BlockingIOError("planted")

    root = project(tmp_path)
    with pytest.raises(BlockingIOError, match="planted"):
        gate(root, StandIn(CAUGHT, then=full))
    with held(root):
        pass


def test_the_gate_reads_the_repository_that_it_is_given_wherever_it_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = project(tmp_path / "repository")
    monkeypatch.chdir(tmp_path)
    stand_in = StandIn({A: {MUTANT: (0, 2)}})
    asked_at = []

    def call(arguments: Sequence[str], at: Path, tests: Sequence[str]) -> tuple[int, str]:
        asked_at.append(at)
        return stand_in(arguments, at, tests)

    (problem,) = mutation_gate.gate(root, [], [], call, stand_in.pytest)
    assert problem.startswith(f"{MUTANT} survived the tests that ran over it\n")
    assert asked_at == [root, root]


def test_mutmut_is_the_one_beside_this_python_and_gives_all_that_it_printed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = '#!/bin/sh\npwd\necho "$@" >&2\nprintf "\\377"\nexit 3\n'
    tree(tmp_path, {"bin/mutmut": script, "root/kept.md": "Kept.\n"})
    (tmp_path / "bin" / "mutmut").chmod(0o755)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bin" / "python"))
    assert mutation_gate.mutmut(["show", "a b"], tmp_path / "root") == (
        3,
        f"{(tmp_path / 'root').resolve()}\nshow a b\n\ufffd",
    )


def test_mutmut_starts_with_named_tests_in_this_python_which_imports_nothing_from_the_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Python imports from the current folder first where it runs a text, unless `-P` stands
    before it, and from the program's own folder where it runs a program such as mutmut."""
    python = '#!/bin/sh\nprintf "%s|" "$(pwd -P)" "$@"\nexit 3\n'
    tree(tmp_path, {"bin/python": python, "bin/mutmut": "", "root/kept.md": "Kept.\n"})
    (tmp_path / "bin" / "python").chmod(0o755)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bin" / "python"))
    tests = [OF_A, SECOND]
    root = tmp_path.resolve() / "root"
    status, printed = mutation_gate.mutmut(["run", "a b"], root, tests)
    assert (status, printed.split("|")) == (
        3,
        [str(root), "-P", "-c", mutation_gate.NAMED, json.dumps(tests), "run", "a b", ""],
    )


def test_what_mutmut_runs_finds_a_program_beside_this_python_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """In mutmut's copy each script imports mutmut, so a test that starts one as `python3` needs
    this environment's, also where nobody activated the environment."""
    tree(tmp_path, {"bin/mutmut": '#!/bin/sh\necho "$PATH"\n'})
    (tmp_path / "bin" / "mutmut").chmod(0o755)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bin" / "python"))
    monkeypatch.setenv("PATH", f"/usr/bin{os.pathsep}/bin")
    assert mutation_gate.mutmut(["run"], tmp_path) == (
        0,
        os.pathsep.join([str(tmp_path / "bin"), "/usr/bin", "/bin"]) + "\n",
    )


def test_mutmut_runs_with_a_temporary_folder_of_its_own_that_goes_when_it_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    script = '#!/bin/sh\necho "$PYTEST_DEBUG_TEMPROOT $KEPT"\ntouch "$PYTEST_DEBUG_TEMPROOT/left"\n'
    tree(tmp_path, {"bin/mutmut": script, "a person's/pytest-of-a/pytest-0/kept": ""})
    (tmp_path / "bin" / "mutmut").chmod(0o755)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "bin" / "python"))
    monkeypatch.setenv("PYTEST_DEBUG_TEMPROOT", str(tmp_path / "a person's"))
    monkeypatch.setenv("KEPT", "kept")
    folders = []
    for _ in range(2):
        status, printed = mutation_gate.mutmut(["run"], tmp_path)
        given, kept = printed.rstrip("\n").rsplit(" ", 1)
        assert (status, kept) == (0, "kept")
        folders.append(Path(given))
    assert folders[0] != folders[1]
    for folder in folders:
        assert folder.is_absolute() and not folder.is_relative_to(tmp_path)
        assert not folder.exists()
    assert (tmp_path / "a person's/pytest-of-a/pytest-0/kept").is_file()


def test_pytest_runs_the_tests_that_it_is_given_as_a_mutant_s_process_does_with_no_mutant_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    says = (
        "import os\nfrom pathlib import Path\n\n\n"
        "def test_says(tmp_path):\n"
        "    given = [os.environ[name] for name in ('MUTANT_UNDER_TEST', 'KEPT')]\n"
        "    print(given[0], Path.cwd(), tmp_path, given[1], sep='|')\n"
        "    assert False\n\n\n"
        "def test_passes():\n    pass\n\n\n"
        "def test_is_not_run():\n    raise SystemExit(9)\n"
    )
    root = tree(tmp_path / "copy", {"tests/test_says.py": says})
    monkeypatch.setenv("KEPT", "kept")
    failed = mutation_gate.pytest(
        ["tests/test_says.py::test_says", "tests/test_says.py::test_passes"], root
    )
    # Without colour, whatever the surroundings ask for, since the gate writes it to a log.
    assert "\x1b" not in failed[1], failed[1]
    assert (failed[0], "1 failed, 1 passed" in failed[1]) == (1, True), failed[1]
    (words,) = [line.split("|") for line in failed[1].splitlines() if line.endswith("|kept")]
    assert words[:2] == ["none__mutmut_0", str(root.resolve())]
    assert not Path(words[2]).is_relative_to(tmp_path) and not Path(words[2]).exists()
    assert sorted(path.name for path in root.iterdir()) == ["tests"]
    status, prints = mutation_gate.pytest(["tests/test_says.py::test_passes"], root)
    assert (status, "1 passed" in prints) == (0, True), prints


# --- With the real mutmut -----------------------------------------------------------------

PLANTED = "scripts/planted.py"
SCRIPT = """\
import functools


def raised(number):
    return number + 1


def lowered(number):
    return number - 1


@functools.cache
def kept(number):
    return number * 2
"""
WEAK = """\
import planted


def test_raised_runs():
    planted.raised(1)


def test_lowered():
    assert planted.lowered(3) == 2


def test_kept():
    assert planted.kept(2) == 4
"""
STRONG = planted(WEAK, "    planted.raised(1)\n", "    assert planted.raised(1) == 2\n")
MARKED = planted(
    SCRIPT, "def kept(number):\n", "def kept(number):  # pragma: no mutate - a cache holds it\n"
)


def planted_project(root: Path, files: Mapping[str, str]) -> Path:
    """A project that holds this repository's `pyproject.toml` and `tests/conftest.py`, a script
    and its test, and these files."""
    own = {
        path: (ROOT / path).read_text(encoding="utf-8")
        for path in ("pyproject.toml", "tests/conftest.py")
    }
    return project(root, {**own, PLANTED: SCRIPT, "tests/test_planted.py": WEAK, **files})


def where_mutmut_is_installed() -> None:
    """Skip a test that runs the real mutmut where the lock installs none."""
    if not INSTALLED:
        pytest.skip(mutation_gate.NOT_HERE)


def real_gate(root: Path, *files: str) -> tuple[int, str]:
    """The gate's exit status and what it printed, in a process of its own with the mutmut that
    is installed beside this Python, started by that Python's path alone, as where nobody
    activated the environment: `python3` is another one here, which has no mutmut."""
    where_mutmut_is_installed()
    tree(root, {"system/python3": "#!/bin/sh\nexit 1\n"})
    (root / "system" / "python3").chmod(0o755)
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "mutation_gate.py"), *files],
        cwd=root,
        # A person's own options of pytest would change its words, which the gate prints.
        env={
            **environment_without("PYTEST"),
            "PATH": f"{root / 'system'}{os.pathsep}{os.environ['PATH']}",
        },
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert done.stderr == ""
    assert not (root / "mutants").exists()
    return done.returncode, done.stdout


def test_the_gate_fails_on_a_planted_surviving_mutant_whatever_an_earlier_run_left(
    tmp_path: Path,
) -> None:
    root = planted_project(tmp_path, {})
    # What an earlier run left: results that give each mutant as caught, and a test, since
    # deleted, that catches them.
    names = [f"scripts.planted.x_raised__mutmut_{number}" for number in (1, 2)]
    tree(
        root,
        {
            f"mutants/{PLANTED}.meta": written(dict.fromkeys(names, (1, 5))),
            "mutants/tests/test_earlier.py": STRONG,
        },
    )
    status, printed = real_gate(root)
    assert status == 1, printed
    for name, change in zip(names, ("number - 1", "number + 2"), strict=True):
        assert f"mutation-gate: {name} survived the tests that ran over it\n" in printed
        assert f"-    return number + 1\n+    return {change}\n" in printed
    assert "x_lowered" not in printed
    assert f"{PLANTED}:13: mutmut makes no mutant of kept" in printed


def test_the_gate_passes_once_a_test_checks_what_the_function_returns(tmp_path: Path) -> None:
    """Another starts the script as `python3`, and one checks a package's own file, whose mutants
    mutmut names by the package alone."""
    starts = (
        "\n\ndef test_starts():\n"
        "    subprocess.run(['python3', 'scripts/planted.py'], check=True)\n"
    )
    tests = planted(STRONG, "import planted\n", "import subprocess\n\nimport planted\n") + starts
    root = planted_project(
        tmp_path,
        {
            PLANTED: MARKED,
            "tests/test_planted.py": tests,
            "scripts/package/__init__.py": "def two():\n    return 2\n",
            "tests/test_package.py": (
                "from scripts import package\n\n\ndef test_two():\n    assert package.two() == 2\n"
            ),
        },
    )
    status, printed = real_gate(root)
    assert status == 0, printed
    assert "mutation-gate: mutants of scripts/package/__init__.py: 1\n" in printed
    assert printed.endswith(f"mutation-gate: {PASSES}\n")


# A test that fails wherever it runs, so that mutmut stops before its first mutant where it runs
# every test, and that would catch each mutant of `raised`.
FAILS = "import planted\n\n\ndef test_fails():\n    assert planted.raised(1) == 0\n"


def test_the_named_tests_run_alone_and_a_fault_that_they_miss_fails_the_gate(
    tmp_path: Path,
) -> None:
    root = planted_project(tmp_path, {PLANTED: MARKED, "tests/test_fails.py": FAILS})
    status, printed = real_gate(root, PLANTED)
    assert (status, "before it had results:\n" in printed) == (1, True), printed
    status, printed = real_gate(root, PLANTED, "--tests", "tests/test_planted.py")
    assert (status, "before it had results:\n" in printed) == (1, False), printed
    for number in (1, 2):
        name = f"scripts.planted.x_raised__mutmut_{number}"
        assert f"mutation-gate: {name} survived the tests that ran over it\n" in printed
    assert "x_lowered" not in printed


def test_single_tests_that_catch_each_fault_pass_the_gate_which_names_them(
    tmp_path: Path,
) -> None:
    root = planted_project(
        tmp_path,
        {PLANTED: MARKED, "tests/test_planted.py": STRONG, "tests/test_fails.py": FAILS},
    )
    tests = [f"tests/test_planted.py::{name}" for name in ("test_raised_runs", "test_lowered")]
    status, printed = real_gate(root, PLANTED, "--tests", *tests)
    assert status == 0, printed
    assert printed.endswith(
        f"mutation-gate: these tests caught each mutant: {', '.join(tests)}. This pass does not"
        " stand in for CI's gate, which runs every test\n"
    )


# A test that this repository's settings leave out of mutmut's run.
LEFT_OUT = next(iter(DESELECTED))


@pytest.mark.parametrize(
    ("test", "words"),
    [
        ("tests/test_planted.py::test_none", r"^ERROR: not found: .*/test_planted\.py::test_none$"),
        ("tests/test_broken.py", r"^E +SyntaxError: "),
        (LEFT_OUT, r"^no tests collected \(1 deselected\) in "),
    ],
    ids=["not in its file", "in a file that pytest cannot read", "left out by the settings"],
)
def test_a_named_test_that_pytest_does_not_run_stops_the_gate_with_pytest_s_words(
    tmp_path: Path, test: str, words: str
) -> None:
    file, name = LEFT_OUT.split("::")
    files = {file: f"def {name}():\n    pass\n", "tests/test_broken.py": "def test_a(:\n"}
    root = planted_project(tmp_path, {PLANTED: MARKED, **files})
    status, printed = real_gate(root, PLANTED, "--tests", "tests/test_planted.py", test)
    assert (status, printed.splitlines()[0]) == (1, *not_run(test))
    assert re.search(words, printed, re.M), printed
    assert "mutmut" not in printed


def test_a_script_with_no_function_passes_though_it_alone_is_given(tmp_path: Path) -> None:
    root = planted_project(tmp_path, {"scripts/constant.py": "ONE = 1\n"})
    assert real_gate(root, "scripts/constant.py") == (
        0,
        "mutation-gate: mutmut runs over scripts/constant.py, which can take minutes\n"
        "mutation-gate: mutants of scripts/constant.py: 0\n"
        f"mutation-gate: {PASSES}\n",
    )


def test_the_gate_tells_the_limits_that_stopped_a_mutant_from_the_same_signal_sent_early(
    tmp_path: Path,
) -> None:
    """Of three functions with one mutant each, the tests of two never end where it is on, and the
    test of the third sends its own process the signal, as mutmut can by mistake."""
    if SYSTEM != "linux":
        pytest.skip("the memory bound reads /proc, which Linux alone has (DR-336)")
    names = ("takes_memory", "takes_time", "is_stopped")
    script = "\n\n".join(f"def {name}(given):\n    return not given\n" for name in names)
    tests = (
        "import os\nimport signal\n\nimport planted\n\n\n"
        "def test_takes_memory():\n    held = []\n"
        "    while not planted.takes_memory(False):\n        held.append(bytes(100))\n\n\n"
        "def test_takes_time():\n    while not planted.takes_time(False):\n        pass\n\n\n"
        "def test_is_stopped():\n    if not planted.is_stopped(False):\n"
        "        os.kill(os.getpid(), signal.SIGXCPU)\n"
    )
    lower = {
        "pyproject.toml": ("timeout_multiplier = 15\n", "timeout_multiplier = 5\n"),
        "tests/conftest.py": ("MEMORY_BOUND = 2 * 1024**3\n", "MEMORY_BOUND = 64 * 1024**2\n"),
    }
    limits = {
        path: planted((ROOT / path).read_text(encoding="utf-8"), *change)
        for path, change in lower.items()
    }
    root = planted_project(tmp_path, {**limits, PLANTED: script, "tests/test_planted.py": tests})
    status, printed = real_gate(root)
    assert status == 1, printed
    memory, time, signalled = (f"scripts.planted.x_{name}__mutmut_1" for name in names)
    assert f"mutation-gate: {memory} was stopped by the tests' memory bound\n" in printed
    assert f"mutation-gate: {time} was stopped by mutmut's time limit, " in printed
    assert f"mutation-gate: {signalled} {mutation_gate.BECAME[-24]}\n" in printed
    assert printed.count("+    return given\n") == 1


def test_a_test_that_fails_in_each_mutant_s_process_whatever_the_mutant_fails_the_gate(
    tmp_path: Path,
) -> None:
    """It passes where mutmut runs the tests before its first mutant, and is the only test that
    fails on the mutants of a function whose own test checks nothing."""
    by_itself = (
        "\n\ndef test_that_fails_by_itself():\n"
        "    planted.raised(1)\n"
        "    assert '__mutmut_' not in os.environ['MUTANT_UNDER_TEST']\n"
    )
    tests = planted(WEAK, "import planted\n", "import os\n\nimport planted\n") + by_itself
    root = planted_project(tmp_path, {PLANTED: MARKED, "tests/test_planted.py": tests})
    status, printed = real_gate(root)
    assert status == 1, printed
    assert "survived the tests that ran over it" not in printed
    assert "a test that caught a mutant also fails with no mutant on, in " in printed
    assert "FAILED tests/test_planted.py::test_that_fails_by_itself - " in printed


def test_an_internal_error_of_pytest_s_in_a_mutant_s_process_alone_fails_the_gate(
    tmp_path: Path,
) -> None:
    own = (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    fault = (
        "\n\ndef pytest_collection_modifyitems() -> None:\n"
        "    if '__mutmut_' in os.environ.get('MUTANT_UNDER_TEST', ''):\n"
        "        raise RuntimeError('planted')\n"
    )
    root = planted_project(
        tmp_path, {"tests/conftest.py": own + fault, "tests/test_planted.py": STRONG}
    )
    status, printed = real_gate(root)
    assert status == 1, printed
    assert "x_lowered__mutmut_1 ended with pytest's internal error\n" in printed
