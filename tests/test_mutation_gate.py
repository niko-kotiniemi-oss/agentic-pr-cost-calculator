"""The mutation gate's script: `scripts/mutation_gate.py`, which runs mutmut and decides.

R330 in `project-standards`, design decision 28 of `add-pr-cost-calculator`, DR-334 and DR-335
give what these tests hold. In most of them a stand-in takes mutmut's place in this process,
where mutmut can change the gate's own code in its turn. The last ones run the gate with the
real mutmut, in processes of their own, over a planted project that holds this repository's
settings of mutmut's and its `tests/conftest.py`.
"""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import mutation_gate
import pytest
from packaging.markers import Marker
from test_lock import MARKERS
from test_repository import ROOT
from test_roadmap import isolated_environment
from test_spec_form import planted, tree

A = "scripts/a.py"
MUTANT = "scripts.a.x_one__mutmut_1"
# A project whose settings give mutmut the folder `scripts/`, with one function in it, whose
# code is on its second line, a file beside it that is no Python, and a page.
FILES = {
    "pyproject.toml": '[tool.mutmut]\nsource_paths = ["scripts"]\n',
    "README.md": "A page.\n",
    A: "def one():\n    return 1\n",
    "scripts/b.sh": "echo b\n",
}
RUNS = "mutmut runs over scripts/a.py, which can take minutes"
PASSES = "a test caught each mutant"


def project(root: Path, files: Mapping[str, str] = FILES) -> Path:
    """A repository of git's at root that tracks these files."""
    tree(root, files)
    for arguments in (["init", "-q"], ["add", "--", *files]):
        subprocess.run(["git", *arguments], cwd=root, check=True, env=isolated_environment(root))
    return root


@dataclass
class StandIn:
    """What takes mutmut's place: it copies the project into `mutants/` as mutmut does, writes
    there what became of each mutant and its line, for each file, and keeps what it was asked.
    `then` changes that copy as a mutant's test could."""

    results: Mapping[str, Mapping[str, tuple[int | None, int]]]
    status: int = 0
    prints: str = ""
    then: Callable[[Path], object] = lambda copy: None
    asked: list[list[str]] = field(default_factory=list)

    def __call__(self, arguments: Sequence[str], root: Path) -> tuple[int, str]:
        self.asked.append([*arguments])
        if arguments[0] == "show":
            return 0, f"# {arguments[1]}\n-    return 1\n+    return 2\n"
        # Like mutmut's own copy of a file, this fails nothing where the copy is there already,
        # so the assertion does.
        copy = root / "mutants"
        assert not copy.exists(), "an earlier run's copy is there"
        shutil.copytree(root, copy, ignore=shutil.ignore_patterns(".git"))
        for name, mutants in self.results.items():
            tree(copy, {f"{name}.meta": written(mutants)})
        self.then(copy)
        return self.status, self.prints


def written(mutants: Mapping[str, tuple[int | None, int]]) -> str:
    """What mutmut writes of a file's mutants, each given by its status and its line: 31.25
    seconds for the tests of each, where it expected 0.5."""
    return json.dumps(
        {
            "exit_code_by_key": {name: status for name, (status, _) in mutants.items()},
            "durations_by_key": dict.fromkeys(mutants, 31.25),
            "estimated_durations_by_key": dict.fromkeys(mutants, 0.5),
            "source_span_by_key": {
                name: [line, 4, line, 12] for name, (_, line) in mutants.items()
            },
        }
    )


CAUGHT = {A: {MUTANT: (1, 2)}}
Gate = Callable[..., tuple[int, list[str]]]


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Gate:
    """The gate's exit status and the lines that it prints, run in this process at a project's
    root with a stand-in for mutmut."""

    def run(root: Path, stand_in: StandIn, *files: str) -> tuple[int, list[str]]:
        monkeypatch.chdir(root)
        status = mutation_gate.main(files, stand_in)
        printed = capsys.readouterr()
        assert printed.err == ""
        return status, printed.out.splitlines()

    return run


def said(*lines: str) -> list[str]:
    return [f"mutation-gate: {line}" for line in lines]


# --- What became of each mutant -----------------------------------------------------------


def test_the_gate_passes_where_a_test_caught_each_mutant(tmp_path: Path, gate: Gate) -> None:
    stand_in = StandIn(CAUGHT)
    assert gate(project(tmp_path), stand_in) == (0, said(RUNS, f"mutants of {A}: 1", PASSES))
    assert stand_in.asked == [["run", "scripts.a.*"]]


@pytest.mark.parametrize(
    ("status", "became"),
    [
        (0, "survived the tests that reach it"),
        (None, "was left unchecked"),
        (2, "was interrupted"),
        (3, "ended with pytest's internal error"),
        (5, "was reached by no test"),
        (33, "was reached by no test"),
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
            *said(RUNS, f"mutants of {A}: 2", f"{MUTANT} {became}"),
            f"# {MUTANT}",
            "-    return 1",
            "+    return 2",
            "",
        ],
    )
    assert stand_in.asked == [["run", "scripts.a.*"], ["show", MUTANT]]


def test_a_mutant_that_the_time_limit_stopped_is_named_with_its_time_and_passes(
    tmp_path: Path, gate: Gate
) -> None:
    assert gate(project(tmp_path), StandIn({A: {MUTANT: (-24, 2)}})) == (
        0,
        said(
            RUNS,
            f"mutants of {A}: 1",
            f"{MUTANT} was stopped by mutmut's time limit, or by the tests' memory bound, after"
            " 31.2 s, where mutmut expected 0.5 s",
            PASSES,
        ),
    )


def test_what_the_gate_prints_holds_printable_ascii_alone(tmp_path: Path, gate: Gate) -> None:
    status, lines = gate(project(tmp_path), StandIn({A: {"scripts.a.\u202ex\u01c1": (0, 2)}}))
    assert status == 1
    assert "scripts.a.U+202ExU+01C1 survived the tests that reach it" in lines[2]
    assert all(line.isascii() and line.isprintable() for line in lines)


# --- The files that it holds --------------------------------------------------------------

TWO = {**FILES, "scripts/sub/c.py": "def two():\n    return 2\n"}
CAUGHT_TWO = {**CAUGHT, "scripts/sub/c.py": {"scripts.sub.c.x_two__mutmut_1": (1, 2)}}


def test_the_gate_runs_every_python_file_of_the_folders_that_mutmut_changes(
    tmp_path: Path, gate: Gate
) -> None:
    stand_in = StandIn(CAUGHT_TWO)
    status, lines = gate(project(tmp_path, TWO), stand_in)
    assert (status, lines[1:3]) == (0, said(f"mutants of {A}: 1", "mutants of scripts/sub/c.py: 1"))
    assert stand_in.asked == [["run", "scripts.a.*", "scripts.sub.c.*"]]


def test_the_gate_runs_only_the_files_that_it_is_given(tmp_path: Path, gate: Gate) -> None:
    stand_in = StandIn(CAUGHT_TWO)
    status, lines = gate(project(tmp_path, TWO), stand_in, "scripts/sub/c.py")
    assert status == 0
    assert f"mutants of {A}" not in "\n".join(lines)
    assert stand_in.asked == [["run", "scripts.sub.c.*"]]


@pytest.mark.parametrize("given", [(), (A,)])
def test_a_file_that_waits_for_its_task_is_named_with_it_and_not_run(
    tmp_path: Path, gate: Gate, monkeypatch: pytest.MonkeyPatch, given: tuple[str, ...]
) -> None:
    monkeypatch.setattr(mutation_gate, "LATER", {"scripts/sub/c.py": "1.66", "scripts/d.py": "9.9"})
    stand_in = StandIn(CAUGHT_TWO)
    status, lines = gate(project(tmp_path, TWO), stand_in, *given)
    assert (status, lines[0]) == (
        0,
        "mutation-gate: scripts/sub/c.py is not held yet: task 1.66 of add-pr-cost-calculator"
        " brings it",
    )
    assert "scripts/d.py" not in "\n".join(lines)
    assert stand_in.asked == [["run", "scripts.a.*"]]


def test_a_file_that_waits_for_its_task_runs_where_it_is_given(
    tmp_path: Path, gate: Gate, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mutation_gate, "LATER", {A: "1.66"})
    stand_in = StandIn({A: {MUTANT: (0, 2)}})
    assert gate(project(tmp_path), stand_in, A)[0] == 1
    assert stand_in.asked[0] == ["run", "scripts.a.*"]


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


@pytest.mark.parametrize("later", [{}, {A: "1.66"}])
def test_the_gate_fails_where_it_holds_no_file(
    tmp_path: Path, gate: Gate, monkeypatch: pytest.MonkeyPatch, later: dict[str, str]
) -> None:
    monkeypatch.setattr(mutation_gate, "LATER", later)
    files = FILES if later else {path: text for path, text in FILES.items() if path != A}
    stand_in = StandIn({})
    status, lines = gate(project(tmp_path, files), stand_in)
    assert (status, lines[-1]) == (1, "mutation-gate: the gate holds no file")
    assert stand_in.asked == []


# --- Its results --------------------------------------------------------------------------


def test_a_file_with_no_results_fails_the_gate_which_names_it(tmp_path: Path, gate: Gate) -> None:
    assert gate(project(tmp_path, TWO), StandIn(CAUGHT)) == (
        1,
        said(
            "mutmut runs over scripts/a.py, scripts/sub/c.py, which can take minutes",
            f"mutants of {A}: 1",
            "mutmut wrote no results for scripts/sub/c.py",
        ),
    )


def test_results_that_hold_no_mutant_pass_for_a_file_with_no_function(
    tmp_path: Path, gate: Gate
) -> None:
    files = {**FILES, "scripts/c.py": "C = 1\n"}
    status, lines = gate(project(tmp_path, files), StandIn({**CAUGHT, "scripts/c.py": {}}))
    assert (status, lines[2:]) == (0, said("mutants of scripts/c.py: 0", PASSES))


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
            f"{path} differs in mutmut's copy from the repository's own: a test or a mutant wrote"
            " there, which can change what every later mutant's tests read",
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


def test_the_gate_says_why_it_does_not_run_somewhere_and_what_to_do() -> None:
    assert "does not run on Windows or on a Mac with an Intel processor" in mutation_gate.NOT_HERE
    assert "the lock installs no mutmut there" in mutation_gate.NOT_HERE
    assert "CI runs it on Linux" in mutation_gate.NOT_HERE
    assert "do not install mutmut another way" in mutation_gate.NOT_HERE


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


def test_the_gate_reads_the_repository_that_it_is_given_wherever_it_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = project(tmp_path / "repository")
    monkeypatch.chdir(tmp_path)
    stand_in = StandIn({A: {MUTANT: (0, 2)}})
    asked_at = []

    def call(arguments: Sequence[str], at: Path) -> tuple[int, str]:
        asked_at.append(at)
        return stand_in(arguments, at)

    (problem,) = mutation_gate.gate(root, [], call)
    assert problem.startswith(f"{MUTANT} survived the tests that reach it\n")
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
    if not Marker(MARKERS["mutmut"]).evaluate():
        pytest.skip(mutation_gate.NOT_HERE)


def real_gate(root: Path) -> tuple[int, str]:
    """The gate's exit status and what it printed, in a process of its own with the mutmut that
    is installed beside this Python."""
    where_mutmut_is_installed()
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "mutation_gate.py")],
        cwd=root,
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
        assert f"mutation-gate: {name} survived the tests that reach it\n" in printed
        assert f"-    return number + 1\n+    return {change}\n" in printed
    assert "x_lowered" not in printed
    assert f"{PLANTED}:13: mutmut makes no mutant of kept" in printed


def test_the_gate_passes_once_a_test_checks_what_the_function_returns(tmp_path: Path) -> None:
    script = planted(
        SCRIPT, "def kept(number):\n", "def kept(number):  # pragma: no mutate - a cache holds it\n"
    )
    root = planted_project(tmp_path, {PLANTED: script, "tests/test_planted.py": STRONG})
    status, printed = real_gate(root)
    assert status == 0, printed
    assert printed.endswith(f"mutation-gate: {PASSES}\n")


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
