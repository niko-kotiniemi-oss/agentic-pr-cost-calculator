"""How a test runs a copy of a script so that coverage counts the copy toward the script.

R328 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-326 give
what it does. A test that runs a copy of a script in a process of its own, as from the base
commit that it plants, passes that process the environment that `measured` gives, which
refuses a copy whose text is not its script's own, or whose path the gate would count toward
another script. Where coverage.py measures the tests, its setting `patch = subprocess` hands
its settings to each Python process that they start, and `measured` changes them so that the
process measures the copies alone, which the gate's `[tool.coverage.paths]` counts toward
their scripts. A copy run in any other environment counts for nothing, since coverage.py
measures only the folders that its settings name. Both reach into coverage.py itself, its
settings as `CoverageConfig` hands them to a process and its `PathAliases`, so a new release
of coverage.py is read for them.
"""

from __future__ import annotations

import functools
import tomllib
from collections.abc import Mapping
from pathlib import Path

from coverage.config import CoverageConfig
from coverage.files import PathAliases

ROOT = Path(__file__).resolve().parents[1]
# The variable through which coverage.py's setting `patch = subprocess` hands its settings to
# each Python process that a measured one starts.
PROCESS_CONFIG = "COVERAGE_PROCESS_CONFIG"


def text(path: Path) -> bytes:
    """A file's bytes with each carriage return before a line feed taken as the line feed,
    as git stages a text file and Python reads a script, so that a copy written from the
    script's text is its copy on a checkout with Windows line endings too (R276)."""
    return path.read_bytes().replace(b"\r\n", b"\n")


@functools.cache
def coverage_paths() -> tuple[tuple[str, ...], ...]:
    """The lists of `[tool.coverage.paths]`, each a path that the gate counts toward and the
    patterns that it counts as that path, read once."""
    settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return tuple(tuple(paths) for paths in settings["tool"]["coverage"]["paths"].values())


def counted_as(path: Path) -> str:
    """The path that the gate counts a file's lines toward, by `[tool.coverage.paths]` as
    coverage.py's combining reads them, each result relative so that a path is counted alike
    from any folder: a path that no pattern matches stays as it is. Each path gets aliases of
    its own, since mapping a relative path that no pattern matches adds a pattern to them."""
    aliases = PathAliases(relative=True)
    for paths in coverage_paths():
        for pattern in paths[1:]:
            aliases.add(pattern, paths[0])
    return aliases.map(str(path), exists=lambda _: True)


def copy_problems(copies: Mapping[Path, Path]) -> list[str]:
    """Each copy, by its path, that would not count as its script alone: one that is no file,
    one that the gate would count toward another path, or one whose text differs."""
    problems = []
    for copy, script in copies.items():
        if not copy.is_file():
            problems.append(f"{copy} is no file, so it is no copy of {script}")
        elif (counted := counted_as(copy)) != (toward := counted_as(script)):
            problems.append(f"{copy} counts as {counted}, and its script {script} as {toward}")
        elif text(copy) != text(script):
            problems.append(f"{copy} is no copy of {script}: its text differs")
    return problems


def measured(environment: Mapping[str, str], copies: Mapping[Path, Path]) -> dict[str, str]:
    """The environment for a process that runs copies of scripts, each given with its
    script: where coverage.py measures the process that passes the environment on, it
    measures the copies alone there, and elsewhere the environment is as it was given.
    Raises AssertionError, naming each, where a copy would not count as its script alone."""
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
