"""No test, and no process that a test starts, reaches the network.

R325 and R326 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and
DR-329 give what these tests hold. `tests/conftest.py` fails a test that opens a connection
or looks up a host, naming the address or the host, even where the code under test caught
the error, and loads the Hypothesis profile that CI derandomises. CI runs the tests in a
network namespace of their own after the probe `scripts/no_network.py`, and runs the probe
outside it too, where it must fail. The planted tests below run in a process of their own,
with a copy of this folder's conftest.
"""

from __future__ import annotations

import os
import re
import runpy
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any

import no_network
import pytest
import yaml
from conftest import GUARDS, hypothesis_profile, named
from hypothesis import settings
from test_repository import ROOT

pytest_plugins = ("pytester",)

CONFTEST = Path(__file__).with_name("conftest.py")
WORKFLOWS = ROOT / ".github" / "workflows"
PROBE = "python scripts/no_network.py"
# The step that runs the probe outside the namespace and fails where the probe passes there.
OUTSIDE = f"! {PROBE}"
NAMESPACE = re.compile(r"unshare --user --map-current-user --net -- bash -c '(?P<inner>[^']*)'")
# A command that names pytest, by either of the names that it installs, and so may run it.
RUNS_PYTEST = re.compile(r"(?<![\w.-])py\.?test(?![\w.-])")
# A shell's operators and substitutions, by which a command after the probe could run the
# tests where the probe failed, run them in the background, or run something in their place.
SHELL_SIGNS = re.compile(r"[|;&<>`\n]|\$\(")
# A command whose program is pytest, by its name or as a module that a Python runs.
RUNS_AS_PROGRAM = re.compile(r"^(?:\S*/)?py\.?test(?:\s|$)|\s-m\s+py\.?test(?:\s|$)")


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
    "urlopen": (
        'urllib.request.urlopen("http://192.0.2.7/", timeout=1)',
        "looks up 192.0.2.7",
    ),
    "tls": (
        'ssl.create_default_context().wrap_socket(socket.socket(), server_hostname="x")'
        '.connect(("192.0.2.8", 443))',
        "connects to 192.0.2.8:443",
    ),
}


def test_a_test_that_catches_the_guard_s_error_still_fails(pytester: pytest.Pytester) -> None:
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
    assert tried == ["pypi.org", "files.pythonhosted.org", "github.com"]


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
        " files.pythonhosted.org or github.com\n"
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
            if RUNS_PYTEST.search(command):
                found.append((str(job), number, command, commands[: number - 1]))
    return found


def in_the_namespace(command: str) -> bool:
    """Whether a step's command runs the tests in a namespace of their own, after the probe
    there, which must pass for them to run: commands joined by `&&` alone after it, with no
    other operator of the shell, one of which runs pytest as its program."""
    matched = NAMESPACE.fullmatch(command)
    if matched is None or not matched["inner"].startswith(f"{PROBE} && "):
        return False
    after = [part.strip() for part in matched["inner"][len(f"{PROBE} && ") :].split(" && ")]
    if any(not part or SHELL_SIGNS.search(part) for part in after):
        return False
    return any(RUNS_AS_PROGRAM.search(part) for part in after)


def namespace_problems(name: str, workflow: Any) -> list[str]:
    """Each step that runs pytest outside a namespace with the probe before it, or in a job
    with no step before it that requires the probe to fail outside the namespace."""
    problems = []
    for job, number, command, before in pytest_steps(workflow):
        at = f"{name}: job {job}, step {number}"
        if not in_the_namespace(command):
            problems.append(
                f"{at} runs pytest outside a network namespace of its own with the probe first"
            )
        if OUTSIDE not in before:
            problems.append(
                f"{at} runs pytest with no step before it that requires the probe to fail"
                " outside the namespace"
            )
    return problems


def test_every_step_that_runs_the_tests_runs_them_in_a_namespace_after_the_probe() -> None:
    paths = sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")])
    workflows = {path.name: yaml.safe_load(path.read_text(encoding="utf-8")) for path in paths}
    assert [step for doc in workflows.values() for step in pytest_steps(doc)], (
        "no step of a workflow runs pytest, so this test examined nothing"
    )
    assert [
        problem for name, doc in workflows.items() for problem in namespace_problems(name, doc)
    ] == []


TESTS_IN_THE_NAMESPACE = f"unshare --user --map-current-user --net -- bash -c '{PROBE} && pytest'"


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
            job(OUTSIDE, "unshare --user --map-current-user --net -- bash -c 'pytest'"),
            [
                "ci.yml: job tests, step 3 runs pytest outside a network namespace of its own with"
                " the probe first"
            ],
        ),
        (
            job(OUTSIDE, f"unshare --user --map-current-user --net -- bash -c '{PROBE}; pytest'"),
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
                f"unshare --user --map-current-user --net -- bash -c '{PROBE} && pytest || true'",
                f"unshare --user --map-current-user --net -- bash -c '{PROBE} && true || pytest'",
                f"unshare --user --map-current-user --net -- bash -c '{PROBE} && echo pytest'",
                f"unshare --user --map-current-user --net -- bash -c '{PROBE} && pytest &'",
                f"unshare --user --map-current-user --net -- bash -c '{PROBE} && pytest | tee log'",
                "unshare --user --map-current-user --net -- bash -c"
                f" '{PROBE} && pytest $(cat args)'",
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
        f"unshare --user --map-current-user --net -- bash -c '{PROBE} && python -m pytest -x'",
        "unshare --user --map-current-user --net -- bash -c"
        f" '{PROBE} && coverage run -m pytest && coverage report'",
        f"unshare --user --map-current-user --net -- bash -c '{PROBE} && py.test -q'",
        "unshare --user --map-current-user --net -- bash -c"
        f" '{PROBE} && pytest tests/test_glossary.py'",
    ],
)
def test_the_tests_in_the_namespace_after_the_probe_pass(command: str) -> None:
    assert namespace_problems("ci.yml", job(OUTSIDE, f"{command}\n")) == []


def test_a_job_that_runs_no_tests_needs_no_probe() -> None:
    assert namespace_problems("ci.yml", job("scripts/verify-openspec.sh")) == []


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
    assert GUARDS, "the guard wraps nothing"
    assert [name for owner, name, guard in GUARDS if getattr(owner, name) is not guard] == []
    assert {name for _, name, _ in GUARDS} == {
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
    assert [owner for owner, _, _ in GUARDS if owner not in (socket, socket.socket)] == []
