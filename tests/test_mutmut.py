"""What mutmut does that the mutation gate, its tests and its records rely on (A22).

Each test here holds a fact of the assumption A22, so that a release of mutmut that does
otherwise fails here, rather than weakening the gate with nothing failing. All of them read
one run of mutmut over a planted project that holds this repository's settings of mutmut's and
its `tests/conftest.py`. That run tries the mutants of the script `ran.py` alone, and the
tests read which mutants mutmut made of the others.
"""

from __future__ import annotations

import ast
import importlib
import json
import re
from collections import Counter
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import mutation_gate
import pytest
from test_mutation import READ_AS_MARK, mark_problems
from test_mutation_gate import project, where_mutmut_is_installed
from test_repository import ROOT
from test_spec_form import tree

# The script whose mutants the run tries, by its functions, each with how the processes of its
# mutants end and what mutmut calls that.
ENDS = {
    "caught": (1, "killed"),
    "weak": (0, "survived"),
    "stopped": (-24, "timeout"),
    "broken": (3, "killed"),
    "renamed": (35, "suspicious"),
    "alone": (33, "no tests"),
}
RAN = "\n\n".join(f"def {name}(number):\n    return number + 1\n" for name in ENDS)
# Its tests. In a mutant's process, pytest stops on an internal error where the mutant is one of
# `broken`, and finds no test of the name that mutmut's first run recorded for `renamed`.
TESTS = """\
import os
import signal
from pathlib import Path

import ran

# The processes that ran `test_weak`: a session of pytest keeps this module from the ones before
# it in the same process, and in the one that started it.
SEEN = []


def test_caught():
    assert ran.caught(1) == 2


def test_weak():
    ran.weak(1)
    SEEN.append(os.getpid())
    with Path("README.md").open("a") as page:
        page.write(f"{os.environ['MUTANT_UNDER_TEST']}:{len(set(SEEN))}\\n")


def test_stopped():
    if ran.stopped(1) != 2:
        os.kill(os.getpid(), signal.SIGXCPU)


def test_broken():
    ran.broken(1)


def test_renamed(process):
    ran.renamed(1)
"""
CONFTEST = """

def pytest_collection_modifyitems():
    if ".x_broken__mutmut_" in os.environ.get("MUTANT_UNDER_TEST", ""):
        raise RuntimeError("planted")


def pytest_generate_tests(metafunc):
    if "process" in metafunc.fixturenames:
        metafunc.parametrize("process", [os.getpid()])
"""

# Functions whose marks the test of marks passes: each stands on a whole line of its own.
PASSED = """\
def simple(number):
    more = number + 1  # pragma: no mutate - why
    return more + 1


def given(number=1):  # pragma: no mutate - why
    return number + 1


def branches(number):
    if number > 1:  # pragma: no mutate - why
        return number + 1
    elif number > 0:  # pragma: no mutate - why
        return number + 2
    else:  # pragma: no mutate - why
        return number + 3


def loops(number):
    for more in range(1, number):  # pragma: no mutate - why
        number = number + more
    while number > 1:  # pragma: no mutate - why
        number = number - 1
    return number + 1


def blocks(number):
    with open("a") as page:  # pragma: no mutate - why
        number = number + 1
    try:  # pragma: no mutate - why
        number = number + 1
    except ValueError:  # pragma: no mutate - why
        number = number + 2
    finally:  # pragma: no mutate - why
        number = number + 3
    return number + 1
"""
# Functions whose marks it refuses, since each leaves out changes of other lines too.
REFUSED = """\
def block(number):  # pragma: no mutate block
    return number + 1


def stretch(number):
    # pragma: no mutate start
    more = number + 1
    # pragma: no mutate end
    return more + 1


def first_line(number):
    return max(  # pragma: no mutate - why
        number,
        number + 1,
    )


def inner_line(number):
    return max(
        number,  # pragma: no mutate - why
        number + 1,
    )


def last_line(number):
    return max(
        number,
        number + 1,
    )  # pragma: no mutate - why


def statement(number):
    match number:  # pragma: no mutate - why
        case 1:
            return number + 1
        case _:
            return number + 2


def case(number):
    match number:
        case 1:  # pragma: no mutate - why
            return number + 1
        case _:
            return number + 2
"""
# Comments that look like a mark, each on a line of its own function.
COMMENTS = [
    "# pragma: no mutate - why",
    "# pragma:no mutate",
    "# why  # pragma: no cover, no mutate",
    "# pragma: why no mutate",
    "#pragma: no mutate",
    "# no mutate",
    "# pragma: no-mutate",
]
COMMENTED = "\n\n".join(
    f"def number_{number}():\n    return 1  {comment}\n" for number, comment in enumerate(COMMENTS)
)

# Functions and lines of each kind that mutmut leaves out, each with a change that it would
# make elsewhere, and of the kinds beside them that it does not.
KINDS = """\
import enum
import functools
import typing

MODULE = 1 + 1


def ordinary(number):
    return number + 1


async def later(number):
    return number + 1


def outer(number):
    def inner():
        return number + 1

    return inner


def around(number):
    @functools.cache
    def decorated_inside():
        return number + 1

    return decorated_inside


@functools.cache
def decorated(number):
    return number + 1


def in_len(numbers):
    return len(numbers + [1])


def in_isinstance(number):
    return isinstance(number + 1, int)


def in_a_call(number):
    return max(number, number)


def in_a_list(number):
    return [number, number], {number, number}, (number, number)


def quoted():
    return ":y"


def formatted(number):
    return f"{number}:y"


def tripled():
    return ''':y'''


def annotated(number: "1") -> "1":
    return number


def with_a_default(number=1):
    return number


def with_a_call_as_default(number=abs(-1)):
    return number


class Held:
    OWN = 1 + 1

    def method(self):
        return 1

    @staticmethod
    def static():
        return 1

    @classmethod
    def of_class(cls):
        return 1

    @property
    def wide(self):
        return 1

    def __new__(cls):
        return 1

    def __setattr__(self, name, value):
        return 1

    def __getattribute__(self, name):
        return 1

    class Inner:
        def nested(self):
            return 1


class Kind(enum.Enum):
    def __init__(self):
        self.one = 1

    def _generate_next_value_(name, start, count, last_values):
        return 1

    def of_kind(self):
        return 1


class Shape(typing.Protocol):
    def area(self):
        return 1


if MODULE:

    def in_an_if():
        return 1


try:

    def in_a_try():
        return 1

except ValueError:
    pass
"""
MUTATED = {
    "ordinary",
    "later",
    "outer",
    "inner",
    "in_a_call",
    "quoted",
    "with_a_default",
    "method",
    "static",
    "of_class",
    "of_kind",
}
# A script that Python reads and the parser that mutmut reads scripts with does not.
UNREAD = "(MODULE): int = 1\n\n\ndef unread():\n    return 1\n"
# Settings of mutmut's in its other file, which name another folder.
SETUP_CFG = "[mutmut]\nsource_paths=elsewhere\n"
ELSEWHERE = "elsewhere/a.py"
TWIN = "_twin"
MARKED = {"passed": PASSED, "refused": REFUSED}


@pytest.fixture(scope="module")
def ran(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The planted project after `mutmut run` over the mutants of `scripts/ran.py`. Each script
    with marks has a twin, whose comments no longer read as marks, on the same lines."""
    where_mutmut_is_installed()
    settings, conftest = (
        (ROOT / path).read_text(encoding="utf-8")
        for path in ("pyproject.toml", "tests/conftest.py")
    )
    scripts = {"ran": RAN, "commented": COMMENTED, "kinds": KINDS, "unread": UNREAD}
    for name, text in MARKED.items():
        scripts |= {name: text, name + TWIN: text.replace("no mutate", "no change")}
    root = project(
        tmp_path_factory.mktemp("mutmut"),
        {
            **{f"scripts/{name}.py": text for name, text in scripts.items()},
            "pyproject.toml": settings,
            "tests/conftest.py": conftest + CONFTEST,
            "tests/test_ran.py": TESTS,
            "README.md": "",
            "docs/page.md": "",
            ".claude/hooks/a.sh": "",
            ".claude/settings.json": "{}",
            "setup.cfg": SETUP_CFG,
            ELSEWHERE: RAN,
        },
    )
    tree(root, {"docs/own.md": "", ".claude/settings.local.json": "{}", "own.md": ""})
    mutmut(root, "run", "scripts.ran.*")
    return root


def mutmut(root: Path, *arguments: str) -> str:
    """What mutmut prints as the gate runs it, once it has ended with 0."""
    status, printed = mutation_gate.mutmut(arguments, root)
    assert status == 0, printed
    return printed


def results(root: Path, script: str) -> dict[str, Any]:
    written: dict[str, Any] = json.loads(
        (root / "mutants" / "scripts" / f"{script}.py.meta").read_bytes()
    )
    return written


def function(mutant: str) -> str:
    """The function that a mutant changes, by the name that mutmut gives it."""
    return re.sub(r"^scripts\.\w+\.x_|__mutmut_[0-9]+$", "", mutant, flags=re.ASCII)


def spans(root: Path, script: str) -> Counter[tuple[int, int]]:
    """Each change that mutmut made of a script, by the first and the last line of the code
    that it changes."""
    return Counter(
        (first, last) for first, _, last, _ in results(root, script)["source_span_by_key"].values()
    )


# --- What it writes -----------------------------------------------------------------------


def test_mutmut_gives_the_status_that_each_mutant_s_process_ended_with(ran: Path) -> None:
    """`mutmut run` ends with 0 whatever they were, which the fixture holds, and gives none to a
    mutant that it did not run. mutmut calls pytest's internal error a kill, and SIGXCPU, by
    which it stops tests that run past its time limit, a timeout, whoever sent it."""
    ended = results(ran, "ran")["exit_code_by_key"]
    called = dict(re.findall(r"^ +(\S+): (.+)$", mutmut(ran, "results", "--all", "1"), re.M))
    assert {(function(name), (status, called[name])) for name, status in ended.items()} == {
        *ENDS.items()
    }
    assert {*results(ran, "kinds")["exit_code_by_key"].values()} == {None}


def test_mutmut_gives_the_lines_of_the_file_that_each_mutant_changes(ran: Path) -> None:
    lines = [number for number, line in enumerate(RAN.split("\n"), 1) if "return" in line]
    assert set(spans(ran, "ran")) == {(line, line) for line in lines}


# --- Its copy -----------------------------------------------------------------------------


def test_a_file_that_a_mutant_s_tests_change_in_the_copy_stays_for_the_next_ones(
    ran: Path,
) -> None:
    left = (ran / "mutants" / "README.md").read_text(encoding="utf-8").splitlines()
    weak = [name for name in results(ran, "ran")["exit_code_by_key"] if function(name) == "weak"]
    assert len(weak) > 1
    assert {line.partition(":")[0] for line in left} == {"stats", "", *weak}
    assert (ran / "README.md").read_bytes() == b""


def test_a_mutant_s_process_begins_with_what_mutmut_s_own_process_held(ran: Path) -> None:
    left = (ran / "mutants" / "README.md").read_text(encoding="utf-8").splitlines()
    assert {(line.startswith("scripts."), line.partition(":")[2]) for line in left} == {
        (False, "1"),
        (True, "2"),
    }


def test_the_copy_holds_what_also_copy_names_and_the_whole_of_each_folder(ran: Path) -> None:
    copy = ran / "mutants"
    assert (copy / "docs" / "page.md").is_file()
    assert (copy / "docs" / "own.md").is_file(), "git does not track it, and mutmut copies it"
    assert (copy / ".claude" / "hooks" / "a.sh").is_file()
    assert (copy / ".claude" / "settings.json").is_file()
    assert not (copy / ".claude" / "settings.local.json").exists()
    assert not (copy / "own.md").exists()
    assert not (ran / "vendor").exists(), "the settings name it, and mutmut passes over it"


def test_mutmut_reads_setup_cfg_only_where_pyproject_toml_gives_it_no_settings(
    ran: Path, tmp_path: Path
) -> None:
    assert (ran / "setup.cfg").read_text(encoding="utf-8") == SETUP_CFG
    assert not (ran / "mutants" / "elsewhere").exists()
    alone = tree(tmp_path, {"setup.cfg": SETUP_CFG, ELSEWHERE: RAN})
    # It makes the mutants, and stops there, since the project holds no test.
    mutation_gate.mutmut(["run"], alone)
    assert (alone / "mutants" / f"{ELSEWHERE}.meta").is_file()


# --- The names of its mutants -------------------------------------------------------------


def test_the_gate_asks_for_every_mutant_that_mutmut_makes_of_a_file(ran: Path) -> None:
    """Those of its functions and those of its methods, whose names begin otherwise."""
    starts = set()
    for script in ("ran", "kinds"):
        pattern = mutation_gate.pattern(f"scripts/{script}.py")
        for name in results(ran, script)["exit_code_by_key"]:
            assert fnmatch(name, pattern), name
            starts.add(name.removeprefix(f"scripts.{script}.")[:2])
    assert starts == {"x_", "x\u01c1"}


@pytest.mark.parametrize(
    ("path", "module"),
    [
        ("scripts/a.py", "scripts.a"),
        ("scripts/sub/a.py", "scripts.sub.a"),
        ("scripts/sub/__init__.py", "scripts.sub"),
        ("src/a.py", "a"),
        ("src/a/__init__.py", "a"),
    ],
)
def test_the_gate_names_a_file_s_module_as_mutmut_does(path: str, module: str) -> None:
    where_mutmut_is_installed()
    names = importlib.import_module("mutmut.utils.format_utils")
    name = names.get_mutant_name(Path(path), "x_one__mutmut_1")
    assert name == f"{module}.x_one__mutmut_1"
    assert fnmatch(name, mutation_gate.pattern(path))


def test_mutmut_stops_with_an_error_where_no_mutant_has_a_name_that_it_is_given(
    tmp_path: Path,
) -> None:
    """It has written each file's results by then."""
    where_mutmut_is_installed()
    files = {
        "pyproject.toml": (ROOT / "pyproject.toml").read_text(encoding="utf-8"),
        "scripts/a.py": "def one():\n    return 1\n",
        "tests/test_a.py": "from scripts import a\n\n\ndef test_one():\n    assert a.one() == 1\n",
    }
    status, printed = mutation_gate.mutmut(["run", "scripts.b.x_*"], tree(tmp_path, files))
    assert (status, "nothing matches" in printed) == (1, True), printed
    written = json.loads((tmp_path / "mutants" / "scripts" / "a.py.meta").read_bytes())
    assert written["exit_code_by_key"] == {"scripts.a.x_one__mutmut_1": None}


# --- Its marks ----------------------------------------------------------------------------


def lost(root: Path, script: str) -> Counter[tuple[int, int]]:
    """The changes that the marks of a script leave out, which its twin has."""
    kept, all_of_them = spans(root, script), spans(root, script + TWIN)
    assert not kept - all_of_them
    return all_of_them - kept


def marked_lines(text: str) -> set[int]:
    return {number for number, line in enumerate(text.split("\n"), 1) if "no mutate" in line}


def test_a_mark_that_the_test_of_marks_passes_leaves_out_the_changes_of_its_line_alone(
    ran: Path,
) -> None:
    assert mark_problems("passed.py", PASSED) == []
    marked = marked_lines(PASSED)
    assert lost(ran, "passed")
    assert {line for span in lost(ran, "passed") for line in span} <= marked
    assert not {line for span in spans(ran, "passed") for line in span} & marked


def test_a_mark_that_the_test_of_marks_refuses_leaves_out_changes_of_other_lines(
    ran: Path,
) -> None:
    named = {int(problem.split(":")[1]) for problem in mark_problems("refused.py", REFUSED)}
    marked = marked_lines(REFUSED)
    assert named == marked
    for node in ast.parse(REFUSED).body:
        assert isinstance(node, ast.FunctionDef)
        own = {
            span
            for span in lost(ran, "refused")
            if node.lineno <= span[0] <= (node.end_lineno or node.lineno)
        }
        assert {line for span in own for line in span} - marked, node.name


def test_mutmut_reads_as_its_mark_the_comments_that_the_test_of_marks_reads(ran: Path) -> None:
    mutated = {function(name) for name in results(ran, "commented")["exit_code_by_key"]}
    read = [f"number_{at}" not in mutated for at, _ in enumerate(COMMENTS)]
    assert read == [True, True, True, True, False, False, False]
    assert read == [READ_AS_MARK.match(comment) is not None for comment in COMMENTS]


# --- What it leaves out -------------------------------------------------------------------


def test_mutmut_makes_mutants_of_the_listed_kinds_of_function_alone(ran: Path) -> None:
    lines = {first for first, _ in spans(ran, "kinds")}
    assert MUTATED == {
        node.name
        for node in ast.walk(ast.parse(KINDS))
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        and lines & {*range(node.lineno, (node.end_lineno or node.lineno) + 1)}
    }


def test_mutmut_makes_no_mutant_of_a_line_outside_every_function(ran: Path) -> None:
    outside = {number for number, line in enumerate(KINDS.split("\n"), 1) if "1 + 1" in line}
    assert len(outside) == 2
    assert not {line for span in spans(ran, "kinds") for line in span} & outside


def test_mutmut_gives_no_mutant_of_a_file_that_it_cannot_read(ran: Path) -> None:
    assert ast.parse(UNREAD)
    assert results(ran, "unread")["exit_code_by_key"] == {}
