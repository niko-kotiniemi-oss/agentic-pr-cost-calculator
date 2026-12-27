"""Every run of the tests has the same hard surroundings.

R339 in `project-standards`, design decision 31 of `add-pr-cost-calculator` and DR-352 give what
these tests hold. As a session starts, `tests/conftest.py` takes away what the session holds of
the surroundings and gives each test hard ones: pytest's own temporary folder under an awkward
name, a Python by a path in it, a stand-in for git that words git's messages otherwise, and
variables that ask for colour, name a proxy with a password and are Claude Code's.
`--plain-surroundings` turns them off. The planted tests below run in a process of their own, with
a copy of this folder's conftest, for a person named alice whose own temporary folder is `own`.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import conftest
import pytest
from test_conventions import WINDOWS_JOB
from test_no_network import workflows_running_the_tests
from test_repository import ROOT

PLAIN = "--plain-surroundings"
# The surroundings as every run has to give them: the name of the folder in which pytest makes a
# person's temporary folders, before the person's own, and the variables of one value everywhere.
FOLDER = "pytest-of-it's \u00f8 $x-"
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
SET = ("LOGNAME", "PATH", *TEMPORARY)


def outside(folder: Path, **variables: str) -> dict[str, str]:
    """The environment in which alice starts the planted tests of this folder. It holds nothing else
    of this session's, whose tokens a planted test would write to its files."""
    own = {name: os.environ[name] for name in ("HOME", "PATH", "SYSTEMROOT") if name in os.environ}
    alice = {"LOGNAME": "alice", "TMPDIR": str(folder / "own"), "USER": "bob"}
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


def test_no_colour():
    says = "import os; print('red' if 'FORCE_COLOR' in os.environ else 'plain')"
    done = subprocess.run([sys.executable, "-c", says], capture_output=True, text=True)
    assert done.stdout == "plain\\n"


def test_no_password():
    assert "@" not in urllib.request.getproxies().get("http", "")


def test_no_folder_of_claude_code_s():
    assert "CLAUDE_CONFIG_DIR" not in os.environ
"""


def test_a_test_that_rests_on_its_machine_fails_where_it_is_written(tmp_path: Path) -> None:
    git = plant(tmp_path / "programs", "echo \"git: '$1' is not a git command.\" >&2\nexit 1\n")
    path = f"{git.parent}{os.pathsep}{os.environ['PATH']}"
    hard = run(tmp_path, WEAK, OWN=str(tmp_path / "own"), PATH=path)
    failed = re.findall(r"^FAILED test_planted\.py::(\w+)", hard.stdout, re.M)
    assert sorted(failed) == sorted(re.findall(r"^def (test_\w+)", WEAK, re.M))
    assert PLAIN in last_line(hard)
    plain = run(tmp_path, WEAK, PLAIN, OWN=str(tmp_path / "own"), PATH=path)
    assert plain.returncode == 0, plain.stdout
    assert "none of the hard surroundings" in last_line(plain)


def held(environ: Mapping[str, str]) -> dict[str, str]:
    """The variables of this environment that the surroundings take away and give."""
    words = ("CLAUDE", "COLOR", "PROXY")
    return {n: v for n, v in environ.items() if any(word in n.upper() for word in words)}


def test_this_run_has_the_surroundings(request: pytest.FixtureRequest, tmp_path: Path) -> None:
    """In each run of the tests, or none of them where its command line turns them off."""
    done = subprocess.run(["git", "no-command"], capture_output=True, text=True)
    assert done.returncode == 1
    if request.config.getoption(PLAIN):
        assert held(os.environ) == {}
        assert FOLDER not in str(tmp_path) + sys.executable
        assert not done.stderr.endswith("\u00f8\n")
    else:
        assert held(os.environ) == {**GIVEN, **{name: os.environ[name] for name in PLANTED}}
        assert FOLDER in str(tmp_path)
        # Windows asks for a right to make the link.
        assert sys.platform == "win32" or FOLDER in sys.executable
        assert done.stderr.endswith("\u00f8\n")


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
                assert path.is_relative_to(tmp_path / "own" / f"{FOLDER}alice")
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
    folder = tmp_path / "own" / f"{FOLDER}alice"
    for _ in range(5):
        assert run(tmp_path, PLACES).returncode == 1
        for place in json.loads((tmp_path / "places").read_text(encoding="utf-8")):
            assert Path(place).is_dir()
            assert Path(place).is_relative_to(folder)
    assert list(folder.parent.iterdir()) == [folder]
    left = sorted(path.name for path in folder.iterdir() if not path.is_symlink())
    assert left == ["pytest-2", "pytest-3", "pytest-4"]
    # Each folder that pytest removed held a link to the folder that this Python is installed in.
    assert Path(sys.executable).is_file()
    # Windows gives a folder to one person otherwise.
    assert sys.platform == "win32" or folder.stat().st_mode & 0o077 == 0


PASSES = "def test_passes():\n    pass\n"


def test_a_pytest_that_a_test_starts_has_the_same_folder_name(tmp_path: Path) -> None:
    name = f"{FOLDER}alice".removeprefix("pytest-of-")
    assert run(tmp_path, PASSES, LOGNAME=name).returncode == 0
    assert [path.name for path in (tmp_path / "own").iterdir()] == [f"{FOLDER}alice"]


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


def test_an_account_with_no_name_runs_the_tests(tmp_path: Path) -> None:
    nameless = """
import pwd


def nobody(uid):
    raise KeyError(uid)


pwd.getpwuid = nobody
"""
    unset = dict.fromkeys(("LOGNAME", "USER", "LNAME", "USERNAME"), "")
    done = run(tmp_path, PASSES, more=nameless, **unset)
    assert done.returncode == 0, done.stdout
    assert [path.name for path in (tmp_path / "own").iterdir()] == [f"{FOLDER}unknown"]


def test_a_temporary_folder_that_another_user_owns_stops_the_run(tmp_path: Path) -> None:
    stranger = "\nME = os.getuid()\nos.getuid = lambda: ME + 1\n"
    done = run(tmp_path, PASSES, more=stranger)
    assert done.returncode != 0
    assert "passed" not in done.stdout
    folder = tmp_path / "own" / f"{FOLDER}alice"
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
    done = run(tmp_path, "def test_fails():\n    raise ValueError\n", PLAIN)
    assert done.returncode == 1
    assert "none of the hard surroundings" in last_line(done)
    assert done.stdout.count(PLAIN) == 1


def test_a_run_whose_test_file_cannot_be_read_names_the_option_last(tmp_path: Path) -> None:
    done = run(tmp_path, "raise ValueError\n")
    assert done.returncode == pytest.ExitCode.INTERRUPTED
    assert PLAIN in last_line(done)


def test_a_run_that_passes_in_the_surroundings_names_no_option(tmp_path: Path) -> None:
    done = run(tmp_path, PASSES)
    assert done.returncode == 0, done.stdout
    assert PLAIN not in done.stdout


NEITHER_COUNTS = (
    "A run of the mutation gate with `--tests`, or of the tests with `--plain-surroundings`, does"
    " not count (DR-352, DR-354)."
)


def test_the_root_says_that_a_run_with_either_option_does_not_count() -> None:
    """Since each ends as a pass does, by whose exit code an agent goes."""
    assert NEITHER_COUNTS in " ".join((ROOT / "CLAUDE.md").read_text(encoding="utf-8").split())


# --- CI's one run without them ------------------------------------------------------------


def option_problems(name: str, workflow: Any) -> list[str]:
    """Each job of a workflow that holds PLAIN, wherever it stands in the job, but for CI's job
    WINDOWS_JOB, which holds it once, in the step whose command `tests/test_conventions.py`
    gives."""
    due = {("ci.yml", WINDOWS_JOB): 1}
    return [
        f"{name}: the job `{job}` gives {PLAIN} {given} times, not {expected}"
        for job, body in workflow["jobs"].items()
        if (given := json.dumps(body).count(PLAIN)) != (expected := due.get((name, job), 0))
    ]


def test_one_job_of_ci_s_alone_runs_the_tests_without_the_surroundings() -> None:
    """So that a test which passes in the surroundings alone fails there, and one that rests on
    its machine in every other job."""
    assert [
        problem
        for name, workflow in workflows_running_the_tests().items()
        for problem in option_problems(name, workflow)
    ] == []


def workflow_of(name: str, **keys: Any) -> dict[str, Any]:
    """A workflow with one job of this name, which runs the tests without the surroundings, and
    these keys beside its steps."""
    return {"jobs": {name: {"steps": [{"run": f"pytest {PLAIN}"}], **keys}}}


@pytest.mark.parametrize(
    ("file", "workflow", "problems"),
    [
        ("ci.yml", workflow_of(WINDOWS_JOB), []),
        ("ci.yml", workflow_of("python"), [f"the job `python` gives {PLAIN} 1 times, not 0"]),
        (
            "nightly.yml",
            workflow_of(WINDOWS_JOB),
            [f"the job `{WINDOWS_JOB}` gives {PLAIN} 1 times, not 0"],
        ),
        (
            "ci.yml",
            workflow_of(WINDOWS_JOB, steps=[{"run": "pytest"}]),
            [f"the job `{WINDOWS_JOB}` gives {PLAIN} 0 times, not 1"],
        ),
        (
            "ci.yml",
            workflow_of(WINDOWS_JOB, env={"PYTEST_ADDOPTS": PLAIN}),
            [f"the job `{WINDOWS_JOB}` gives {PLAIN} 2 times, not 1"],
        ),
    ],
    ids=["the one", "another job", "another workflow", "the one without it", "elsewhere in it"],
)
def test_a_job_of_a_workflow_that_gives_the_option_otherwise_is_named(
    file: str, workflow: dict[str, Any], problems: list[str]
) -> None:
    assert option_problems(file, workflow) == [f"{file}: {problem}" for problem in problems]


# --- The stand-in for git -----------------------------------------------------------------


def plant(folder: Path, text: str) -> Path:
    """Write a `git` of this shell text into a new folder."""
    folder.mkdir()
    git = folder / "git"
    git.write_text(f"#!/bin/sh\n{text}", encoding="utf-8")
    git.chmod(0o755)
    return git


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
    git = plant(
        tmp_path / "own",
        f"printf '<%s>' \"$@\"\ncat\nprintf '\\377\\000'\nprintf %s {said} >&2\nexit 7\n",
    )
    (tmp_path / "it's").mkdir()
    conftest.word_git_otherwise(tmp_path / "it's", str(git))
    done = subprocess.run(
        [tmp_path / "it's" / "git", "-c", "a  b", "", "$x"],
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
    git = plant(
        tmp_path / "own", "printf %s \"$PATH\"\n(echo >&3) 2> /dev/null && printf ' and a file'\n"
    )
    (tmp_path / "programs").mkdir()
    conftest.word_git_otherwise(tmp_path / "programs", str(git))
    done = subprocess.run(
        [tmp_path / "programs" / "git"],
        env={"PATH": path.format(own=tmp_path / "programs")},
        capture_output=True,
    )
    assert done.stdout == b"/a:/b"


def test_the_words_of_git_are_changed_as_bytes_whatever_the_session_s_language(
    tmp_path: Path,
) -> None:
    """Since a `sed` can stop at a byte that is no text in that language, and lose the message."""
    git = plant(tmp_path / "own", "echo a message >&2\n")
    sed = git.with_name("sed")
    sed.write_text('#!/bin/sh\ncat > /dev/null\nprintf %s "$LC_ALL"\n', encoding="utf-8")
    sed.chmod(0o755)
    (tmp_path / "programs").mkdir()
    conftest.word_git_otherwise(tmp_path / "programs", str(git))
    done = subprocess.run(
        [tmp_path / "programs" / "git"],
        env={"LC_ALL": "da_DK.UTF-8", "PATH": f"{git.parent}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True,
    )
    assert done.stderr == b"C"


@pytest.mark.parametrize("before", [True, False], ids=["before it", "after it"])
def test_another_git_beside_the_one_with_changed_words_runs_once(
    tmp_path: Path, before: bool
) -> None:
    """One that a test puts before it, and that runs by its whole path the one found before it, and
    a person's own after it, which takes its own folder off `PATH` and runs the next one."""
    calls = shlex.quote(str(tmp_path / "calls"))
    # The fifth call stops a round without end.
    counts = f'echo >> {calls}\n[ "$(wc -l < {calls})" -lt 5 ] || exit 9\n'
    programs = tmp_path / "programs"
    programs.mkdir()
    if before:
        conftest.word_git_otherwise(programs, str(shutil.which("git")))
        git = plant(tmp_path / "test", f'{counts}exec {shlex.quote(str(programs))}/git "$@"\n')
        path = [git.parent, programs]
    else:
        own = shlex.quote(str(tmp_path / "own"))
        rest = f"PATH=$(printf %s \"$PATH\" | tr : '\\n' | grep -vxF {own} | paste -sd : -)\n"
        git = plant(tmp_path / "own", f'{counts}{rest}exec git "$@"\n')
        conftest.word_git_otherwise(programs, str(git))
        path = [programs, git.parent]
    environ = {**os.environ, "PATH": os.pathsep.join([*map(str, path), os.environ["PATH"]])}
    done = subprocess.run(["git", "--version"], env=environ, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("git version ")
    assert (tmp_path / "calls").read_text(encoding="utf-8") == "\n"
