"""Every run of the tests has the same hard surroundings.

R339 in `project-standards`, design decision 31 of `add-pr-cost-calculator`, DR-355 and DR-398
give what these tests hold of `tests/conftest.py`. The planted tests below run in a process of their
own, with a copy of it, for a person named alice whose own temporary folder is `own`.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import conftest
import mutation_gate
import pytest
from test_conventions import WINDOWS_JOB
from test_no_network import GATE, workflows_running_the_tests
from test_repository import ROOT
from test_vendor_sync import with_programs

PLAIN = "--plain-surroundings"
# The surroundings as every run has to give them: the name of the folder that holds the temporary
# folder of each test, and the variables of one value everywhere.
FOLDER = "it's \u00f8$x"
PROXY = "http://user:secret@127.0.0.1:9"
GIVEN = {
    "ALL_PROXY": PROXY,
    "CLAUDECODE": "1",
    "CLICOLOR_FORCE": "1",
    "FORCE_COLOR": "1",
    "HTTPS_PROXY": PROXY,
    "HTTP_PROXY": PROXY,
    "PYTHON_COLORS": "1",
    "all_proxy": PROXY,
    "http_proxy": PROXY,
    "https_proxy": PROXY,
}
# The variables that name a planted folder, those that name the folder for temporary files on one
# system or another, and all those, beside these, whose value every run changes.
PLANTED = ("CLAUDE_CONFIG_DIR", "CLAUDE_PROJECT_DIR")
TEMPORARY = ("TEMP", "TMP", "TMPDIR")
SET = ("PATH", *TEMPORARY)


def outside(folder: Path, **variables: str) -> dict[str, str]:
    """The environment in which alice starts the planted tests of this folder. It holds nothing else
    of this session's, whose tokens a planted test would write to its files."""
    own = {name: os.environ[name] for name in ("HOME", "PATH", "SYSTEMROOT") if name in os.environ}
    alice = {"LOGNAME": "alice", "TMPDIR": str(folder / "own")}
    return {**own, **alice, **variables}


def write(folder: Path, planted: str, more: str = "") -> None:
    """Write planted tests, with a copy of this folder's conftest and `more` below it."""
    (folder / "own").mkdir(exist_ok=True)
    text = Path(str(conftest.__file__)).read_text(encoding="utf-8")
    (folder / "conftest.py").write_text(text + more, encoding="utf-8")
    (folder / "test_planted.py").write_text(planted, encoding="utf-8")


def run(
    folder: Path, planted: str, *given: str, more: str = "", **variables: str
) -> subprocess.CompletedProcess[str]:
    """Run planted tests by a pytest of their own."""
    write(folder, planted, more)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--color=no", *given],
        cwd=folder,
        env=outside(folder, **variables),
        capture_output=True,
        encoding="utf-8",
    )


def last_line(done: subprocess.CompletedProcess[str]) -> str:
    return done.stdout.splitlines()[-1]


PASSES = "def test_passes():\n    pass\n"
FAILS = "def test_fails():\n    raise ValueError\n"


# --- Each surrounding is there ------------------------------------------------------------

# A test for each surrounding that passes only without it. A test's folder and Python's are given
# by their paths from the session's own temporary folder, which in this run has a hard name too.
WEAK = """
import os
import shlex
import subprocess
import sys
import urllib.request

import pytest


@pytest.fixture
def folder(tmp_path):
    return str(tmp_path.relative_to(os.environ["OWN"]))


def test_no_space(folder):
    assert folder.split() == [folder]


def test_no_apostrophe(folder):
    assert shlex.split(f"'{folder}'") == [folder]


def test_no_dollar_sign(folder):
    subprocess.run(["sh", "-c", f'test -d "{folder}"'], cwd=os.environ["OWN"], check=True)


def test_no_letter_beyond_ascii(folder):
    folder.encode("ascii")


def test_no_space_in_the_path_of_python():
    assert " " not in sys.executable.partition(os.environ["OWN"])[2]


def test_git_s_own_words():
    done = subprocess.run(["git", "no-command"], capture_output=True, text=True)
    assert "is not a git command" in done.stderr


def test_diff_s_own_words(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "f").write_text("")
    done = subprocess.run(
        ["diff", "-r", str(tmp_path / "a"), str(tmp_path / "b")], capture_output=True, text=True
    )
    assert f"Only in {tmp_path / 'a'}: f" in done.stdout


def test_no_colour():
    says = "import os; print('red' if 'FORCE_COLOR' in os.environ else 'plain')"
    done = subprocess.run([sys.executable, "-c", says], capture_output=True, text=True)
    assert done.stdout == "plain\\n"


def test_no_password():
    assert "@" not in urllib.request.getproxies().get("http", "")


def test_no_folder_of_claude_code_s():
    assert "CLAUDE_CONFIG_DIR" not in os.environ
"""

# Below a copy of the conftest: the surroundings as on Windows. The system's name stands only while
# they are given, since modules of Python's own go by it too, such as asyncio, which the debugger of
# Python 3.15 imports, and pytest imports that debugger.
AS_ON_WINDOWS = """
given = surround


def surround(config):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "platform", "win32")
        given(config)
"""


@pytest.mark.parametrize(
    ("given", "more", "passes"),
    [
        ((), "", []),
        (("--basetemp=own/a-folder",), "", []),
        (
            (),
            AS_ON_WINDOWS,
            [
                "test_no_space_in_the_path_of_python",
                "test_git_s_own_words",
                "test_diff_s_own_words",
            ],
        ),
    ],
    ids=["in pytest's own folder", "in one that a person names", "on Windows"],
)
def test_a_test_that_rests_on_its_machine_fails_where_it_is_written(
    tmp_path: Path, given: tuple[str, ...], more: str, passes: list[str]
) -> None:
    refuses = "echo \"git: '$1' is not a git command.\" >&2\nexit 1"
    # A diff that writes the folder that one alone holds a file in as an older diff does, with
    # no quotes, whatever this machine's own diff does, so that the planted test passes in a
    # plain run on every machine.
    diff = "printf 'Only in %s: f\\n' \"$2\"\nexit 1"
    path = with_programs(tmp_path / "programs", git=refuses, diff=diff)
    own = str(tmp_path / "own")
    hard = run(tmp_path, WEAK, *given, more=more, OWN=own, PATH=path)
    failed = re.findall(r"^FAILED test_planted\.py::(\w+)", hard.stdout, re.M)
    assert sorted([*failed, *passes]) == sorted(re.findall(r"^def (test_\w+)", WEAK, re.M))
    assert PLAIN in last_line(hard)
    plain = run(tmp_path, WEAK, PLAIN, *given, more=more, OWN=own, PATH=path)
    assert plain.returncode == 0, plain.stdout
    assert "none of the hard surroundings" in last_line(plain)


def plain_diff() -> Path:
    """The diff of this machine, which the surroundings' stand-in runs, on the rest of PATH."""
    found = shutil.which("diff", path=os.environ["PATH"].split(os.pathsep, 1)[1])
    assert found is not None
    return Path(found)


def held(environ: Mapping[str, str]) -> dict[str, str]:
    """The variables of this environment that the surroundings take away and give."""
    words = ("CLAUDE", "COLOR", "PROXY")
    return {n: v for n, v in environ.items() if any(word in n.upper() for word in words)}


# Windows gets neither of these two.
NOT_ON_WINDOWS = ("the path of Python", "the words of git") if sys.platform == "win32" else ()


def lacking(hard: Path) -> list[str]:
    """What this process lacks of the surroundings, or keeps of its session's, by name alone: pytest
    prints what a failing test holds, and a value of the session's can be a token."""
    # Before a name here holds a value, which pytest can be told to print where no git is found.
    git = subprocess.run(["git", "no-command"], capture_output=True, text=True)
    folders = {name: os.environ.get(name, "") for name in (*PLANTED, *TEMPORARY)}
    folders["Python's temporary folder"] = tempfile.gettempdir()
    right = {
        **{name: name in (*GIVEN, *PLANTED) for name in held(os.environ)},
        **{name: os.environ.get(name) == value for name, value in GIVEN.items()},
        **{name: Path(folder).is_relative_to(hard) for name, folder in folders.items()},
        "the folder's name": hard.name == FOLDER,
        "the path of Python": FOLDER in Path(sys.executable).parts,
        "the words of git": git.stderr.endswith("\u00f8\n"),
    }
    return sorted(name for name in right if not right[name] and name not in NOT_ON_WINDOWS)


def test_this_run_has_the_surroundings(request: pytest.FixtureRequest, tmp_path: Path) -> None:
    """In each run of the tests, or none of them where its command line turns them off."""
    if request.config.getoption(PLAIN):
        kept = sorted(held(os.environ))
        assert kept == []
        assert FOLDER not in str(tmp_path) + sys.executable
        git = subprocess.run(["git", "no-command"], capture_output=True, text=True)
        assert (git.returncode, git.stderr.endswith("\u00f8\n")) == (1, False)
    else:
        lacks = lacking(tmp_path.parent)
        assert not lacks, ", ".join(lacks)


TOKEN = "the token of this session"
# What a planted plugin does to a run that has the surroundings, by what the run then lacks. On
# Windows the two names of the proxy are one variable, so that a change of either changes both.
CHANGES = {
    "CLAUDECODE": f"os.environ['CLAUDECODE'] = '{TOKEN}'",
    "CLAUDE_CODE_TOKEN": f"os.environ['CLAUDE_CODE_TOKEN'] = '{TOKEN}'",
    "CLAUDE_CONFIG_DIR": f"os.environ['CLAUDE_CONFIG_DIR'] = '{TOKEN}'",
    "CLAUDE_PROJECT_DIR": "del os.environ['CLAUDE_PROJECT_DIR']",
    "FORCE_COLOR": "del os.environ['FORCE_COLOR']",
    "HTTPS_PROXY": f"os.environ['HTTPS_PROXY'] = '{TOKEN}'",
    "TEMP": "del os.environ['TEMP']",
    "TMPDIR": "os.environ['TMPDIR'] = '/tmp'",
    "https_proxy": f"os.environ['https_proxy'] = '{TOKEN}'",
    "Python's temporary folder": "tempfile.tempdir = '/tmp'",
    "the folder's name": "folders._basetemp = folders._basetemp.parent",
    "the path of Python": "sys.executable = 'python'",
    "the words of git": (
        "os.environ['PATH'] = os.pathsep.join(path for path in"
        f" os.environ['PATH'].split(os.pathsep) if {FOLDER!r} not in path)"
    ),
}


LACKED = {name: line for name, line in CHANGES.items() if name not in NOT_ON_WINDOWS}
OWN = "tests/test_surroundings.py::test_this_run_has_the_surroundings"
# An older test that reads the whole environment, and the fault that it is for.
OLDER = (
    "tests/test_conventions.py"
    "::test_git_is_given_the_session_s_environment_without_its_git_variables"
)
FAULT = ("import conventions", "conventions.session_free_environment = lambda: dict(os.environ)")


@pytest.mark.parametrize(
    ("test", "changes", "says"),
    [
        (OWN, LACKED.values(), f"AssertionError: {', '.join(sorted(LACKED))}\n"),
        (
            OWN,
            (CHANGES["CLAUDE_CONFIG_DIR"], "os.environ['PATH'] = '/nowhere'"),
            "in lacking\n",
        ),
        (OLDER, FAULT, "AssertionError: assert ['GIT_"),
    ],
    ids=["one of each kind is gone", "no git is found", "git gets its variables"],
)
def test_a_test_that_reads_the_environment_names_what_is_wrong_and_prints_no_value(
    tmp_path: Path, test: str, changes: Iterable[str], says: str
) -> None:
    """With pytest told to print all that it can, in a session that holds a token."""
    (tmp_path / "late.py").write_text(
        "import os\nimport sys\nimport tempfile\n\n\ndef pytest_collection_finish(session):\n"
        "    folders = session.config._tmp_path_factory\n"
        + "".join(f"    {line}\n" for line in changes),
        encoding="utf-8",
    )
    (tmp_path / "own").mkdir()
    done = subprocess.run(
        [
            *(sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-p", "late"),
            *("-vvvv", "--showlocals", "--color=no", test),
        ],
        cwd=ROOT,
        env=outside(tmp_path, PYTHONPATH=str(tmp_path), A_TOKEN=TOKEN),
        capture_output=True,
        encoding="utf-8",
    )
    assert done.returncode == pytest.ExitCode.TESTS_FAILED, done.stdout + done.stderr
    assert says in done.stdout, done.stdout
    assert TOKEN not in done.stdout + done.stderr


# --- What the session holds ---------------------------------------------------------------

SEES = """
import json
import os
import subprocess
import sys
from pathlib import Path

SEEN = [dict(os.environ)]


def test_sees():
    says = "import json, os; print(json.dumps(dict(os.environ)))"
    done = subprocess.run([sys.executable, "-c", says], capture_output=True, check=True)
    Path("seen").write_text(json.dumps([*SEEN, dict(os.environ), json.loads(done.stdout)]))
"""
SESSION = {
    "CLAUDE_CODE_TOKEN": "the session's",
    "CLAUDE_CONFIG_DIR": "the session's",
    "CLICOLOR": "0",
    "NO_COLOR": "1",
    "https_proxy": "http://the.session:1",
    "npm_config_noproxy": "*",
}


@pytest.mark.parametrize("given", [(), (PLAIN,)], ids=["with them", "without them"])
def test_what_the_session_holds_reaches_no_test(tmp_path: Path, given: tuple[str, ...]) -> None:
    """Neither a test's file as pytest reads it, nor a test, nor a process that a test starts."""
    session = outside(tmp_path, **SESSION, KEPT="the session's")
    done = run(tmp_path, SEES, *given, **SESSION, KEPT="the session's")
    assert done.returncode == 0, done.stdout
    for seen in json.loads((tmp_path / "seen").read_text(encoding="utf-8")):
        if given:
            assert held(seen) == {}
            left = {name: value for name, value in session.items() if name not in held(session)}
        else:
            folders = {name: Path(seen[name]) for name in PLANTED}
            assert held(seen) == {**GIVEN, **{name: str(path) for name, path in folders.items()}}
            for path in [*folders.values(), *(Path(seen[name]) for name in TEMPORARY)]:
                assert path.is_dir()
                assert path.is_relative_to(tmp_path / "own" / "pytest-of-alice")
            left = {n: v for n, v in session.items() if n not in {*held(session), *SET}}
        assert left.items() <= seen.items()
        assert left["KEPT"] == "the session's"


def test_no_file_that_the_planted_tests_leave_holds_what_this_session_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Such as a token, which would stand there in plain text for as long as pytest keeps it."""
    monkeypatch.setenv("A_TOKEN", "the token of this session")
    assert run(tmp_path, SEES).returncode == 0
    left = [path for path in tmp_path.rglob("*") if path.is_file()]
    assert tmp_path / "seen" in left
    assert [path for path in left if b"the token of this session" in path.read_bytes()] == []


# --- The tests' folders -------------------------------------------------------------------

PLACES = """
import json
import subprocess
import tempfile
from pathlib import Path


def test_places(tmp_path):
    made = subprocess.run(["sh", "-c", 'mktemp -d "$TMPDIR/tmp.XXXXXXXXXX"'], capture_output=True)
    Path("places").write_text(
        json.dumps([str(tmp_path), tempfile.mkdtemp(), made.stdout.decode()[:-1]])
    )
    raise ValueError
"""


def test_the_tests_folders_lie_where_the_session_s_do_and_pytest_clears_them(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "own" / "pytest-of-alice"
    for _ in range(5):
        assert run(tmp_path, PLACES).returncode == 1
        for place in json.loads((tmp_path / "places").read_text(encoding="utf-8")):
            assert Path(place).is_dir()
            assert FOLDER in Path(place).relative_to(folder).parts
    assert list(folder.parent.iterdir()) == [folder]
    left = sorted(path.name for path in folder.iterdir() if not path.is_symlink())
    assert left == ["pytest-2", "pytest-3", "pytest-4"]
    # Each folder that pytest removed held a link to the folder that this Python is installed in.
    assert Path(sys.executable).is_file()
    # Windows gives a folder to one person otherwise.
    assert sys.platform == "win32" or folder.stat().st_mode & 0o077 == 0


FINDS = """
import json
import shutil
import sys
from pathlib import Path


def test_finds(tmp_path):
    Path("found").write_text(json.dumps([str(tmp_path), sys.executable, shutil.which("git")]))
"""


@pytest.mark.parametrize(
    "given",
    ['"{0}"', "$FOUND", "{0}/a {0}/b", "'{0}/a' '{0}/b'"],
    ids=["in double quotes", "in a variable", "twice with no quotes", "twice in single quotes"],
)
def test_a_path_that_a_shell_misreads_lies_in_the_person_s_own_folder(
    tmp_path: Path, given: str
) -> None:
    """Or below the one where the command runs, as what follows a space in the path does. Where
    another user of the machine could make the place that the shell reads, the test would run that
    user's program, with what the person's session holds, and pass."""
    assert run(tmp_path, FINDS).returncode == 0
    for found in json.loads((tmp_path / "found").read_text(encoding="utf-8")):
        # By its path from alice's temporary folder, since this run's own has a hard name too.
        path = str(Path(found).relative_to(tmp_path / "own"))
        first, *rest = subprocess.run(
            ["sh", "-c", f"printf '%s\\n' {given.format(path)}"],
            env={"FOUND": path, "PATH": os.environ["PATH"]},
            capture_output=True,
            check=True,
            encoding="utf-8",
        ).stdout.splitlines()
        assert first not in (path, f"{path}/a")
        assert first.startswith("pytest-of-alice/pytest-0/")
        assert [word for word in rest if word.startswith("/")] == []


def test_a_process_has_its_own_surroundings_back_once_the_session_ends(tmp_path: Path) -> None:
    """As mutmut's has to, which runs pytest more than once."""
    twice = """
import os
import sys
import tempfile

import pytest

own = dict(os.environ), tempfile.gettempdir(), sys.executable
assert pytest.main() == pytest.main() == 0
assert own == (dict(os.environ), tempfile.gettempdir(), sys.executable)
"""
    write(tmp_path, PASSES)
    subprocess.run([sys.executable, "-c", twice], cwd=tmp_path, env=outside(tmp_path), check=True)


def test_a_temporary_folder_that_another_user_owns_stops_the_run(tmp_path: Path) -> None:
    if sys.platform == "win32":
        pytest.skip("Windows numbers no users")
    stranger = "\nME = os.getuid()\nos.getuid = lambda: ME + 1\n"
    done = run(tmp_path, PASSES, more=stranger)
    assert done.returncode != 0
    assert "passed" not in done.stdout
    folder = tmp_path / "own" / "pytest-of-alice"
    assert f"{folder} is not owned by the current user" in done.stdout


def test_a_pytest_that_a_test_starts_runs_none_of_the_installed_python_s_tests(
    tmp_path: Path,
) -> None:
    """Where the folder in which it looks for tests holds its own temporary folder, and there the
    link to the folder that Python is installed in, which here is no virtual environment, since
    pytest passes over one of those by itself."""
    installed = tmp_path / "installed"
    (installed / "bin").mkdir(parents=True)
    (installed / "test_python.py").write_text(
        "def test_python():\n    raise ValueError\n", encoding="utf-8"
    )
    (tmp_path / "started").mkdir()
    more = f"\nsys.executable = {str(installed / 'bin' / 'python')!r}\n"
    done = run(tmp_path / "started", PASSES, more=more)
    assert done.returncode == 0, done.stdout
    assert "1 passed" in done.stdout


# --- The option ---------------------------------------------------------------------------


@pytest.mark.parametrize("place", ["pytest.ini", "PYTEST_ADDOPTS"])
def test_the_surroundings_turned_off_anywhere_but_on_the_command_line_stop_the_run(
    tmp_path: Path, place: str
) -> None:
    if place == "PYTEST_ADDOPTS":
        done = run(tmp_path, PASSES, PYTEST_ADDOPTS=PLAIN)
    else:
        (tmp_path / place).write_text(f"[pytest]\naddopts = {PLAIN}\n", encoding="utf-8")
        done = run(tmp_path, PASSES)
    assert done.returncode == pytest.ExitCode.USAGE_ERROR
    assert "passed" not in done.stdout
    assert f"{PLAIN} counts on pytest's command line alone" in done.stderr


def test_a_run_without_the_surroundings_that_fails_says_so_last(tmp_path: Path) -> None:
    done = run(tmp_path, FAILS, PLAIN)
    assert done.returncode == 1
    assert "none of the hard surroundings" in last_line(done)
    assert done.stdout.count(PLAIN) == 1


def test_a_run_whose_test_file_cannot_be_read_names_the_option_last(tmp_path: Path) -> None:
    done = run(tmp_path, "raise ValueError\n")
    assert done.returncode == pytest.ExitCode.INTERRUPTED
    assert PLAIN in last_line(done)


@pytest.mark.parametrize(
    ("planted", "status"),
    [
        (PASSES, pytest.ExitCode.OK),
        ("def test_waits():\n    raise KeyboardInterrupt\n", pytest.ExitCode.INTERRUPTED),
    ],
    ids=["passes", "is stopped by a person"],
)
def test_a_run_in_the_surroundings_in_which_nothing_fails_names_no_option(
    tmp_path: Path, planted: str, status: pytest.ExitCode
) -> None:
    done = run(tmp_path, planted)
    assert done.returncode == status, done.stdout
    assert PLAIN not in done.stdout


@pytest.mark.parametrize(
    "planted", [FAILS, "import nothing_of_this_name\n"], ids=["a test", "its file"]
)
def test_the_colour_that_the_tests_get_colours_none_of_pytest_s_own_words(
    tmp_path: Path, planted: str
) -> None:
    done = run(tmp_path, planted, "--tb=line", "--junitxml=report")
    assert done.returncode != 0
    report = (tmp_path / "report").read_text(encoding="utf-8")
    # XML gives the character that starts a colour code by its number.
    assert "\x1b" not in done.stdout
    assert "#x1B" not in report


NEITHER_COUNTS = (
    "A run of the mutation gate with `--tests`, or of the tests with `--plain-surroundings`, does"
    " not count (DR-354, DR-355)."
)


def test_the_root_says_that_a_run_with_either_option_does_not_count() -> None:
    """Since each ends as a pass does, by whose exit code an agent goes."""
    assert NEITHER_COUNTS in " ".join((ROOT / "CLAUDE.md").read_text(encoding="utf-8").split())


# --- CI's one run without them ------------------------------------------------------------


def options_given(workflows: Mapping[str, Any]) -> list[tuple[str, str, str]]:
    """Each option whose run does not count that a job of these workflows holds, wherever it stands
    in the job, by the workflow's file and the job, once for each time."""
    return [
        (name, job, option)
        for name, workflow in workflows.items()
        for job, body in workflow["jobs"].items()
        for option in re.findall(f"{PLAIN}|{mutation_gate.TESTS}", json.dumps(body))
    ]


def test_one_job_of_ci_s_alone_gives_an_option_whose_run_does_not_count() -> None:
    """So that a test which passes in the surroundings alone fails there, one that rests on its
    machine in every other job, and a mutant that only some of the tests catch in the gate's.
    `tests/test_conventions.py` gives the command of the step that gives it."""
    assert options_given(workflows_running_the_tests()) == [("ci.yml", WINDOWS_JOB, PLAIN)]


def test_each_job_that_gives_an_option_whose_run_does_not_count_is_named() -> None:
    jobs = {
        "a step": {"steps": [{"run": f"{GATE} scripts/a.py \\\n  --tests tests/test_a.py"}]},
        "a matrix": {"strategy": {"matrix": {"files": ["scripts/a.py --tests tests/test_a.py"]}}},
        "both": {"env": {"PYTEST_ADDOPTS": PLAIN}, "steps": [{"run": f"pytest {PLAIN}"}]},
        "neither": {"steps": [{"run": "pytest"}]},
    }
    assert options_given({"a.yml": {"jobs": jobs}}) == [
        ("a.yml", "a step", "--tests"),
        ("a.yml", "a matrix", "--tests"),
        ("a.yml", "both", PLAIN),
        ("a.yml", "both", PLAIN),
    ]


# --- The stand-in for git -----------------------------------------------------------------


def stand_in(folder: Path, git: Path | None = None) -> Path:
    """The stand-in for this git, or for the one on the `PATH`, in a new folder."""
    if sys.platform == "win32":
        pytest.skip("Windows runs no shell script as a program, and gets no stand-in for git")
    folder.mkdir()
    conftest.word_git_otherwise(folder, str(git or shutil.which("git")))
    return folder / "git"


@pytest.mark.parametrize(
    ("message", "heard"),
    [
        ("", ""),
        ("fatal: no\nTry \u00e9 again\n", "fAtAl: nO \u00f8\nTrY \u00e9 AgAIn \u00f8\n"),
        ("no line feed", "nO lInE fEEd \u00f8\n"),
        ("100%s \\n $x\n", "100%s \\n $x \u00f8\n"),
    ],
    ids=["none", "two lines", "no line feed", "signs of a shell's"],
)
def test_what_git_does_comes_through_its_changed_words(
    tmp_path: Path, message: str, heard: str
) -> None:
    said = shlex.quote(message)
    git = f"printf '<%s>' \"$@\"\ncat\nprintf '\\377\\000'\nprintf %s {said} >&2\nexit 7"
    with_programs(tmp_path / "own", git=git)
    done = subprocess.run(
        [stand_in(tmp_path / "it's", tmp_path / "own" / "git"), "-c", "a  b", "", "$x"],
        input=b"\x00in\xff",
        capture_output=True,
    )
    assert done.returncode == 7
    assert done.stdout == b"<-c><a  b><><$x>\x00in\xff\xff\x00"
    assert done.stderr == heard.encode()


@pytest.mark.parametrize("path", ["{own}:/a:/b", "/a:{own}:/b", "/a:/b:{own}"])
def test_git_gets_the_rest_of_the_path_and_no_file_that_the_stand_in_opened(
    tmp_path: Path, path: str
) -> None:
    """And no empty entry on the path, which would name the folder that git runs in."""
    git = "printf %s \"$PATH\"\n(echo >&3) 2> /dev/null && printf ' and a file'"
    with_programs(tmp_path / "own", git=git)
    done = subprocess.run(
        [stand_in(tmp_path / "programs", tmp_path / "own" / "git")],
        env={"PATH": path.format(own=tmp_path / "programs")},
        capture_output=True,
    )
    assert done.stdout == b"/a:/b"


def test_the_words_of_git_are_changed_as_bytes_whatever_the_session_s_language(
    tmp_path: Path,
) -> None:
    """Since a `sed` can stop at a byte that is no text in that language, and lose the message."""
    sed = 'cat > /dev/null\nprintf %s "$LC_ALL"'
    path = with_programs(tmp_path / "own", git="echo a message >&2", sed=sed)
    done = subprocess.run(
        [stand_in(tmp_path / "programs", tmp_path / "own" / "git")],
        env={"LC_ALL": "da_DK.UTF-8", "PATH": path},
        capture_output=True,
    )
    assert done.stderr == b"C"


@pytest.mark.parametrize("before", [True, False], ids=["before it", "after it"])
def test_another_git_beside_the_one_with_changed_words_runs_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, before: bool
) -> None:
    """One that a test puts before it, and that runs by its whole path the one found before it, and
    a person's own after it, which takes its own folder off `PATH` and runs the next one."""
    calls = shlex.quote(str(tmp_path / "calls"))
    # The fifth call stops a round without end.
    counts = f'echo >> {calls}\n[ "$(wc -l < {calls})" -lt 5 ] || exit 9\n'
    programs = tmp_path / "programs"
    if before:
        stand_in(programs)
        monkeypatch.setenv("PATH", str(programs), prepend=os.pathsep)
        git = f'{counts}exec {shlex.quote(str(programs))}/git "$@"'
        monkeypatch.setenv("PATH", with_programs(tmp_path / "test", git=git))
    else:
        own = shlex.quote(str(tmp_path / "own"))
        rest = f"PATH=$(printf %s \"$PATH\" | tr : '\\n' | grep -vxF {own} | paste -sd : -)\n"
        git = f'{counts}{rest}exec git "$@"'
        monkeypatch.setenv("PATH", with_programs(tmp_path / "own", git=git))
        stand_in(programs, tmp_path / "own" / "git")
        monkeypatch.setenv("PATH", str(programs), prepend=os.pathsep)
    done = subprocess.run(["git", "--version"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("git version ")
    assert (tmp_path / "calls").read_text(encoding="utf-8") == "\n"


# --- The stand-in for diff ----------------------------------------------------------------


def diff_stand_in(folder: Path, diff: Path | None = None) -> Path:
    """The stand-in for this diff, or for this machine's own, in a new folder, rather than for
    the surroundings' stand-in first on the `PATH`, which would quote each name twice."""
    if sys.platform == "win32":
        pytest.skip("Windows runs no shell script as a program, and gets no stand-in for diff")
    folder.mkdir()
    conftest.word_diff_otherwise(folder, str(diff or plain_diff()), sys.executable)
    return folder / "diff"


def two_folders(root: Path) -> tuple[Path, Path]:
    """Two folders that differ by a file that one alone holds, a file of text and one of bytes
    that differ, and a folder that both hold. A file that is a folder in the other is left out:
    what CI's diff writes of it is not known (DR-398)."""
    first, second = root / "it's a $b", root / "plain"
    for folder in (first, second):
        (folder / "both").mkdir(parents=True)
    (first / "alone").write_text("x\n", encoding="utf-8")
    (first / "differs").write_text("Only in a: b\n", encoding="utf-8")
    (second / "differs").write_text("y\n", encoding="utf-8")
    (first / "bytes").write_bytes(b"\0a")
    (second / "bytes").write_bytes(b"\0b")
    return first, second


def in_quotes(name: str) -> str:
    """A name between apostrophes, each of its own written as a shell reads it there."""
    return "'" + name.replace("'", "'\\''") + "'"


def test_diff_s_lines_that_name_a_file_put_a_name_with_a_shell_s_sign_in_quotes(
    tmp_path: Path,
) -> None:
    first, second = two_folders(tmp_path / "folders")
    # A diff that writes names bare, as GNU diffutils 3.10 does, whatever this machine's does.
    bare = (
        'case $1 in -q) printf "Files %s/differs and %s/differs differ\\n" "$2" "$3" ;;\n'
        '*) printf "Only in %s: alone\\n" "$1"\n'
        '   printf "Common subdirectories: %s/both and %s/both\\n" "$1" "$2"\n'
        '   printf "Binary files %s/bytes and %s/bytes differ\\n" "$1" "$2"\n'
        '   printf "< Only in a: b\\n> y\\n" ;;\n'
        "esac\nexit 1"
    )
    with_programs(tmp_path / "own", diff=bare)
    stand_in = diff_stand_in(tmp_path / "programs", tmp_path / "own" / "diff")
    # By names from their folder, so that what is quoted does not rest on the path above it.
    done = subprocess.run(
        [stand_in, first.name, second.name],
        cwd=first.parent,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 1, done.stderr
    lines = done.stdout.splitlines()
    assert f"Only in {in_quotes(first.name)}: alone" in lines
    assert f"Common subdirectories: {in_quotes(first.name + '/both')} and plain/both" in lines
    assert f"Binary files {in_quotes(first.name + '/bytes')} and plain/bytes differ" in lines
    # The text of a file is left as it is, whatever it holds.
    assert "< Only in a: b" in lines and "> y" in lines
    briefly = subprocess.run(
        [stand_in, "-q", first.name, second.name],
        cwd=first.parent,
        capture_output=True,
        text=True,
    )
    assert f"Files {in_quotes(first.name + '/differs')} and plain/differs differ" in (
        briefly.stdout.splitlines()
    )


@pytest.mark.parametrize(
    ("name", "written"),
    [
        ("plain/a-b_c.d", "plain/a-b_c.d"),
        ("it's", '"it\'s"'),
        ("it's $x", "'it'\\''s $x'"),
        ("a b", "'a b'"),
        ("'given'", "\"'given'\""),
        ("tilde~in", "tilde~in"),
        ("hash#in", "hash#in"),
        ("~first", "'~first'"),
        ("#first", "'#first'"),
    ],
)
def test_a_name_is_quoted_as_the_newer_diff_quotes_it(
    tmp_path: Path, name: str, written: str
) -> None:
    (tmp_path / name).mkdir(parents=True)
    (tmp_path / name / "f").write_text("", encoding="utf-8")
    (tmp_path / "other").mkdir()
    # A diff that writes the name bare, whatever this machine's does.
    with_programs(tmp_path / "own", diff='printf "Only in %s: f\\n" "$2"')
    done = subprocess.run(
        [diff_stand_in(tmp_path / "programs", tmp_path / "own" / "diff"), "-r", name, "other"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert done.stdout == f"Only in {written}: f\n"


def test_what_diff_does_comes_through_the_stand_in(tmp_path: Path) -> None:
    diff = "printf '<%s>' \"$@\"\ncat\nprintf 'said\\377' >&2\nexit 2"
    with_programs(tmp_path / "own", diff=diff)
    done = subprocess.run(
        [diff_stand_in(tmp_path / "it's", tmp_path / "own" / "diff"), "-c", "a  b", ""],
        input=b"in",
        capture_output=True,
    )
    assert done.returncode == 2
    assert done.stdout == b"<-c><a  b><>in"
    assert done.stderr == b"said\xff"


def test_a_diff_ended_by_a_signal_ends_the_stand_in_as_a_shell_gives_it(tmp_path: Path) -> None:
    with_programs(tmp_path / "own", diff="kill -TERM $$")
    done = subprocess.run(
        [diff_stand_in(tmp_path / "programs", tmp_path / "own" / "diff")], capture_output=True
    )
    assert (done.returncode, done.stderr) == (128 + signal.SIGTERM, b"")


def test_a_reader_that_stops_reading_ends_the_stand_in_as_it_ends_diff(tmp_path: Path) -> None:
    with_programs(tmp_path / "own", diff="yes | head -c 1000000")
    stand_in = diff_stand_in(tmp_path / "programs", tmp_path / "own" / "diff")
    # A reader that takes one line and goes, as `| head -1` does.
    with subprocess.Popen([stand_in], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as done:
        assert done.stdout is not None and done.stderr is not None
        done.stdout.readline()
        done.stdout.close()
        said = done.stderr.read()
    assert (done.returncode, said) == (128 + signal.Signals["SIGPIPE"], b"")


def test_diff_gets_the_rest_of_the_path(tmp_path: Path) -> None:
    with_programs(tmp_path / "own", diff='printf %s "$PATH"')
    programs = tmp_path / "programs"
    done = subprocess.run(
        [diff_stand_in(programs, tmp_path / "own" / "diff")],
        env={"PATH": f"{programs}:/a:/b"},
        capture_output=True,
    )
    assert done.stdout == b"/a:/b"


@pytest.mark.skipif(sys.platform == "win32", reason="the planted diff is a shell script")
def test_a_diff_that_quotes_names_already_comes_through_the_surroundings_as_it_writes(
    tmp_path: Path,
) -> None:
    quoting = tmp_path / "quoting"
    path = with_programs(quoting, diff="printf \"Only in 'a b': f\\n\"; exit 1")
    planted = (
        "import shutil, subprocess\n\n"
        "def test_diff():\n"
        f"    assert shutil.which('diff') == {str(quoting / 'diff')!r}\n"
        "    done = subprocess.run(['diff', '-r', 'x', 'y'], capture_output=True, text=True)\n"
        "    assert done.stdout == \"Only in 'a b': f\\n\"\n"
    )
    (tmp_path / "run").mkdir()
    done = run(tmp_path / "run", planted, PATH=path)
    assert done.returncode == 0, done.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="the planted diff is a shell script")
@pytest.mark.parametrize(
    ("written", "bare"),
    [
        ("Only in a b: f", True),
        ("Only in 'a b': f", False),
        ('Only in "a b": f', False),
        # A diff in another language is left as it writes.
        ("Nur in a b: f", False),
    ],
)
def test_a_diff_is_known_to_write_names_bare_by_how_it_writes_one(
    tmp_path: Path, written: str, bare: bool
) -> None:
    with_programs(tmp_path / "own", diff=f"printf '%s\\n' {shlex.quote(written)}; exit 1")
    assert conftest.writes_names_bare(str(tmp_path / "own" / "diff")) is bare


def test_the_surroundings_give_a_stand_in_for_diff_only_where_diff_writes_names_bare(
    request: pytest.FixtureRequest,
) -> None:
    """A diff that quotes names already, as CI's does, is left as it is: a stand-in over it
    would quote each name twice."""
    if sys.platform == "win32":
        pytest.skip("Windows runs no shell script as a program, and gets no stand-in for diff")
    if request.config.getoption(PLAIN):
        pytest.skip(
            "a run with none of the surroundings gives no stand-in: `surround` returns first"
        )
    found = shutil.which("diff")
    assert found is not None
    first = os.environ["PATH"].split(os.pathsep)[0]
    assert (Path(found).parent == Path(first)) is conftest.writes_names_bare(str(plain_diff()))


def test_a_program_that_diff_reads_from_a_descriptor_comes_through(tmp_path: Path) -> None:
    """bash gives diff each `<(...)` as a descriptor that the stand-in's diff must keep."""
    stand_in = diff_stand_in(tmp_path / "programs")
    command = f"{shlex.quote(str(stand_in))} <(echo a) <(echo b)"
    done = subprocess.run(["bash", "-c", command], capture_output=True, text=True)
    assert (done.returncode, done.stdout) == (1, "1c1\n< a\n---\n> b\n"), done.stderr


@pytest.mark.parametrize(
    "options",
    [
        ["-D", "X"],
        ["-DX"],
        ["--ifdef=X"],
        ["--line-format=%L"],
        ["--old-line-format=%L", "--new-line-format=%L", "--unchanged-line-format=%L"],
        ["--changed-group-format=%<%>"],
        ["-y"],
        ["--side-by-side"],
        ["-e"],
        ["--ed"],
        ["-f"],
        ["-n"],
        ["--rcs"],
    ],
)
def test_a_file_s_own_text_that_reads_as_a_line_of_diff_s_is_left_as_it_is(
    tmp_path: Path, options: list[str]
) -> None:
    """Where diff writes the files' text in a form of its own, a line of it can read as one
    that names files."""
    (tmp_path / "old").write_text("Only in my dir: a b\n", encoding="utf-8")
    (tmp_path / "new").write_text("Files x y and z w differ\n", encoding="utf-8")
    real = str(plain_diff())
    command = [*options, "old", "new"]
    own = subprocess.run([real, *command], cwd=tmp_path, capture_output=True, text=True)
    stood = subprocess.run(
        [diff_stand_in(tmp_path / "programs", Path(real)), *command],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert (stood.returncode, stood.stdout) == (own.returncode, own.stdout)


def test_diff_s_message_names_it_as_diff_run_by_its_name_does(tmp_path: Path) -> None:
    real = str(plain_diff())
    own = subprocess.run(
        ["diff", "nothing", "other"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        executable=real,
    )
    stood = subprocess.run(
        [diff_stand_in(tmp_path / "programs", Path(real)), "nothing", "other"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert own.stderr.startswith("diff: ")
    assert (stood.returncode, stood.stderr) == (own.returncode, own.stderr)


def test_the_stand_in_is_written_whole_whatever_its_paths_hold(tmp_path: Path) -> None:
    """Each path is quoted as itself, whatever placeholder another holds."""
    if sys.platform == "win32":
        pytest.skip("Windows runs no shell script as a program, and gets no stand-in for diff")
    folder = tmp_path / "x @DIFF@ y"
    folder.mkdir()
    own = tmp_path / "own"
    with_programs(own, diff='printf %s "$PATH"')
    conftest.word_diff_otherwise(folder, str(own / "diff"), sys.executable)
    done = subprocess.run(
        [str(folder / "diff")], env={"PATH": f"{folder}:/a"}, capture_output=True, text=True
    )
    assert (done.returncode, done.stdout) == (0, "/a"), done.stderr
