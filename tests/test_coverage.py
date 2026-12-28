"""The scripts and the skeleton keep full branch coverage, counting the processes they run in.

R328 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-326 give
what these tests hold. coverage.py measures every line and branch of `scripts/` and
`skeleton/` with the settings that `COVERAGE` lists, which `pyproject.toml` holds exactly, and
CI's job `python` runs the gate, `GATE`, which fails below 100%, on each Python of its matrix,
the oldest supported and the newest release, which the test of the oldest Python's copies
holds. A line or a branch left out of coverage gives its reason beside it. A script that a
test runs as a process of its own counts, from the repository, or from a copy whose text is
the script's own where the test runs it in the environment that `coverage_copies.measured`
gives; a copy run in any other counts for nothing.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import pytest
from coverage.config import CoverageConfig, config_files_to_try
from coverage.files import find_python_files
from coverage.parser import PythonParser
from coverage_copies import PROCESS_CONFIG, copy_problems, measured
from test_no_network import (
    NAMESPACE,
    PROBE,
    WORKING_DIRECTORY,
    namespaced,
    variable_problems,
    working_directory_problems,
)
from test_repository import ROOT, environment_without, load_workflow, tracked_files
from test_spec_form import tree

# coverage.py's own patterns for a line and for a branch left out of coverage, the only ones
# that the gate reads, each of whose uses gives its reason beside it (R328).
NO_COVER = r"#\s*(pragma|PRAGMA)[:\s]?\s*(no|NO)\s*(cover|COVER)"
NO_BRANCH = r"#\s*(pragma|PRAGMA)[:\s]?\s*(no|NO)\s*(branch|BRANCH)"
# The folders whose every line and branch the gate measures; the tool's package joins them
# once it exists (R328).
MEASURED = ("scripts", "skeleton")
# The settings of coverage.py that `pyproject.toml` holds, exactly: branches; the measured
# folders alone; each Python process that a measured one starts, as a test's script is;
# a copy that such a process measures, counted toward its script; and a threshold of 100,
# with no line left out but by the pattern that needs its reason.
COVERAGE: dict[str, dict[str, Any]] = {
    "run": {
        "branch": True,
        "source": list(MEASURED),
        "patch": ["subprocess"],
        "parallel": True,
    },
    "paths": {folder: [f"{folder}/", f"*/{folder}/"] for folder in MEASURED},
    "report": {
        "fail_under": 100,
        "show_missing": True,
        "skip_covered": True,
        "exclude_lines": [NO_COVER],
        "partial_branches": [NO_BRANCH],
    },
}
# The gate, which CI's job `python` runs in the tests' namespace after the probe: it starts
# from no data, measures the tests and the processes that they start, combines what each
# process measured, and fails below the threshold, naming each file and line that it missed.
GATE = "coverage erase && coverage run -m pytest && coverage combine -q && coverage report"
# The files from which coverage.py reads its settings before `pyproject.toml`'s, and those of
# them that are its own, which give it settings whatever they hold.
BEFORE_PYPROJECT = (".coveragerc", ".coveragerc.toml", "setup.cfg", "tox.ini")
OWN_FILES = {".coveragerc", ".coveragerc.toml"}
COVERAGE_SECTION = re.compile(r"^\[coverage:", re.MULTILINE)
# What follows a pattern that leaves a line or a branch out, where it gives its reason: the
# pattern's word ends there, as `cover` in `coverage` does not, and a word follows before any
# other comment, such as a linter's.
REASON = re.compile(r"^(?!\w)[^\w#]*\w")
# How long a planted project's gate may take before the test stops it.
TIMEOUT = 120


# --- The settings --------------------------------------------------------------------------


def gives_settings(path: Path) -> bool:
    """Whether coverage.py would read its settings from a file before `pyproject.toml`."""
    if not path.is_file():
        return False
    if path.name in OWN_FILES:
        return True
    return bool(COVERAGE_SECTION.search(path.read_text(encoding="utf-8", errors="replace")))


def settings_problems(root: Path) -> list[str]:
    """What departs from the settings that `COVERAGE` lists: a file from which coverage.py
    would read its settings in place of `pyproject.toml`'s, and each setting of the latter's
    `tool.coverage` that is missing, differs or is not listed, by its section and its name."""
    problems = [
        f"{name} gives coverage.py settings, which it reads in place of pyproject.toml's"
        for name in BEFORE_PYPROJECT
        if gives_settings(root / name)
    ]
    with (root / "pyproject.toml").open("rb") as handle:
        tool = tomllib.load(handle).get("tool", {})
    given = tool.get("coverage", {}) if isinstance(tool, dict) else {}
    for section in sorted({*COVERAGE, *given}):
        wanted = COVERAGE.get(section, {})
        found = given.get(section, {})
        if not isinstance(found, dict):
            problems.append(f"coverage's settings {section} are no table")
            continue
        for key in sorted({*wanted, *found}):
            name = f"tool.coverage.{section}.{key}"
            if key not in found:
                problems.append(f"{name} is missing")
            elif key not in wanted:
                problems.append(f"{name} is not one of the settings that the test lists")
            elif found[key] != wanted[key]:
                problems.append(f"{name} is {found[key]!r}, not {wanted[key]!r}")
    return problems


def test_the_coverage_settings_are_the_listed_ones() -> None:
    assert settings_problems(ROOT) == []


def planted_pyproject(root: Path, text: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(text, encoding="utf-8")
    return root


# This repository's own `pyproject.toml`, which each planted change below alters once.
PYPROJECT = (ROOT / "pyproject.toml").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        (
            'source = ["scripts", "skeleton"]',
            'source = ["scripts", "skeleton", "tests"]',
            "tool.coverage.run.source is ['scripts', 'skeleton', 'tests'],"
            " not ['scripts', 'skeleton']",
        ),
        (
            'source = ["scripts", "skeleton"]',
            'source = ["scripts", "skeleton"]\nomit = ["scripts/base_checks.py"]',
            "tool.coverage.run.omit is not one of the settings that the test lists",
        ),
        ("fail_under = 100", "fail_under = 99", "tool.coverage.report.fail_under is 99, not 100"),
        ("branch = true", "branch = false", "tool.coverage.run.branch is False, not True"),
        ('patch = ["subprocess"]\n', "", "tool.coverage.run.patch is missing"),
        (
            "partial_branches = [",
            'exclude_also = ["def main"]\npartial_branches = [',
            "tool.coverage.report.exclude_also is not one of the settings that the test lists",
        ),
        (
            "[tool.coverage.paths]",
            "[tool.coverage.html]\ndirectory = 'out'\n\n[tool.coverage.paths]",
            "tool.coverage.html.directory is not one of the settings that the test lists",
        ),
    ],
)
def test_a_coverage_setting_that_departs_from_the_listed_ones_is_named(
    tmp_path: Path, old: str, new: str, problem: str
) -> None:
    assert PYPROJECT.count(old) == 1, old
    root = planted_pyproject(tmp_path, PYPROJECT.replace(old, new))
    assert settings_problems(root) == [problem]


@pytest.mark.parametrize(
    ("name", "text"),
    [
        (".coveragerc", "[run]\nbranch = true\n"),
        (".coveragerc.toml", "[report]\nfail_under = 50\n"),
        ("setup.cfg", "[metadata]\nname = a\n\n[coverage:run]\nomit = scripts/*\n"),
        ("tox.ini", "[coverage:report]\nfail_under = 50\n"),
    ],
)
def test_a_file_that_coverage_reads_before_pyproject_is_named(
    tmp_path: Path, name: str, text: str
) -> None:
    root = planted_pyproject(tmp_path, PYPROJECT)
    (root / name).write_text(text, encoding="utf-8")
    assert settings_problems(root) == [
        f"{name} gives coverage.py settings, which it reads in place of pyproject.toml's"
    ]


def test_the_files_read_before_pyproject_are_those_that_coverage_tries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The check reads each file from which coverage.py tries its settings before
    `pyproject.toml`, as coverage.py itself lists them, and takes the ones that are coverage.py's
    own as giving settings whatever they hold, so that a file that a release of coverage.py
    adds fails this test until the check reads it (R328, T331)."""
    monkeypatch.delenv("COVERAGE_RCFILE", raising=False)
    tried = config_files_to_try(True)
    names = [name for name, _, _ in tried]
    assert BEFORE_PYPROJECT == tuple(names[: names.index("pyproject.toml")])
    assert OWN_FILES == {name for name, own, _ in tried if own}


def test_a_setup_file_with_no_coverage_settings_is_left_alone(tmp_path: Path) -> None:
    root = planted_pyproject(tmp_path, PYPROJECT)
    (root / "setup.cfg").write_text("[metadata]\nname = a\n", encoding="utf-8")
    assert settings_problems(root) == []


# --- The gate in CI ------------------------------------------------------------------------


def gate_problems(doc: Any) -> list[str]:
    """What keeps CI's job `python` from running the gate after the probe in the tests'
    namespace, by the step that runs the tests. A variable that reaches that step, which
    coverage.py or pytest may read, is named by `variable_problems`, as for every step of CI
    that runs the tests (R325, R328)."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    job = (jobs or {}).get("python")
    steps = job.get("steps") if isinstance(job, dict) else None
    found = [
        (number, matched["inner"])
        for number, step in enumerate(steps or [], 1)
        if isinstance(step, dict)
        and isinstance(step.get("run"), str)
        and (matched := NAMESPACE.fullmatch(step["run"].strip()))
    ]
    if not found:
        return ["CI's job `python` runs nothing in the tests' namespace, so it runs no gate"]
    wanted = f"{PROBE} && {GATE}"
    return [
        f"CI's job `python`, step {number}, runs `{inner}` in the tests' namespace, not `{wanted}`"
        for number, inner in found
        if inner != wanted
    ]


def ci_workflow() -> Any:
    return load_workflow((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))


def test_ci_runs_the_gate_in_the_tests_namespace() -> None:
    assert gate_problems(ci_workflow()) == []


def python_job(run: str, env: Mapping[str, str] | None = None) -> dict[str, Any]:
    step: dict[str, Any] = {"run": run}
    if env is not None:
        step["env"] = dict(env)
    return {"jobs": {"python": {"steps": [{"uses": "actions/checkout@0123"}, step]}}}


@pytest.mark.parametrize(
    ("doc", "problems"),
    [
        (python_job(namespaced(f"{PROBE} && {GATE}")), []),
        (
            python_job(namespaced(f"{PROBE} && pytest")),
            [
                f"CI's job `python`, step 2, runs `{PROBE} && pytest` in the tests' namespace,"
                f" not `{PROBE} && {GATE}`"
            ],
        ),
        (
            python_job(namespaced(f"{PROBE} && {GATE} --fail-under=90")),
            [
                f"CI's job `python`, step 2, runs `{PROBE} && {GATE} --fail-under=90` in the"
                f" tests' namespace, not `{PROBE} && {GATE}`"
            ],
        ),
        (
            python_job(GATE),
            ["CI's job `python` runs nothing in the tests' namespace, so it runs no gate"],
        ),
        (
            {"jobs": {}},
            ["CI's job `python` runs nothing in the tests' namespace, so it runs no gate"],
        ),
    ],
)
def test_a_job_that_does_not_run_the_gate_as_it_is_is_named(
    doc: dict[str, Any], problems: list[str]
) -> None:
    assert gate_problems(doc) == problems


def test_a_variable_on_the_gate_s_own_step_is_named_by_the_check_of_the_tests_variables() -> None:
    """The gate's step is one of the steps that run pytest whose variables the network guard's
    check reads: it names any but BASE_COMMIT and HEAD_COMMIT that the step, its job or its workflow sets,
    and each step of its job that writes to a file from which GitHub sets the later steps'
    variables or PATH, as its own tests show for each, while the check of the gate's command
    leaves the step's variables alone. So a variable of coverage.py's, such as
    COVERAGE_RCFILE, cannot change what the gate measures while its command reads as
    written (R328, T331)."""
    doc = python_job(namespaced(f"{PROBE} && {GATE}"), {"COVERAGE_RCFILE": "a.ini"})
    assert gate_problems(doc) == []
    assert variable_problems("ci.yml", doc) == [
        "ci.yml: job python, step 2 runs pytest with COVERAGE_RCFILE set, which may change what"
        " the tests run"
    ]


def test_the_gate_s_working_directory_is_named_by_the_check_of_the_tests_folders() -> None:
    """coverage.py reads its settings from the folder in which it runs, so a working directory
    on the gate's step would measure by another folder's settings, which the test of the
    settings never reads. The gate's step is one of the steps that run pytest whose working
    directory the network guard's check reads, as its own tests show for the step, the job and
    the workflow, while the check of the gate's command leaves it alone (R328, T331)."""
    doc = python_job(namespaced(f"{PROBE} && {GATE}"))
    doc["jobs"]["python"]["steps"][1][WORKING_DIRECTORY] = "tests"
    assert gate_problems(doc) == []
    assert working_directory_problems("ci.yml", doc) == [
        "ci.yml: job python, step 2 runs pytest in the working directory 'tests', from which"
        " pytest and coverage.py read their settings"
    ]


# --- Lines left out ------------------------------------------------------------------------


def reason_problems(root: Path) -> list[str]:
    """Each line of a file that the gate measures that leaves a line or a branch out of
    coverage with no reason beside it, or by a match that spans more than one line, by its
    path and its line: each file of the measured folders that Python runs, by its name or by
    its first line. The patterns are matched over the whole text, as coverage.py matches them.
    Finding no such file is a problem too, since the check would then have examined nothing."""
    patterns = {
        "line": COVERAGE["report"]["exclude_lines"],
        "branch": COVERAGE["report"]["partial_branches"],
    }
    read = [
        path
        for folder in MEASURED
        for path in sorted((root / folder).rglob("*"))
        if path.is_file() and runs_as_python(path)
    ]
    if not read:
        return [
            f"found no file of {' or '.join(MEASURED)} that Python runs, so the check examined"
            " nothing"
        ]
    problems = []
    for path in read:
        text = path.read_text(encoding="utf-8")
        for kind, found in patterns.items():
            for pattern in found:
                for match in re.finditer(pattern, text, flags=re.MULTILINE):
                    if "\n" in match[0]:
                        why = "by a match of the pattern that spans more than one line"
                    elif not REASON.search(text[match.end() :].partition("\n")[0]):
                        why = "with no reason beside it"
                    else:
                        continue
                    number = text.count("\n", 0, match.start()) + 1
                    problems.append(
                        f"{path.relative_to(root).as_posix()}:{number}: leaves a {kind} out of"
                        f" coverage {why}"
                    )
    return problems


def test_every_line_left_out_of_coverage_gives_its_reason() -> None:
    assert reason_problems(ROOT) == []


def test_a_line_or_branch_left_out_with_no_reason_is_named(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "skeleton").mkdir()
    (tmp_path / "scripts" / "a.py").write_text(
        "import sys\n"
        "if sys.platform == 'win32':  # pragma: no cover\n"
        "    pass\n"
        "if sys.argv:  # pragma: no branch - every process has its name there\n"
        "    pass\n"
        "x = 1  # PRAGMA: NO COVER -\n",
        encoding="utf-8",
    )
    (tmp_path / "skeleton" / "b.py").write_text(
        "while True:  # pragma: no branch\n    break\n", encoding="utf-8"
    )
    (tmp_path / "notes.py").write_text("x = 1  # pragma: no cover\n", encoding="utf-8")
    assert reason_problems(tmp_path) == [
        "scripts/a.py:2: leaves a line out of coverage with no reason beside it",
        "scripts/a.py:6: leaves a line out of coverage with no reason beside it",
        "skeleton/b.py:1: leaves a branch out of coverage with no reason beside it",
    ]


def test_a_line_left_out_with_no_reason_in_any_file_that_python_runs_is_named(
    tmp_path: Path,
) -> None:
    """coverage.py reports a `.pyw` file of a measured folder, and measures a file that
    Python runs by its first line, so the check reads each as it reads a `.py` file; a file
    that Python does not run is not read."""
    (tmp_path / "scripts").mkdir()
    (tmp_path / "skeleton").mkdir()
    pragma = "x = 1  # pragma: no cover\n"
    (tmp_path / "skeleton" / "extra.pyw").write_text(pragma, encoding="utf-8")
    (tmp_path / "scripts" / "tool").write_text(f"#!/usr/bin/env python3\n{pragma}")
    (tmp_path / "scripts" / "check.sh").write_text(f"#!/bin/sh\n{pragma}", encoding="utf-8")
    (tmp_path / "scripts" / "notes.md").write_text(pragma, encoding="utf-8")
    assert reason_problems(tmp_path) == [
        "scripts/tool:2: leaves a line out of coverage with no reason beside it",
        "skeleton/extra.pyw:1: leaves a line out of coverage with no reason beside it",
    ]


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        ("x = 1  # pragma: no coverage", "line"),
        ("x = 1  # pragma: no covers", "line"),
        ("x = 1  # pragma: no cover  # noqa: E501", "line"),
        ("x = 1  # pragma: no cover:", "line"),
        ("if x:  # pragma: no branches", "branch"),
        ("if x:  # pragma: no branch # type: ignore", "branch"),
    ],
)
def test_a_longer_word_or_another_comment_is_no_reason(
    tmp_path: Path, line: str, kind: str
) -> None:
    """coverage.py's patterns match a word that begins with `cover` or `branch`, so the
    reason is what follows the pattern's word, and another comment beside it gives none."""
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "a.py").write_text(f"x = 0\n{line}\n", encoding="utf-8")
    patterns = COVERAGE["report"]["exclude_lines" if kind == "line" else "partial_branches"]
    assert re.search(patterns[0], line), "coverage.py would not leave the line out"
    assert reason_problems(tmp_path) == [
        f"scripts/a.py:2: leaves a {kind} out of coverage with no reason beside it"
    ]


@pytest.mark.parametrize(
    "line",
    [
        "x = 1  # pragma: no cover - only Windows runs it",
        "x = 1  # pragma: no cover: only Windows runs it",
        "x = 1  # pragma: no cover (only Windows runs it)",
        "if x:  # pragma: no branch - the loop always breaks",
    ],
)
def test_a_reason_after_the_pattern_s_word_is_a_reason(tmp_path: Path, line: str) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "a.py").write_text(f"x = 0\n{line}\n", encoding="utf-8")
    assert reason_problems(tmp_path) == []


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("if x:  # pragma\n    nocover = 1\n", "line"),
        ("if x:  # pragma: no\n    branch = 1\n", "branch"),
        ("if x:  # PRAGMA: NO\n\n    COVER = 1  # a reason beside the last line\n", "line"),
    ],
)
def test_a_match_of_the_pattern_that_spans_lines_is_named(
    tmp_path: Path, text: str, kind: str
) -> None:
    """coverage.py matches its patterns over a file's whole text, where the patterns'
    whitespace matches the end of a line, and leaves out every line from the match's first to
    its last: a comment can begin a match that the next line's code ends, so that no reason is
    beside the lines that it leaves out (R328, T331)."""
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "a.py").write_text(f"x = 0\n{text}", encoding="utf-8")
    pattern = COVERAGE["report"]["exclude_lines" if kind == "line" else "partial_branches"][0]
    left_out = set(range(2, 2 + text.count("\n")))
    assert PythonParser(text=f"x = 0\n{text}").lines_matching(pattern) == left_out
    assert reason_problems(tmp_path) == [
        f"scripts/a.py:2: leaves a {kind} out of coverage by a match of the pattern that spans"
        " more than one line"
    ]


def test_a_tree_with_no_file_that_python_runs_fails_the_check_of_reasons(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "run.sh").write_text("true  # pragma: no cover\n", encoding="utf-8")
    (tmp_path / "notes.py").write_text("x = 1  # pragma: no cover\n", encoding="utf-8")
    assert reason_problems(tmp_path) == [
        "found no file of scripts or skeleton that Python runs, so the check examined nothing"
    ]


# --- Files that the gate reports -----------------------------------------------------------

# A first line by which Python runs a file whose name does not end in `.py`.
PYTHON_LINE = re.compile(rb"^#!.*\bpython")


def runs_as_python(path: Path) -> bool:
    """Whether Python runs the file, by its name's extension or by its first line: `.py` and
    `.pyw`, as coverage.py finds them, not a stub, which nothing runs, unlike the test of
    what is read as Python in `test_conventions`."""
    if path.suffix in (".py", ".pyw"):
        return True
    with path.open("rb") as file:
        return bool(PYTHON_LINE.match(file.readline()))


def unreported_problems(root: Path, paths: Iterable[str]) -> list[str]:
    """Each file of a measured folder, among the paths given from the root, that Python runs
    but that coverage.py, by its own search and the settings, would not report where no test
    ran it, so that the gate would pass without it. Finding no file of a measured folder that
    Python runs is a problem too, since the check would then have examined nothing."""
    run = [
        path
        for path in sorted(paths)
        if path.split("/", 1)[0] in MEASURED and runs_as_python(root / path)
    ]
    if not run:
        return [
            f"found no file of {' or '.join(MEASURED)} that Python runs among the paths, so the"
            " check examined nothing"
        ]
    # coverage.py's search leaves out a folder below a measured one that holds no
    # `__init__.py` unless `include_namespace_packages` is set, which COVERAGE does not list,
    # so that `settings_problems` refuses it.
    reported = {
        Path(found).resolve()
        for folder in MEASURED
        for found in find_python_files(str(root / folder), False)
    }
    return [
        f"{path}: Python runs it, but coverage.py would not report it unrun"
        for path in run
        if (root / path).resolve() not in reported
    ]


def test_every_file_of_the_measured_folders_that_python_runs_is_reported() -> None:
    assert unreported_problems(ROOT, tracked_files()) == []


def test_a_file_that_python_runs_but_coverage_would_not_report_is_named(
    tmp_path: Path,
) -> None:
    """coverage.py reports a file that no test ran only where its name ends in `.py` or
    `.pyw` with no other dot or sign, in a measured folder or in a package below it, so a
    file that Python runs otherwise would leave the gate at 100% unrun (R328)."""
    files = {
        "scripts/a.py": "x = 1\n",
        "scripts/sub/helper.py": "x = 1\n",
        "scripts/old.copy.py": "x = 1\n",
        "scripts/tool": "#!/usr/bin/env python3\nx = 1\n",
        "scripts/run.sh": "#!/bin/bash\ntrue\n",
        "skeleton/package/__init__.py": "",
        "skeleton/package/module.py": "x = 1\n",
        "skeleton/data.json": "{}\n",
        "notes/b.py": "x = 1\n",
    }
    tree(tmp_path, files)
    assert unreported_problems(tmp_path, files) == [
        f"{name}: Python runs it, but coverage.py would not report it unrun"
        for name in ("scripts/old.copy.py", "scripts/sub/helper.py", "scripts/tool")
    ]


def test_paths_with_no_file_of_the_measured_folders_that_python_runs_fail_the_check(
    tmp_path: Path,
) -> None:
    files = {"scripts/run.sh": "#!/bin/bash\ntrue\n", "notes/b.py": "x = 1\n"}
    tree(tmp_path, files)
    expected = [
        "found no file of scripts or skeleton that Python runs among the paths, so the check"
        " examined nothing"
    ]
    assert unreported_problems(tmp_path, files) == expected
    assert unreported_problems(ROOT, []) == expected


# --- Copies of a script --------------------------------------------------------------------


def planted_script(root: Path, text: bytes) -> Path:
    """A script of a planted repository, in the first measured folder, with the text given."""
    return written(root / "repo" / MEASURED[0] / "script.py", text)


def written(path: Path, text: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text)
    return path


def test_a_copy_whose_text_is_the_script_s_own_has_no_problem(tmp_path: Path) -> None:
    script = planted_script(tmp_path, b"import sys\nprint(sys.argv)\n")
    copy = written(tmp_path / "base" / MEASURED[0] / "script.py", script.read_bytes())
    assert copy_problems({copy: script}) == []


def test_a_copy_saved_with_other_line_endings_is_the_script_s_own(tmp_path: Path) -> None:
    """A checkout with Windows line endings saves the script with a carriage return before
    each line feed, and a test that writes the copy from the script's text writes line feeds
    alone, as git stages a text file and as Python reads one (R276)."""
    script = planted_script(tmp_path, b"import sys\r\nprint(sys.argv)\r\n")
    copy = written(tmp_path / "base" / MEASURED[0] / "script.py", b"import sys\nprint(sys.argv)\n")
    assert copy_problems({copy: script}) == []


def test_a_copy_that_differs_or_is_gone_is_named(tmp_path: Path) -> None:
    script = planted_script(tmp_path, b"print('a')\n")
    differs = written(tmp_path / "differs" / MEASURED[0] / "script.py", b"print('b')\n")
    gone = tmp_path / "gone" / MEASURED[0] / "script.py"
    assert copy_problems({differs: script, gone: script}) == [
        f"{differs} is no copy of {script}: its text differs",
        f"{gone} is no file, so it is no copy of {script}",
    ]


def test_a_copy_that_coverage_would_count_toward_another_script_is_named(
    tmp_path: Path,
) -> None:
    """coverage.py counts a copy toward the script that its own path names within a measured
    folder, by the gate's `[tool.coverage.paths]`, whatever script a test pairs it with: a
    copy of one script's text saved as another would count toward that other (R328)."""
    script = planted_script(tmp_path, b"print('a')\n")
    other = written(tmp_path / "base" / MEASURED[0] / "other.py", script.read_bytes())
    crossed = written(tmp_path / "base" / MEASURED[1] / "script.py", script.read_bytes())
    nowhere = written(tmp_path / "base" / "script.py", script.read_bytes())
    counted = f"{MEASURED[0]}/script.py"
    assert copy_problems({other: script, crossed: script, nowhere: script}) == [
        f"{other} counts as {MEASURED[0]}/other.py, and its script {script} as {counted}",
        f"{crossed} counts as {MEASURED[1]}/script.py, and its script {script} as {counted}",
        f"{nowhere} counts as {nowhere}, and its script {script} as {counted}",
    ]


def serialized(**changes: Any) -> str:
    """coverage.py's settings as it hands them to a process that it measures, with the
    changes given."""
    config = CoverageConfig()
    config.branch = True
    config.source = [str(ROOT / folder) for folder in MEASURED]
    config.data_file = str(ROOT / ".coverage")
    for name, value in changes.items():
        setattr(config, name, value)
    return config.serialize()


def test_a_measured_process_that_runs_copies_measures_the_copies_alone(tmp_path: Path) -> None:
    script = ROOT / "scripts" / "no_network.py"
    copy = written(tmp_path / "base" / "scripts" / "no_network.py", script.read_bytes())
    given = {"PATH": "/bin", PROCESS_CONFIG: serialized()}
    environment = measured(given, {copy: script})
    assert set(environment) == {"PATH", PROCESS_CONFIG}
    assert environment["PATH"] == "/bin"
    config = CoverageConfig.deserialize(environment[PROCESS_CONFIG])
    assert config.source is None
    assert config.run_include == [str(copy)]
    assert (config.branch, config.data_file) == (True, str(ROOT / ".coverage"))


def test_a_process_that_coverage_does_not_measure_gets_the_environment_as_it_is(
    tmp_path: Path,
) -> None:
    script = ROOT / "scripts" / "no_network.py"
    copy = written(tmp_path / "base" / "scripts" / "no_network.py", script.read_bytes())
    assert measured({"PATH": "/bin"}, {copy: script}) == {"PATH": "/bin"}


def test_a_copy_whose_text_differs_is_refused_whether_or_not_coverage_measures(
    tmp_path: Path,
) -> None:
    script = ROOT / "scripts" / "no_network.py"
    copy = written(
        tmp_path / "base" / "scripts" / "no_network.py", script.read_bytes() + b"# an edit\n"
    )
    for given in ({"PATH": "/bin"}, {"PATH": "/bin", PROCESS_CONFIG: serialized()}):
        with pytest.raises(AssertionError) as refused:
            measured(given, {copy: script})
        assert str(refused.value) == f"{copy} is no copy of {script}: its text differs"


# --- The gate in a planted project ---------------------------------------------------------

# A script of a planted project with a branch that `clipped` takes only for a number above
# nine, a line that `kind` reaches only for a number that is not positive, and lines that only
# a process of its own runs.
SAMPLE = """\
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def clipped(number: int) -> int:
    if number > 9:
        number = 9
    return number


def kind(number: int) -> str:
    if number > 0:
        return "positive"
    return "not positive"


if __name__ == "__main__":
    print(kind(int(sys.argv[1])), ROOT.name)
"""
# The tests of a planted project, each as `TESTS` names it, run in it by the gate.
TESTS = {
    "clipped above nine": "def test_above_nine():\n    assert sample.clipped(10) == 9\n",
    "clipped both ways": (
        "def test_both_ways():\n"
        "    assert sample.clipped(10) == 9\n"
        "    assert sample.clipped(1) == 1\n"
    ),
    "kind in this process": (
        "def test_kind():\n"
        "    assert sample.kind(1) == 'positive'\n"
        "    assert sample.kind(0) == 'not positive'\n"
    ),
    "the script in a process of its own": (
        "def test_the_script(tmp_path):\n"
        "    done = subprocess.run(\n"
        "        [sys.executable, '-I', 'scripts/sample.py', '0'],\n"
        "        capture_output=True, text=True, env=dict(os.environ),\n"
        "    )\n"
        "    assert done.stdout.split()[:2] == ['not', 'positive'], done.stderr\n"
    ),
    "a copy, measured": (
        "def test_a_copy(tmp_path):\n"
        "    copy = planted_copy(tmp_path)\n"
        "    environment = measured(dict(os.environ), {copy: SCRIPT})\n"
        "    done = run_copy(copy, environment)\n"
        "    assert done.stdout == 'not positive base\\n', done.stderr\n"
    ),
    "a copy, not measured": (
        "def test_a_copy(tmp_path):\n"
        "    copy = planted_copy(tmp_path)\n"
        "    done = run_copy(copy, dict(os.environ))\n"
        "    assert done.stdout == 'not positive base\\n', done.stderr\n"
    ),
    "a copy under another script's name, measured": (
        "def test_a_copy(tmp_path):\n"
        "    copy = planted_copy(tmp_path).with_name('other.py')\n"
        "    copy.write_bytes(SCRIPT.read_bytes())\n"
        "    environment = measured(dict(os.environ), {copy: SCRIPT})\n"
        "    done = run_copy(copy, environment)\n"
        "    assert done.stdout == 'not positive base\\n', done.stderr\n"
    ),
}
# What every planted test file starts with: the copy of `sample.py` that a test plants in a
# base of its own, beside a planted file that is no script's copy, and runs there.
PREAMBLE = f"""\
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, {str(ROOT / "tests")!r})

from coverage_copies import measured
from scripts import sample

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sample.py"


def planted_copy(tmp_path):
    copy = tmp_path / "base" / "scripts" / "sample.py"
    copy.parent.mkdir(parents=True)
    copy.write_bytes(SCRIPT.read_bytes())
    (copy.parent / "planted.py").write_text("print('planted')\\n")
    return copy


def run_copy(copy, environment):
    subprocess.run(
        [sys.executable, "-I", str(copy.parent / "planted.py")], env=environment, check=True
    )
    return subprocess.run(
        [sys.executable, "-I", str(copy), "0"],
        capture_output=True, text=True, env=environment, cwd=copy.parents[1],
    )


"""


def planted_project(root: Path, *tests: str) -> Path:
    """A project with this repository's `pyproject.toml`, so its settings of coverage.py, the
    measured folders, `sample.py` in `scripts/`, and a test file for each test named."""
    for folder in (*MEASURED, "tests"):
        (root / folder).mkdir(parents=True)
    (root / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    (root / "scripts" / "sample.py").write_text(SAMPLE, encoding="utf-8")
    for number, name in enumerate(tests):
        (root / "tests" / f"test_planted_{number}.py").write_text(
            PREAMBLE + TESTS[name], encoding="utf-8"
        )
    return root


def gate(project: Path) -> subprocess.CompletedProcess[str]:
    """The gate's command, run by bash in a planted project with this Python's coverage.py
    and pytest, and with no variable of coverage.py's that this process was given, so that
    only the gate measures what runs there. Pytest writes no colour, which a test's own search
    of what it printed would meet (R339)."""
    environment = environment_without("COVERAGE_")
    environment["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), os.defpath])
    environment["PYTEST_ADDOPTS"] = "--color=no"
    return subprocess.run(
        ["bash", "-c", GATE],
        cwd=project,
        env=environment,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
    )


def missed(done: subprocess.CompletedProcess[str]) -> dict[str, str]:
    """What the gate's report says that it missed, by each file that it names."""
    found = {}
    for line in done.stdout.splitlines():
        parts = line.split(maxsplit=6)
        if len(parts) == 7 and parts[0].endswith(".py"):
            found[parts[0]] = parts[6]
    return found


def test_a_line_left_out_with_its_reason_passes_the_gate(tmp_path: Path) -> None:
    project = planted_project(tmp_path / "project", "clipped both ways", "kind in this process")
    main = 'if __name__ == "__main__":'
    (project / "scripts" / "sample.py").write_text(
        SAMPLE.replace(main, f"{main}  # pragma: no cover - a process of its own runs it"),
        encoding="utf-8",
    )
    done = gate(project)
    assert done.returncode == 0, done.stdout + done.stderr
    assert missed(done) == {}


def test_an_uncovered_branch_fails_the_gate_naming_the_file_and_the_line(tmp_path: Path) -> None:
    project = planted_project(
        tmp_path / "project",
        "clipped above nine",
        "kind in this process",
        "the script in a process of its own",
    )
    done = gate(project)
    assert done.returncode == 2, done.stdout + done.stderr
    assert missed(done) == {"scripts/sample.py": "8->10"}
    assert "Coverage failure: total of" in done.stdout


def test_a_script_that_a_test_runs_as_a_process_of_its_own_counts(tmp_path: Path) -> None:
    """Line 20 of the sample runs only where the script runs as a process of its own."""
    project = planted_project(
        tmp_path / "project",
        "clipped both ways",
        "kind in this process",
        "the script in a process of its own",
    )
    done = gate(project)
    assert done.returncode == 0, done.stdout + done.stderr
    assert missed(done) == {}


def test_a_copy_whose_text_is_the_script_s_own_counts_where_its_test_measures_it(
    tmp_path: Path,
) -> None:
    project = planted_project(
        tmp_path / "project", "clipped both ways", "kind in this process", "a copy, measured"
    )
    done = gate(project)
    assert done.returncode == 0, done.stdout + done.stderr
    assert missed(done) == {}


def test_a_copy_run_where_its_test_does_not_measure_it_counts_for_nothing(
    tmp_path: Path,
) -> None:
    project = planted_project(
        tmp_path / "project", "clipped both ways", "kind in this process", "a copy, not measured"
    )
    done = gate(project)
    assert done.returncode == 2, done.stdout + done.stderr
    assert missed(done) == {"scripts/sample.py": "20"}


def test_the_gate_reports_no_file_that_coverage_would_not_find_and_passes(tmp_path: Path) -> None:
    """A script in a subfolder with no `__init__.py`, which no test runs, is left out of the
    report, and the gate passes: the hole that the test of unreported files closes."""
    project = planted_project(
        tmp_path / "project",
        "clipped both ways",
        "kind in this process",
        "the script in a process of its own",
    )
    (project / "scripts" / "sub").mkdir()
    (project / "scripts" / "sub" / "helper.py").write_text("x = 1\n", encoding="utf-8")
    done = gate(project)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "helper.py" not in done.stdout
    assert unreported_problems(project, ["scripts/sample.py", "scripts/sub/helper.py"]) == [
        "scripts/sub/helper.py: Python runs it, but coverage.py would not report it unrun"
    ]


def test_a_copy_under_another_script_s_name_fails_its_test_rather_than_counting(
    tmp_path: Path,
) -> None:
    """A copy of `sample.py`'s text saved as `other.py`, which no test runs, would count
    toward `other.py`, so the environment for it is refused and its test fails."""
    project = planted_project(
        tmp_path / "project",
        "clipped both ways",
        "kind in this process",
        "the script in a process of its own",
        "a copy under another script's name, measured",
    )
    (project / "scripts" / "other.py").write_text("x = 1\n", encoding="utf-8")
    done = gate(project)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "counts as scripts/other.py, and its script " in done.stdout
    assert "1 failed, 3 passed" in done.stdout
