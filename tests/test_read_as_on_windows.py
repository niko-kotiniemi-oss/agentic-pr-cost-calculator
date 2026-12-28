"""The Python code is read as on Windows too.

R340 in `project-standards`, design decision 31 of `add-pr-cost-calculator`, DR-353 and DR-356
give what these tests hold. No job of CI runs on Windows until B-027 is built, so mypy reads the
code a second time as on Windows, where it names each use of what its list of types lacks there,
and ruff refuses an import, at the top of a file, of each module that Windows lacks or that Python
refuses to import there, which mypy passes. The planted projects below take this repository's own
settings of both.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from test_conventions import ci_workflow, configured, ruff_check
from test_repository import environment_without

COMMAND = "mypy --platform win32"
# Each module of the standard library that Python's documentation gives for Unix alone, or for
# all but Windows, and `asyncio.unix_events`, which refuses to be imported there: Python 3.13
# removed `crypt`, `nis`, `ossaudiodev` and `spwd`, and the tool supports 3.11 and later (DR-025).
LACKED = (
    "asyncio.unix_events",
    *("crypt", "curses", "dbm.gnu", "dbm.ndbm", "fcntl", "grp", "nis", "ossaudiodev", "posix"),
    *("pty", "pwd", "readline", "resource", "spwd", "syslog", "termios", "tty"),
)
# Each folder whose Python code this repository's own settings have both read.
FOLDERS = ("scripts", "skeleton", "tests")
USES = '''\
"""A planted script."""

import os
import signal
import sys


def lacked() -> None:
    os.mkfifo("pipe")
    print(signal.SIGKILL)


def kept_from_windows() -> None:
    if sys.platform != "win32":
        os.mkfifo("pipe")


def with_a_reason() -> None:
    # A test of this repository's plants this use, and nothing runs it.
    os.mkfifo("pipe")  # type: ignore[attr-defined,unused-ignore]
'''


def mypy(root: Path, system: str) -> tuple[int, list[str]]:
    """How mypy ends that reads the project at root as on this system, and what it says of each
    line, its last line of what it found aside."""
    command = [sys.executable, "-m", "mypy", "--no-color-output", "--no-error-summary"]
    done = subprocess.run(
        [*command, "--platform", system],
        cwd=root,
        env=environment_without("MYPY"),
        capture_output=True,
        text=True,
    )
    return done.returncode, (done.stdout + done.stderr).splitlines()


def test_a_name_that_python_lacks_on_windows_fails_the_second_reading_and_is_named(
    tmp_path: Path,
) -> None:
    # mypy passes an import of what is only empty there, which ruff refuses below.
    files = {"scripts/passed.py": '"""Planted."""\n\nimport fcntl\n'}
    root = configured(tmp_path, {**files, **{f"{name}/in_{name}.py": USES for name in FOLDERS}})
    lacks = 'error: Module has no attribute "{}"'
    status, said = mypy(root, "win32")
    assert status == 1
    assert sorted(line.partition(";")[0].partition("  [")[0] for line in said) == [
        f"{name}/in_{name}.py:{line}: {lacks.format(lacked)}"
        for name in FOLDERS
        for line, lacked in ((10, "SIGKILL"), (9, "mkfifo"))
    ]
    assert mypy(root, "linux") == (0, [])


def imports(module: str, depth: str) -> str:
    """The text of a planted script that imports a module at its top, or not at its top."""
    use = f"import {module}\n\nprint({module})\n"
    nested = "".join(f"    {line}\n" if line else "\n" for line in use.splitlines())
    return {
        "at the top": use,
        "in a function": f"def lazily() -> None:\n{nested}",
        "under a test of the system": f'import sys\n\nif sys.platform != "win32":\n{nested}',
        "in a try": f"try:\n{nested}except ImportError:\n    pass\n",
    }[depth]


def test_an_import_at_the_top_of_a_file_of_each_module_that_windows_lacks_fails_ruff(
    tmp_path: Path,
) -> None:
    use = {f"{module}.py": imports(module, "at the top") for module in LACKED}
    files = {f"{folder}/{name}": text for folder in FOLDERS for name, text in use.items()}
    found = [(name, 1, "TID253") for name in sorted(files)]
    assert ruff_check(configured(tmp_path, files)) == (1, found)


@pytest.mark.parametrize("depth", ["in a function", "under a test of the system", "in a try"])
def test_the_same_import_elsewhere_passes_ruff(tmp_path: Path, depth: str) -> None:
    files = {f"scripts/{module}.py": imports(module, depth) for module in LACKED}
    assert ruff_check(configured(tmp_path, files)) == (0, [])


def reading_problems(doc: Mapping[str, Any]) -> list[str]:
    """What keeps CI's job `python` from reading the code as on Windows (R340)."""
    steps = ((doc.get("jobs") or {}).get("python") or {}).get("steps") or []
    if any(step.get("run") == COMMAND for step in steps):
        return []
    return [f"the job `python` does not run `{COMMAND}`"]


@pytest.mark.parametrize(
    ("doc", "read"),
    [
        ({"jobs": {"python": {"steps": [{"run": "mypy"}, {"run": COMMAND}]}}}, True),
        ({"jobs": {"python": {"steps": [{"uses": "a/b@0123"}, {"run": "mypy"}]}}}, False),
        ({"jobs": {"python": {"steps": [{"run": f"{COMMAND} || true"}]}}}, False),
        ({"jobs": {"python": {"steps": []}, "openspec": {"steps": [{"run": COMMAND}]}}}, False),
        ({}, False),
    ],
    ids=["it does", "it reads it once", "its failure dropped", "another job does", "no job"],
)
def test_a_job_that_does_not_read_the_code_as_on_windows_is_named(
    doc: Mapping[str, Any], read: bool
) -> None:
    named = ["the job `python` does not run `mypy --platform win32`"]
    assert reading_problems(doc) == ([] if read else named)


def test_ci_reads_the_code_as_on_windows() -> None:
    assert reading_problems(ci_workflow()) == []
