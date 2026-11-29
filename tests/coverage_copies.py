"""How a test runs a copy of a script so that coverage counts the copy toward the script.

R328 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-326 give
what it does. A test that runs a copy of a script in a process of its own, as from the base
commit that it plants, passes that process the environment that `measured` gives, which
refuses a copy whose text is not its script's own. Where coverage.py measures the tests, its
setting `patch = subprocess` hands its settings to each Python process that they start, and
`measured` changes them so that the process measures the copies alone, which the gate's
`[tool.coverage.paths]` counts toward their scripts. A copy run in any other environment
counts for nothing, since coverage.py measures only the folders that its settings name.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from coverage.config import CoverageConfig

# The variable through which coverage.py's setting `patch = subprocess` hands its settings to
# each Python process that a measured one starts.
PROCESS_CONFIG = "COVERAGE_PROCESS_CONFIG"


def text(path: Path) -> bytes:
    """A file's bytes with each carriage return before a line feed taken as the line feed,
    as git stages a text file and Python reads a script, so that a copy written from the
    script's text is its copy on a checkout with Windows line endings too (R276)."""
    return path.read_bytes().replace(b"\r\n", b"\n")


def copy_problems(copies: Mapping[Path, Path]) -> list[str]:
    """Each copy, by its path, whose text is not its script's: one that is no file, or one
    whose text differs."""
    problems = []
    for copy, script in copies.items():
        if not copy.is_file():
            problems.append(f"{copy} is no file, so it is no copy of {script}")
        elif text(copy) != text(script):
            problems.append(f"{copy} is no copy of {script}: its text differs")
    return problems


def measured(environment: Mapping[str, str], copies: Mapping[Path, Path]) -> dict[str, str]:
    """The environment for a process that runs copies of scripts, each given with its
    script: where coverage.py measures the process that passes the environment on, it
    measures the copies alone there, and elsewhere the environment is as it was given.
    Raises AssertionError, naming each, where a copy's text is not its script's."""
    problems = copy_problems(copies)
    if problems:
        raise AssertionError("; ".join(problems))
    given = dict(environment)
    settings = given.get(PROCESS_CONFIG)
    if settings is None:
        return given
    config = CoverageConfig.deserialize(settings)
    # The settings name the folders that the gate measures, and a planted file beside a
    # copy, which no script's text holds, must count for nothing.
    config.source = None
    config.run_include = [str(copy) for copy in copies]
    given[PROCESS_CONFIG] = config.serialize()
    return given
