"""The tests run under mutmut as they run alone.

R330 in `project-standards`, design decision 28 of `add-pr-cost-calculator` and DR-336 give
what these tests hold. mutmut runs this repository's tests from a copy of it, one pytest
session after another in its own process, and then the tests that reach each mutant in a
process of the mutant's own. `tests/conftest.py` gives a script one module under both of its
names, so that a mutant that mutmut switches on in one runs in the other; and in a process that
runs a mutant's tests it gives pytest a temporary folder, names the test that fails and bounds
the memory. The planted runs below are processes of their own, with a copy of this folder's
conftest.
"""

from __future__ import annotations

import getpass
import importlib
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

import conftest
import pytest
from test_repository import ROOT
from test_spec_form import tree

SCRIPTS = sorted(
    path.relative_to(ROOT)
    for folder in ("scripts", "skeleton")
    for path in ROOT.glob(f"{folder}/*.py")
)
MUTANT = "scripts.wording.x_width__mutmut_1"
# The bound in the planted runs, in place of the one that this repository's tests run under.
PLANTED_BOUND = 64 * 1024**2


def planted_run(root: Path, test: str, first: str = "", /, **variables: str) -> int:
    """How a process ends that runs these lines first and then a planted test at root, as a
    mutant's process does: under this folder's conftest, with the memory bound lower, with
    MUTANT on and these other variables."""
    text = Path(str(conftest.__file__)).read_text(encoding="utf-8")
    bound = "MEMORY_BOUND = 2 * 1024**3\n"
    assert text.count(bound) == 1
    tree(
        root,
        {
            "tests/conftest.py": text.replace(bound, f"MEMORY_BOUND = {PLANTED_BOUND}\n"),
            "tests/test_planted.py": test,
        },
    )
    code = (
        f"import sys, pytest\n{first}\n"
        "sys.exit(int(pytest.main(['-p', 'no:cacheprovider', 'tests'])))\n"
    )
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=root,
        env={**os.environ, "MUTANT_UNDER_TEST": MUTANT, **variables},
        capture_output=True,
        timeout=60,
    ).returncode


# --- One module under both names ----------------------------------------------------------


def test_the_scripts_are_found() -> None:
    assert Path("scripts/wording.py") in SCRIPTS
    assert Path("skeleton/report.py") in SCRIPTS


@pytest.mark.parametrize("path", SCRIPTS, ids=str)
def test_a_script_is_one_module_under_its_bare_name_and_its_folder_s(path: Path) -> None:
    bare = importlib.import_module(path.stem)
    assert bare is importlib.import_module(f"{path.parent}.{path.stem}")
    assert bare.__name__ == f"{path.parent}.{path.stem}"
    assert Path(str(bare.__file__)) == ROOT / path


@pytest.mark.parametrize("first", ["wording", "scripts.wording"])
def test_a_script_is_one_module_whichever_name_is_imported_first(
    monkeypatch: pytest.MonkeyPatch, first: str
) -> None:
    before = importlib.import_module("wording")
    monkeypatch.setattr(sys.modules["scripts"], "wording", before)
    for name in ("wording", "scripts.wording"):
        monkeypatch.delitem(sys.modules, name)
    again = importlib.import_module(first)
    assert again is not before
    assert importlib.import_module("wording") is again
    assert importlib.import_module("scripts.wording") is again


def test_a_module_that_is_no_script_keeps_its_own_finder() -> None:
    assert conftest.ByFolder().find_spec("json", None) is None
    assert conftest.ByFolder().find_spec("scripts.wording", None) is None


# --- Each session its own guard -----------------------------------------------------------


def test_the_guard_s_own_test_passes_in_a_second_session_of_one_process() -> None:
    """As mutmut runs it: pytest loads this folder's conftest again in each session, while a
    test module keeps what it imported in the first."""
    test = "tests/test_no_network.py::test_the_guard_is_on_in_the_process_that_runs_these_tests"
    code = (
        "import pytest\n"
        f"runs = [int(pytest.main(['-p', 'no:cacheprovider', {test!r}])) for _ in range(2)]\n"
        "print('runs', runs)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert "runs [0, 0]" in done.stdout, done.stdout + done.stderr


# --- The temporary folder -----------------------------------------------------------------


def planted_session(tmp_path: Path, mutant: str) -> tuple[str, list[str]]:
    """Where a session of a planted test, under this folder's conftest and with this mutant on,
    writes in the temporary folder that it is given, by the first folder below that one, and
    which of the folders that three other sessions had left there it leaves."""
    shared = tmp_path.resolve() / "shared"
    sessions = f"pytest-of-{getpass.getuser()}"
    tree(shared, {f"{sessions}/pytest-{number}/kept": "" for number in range(3)})
    test = (
        "from pathlib import Path\n\n\n"
        "def test_writes(tmp_path):\n"
        "    Path('used').write_text(str(tmp_path))\n"
    )
    variables = {"PYTEST_DEBUG_TEMPROOT": str(shared), "MUTANT_UNDER_TEST": mutant}
    assert planted_run(tmp_path, test, **variables) == pytest.ExitCode.OK
    used = Path((tmp_path / "used").read_text(encoding="utf-8")).relative_to(shared)
    left = (shared / sessions).glob("*/kept")
    return used.parts[0], sorted(path.parent.name for path in left)


def test_a_mutant_s_process_uses_a_temporary_folder_of_its_own_and_leaves_the_others(
    tmp_path: Path,
) -> None:
    used, left = planted_session(tmp_path, MUTANT)
    assert not used.startswith("pytest-of-")
    assert left == ["pytest-0", "pytest-1", "pytest-2"]


@pytest.mark.parametrize("mutant", ["stats", ""])
def test_another_process_s_temporary_folder_is_pytest_s(tmp_path: Path, mutant: str) -> None:
    """mutmut's first runs of the tests, one after another, share the one that the gate gives."""
    assert planted_session(tmp_path, mutant) == (
        f"pytest-of-{getpass.getuser()}",
        ["pytest-1", "pytest-2"],
    )


def test_a_mutant_s_process_makes_no_folder_where_mutmut_runs_by_hand(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Nothing would remove it."""
    monkeypatch.delenv("PYTEST_DEBUG_TEMPROOT", raising=False)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    environ = {"MUTANT_UNDER_TEST": MUTANT}
    conftest.give_a_folder(environ)
    assert environ == {"MUTANT_UNDER_TEST": MUTANT}
    assert list(tmp_path.iterdir()) == []


# --- The test that caught a mutant --------------------------------------------------------


def named_after(
    monkeypatch: pytest.MonkeyPatch, folder: Path, environ: dict[str, str], *outcomes: str
) -> dict[str, str]:
    """What the folder holds, by the names of its files, once a process that has this environment
    has reported tests of these outcomes, `tests/test_a.py::test_0` first."""
    monkeypatch.setattr(conftest, "CAUGHT_BY", folder)
    monkeypatch.setattr(conftest, "MUTANT", conftest.mutant_on(environ))
    for number, outcome in enumerate(outcomes):
        nodeid = f"tests/test_a.py::test_{number}"
        conftest.pytest_runtest_logreport(
            pytest.TestReport(nodeid, ("", None, ""), {}, outcome, None, "call")  # type: ignore[arg-type]
        )
    return {path.name: path.read_text(encoding="utf-8") for path in folder.iterdir()}


@pytest.mark.parametrize(
    ("environ", "outcomes", "named"),
    [
        ({"MUTANT_UNDER_TEST": MUTANT}, ("passed", "failed"), {MUTANT: "tests/test_a.py::test_1"}),
        # A session of its own that a test starts can fail a test that is meant to fail before
        # the test that caught the mutant fails.
        ({"MUTANT_UNDER_TEST": MUTANT}, ("failed", "failed"), {MUTANT: "tests/test_a.py::test_1"}),
        ({"MUTANT_UNDER_TEST": MUTANT}, ("passed", "skipped"), {}),
        ({"MUTANT_UNDER_TEST": "stats"}, ("failed",), {}),
        ({"MUTANT_UNDER_TEST": ""}, ("failed",), {}),
        ({}, ("failed",), {}),
    ],
)
def test_the_last_test_that_fails_in_a_mutant_s_process_alone_is_named(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    environ: dict[str, str],
    outcomes: tuple[str, ...],
    named: dict[str, str],
) -> None:
    assert named_after(monkeypatch, tmp_path, environ, *outcomes) == named


def test_no_test_is_named_where_the_gate_made_no_folder_for_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """As where mutmut runs by hand, or in a planted project's own session."""
    monkeypatch.setattr(conftest, "CAUGHT_BY", tmp_path / "caught-by")
    monkeypatch.setattr(conftest, "MUTANT", MUTANT)
    conftest.pytest_runtest_logreport(
        pytest.TestReport("a", ("", None, ""), {}, "failed", None, "call")
    )
    assert list(tmp_path.iterdir()) == []


def test_a_session_names_the_test_whose_fixture_fails_by_the_mutant_that_it_started_with(
    tmp_path: Path,
) -> None:
    """The folder lies beside `tests/`, in the copy that mutmut runs the tests from, and what a
    test does to the variable changes nothing."""
    test = (
        "import os\nimport pytest\n\n\n"
        "@pytest.fixture\ndef broken():\n"
        "    os.environ['MUTANT_UNDER_TEST'] = 'another__mutmut_1'\n"
        "    raise ValueError\n\n\n"
        "@pytest.mark.parametrize('text', ['a b/c'])\ndef test_it(broken, text):\n    pass\n"
    )
    (tmp_path / "caught-by").mkdir()
    assert planted_run(tmp_path, test) == pytest.ExitCode.TESTS_FAILED
    (named,) = (tmp_path / "caught-by").iterdir()
    assert (named.name, named.read_text(encoding="utf-8")) == (
        MUTANT,
        "tests/test_planted.py::test_it[a b/c]",
    )


# --- The memory bound ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("environ", "system", "bounded"),
    [
        ({"MUTANT_UNDER_TEST": MUTANT}, "linux", True),
        ({"MUTANT_UNDER_TEST": MUTANT}, "darwin", False),
        ({"MUTANT_UNDER_TEST": "stats"}, "linux", False),
        ({"MUTANT_UNDER_TEST": ""}, "linux", False),
        ({}, "linux", False),
    ],
)
def test_the_memory_of_a_process_that_runs_a_mutant_s_tests_on_linux_alone_is_bounded(
    environ: dict[str, str], system: str, bounded: bool
) -> None:
    assert conftest.is_bounded(conftest.mutant_on(environ), system) is bounded


def bounded_run(root: Path, test: str, first: str = "", mutant: str = MUTANT) -> int:
    if sys.platform != "linux":
        pytest.skip("a mutant's process is bounded on Linux alone (DR-336, DR-342)")
    return planted_run(root, test, first, MUTANT_UNDER_TEST=mutant)


ENDLESS = "def test_endless():\n    held = []\n    while True:\n        held.append(held)\n"


def test_a_mutant_that_takes_memory_without_end_is_stopped_by_the_time_limit_s_signal(
    tmp_path: Path,
) -> None:
    assert bounded_run(tmp_path, ENDLESS) == -signal.SIGXCPU
    assert not (tmp_path / "caught-by").exists()


def test_a_process_that_stops_itself_for_its_memory_says_so_where_the_gate_made_a_folder(
    tmp_path: Path,
) -> None:
    """The signal alone does not say who sent it."""
    (tmp_path / "caught-by").mkdir()
    assert bounded_run(tmp_path, ENDLESS) == -signal.SIGXCPU
    assert [path.name for path in (tmp_path / "caught-by").iterdir()] == [f"{MUTANT}.memory"]


def test_a_mutant_s_process_that_starts_above_the_bound_ends_by_its_test_s_failure(
    tmp_path: Path,
) -> None:
    # The process holds twice the bound before its session starts, as one that mutmut starts
    # holds what mutmut's own process did, and its test gives the watch time to look again.
    failing = "import time\n\n\ndef test_fails():\n    time.sleep(0.5)\n    assert False\n"
    held = f"held = bytearray(b'x') * {2 * PLANTED_BOUND}"
    assert bounded_run(tmp_path, failing, held) == pytest.ExitCode.TESTS_FAILED


def test_a_test_that_puts_its_own_sleep_in_the_place_of_time_s_meets_none_of_the_watch_s(
    tmp_path: Path,
) -> None:
    """Its failure there would count as catching whatever mutant is on."""
    test = (
        "import time\n\n\n"
        "def test_sleeps(monkeypatch):\n"
        "    slept, sleep = [], time.sleep\n"
        "    monkeypatch.setattr(time, 'sleep', slept.append)\n"
        "    sleep(0.3)\n"
        "    assert slept == []\n"
    )
    assert bounded_run(tmp_path, test) == pytest.ExitCode.OK


# --- No core dump -------------------------------------------------------------------------


def core_limit(soft: str, hard: str = "hard") -> str:
    """Lines that set a process's own limit on its core dump, from its own hard one."""
    return (
        "import resource\n"
        "hard = resource.getrlimit(resource.RLIMIT_CORE)[1]\n"
        f"resource.setrlimit(resource.RLIMIT_CORE, ({soft}, {hard}))"
    )


def test_a_mutant_s_process_that_a_signal_stops_writes_no_core_dump(tmp_path: Path) -> None:
    """The run has the machine write one where it writes any, to a file or to a program, and a
    process that a planted test starts from its own ends as the test's own process would."""
    test = (
        "import os\nimport signal\n\n\n"
        "def test_a_process_like_this_one():\n"
        "    started = os.fork()\n"
        "    if started == 0:\n"
        "        os.kill(os.getpid(), signal.SIGXCPU)\n"
        "    status = os.waitpid(started, 0)[1]\n"
        "    assert os.WTERMSIG(status) == signal.SIGXCPU\n"
        "    assert not os.WCOREDUMP(status)\n"
    )
    assert bounded_run(tmp_path, test, core_limit("hard")) == pytest.ExitCode.OK


def test_a_mutant_s_process_runs_its_tests_where_it_may_set_no_core_limit(tmp_path: Path) -> None:
    passing = "def test_passes():\n    pass\n"
    assert bounded_run(tmp_path, passing, core_limit("0", "0")) == pytest.ExitCode.OK


@pytest.mark.parametrize(("mutant", "limit"), [(MUTANT, 1), ("stats", 0), ("", 0)])
def test_a_mutant_s_process_alone_takes_the_core_limit_at_which_no_handler_gets_a_dump(
    tmp_path: Path, mutant: str, limit: int
) -> None:
    test = (
        "import resource\n\n\n"
        "def test_the_limit():\n"
        "    soft, hard = resource.getrlimit(resource.RLIMIT_CORE)\n"
        f"    assert soft == {limit} or hard == 0\n"
    )
    assert bounded_run(tmp_path, test, core_limit("0"), mutant) == pytest.ExitCode.OK
