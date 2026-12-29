"""No test, and no process that a test starts, reaches the network.

R325, R326 and R332 in `project-standards`, design decision 27 of `add-pr-cost-calculator`,
DR-329 and DR-341 give what these tests hold. `tests/conftest.py` fails a test that opens a
connection or looks up a host, naming the address or the host, even where the code under test
caught the error, loads the Hypothesis profile that CI derandomises, and takes the session's
git variables away. CI runs the tests in a network namespace of their own after the probe
`scripts/no_network.py`, and runs the probe outside it too, where it must fail. The planted
tests below run in a process of their own, with a copy of this folder's conftest.
"""

from __future__ import annotations

import json
import os
import re
import runpy
import socket
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import install_shellcheck
import no_network
import pytest
from conftest import hypothesis_profile, named
from hypothesis import settings
from test_documentation import workflows
from test_repository import ROOT, RUNS_TESTS, load_workflow, unique_keys

pytest_plugins = ("pytester",)

CONFTEST = Path(__file__).with_name("conftest.py")
PROBE = "python scripts/no_network.py"
# The step that runs the probe outside the namespace and fails where the probe passes there.
OUTSIDE = f"! {PROBE}"
# The command by which CI runs the mutation gate, whose script runs mutmut, which runs pytest;
# the files that it runs follow (R330).
GATE = "python scripts/mutation_gate.py"
# The command by which CI runs the tests in a network namespace of their own, which the
# commands that it runs there follow, quoted.
UNSHARE = "unshare --user --map-current-user --net -- bash -c"
NAMESPACE = re.compile(re.escape(UNSHARE) + r" '(?P<inner>[^']*)'")


def namespaced(inner: str) -> str:
    """The command that runs `inner` in a network namespace of its own, as CI runs it."""
    return f"{UNSHARE} '{inner}'"


# A shell's operators and substitutions, by which a command after the probe could run the
# tests where the probe failed, run them in the background, or run something in their place.
SHELL_SIGNS = re.compile(r"[|;&<>`\n]|\$\(")
# A command whose program is pytest or mutmut, by its name or as a module that a Python runs, or
# the mutation gate's script.
RUNS_AS_PROGRAM = re.compile(
    r"(?:^(?:\S*/)?|\s-m\s+)(?:py\.?test|mutmut)(?:\s|$)|^" + re.escape(GATE) + r"(?:\s|$)"
)
# The programs that a step may run after the probe in the namespace: coverage.py, pytest and a
# Python. Any other, an assignment, `env` or `export` among them, could set a variable for
# the tests, as PYTEST_ADDOPTS, while the step's command reads as written (R325).
TEST_PROGRAMS = re.compile(r"(?:[^\s=]*/)?(?:coverage|py\.?test|python(?:\d+(?:\.\d+)*)?)(?:\s|$)")


def run_planted(pytester: pytest.Pytester, tests: str) -> pytest.RunResult:
    """The planted tests, run by pytest in a process of its own under this folder's conftest."""
    pytester.makeconftest(CONFTEST.read_text(encoding="utf-8"))
    pytester.makepyfile(test_planted=tests)
    return pytester.runpytest_subprocess("-p", "no:cacheprovider")


# --- The guard ----------------------------------------------------------------------------


def test_a_test_that_connects_fails_and_names_the_address(pytester: pytest.Pytester) -> None:
    done = run_planted(
        pytester,
        """
import socket

def test_connects():
    with socket.socket() as sock:
        sock.connect(("192.0.2.1", 80))
""",
    )
    done.assert_outcomes(failed=1)
    assert "connects to 192.0.2.1:80" in done.stdout.str()


def test_a_test_that_looks_up_a_host_fails_and_names_the_host(pytester: pytest.Pytester) -> None:
    done = run_planted(
        pytester,
        """
import socket

def test_looks_up():
    socket.getaddrinfo("example.invalid", 443)
""",
    )
    done.assert_outcomes(failed=1)
    assert "looks up example.invalid" in done.stdout.str()


# Each call that the guard refuses, in a test that catches the error, as a client that
# retries on OSError does, with what the failure must name.
CAUGHT = {
    "connect": ('socket.socket().connect(("192.0.2.1", 80))', "connects to 192.0.2.1:80"),
    "connect_ex": ('socket.socket().connect_ex(("192.0.2.2", 80))', "connects to 192.0.2.2:80"),
    "sendto": (
        'socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("192.0.2.3", 53))',
        "sends to 192.0.2.3:53",
    ),
    "sendto_with_flags": (
        'socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", 0, ("192.0.2.4", 53))',
        "sends to 192.0.2.4:53",
    ),
    "sendmsg": (
        "socket.socket(socket.AF_INET, socket.SOCK_DGRAM)"
        '.sendmsg([b"x"], [], 0, ("192.0.2.9", 53))',
        "sends to 192.0.2.9:53",
    ),
    "getaddrinfo": (
        'socket.getaddrinfo("one.example.invalid", 443)',
        "looks up one.example.invalid",
    ),
    "getaddrinfo_by_name": (
        'socket.getaddrinfo(host="ten.example.invalid", port=443)',
        "looks up ten.example.invalid",
    ),
    "gethostbyname": (
        'socket.gethostbyname("two.example.invalid")',
        "looks up two.example.invalid",
    ),
    "gethostbyname_ex": (
        'socket.gethostbyname_ex("three.example.invalid")',
        "looks up three.example.invalid",
    ),
    "gethostbyaddr": ('socket.gethostbyaddr("192.0.2.5")', "looks up 192.0.2.5"),
    "getnameinfo": ('socket.getnameinfo(("192.0.2.6", 80), 0)', "looks up 192.0.2.6:80"),
    # A client of the standard library with no proxy, which it would otherwise take from the
    # environment and look up in place of the address.
    "urlopen": (
        'urllib.request.build_opener(urllib.request.ProxyHandler({})).open("http://192.0.2.7/",'
        " timeout=1)",
        "looks up 192.0.2.7",
    ),
    "tls": (
        'ssl.create_default_context().wrap_socket(socket.socket(), server_hostname="x")'
        '.connect(("192.0.2.8", 443))',
        "connects to 192.0.2.8:443",
    ),
}


def test_a_test_that_catches_the_guard_s_error_still_fails(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    # As behind a proxy, which the planted client of the standard library must not take.
    monkeypatch.setenv("http_proxy", "http://proxy.invalid:3128")
    tests = "import socket\nimport ssl\nimport urllib.request\n" + "".join(
        f"\n\ndef test_{name}():\n    try:\n        {call}\n    except OSError:\n        pass\n"
        for name, (call, _) in CAUGHT.items()
    )
    done = run_planted(pytester, tests)
    done.assert_outcomes(failed=len(CAUGHT))
    output = done.stdout.str()
    assert [what for _, what in CAUGHT.values() if what not in output] == []


def test_a_message_between_a_pair_of_local_sockets_passes(pytester: pytest.Pytester) -> None:
    done = run_planted(
        pytester,
        """
import socket

def test_pair():
    one, two = socket.socketpair()
    with one, two:
        assert one.sendmsg([b"x"]) == 1
        assert one.sendmsg([b"y"], [], 0, None) == 1
        assert two.recv(2) == b"xy"
""",
    )
    done.assert_outcomes(passed=1)


@pytest.mark.parametrize(
    ("address", "name"),
    [
        (("192.0.2.1", 80), "192.0.2.1:80"),
        (("2001:db8::1", 80, 0, 0), "[2001:db8::1]:80"),
        ("/run/planted.sock", "/run/planted.sock"),
        (("192.0.2.1",), "('192.0.2.1',)"),
    ],
)
def test_an_address_is_named_as_a_reader_names_it(address: object, name: str) -> None:
    assert named(address) == name


def test_a_test_whose_fixture_connects_fails(pytester: pytest.Pytester) -> None:
    done = run_planted(
        pytester,
        """
import socket
import pytest

@pytest.fixture
def connected():
    try:
        with socket.socket() as sock:
            sock.connect(("192.0.2.9", 80))
    except OSError:
        pass

def test_uses_it(connected):
    pass
""",
    )
    done.assert_outcomes(errors=1)
    assert "connects to 192.0.2.9:80" in done.stdout.str()


def test_a_test_that_fails_for_another_reason_still_names_the_address(
    pytester: pytest.Pytester,
) -> None:
    done = run_planted(
        pytester,
        """
import socket

def test_fails_after():
    try:
        socket.getaddrinfo("four.example.invalid", 443)
    except OSError:
        pass
    assert False, "another reason"
""",
    )
    done.assert_outcomes(failed=1)
    output = done.stdout.str()
    assert "another reason" in output and "looks up four.example.invalid" in output


def test_a_test_marked_to_fail_or_skipped_after_it_connects_still_fails(
    pytester: pytest.Pytester,
) -> None:
    done = run_planted(
        pytester,
        """
import socket
import pytest

def reach(address):
    try:
        with socket.socket() as sock:
            sock.connect(address)
    except OSError:
        pass

@pytest.mark.xfail(reason="planted")
def test_expected_to_fail():
    reach(("192.0.2.10", 80))
    assert False

def test_skipped():
    reach(("192.0.2.11", 80))
    pytest.skip("planted")
""",
    )
    done.assert_outcomes(failed=2)
    output = done.stdout.str()
    assert "192.0.2.10:80" in output and "192.0.2.11:80" in output


def test_a_run_whose_only_tests_that_reach_the_network_are_expected_to_fail_fails(
    pytester: pytest.Pytester,
) -> None:
    # pytest counts no failure whose report keeps the mark of a test expected to fail, so a
    # run of such tests alone would say that they failed and still exit 0, as CI reads it.
    done = run_planted(
        pytester,
        """
import socket
import pytest

def reach(address):
    try:
        with socket.socket() as sock:
            sock.connect(address)
    except OSError:
        pass

@pytest.mark.xfail(reason="planted")
def test_expected_to_fail():
    reach(("192.0.2.20", 80))
    assert False

@pytest.mark.xfail(strict=True, reason="planted")
def test_strictly_expected_to_fail():
    try:
        socket.getaddrinfo("planted-strict.invalid", 80)
    except OSError:
        pass
    assert False

@pytest.mark.xfail(reason="planted")
def test_expected_to_fail_but_passes():
    reach(("192.0.2.22", 80))

def test_that_says_it_is_expected_to_fail():
    reach(("192.0.2.23", 80))
    pytest.xfail("planted")
""",
    )
    done.assert_outcomes(failed=4)
    assert done.ret == pytest.ExitCode.TESTS_FAILED
    output = done.stdout.str()
    for what in ("192.0.2.20:80", "planted-strict.invalid", "192.0.2.22:80", "192.0.2.23:80"):
        assert what in output


def test_a_plugin_that_reports_after_the_guard_does_not_pass_a_test_that_reached_out(
    pytester: pytest.Pytester,
) -> None:
    # A conftest of a folder below, which pytest registers after this one, turns each failed
    # report into a pass, as a plugin that reruns a failed test may: the guard reports after
    # it, as after any plugin registered later whose wrapper is not `tryfirst` too.
    pytester.makeconftest(CONFTEST.read_text(encoding="utf-8"))
    below = pytester.mkdir("below")
    (below / "conftest.py").write_text(
        """
import pytest

@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.failed:
        report.outcome = "passed"
    return report
""",
        encoding="utf-8",
    )
    (below / "test_below.py").write_text(
        """
import socket

def test_connects():
    try:
        with socket.socket() as sock:
            sock.connect(("192.0.2.30", 80))
    except OSError:
        pass
""",
        encoding="utf-8",
    )
    done = pytester.runpytest_subprocess("-p", "no:cacheprovider")
    done.assert_outcomes(failed=1)
    assert "192.0.2.30:80" in done.stdout.str()


def test_a_test_that_does_neither_passes(pytester: pytest.Pytester) -> None:
    done = run_planted(
        pytester,
        """
import socket

def test_does_neither():
    assert socket.gethostname()
""",
    )
    done.assert_outcomes(passed=1)


# --- The probe ----------------------------------------------------------------------------


def never(host: str) -> bool:
    return False


def test_the_loopback_interface_alone_and_no_host_reachable_passes() -> None:
    assert no_network.problems(["lo"], never) == []


def test_an_interface_beyond_the_loopback_one_is_named() -> None:
    assert no_network.problems(["lo", "eth0", "docker0"], never) == [
        "an interface other than the loopback one: eth0",
        "an interface other than the loopback one: docker0",
    ]


def test_a_host_that_connects_is_named() -> None:
    assert no_network.problems(["lo"], lambda host: host == "files.pythonhosted.org") == [
        "a connection to files.pythonhosted.org succeeds"
    ]


def test_no_interface_at_all_fails_since_the_probe_examined_nothing() -> None:
    assert no_network.problems([], never) == ["found no interface, not even the loopback one"]


def test_the_probe_tries_each_host_that_the_jobs_install_from() -> None:
    tried: list[str] = []

    def reachable(host: str) -> bool:
        tried.append(host)
        return False

    no_network.problems(["lo"], reachable)
    assert tried == list(no_network.HOSTS)


# The hosts from which pip installs the lock where no index is given, as no install of it
# gives one: the Python Package Index and the host of its files.
PIP_HOSTS = {"pypi.org", "files.pythonhosted.org"}


def test_the_probe_tries_each_host_from_which_a_job_that_runs_it_installs_its_tools() -> None:
    lock = json.loads(
        (ROOT / "package-lock.json").read_text(encoding="utf-8"), object_pairs_hook=unique_keys
    )
    npm = {
        str(urlsplit(package["resolved"]).hostname)
        for package in lock["packages"].values()
        if "resolved" in package
    }
    assert npm, "package-lock.json resolves no package, so no host of npm's was examined"
    hosts = PIP_HOSTS | {str(urlsplit(install_shellcheck.RELEASE).hostname)} | npm
    assert sorted(hosts - set(no_network.HOSTS)) == []


def test_a_connection_that_opens_is_reachable(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[tuple[Any, float]] = []

    class Opened:
        def __enter__(self) -> Opened:
            return self

        def __exit__(self, *details: object) -> None:
            opened.append(("closed", 0))

    def create_connection(address: Any, timeout: float) -> Opened:
        opened.append((address, timeout))
        return Opened()

    monkeypatch.setattr(socket, "create_connection", create_connection)
    assert no_network.connects("pypi.org") is True
    assert opened == [(("pypi.org", 443), no_network.TIMEOUT), ("closed", 0)]


def test_a_connection_that_fails_is_not_reachable(monkeypatch: pytest.MonkeyPatch) -> None:
    def create_connection(address: Any, timeout: float) -> None:
        raise OSError("planted: no route")

    monkeypatch.setattr(socket, "create_connection", create_connection)
    assert no_network.connects("pypi.org") is False


def probe(
    monkeypatch: pytest.MonkeyPatch, names: list[str], reachable: Callable[[str], bool]
) -> None:
    indexed = list(enumerate(names, 1))
    monkeypatch.setattr(socket, "if_nameindex", lambda: indexed)
    monkeypatch.setattr(no_network, "connects", reachable)


def test_the_probe_names_what_it_found_and_fails(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    probe(monkeypatch, ["lo", "eth0"], lambda host: host == "github.com")
    assert no_network.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "no_network: an interface other than the loopback one: eth0\n"
        "no_network: a connection to github.com succeeds\n"
    )


def test_the_probe_names_what_it_examined_and_passes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    probe(monkeypatch, ["lo"], never)
    assert no_network.main() == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == (
        "no_network: the loopback interface alone, and no connection to pypi.org,"
        " files.pythonhosted.org, github.com or registry.npmjs.org\n"
    )


@pytest.mark.parametrize(("names", "status"), [(["lo"], 0), (["lo", "eth0"], 1)])
def test_the_probe_run_as_a_script_exits_with_its_status(
    monkeypatch: pytest.MonkeyPatch, names: list[str], status: int
) -> None:
    """As CI runs it, though in this process, under the guard, with stand-ins for the
    interfaces and the connections: a process of its own would reach for the network, which
    no test may use."""
    indexed = list(enumerate(names, 1))
    monkeypatch.setattr(socket, "if_nameindex", lambda: indexed)

    def refused(address: Any, timeout: float) -> None:
        raise OSError("planted: no route")

    monkeypatch.setattr(socket, "create_connection", refused)
    with pytest.raises(SystemExit) as exited:
        runpy.run_path(str(ROOT / "scripts" / "no_network.py"), run_name="__main__")
    assert exited.value.code == status


# --- The workflows ------------------------------------------------------------------------


def pytest_steps(workflow: Any) -> list[tuple[str, int, str, list[str]]]:
    """Each step of each job that runs pytest, by its job, its number and its command, with
    the commands of the steps before it in its job."""
    jobs = workflow.get("jobs") if isinstance(workflow, dict) else None
    found = []
    for job, body in (jobs or {}).items():
        steps = body.get("steps") if isinstance(body, dict) else None
        runs = [step.get("run") if isinstance(step, dict) else None for step in steps or []]
        commands = [run.strip() if isinstance(run, str) else "" for run in runs]
        for number, command in enumerate(commands, 1):
            if RUNS_TESTS.search(command):
                found.append((str(job), number, command, commands[: number - 1]))
    return found


def after_the_probe(command: str) -> list[str]:
    """The commands that a step's command runs in a namespace of its own after the probe,
    joined to it by `&&`, or none where it runs no probe first in such a namespace."""
    matched = NAMESPACE.fullmatch(command)
    if matched is None or not matched["inner"].startswith(f"{PROBE} && "):
        return []
    return [part.strip() for part in matched["inner"][len(f"{PROBE} && ") :].split(" && ")]


def runs_in_the_namespace(command: str) -> bool:
    """Whether a step's command runs the tests in a namespace of their own, after the probe
    there, which must pass for them to run: commands joined by `&&` alone after it, with no
    other operator of the shell, one of which runs pytest as its program."""
    after = after_the_probe(command)
    if any(not part or SHELL_SIGNS.search(part) for part in after):
        return False
    return any(RUNS_AS_PROGRAM.search(part) for part in after)


def namespace_problems(name: str, workflow: Any) -> list[str]:
    """Each step that runs pytest outside a namespace with the probe before it, or that runs
    another program than the tests' own after the probe, or in a job with no step before it
    that requires the probe to fail outside the namespace."""
    problems = []
    for job, number, command, before in pytest_steps(workflow):
        at = f"{name}: job {job}, step {number}"
        if not runs_in_the_namespace(command):
            problems.append(
                f"{at} runs pytest outside a network namespace of its own with the probe first"
            )
        else:
            problems += [
                f"{at} runs {part.split()[0]!r} after the probe, where only coverage.py, pytest"
                " or a Python may run, so that nothing sets a variable for the tests"
                for part in after_the_probe(command)
                if not TEST_PROGRAMS.match(part)
            ]
        if OUTSIDE not in before:
            problems.append(
                f"{at} runs pytest with no step before it that requires the probe to fail"
                " outside the namespace"
            )
    return problems


# The one variable that a step of CI that runs the tests sets: the commit with which they
# compare the records. Any other that the step, its job or its workflow sets, any that a step
# of the job writes to the file from which GitHub sets the later steps' variables, and any
# folder that it writes to the one from which GitHub sets their PATH, could change what the
# tests or the gate run while the step's command reads as written, as PYTEST_ADDOPTS, which
# can also leave this folder's conftest and its guard out, PYTHONPATH or COVERAGE_RCFILE
# would (R325, R328).
TEST_STEP_VARIABLES = frozenset({"BASE_COMMIT", "HEAD_COMMIT"})
GITHUB_FILES = {"GITHUB_ENV": "variables", "GITHUB_PATH": "PATH"}


def jobs_running_the_tests(workflow: Any) -> dict[str, list[int]]:
    """Each job of a workflow that runs pytest, with the numbers of its steps that run it."""
    tested: dict[str, list[int]] = {}
    for job, number, _, _ in pytest_steps(workflow):
        tested.setdefault(job, []).append(number)
    return tested


def variables(holder: Any) -> list[str]:
    """The names of the variables that a workflow, a job or a step sets by its `env`."""
    found = holder.get("env") if isinstance(holder, dict) else None
    return sorted(str(name) for name in found) if isinstance(found, dict) else []


def variable_problems(name: str, workflow: Any) -> list[str]:
    """Each variable but the step's own BASE_COMMIT and HEAD_COMMIT that the `env` of the
    workflow, of the job or of a step that runs pytest sets, and each step of that job whose own
    command names a file from which GitHub sets the later steps' variables or PATH."""
    jobs = workflow.get("jobs") if isinstance(workflow, dict) else None
    tested = jobs_running_the_tests(workflow)
    if not tested:
        return []
    problems = [
        f"{name} sets {variable} for every job, which reaches each step that runs pytest"
        for variable in variables(workflow)
    ]
    for job, numbers in tested.items():
        body = (jobs or {}).get(job)
        problems += [
            f"{name}: job {job} sets {variable}, which reaches each of its steps that runs pytest"
            for variable in variables(body)
        ]
        steps = body.get("steps") if isinstance(body, dict) else None
        for number, step in enumerate(steps or [], 1):
            at = f"{name}: job {job}, step {number}"
            if number in numbers:
                problems += [
                    f"{at} runs pytest with {variable} set, which may change what the tests run"
                    for variable in variables(step)
                    if variable not in TEST_STEP_VARIABLES
                ]
            run = step.get("run") if isinstance(step, dict) else None
            problems += [
                f"{at} writes to {file}, from which GitHub sets the later steps' {what}"
                for file, what in GITHUB_FILES.items()
                if isinstance(run, str) and file in run
            ]
    return problems


# The key by which a step, or the `defaults` of a job or a workflow, give a step's command the
# folder in which it runs, from which pytest, and the folders above it, and coverage.py read
# their settings, as `addopts` that leave this folder's conftest and its guard out, or a lower
# threshold, would be read from another folder's files (R325, R328).
WORKING_DIRECTORY = "working-directory"


def working_directory(holder: Any) -> list[str]:
    """The working directory that a step gives its command, as a list of one, or none."""
    given = isinstance(holder, dict) and WORKING_DIRECTORY in holder
    return [str(holder[WORKING_DIRECTORY])] if given else []


def default_working_directory(holder: Any) -> list[str]:
    """The working directory that the `defaults` of a workflow or a job give its steps'
    commands, as a list of one, or none."""
    defaults = holder.get("defaults") if isinstance(holder, dict) else None
    return working_directory(defaults.get("run") if isinstance(defaults, dict) else None)


def working_directory_problems(name: str, workflow: Any) -> list[str]:
    """Each working directory that the `defaults` of the workflow, or of a job that runs
    pytest, or a step that runs it, give that step."""
    jobs = workflow.get("jobs") if isinstance(workflow, dict) else None
    tested = jobs_running_the_tests(workflow)
    if not tested:
        return []
    problems = [
        f"{name} gives every job's steps the working directory {folder!r}, which reaches each"
        " step that runs pytest"
        for folder in default_working_directory(workflow)
    ]
    for job, numbers in tested.items():
        body = (jobs or {}).get(job)
        problems += [
            f"{name}: job {job} gives its steps the working directory {folder!r}, which reaches"
            " each of its steps that runs pytest"
            for folder in default_working_directory(body)
        ]
        steps = body.get("steps") if isinstance(body, dict) else None
        problems += [
            f"{name}: job {job}, step {number} runs pytest in the working directory {folder!r},"
            " from which pytest and coverage.py read their settings"
            for number, step in enumerate(steps or [], 1)
            if number in numbers
            for folder in working_directory(step)
        ]
    return problems


def workflows_running_the_tests() -> dict[str, Any]:
    """Each workflow of the repository, by its file's name, as YAML reads it, where one of
    their steps runs pytest: where none does, the test that reads them fails, since it would
    have examined nothing."""
    found = {path.name: load_workflow(path.read_text(encoding="utf-8")) for path in workflows()}
    assert [step for doc in found.values() for step in pytest_steps(doc)], (
        "no step of a workflow runs pytest, so this test examined nothing"
    )
    return found


def test_every_step_that_runs_the_tests_runs_them_in_a_namespace_after_the_probe() -> None:
    found = workflows_running_the_tests()
    assert [
        problem for name, doc in found.items() for problem in namespace_problems(name, doc)
    ] == []


def test_the_workflows_set_no_variable_but_the_base_commit_for_a_step_that_runs_the_tests() -> None:
    found = workflows_running_the_tests()
    assert [
        problem for name, doc in found.items() for problem in variable_problems(name, doc)
    ] == []


def test_the_workflows_set_no_working_directory_for_a_step_that_runs_the_tests() -> None:
    found = workflows_running_the_tests()
    assert [
        problem for name, doc in found.items() for problem in working_directory_problems(name, doc)
    ] == []


TESTS_IN_THE_NAMESPACE = namespaced(f"{PROBE} && pytest")


def job(*runs: str) -> dict[str, Any]:
    return {
        "jobs": {
            "tests": {"steps": [{"uses": "actions/checkout"}, *({"run": run} for run in runs)]}
        }
    }


@pytest.mark.parametrize(
    ("workflow", "problems"),
    [
        (
            job(OUTSIDE, "pytest"),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(OUTSIDE, namespaced("pytest")),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(OUTSIDE, namespaced(f"{PROBE}; pytest")),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(OUTSIDE, f"unshare --user --net -- bash -c '{PROBE} && pytest'"),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(OUTSIDE, f"{PROBE} && pytest"),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(OUTSIDE, f"{TESTS_IN_THE_NAMESPACE}\npytest"),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(TESTS_IN_THE_NAMESPACE),
            [
                "ci.yml: job tests, step 2 runs pytest with no step before it that requires the"
                " probe to fail outside the namespace"
            ],
        ),
        (
            job(TESTS_IN_THE_NAMESPACE, OUTSIDE),
            [
                "ci.yml: job tests, step 2 runs pytest with no step before it that requires the"
                " probe to fail outside the namespace"
            ],
        ),
        (
            job(PROBE, TESTS_IN_THE_NAMESPACE),
            [
                "ci.yml: job tests, step 3 runs pytest with no step before it that requires the"
                " probe to fail outside the namespace"
            ],
        ),
        *(
            (
                job(OUTSIDE, run),
                [
                    "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own"
                    " with the probe first"
                ],
            )
            for run in (
                "py.test",
                ".venv/bin/py.test -q",
                namespaced(f"{PROBE} && pytest || true"),
                namespaced(f"{PROBE} && true || pytest"),
                namespaced(f"{PROBE} && echo pytest"),
                namespaced(f"{PROBE} && pytest &"),
                namespaced(f"{PROBE} && pytest | tee log"),
                namespaced(f"{PROBE} && pytest $(cat args)"),
                # mutmut runs pytest, and the mutation gate's script runs mutmut (R330).
                "mutmut run",
                ".venv/bin/mutmut run 'scripts.wording.*'",
                f"{GATE} scripts/wording.py",
                "python3 -m scripts.mutation_gate",
                namespaced(f"{GATE} scripts/wording.py"),
                namespaced(f"{PROBE} && {GATE} scripts/wording.py || true"),
                namespaced(f"{PROBE} && echo mutmut"),
                namespaced(f"{PROBE} && echo {GATE}"),
                namespaced(f"{PROBE} && env PYTEST_ADDOPTS=--noconftest {GATE}"),
            )
        ),
    ],
)
def test_a_step_that_runs_the_tests_outside_the_namespace_is_named(
    workflow: dict[str, Any], problems: list[str]
) -> None:
    assert namespace_problems("ci.yml", workflow) == problems


@pytest.mark.parametrize(
    "command",
    [
        TESTS_IN_THE_NAMESPACE,
        namespaced(f"{PROBE} && python -m pytest -x"),
        namespaced(f"{PROBE} && coverage run -m pytest && coverage report"),
        namespaced(f"{PROBE} && py.test -q"),
        namespaced(f"{PROBE} && pytest tests/test_glossary.py"),
        namespaced(f"{PROBE} && {GATE} scripts/wording.py scripts/no_network.py"),
        namespaced(f"{PROBE} && {GATE}"),
    ],
)
def test_the_tests_in_the_namespace_after_the_probe_pass(command: str) -> None:
    assert namespace_problems("ci.yml", job(OUTSIDE, f"{command}\n")) == []


@pytest.mark.parametrize(
    ("after", "program"),
    [
        ("PYTEST_ADDOPTS=--noconftest python -m pytest", "PYTEST_ADDOPTS=--noconftest"),
        ("env PYTEST_ADDOPTS=--noconftest coverage run -m pytest", "env"),
        ("export PYTEST_ADDOPTS=--noconftest && pytest", "export"),
        ("pytest && cd tests && pytest", "cd"),
        ("X=--noconftest/pytest python -m pytest", "X=--noconftest/pytest"),
        ("mutmut run", "mutmut"),
    ],
)
def test_a_program_after_the_probe_but_the_tests_own_is_named(after: str, program: str) -> None:
    # An assignment, `env` or `export` sets a variable for the tests, as PYTEST_ADDOPTS, which
    # can leave this folder's conftest and its guard out, while the step's command reads as
    # running pytest after the probe (R325).
    command = namespaced(f"{PROBE} && {after}")
    assert namespace_problems("ci.yml", job(OUTSIDE, command)) == [
        f"ci.yml: job tests, step 3 runs {program!r} after the probe, where only coverage.py,"
        " pytest or a Python may run, so that nothing sets a variable for the tests"
    ]


def test_a_job_that_runs_no_tests_needs_no_probe() -> None:
    assert namespace_problems("ci.yml", job("scripts/verify-openspec.sh")) == []


def with_variables(**changes: Any) -> dict[str, Any]:
    """A job that runs the tests in their namespace after the probe, with the workflow's, the
    job's or the step's `env`, or a step before the tests, as given."""
    workflow = job(OUTSIDE, TESTS_IN_THE_NAMESPACE, "scripts/verify-openspec.sh")
    body = workflow["jobs"]["tests"]
    if "workflow_env" in changes:
        workflow["env"] = changes["workflow_env"]
    if "job_env" in changes:
        body["env"] = changes["job_env"]
    if "step_env" in changes:
        body["steps"][2]["env"] = changes["step_env"]
    if "before" in changes:
        body["steps"].insert(1, {"run": changes["before"]})
    return workflow


@pytest.mark.parametrize(
    ("workflow", "problems"),
    [
        (
            with_variables(step_env={"BASE_COMMIT": "0123", "PYTEST_ADDOPTS": "--noconftest"}),
            [
                "ci.yml: job tests, step 3 runs pytest with PYTEST_ADDOPTS set, which may change"
                " what the tests run"
            ],
        ),
        (
            with_variables(job_env={"PYTHONPATH": "planted"}),
            ["ci.yml: job tests sets PYTHONPATH, which reaches each of its steps that runs pytest"],
        ),
        (
            with_variables(workflow_env={"COVERAGE_RCFILE": "ci/coverage.ini"}),
            ["ci.yml sets COVERAGE_RCFILE for every job, which reaches each step that runs pytest"],
        ),
        (
            with_variables(before='echo "PYTEST_ADDOPTS=-k nothing" >> "$GITHUB_ENV"'),
            [
                "ci.yml: job tests, step 2 writes to GITHUB_ENV, from which GitHub sets the later"
                " steps' variables"
            ],
        ),
        (
            with_variables(before='echo "$PWD/planted" >> "${GITHUB_PATH}"'),
            [
                "ci.yml: job tests, step 2 writes to GITHUB_PATH, from which GitHub sets the later"
                " steps' PATH"
            ],
        ),
    ],
)
def test_a_variable_that_the_workflow_sets_for_a_step_that_runs_the_tests_is_named(
    workflow: dict[str, Any], problems: list[str]
) -> None:
    """A variable that the workflow or the job sets, or that a step before writes to the file
    that GitHub reads into the job's later steps, reaches the tests' step as its own does."""
    assert variable_problems("ci.yml", workflow) == problems


def test_a_variable_or_a_folder_that_is_set_for_a_step_of_the_mutation_gate_is_named() -> None:
    workflow = job(OUTSIDE, namespaced(f"{PROBE} && {GATE} scripts/wording.py"))
    step = workflow["jobs"]["tests"]["steps"][2]
    step["env"] = {"BASE_COMMIT": "0123", "PYTEST_ADDOPTS": "--noconftest"}
    step[WORKING_DIRECTORY] = "tests"
    assert variable_problems("ci.yml", workflow) == [
        "ci.yml: job tests, step 3 runs pytest with PYTEST_ADDOPTS set, which may change what the"
        " tests run"
    ]
    assert working_directory_problems("ci.yml", workflow) == [
        "ci.yml: job tests, step 3 runs pytest in the working directory 'tests', from which"
        " pytest and coverage.py read their settings"
    ]


def test_the_base_commit_alone_on_the_step_that_runs_the_tests_passes() -> None:
    assert variable_problems("ci.yml", with_variables(step_env={"BASE_COMMIT": "0123"})) == []


def test_a_job_that_runs_no_tests_may_set_its_variables() -> None:
    workflow = job("scripts/verify-openspec.sh")
    workflow["env"] = {"TZ": "UTC"}
    workflow["jobs"]["tests"]["env"] = {"TZ": "UTC"}
    workflow["jobs"]["tests"]["steps"].insert(1, {"run": 'echo "TZ=UTC" >> "$GITHUB_ENV"'})
    assert variable_problems("ci.yml", workflow) == []


def in_a_folder(where: str) -> dict[str, Any]:
    """A job that runs the tests in their namespace after the probe, in a workflow whose
    `defaults` give their steps a shell, where the workflow's or the job's `defaults`, the
    tests' step or the step before it give the folder `tests` as the working directory."""
    workflow = job(OUTSIDE, TESTS_IN_THE_NAMESPACE)
    workflow["defaults"] = {"run": {"shell": "bash"}}
    body = workflow["jobs"]["tests"]
    if where == "workflow":
        workflow["defaults"]["run"][WORKING_DIRECTORY] = "tests"
    elif where == "job":
        body["defaults"] = {"run": {WORKING_DIRECTORY: "tests"}}
    else:
        body["steps"][2 if where == "step" else 1][WORKING_DIRECTORY] = "tests"
    return workflow


@pytest.mark.parametrize(
    ("where", "problem"),
    [
        (
            "workflow",
            "ci.yml gives every job's steps the working directory 'tests', which reaches each"
            " step that runs pytest",
        ),
        (
            "job",
            "ci.yml: job tests gives its steps the working directory 'tests', which reaches each"
            " of its steps that runs pytest",
        ),
        (
            "step",
            "ci.yml: job tests, step 3 runs pytest in the working directory 'tests', from which"
            " pytest and coverage.py read their settings",
        ),
    ],
)
def test_a_working_directory_that_the_workflow_sets_for_a_step_that_runs_the_tests_is_named(
    where: str, problem: str
) -> None:
    """pytest reads its settings from the folder in which it runs and from those above it, and
    coverage.py from that folder alone, so a working directory could give the tests and the
    gate another folder's settings while the step's command reads as written (R325, R328)."""
    assert working_directory_problems("ci.yml", in_a_folder(where)) == [problem]


def test_a_working_directory_that_reaches_no_step_that_runs_the_tests_passes() -> None:
    """A step before the tests', a job that runs none, and `defaults` that give only a shell,
    as each workflow's do here, leave the folder in which the tests run as it is."""
    workflow = in_a_folder("before")
    workflow["jobs"]["docs"] = {
        "defaults": {"run": {WORKING_DIRECTORY: "docs"}},
        "steps": [{"run": "scripts/verify-openspec.sh"}],
    }
    assert working_directory_problems("ci.yml", workflow) == []
    untested = job("scripts/verify-openspec.sh")
    untested["defaults"] = {"run": {WORKING_DIRECTORY: "docs"}}
    assert working_directory_problems("ci.yml", untested) == []


# --- Hypothesis ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("environ", "profile"),
    [
        ({"CI": "true"}, "ci"),
        ({"CI": "true", "HOME": "/planted"}, "ci"),
        ({}, "default"),
        ({"CI": "false"}, "default"),
        ({"CI": "1"}, "default"),
        ({"CI": ""}, "default"),
    ],
)
def test_ci_gives_the_derandomised_profile_and_elsewhere_the_default(
    environ: dict[str, str], profile: str
) -> None:
    assert hypothesis_profile(environ) == profile


def test_the_ci_profile_derandomises_and_keeps_no_database() -> None:
    ci = settings.get_profile("ci")
    assert ci.derandomize is True
    assert ci.database is None


def test_a_property_test_draws_the_same_examples_in_each_run_of_ci(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CI", "true")
    drawn = pytester.path / "drawn.txt"
    tests = f"""
from hypothesis import given, settings, strategies as st

@settings(max_examples=25)
@given(st.integers())
def test_draws(number):
    with open({str(drawn)!r}, "a") as out:
        out.write(f"{{number}}\\n")
"""
    runs = []
    for _ in range(2):
        drawn.unlink(missing_ok=True)
        run_planted(pytester, tests).assert_outcomes(passed=1)
        runs.append(drawn.read_text().splitlines())
    assert len(set(runs[0])) > 1, "the planted test drew one example, so this examined nothing"
    assert runs[0] == runs[1]


def test_the_loaded_profile_is_the_one_that_the_environment_gives() -> None:
    assert settings.get_current_profile_name() == hypothesis_profile(os.environ)


def test_the_guard_is_on_in_the_process_that_runs_these_tests() -> None:
    # The guard of this session: pytest loads the conftest again in each session of a process,
    # as mutmut runs several in one, while this module keeps what it imported in the first.
    guards = sys.modules["conftest"].GUARDS
    assert guards, "the guard wraps nothing"
    assert [name for owner, name, guard in guards if getattr(owner, name) is not guard] == []
    assert {name for _, name, _ in guards} == {
        "connect",
        "connect_ex",
        "sendto",
        "sendmsg",
        "getaddrinfo",
        "gethostbyname",
        "gethostbyname_ex",
        "gethostbyaddr",
        "getnameinfo",
    }
    assert [owner for owner, _, _ in guards if owner not in (socket, socket.socket)] == []


# --- The session's git variables ------------------------------------------------------------


def test_a_test_gets_none_of_the_session_s_git_variables(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nor does its file, as pytest reads it, or a process that it starts, whether or not git
    knows the variable, while each gets every other, those that GitHub sets among them."""
    for name in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_ANY", "GITHUB_ACTIONS", "NOT_GIT_DIR"):
        monkeypatch.setenv(name, "planted")
    done = run_planted(
        pytester,
        """
import os, subprocess, sys

GOT = "import os; print(*sorted(name for name, value in os.environ.items() if value == 'planted'))"
READ = sorted(name for name, value in os.environ.items() if value == "planted")

def test_gets_no_git_variable():
    started = subprocess.run([sys.executable, "-c", GOT], capture_output=True, text=True)
    assert [READ, started.stdout.split()] == [["GITHUB_ACTIONS", "NOT_GIT_DIR"]] * 2
""",
    )
    done.assert_outcomes(passed=1)
