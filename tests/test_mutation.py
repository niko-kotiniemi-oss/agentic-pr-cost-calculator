"""What could turn the mutation gate off unseen: mutmut's settings, its marks, the files that
the gate does not hold yet and CI's jobs of the gate.

R330 in `project-standards`, design decision 28 of `add-pr-cost-calculator`, DR-335, DR-336
and DR-339 give what these tests hold. mutmut reads its settings from `[tool.mutmut]` in
`pyproject.toml`, which these tests list whole, so that nothing leaves a folder, a file, a
line or a test out of its run, or changes its time limit, without a change here that the
review reads. A comment that mutmut reads as its mark leaves out the changes of the line that
it stands on, and gives its reason there. A file waits for a task only while that task is
still to do. CI's jobs of the gate name every other file once (DR-337).
"""

from __future__ import annotations

import ast
import configparser
import io
import os
import re
import shutil
import subprocess
import sys
import tokenize
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import conftest
import mutation_gate
import pytest
from conventions import written_by_others
from test_coverage import ci_workflow, runs_as_python
from test_no_network import GATE, OUTSIDE, PROBE, after_the_probe, job, namespaced, pytest_steps
from test_repository import ROOT, tracked_files
from test_roadmap import BUILD_CHANGE, CHANGE_TASKS
from test_spec_form import tree

# The folders whose code mutmut changes; the tool's package joins them once it exists (DR-338).
CHANGED = ("scripts",)
# Each test that mutmut's run leaves out, with its reason. Every other job runs them (DR-336).
DESELECTED = {
    "tests/test_conventions.py"
    "::test_every_tracked_file_holds_only_the_characters_that_its_writer_may_use": (
        "reads the characters of the scripts' text, which mutmut's copy holds rewritten"
    ),
    "tests/test_conventions.py"
    "::test_every_python_file_that_this_repository_writes_gives_only_names_that_pep_8_gives": (
        "reads the names that the scripts' text gives, to which mutmut's copy adds its own"
    ),
    "tests/test_printable_log.py"
    "::test_the_step_that_checks_the_filter_fails_a_filter_that_loses_the_status": (
        "plants a fault by editing a script's text, which mutmut's copy holds rewritten"
    ),
}
# What mutmut's sessions of pytest do with the folder that a test writes in: they remove it once
# the test passes. pytest keeps the folders of its last three sessions, and the end of the next
# one removes an older session's, so that a mutant's process would remove what mutmut's first
# run of every test left, against the time limit of its own few tests, and a mutant that no
# test caught would count as caught by that limit (DR-336).
REMOVES = ("-o", "tmp_path_retention_policy=failed")
# What the tests read beside what git tracks: git's history, and the folder of ShellCheck.
BESIDE = [".git", ".tools"]
# How long mutmut lets a mutant's tests run: what they took before its first mutant and one second
# more, times 15. They are mutmut's own defaults, given so that the gate reads the limit that
# mutmut keeps (DR-336).
LIMIT = {"timeout_constant": 1, "timeout_multiplier": 15}
# How much memory a process that runs a mutant's tests may take beyond what it began with.
BOUND = 2 * 1024**3
# mutmut reads any comment that holds both `# pragma:` and `no mutate` as its mark, and leaves
# out a whole block or every line up to an end where a word of its own follows. The one form that
# the gate asks for gives a reason in that word's place.
READ_AS_MARK = re.compile(r"(?=.*# pragma:)(?=.*no mutate)")


# --- The settings -------------------------------------------------------------------------


def copied(tracked: Sequence[str]) -> list[str]:
    """What mutmut must copy beside the folders that it changes: each top-level file and folder
    that git tracks, but `.claude`, where a person's own settings and worktrees lie beside
    what git tracks, by the folders and then the files that git tracks in it, since mutmut
    copies a file only into a folder that its copy holds already; and what BESIDE lists."""
    top = {path.split("/")[0] for path in tracked} - {*CHANGED, ".claude"}
    inside = [path.split("/") for path in tracked if path.startswith(".claude/")]
    folders = {"/".join(parts[:2]) for parts in inside if len(parts) > 2}
    files = {"/".join(parts) for parts in inside if len(parts) == 2}
    return [*sorted(top), *sorted(folders), *sorted(files), *BESIDE]


def added(deselected: Iterable[str]) -> list[str]:
    """What mutmut adds to each command of pytest's that it runs."""
    return [*REMOVES, *(word for test in deselected for word in ("--deselect", test))]


def settings_problems(
    root: Path, tracked: Sequence[str], bound: int = conftest.MEMORY_BOUND
) -> list[str]:
    """Each setting of mutmut's, in `pyproject.toml` or in a `setup.cfg`, which mutmut reads
    where `pyproject.toml` has no table for it, that differs from the ones listed here, and a
    bound on the memory of a mutant's process other than BOUND."""
    listed: dict[str, Any] = {
        "source_paths": list(CHANGED),
        "also_copy": copied(tracked),
        "pytest_add_cli_args": added(DESELECTED),
        **LIMIT,
    }
    given = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    table = given.get("tool", {}).get("mutmut", {})
    problems = [
        f"[tool.mutmut] gives {key} as {table.get(key)!r}, where this test lists"
        f" {listed.get(key)!r}"
        for key in sorted({*listed, *table})
        if table.get(key) != listed.get(key)
    ]
    other = configparser.ConfigParser()
    other.read(root / "setup.cfg", encoding="utf-8")
    if other.has_section("mutmut"):
        problems.append("setup.cfg gives mutmut settings of its own")
    if bound != BOUND:
        problems.append(
            f"tests/conftest.py bounds a mutant's memory at {bound} bytes, where this test lists"
            f" {BOUND}"
        )
    return problems


def test_mutmut_s_settings_are_the_listed_ones() -> None:
    assert settings_problems(ROOT, tracked_files()) == []


TRACKED = ["README.md", "docs/a/b.md", "scripts/a.py", "tests/test_a.py"]
PLANTED: dict[str, Any] = {
    "source_paths": ["scripts"],
    "also_copy": ["README.md", "docs", "tests", ".git", ".tools"],
    "pytest_add_cli_args": added(DESELECTED),
    **LIMIT,
}


def planted(root: Path, changes: dict[str, Any], files: dict[str, str] | None = None) -> Path:
    """A folder whose `pyproject.toml` gives mutmut the settings that the test lists for
    TRACKED, with the changes given, where None leaves a setting out."""
    settings = {key: value for key, value in (PLANTED | changes).items() if value is not None}
    table = "".join(f"{key} = {value}\n" for key, value in settings.items())
    return tree(root, {"pyproject.toml": f"[tool.mutmut]\n{table}", **(files or {})})


def test_the_listed_settings_pass(tmp_path: Path) -> None:
    assert settings_problems(planted(tmp_path, {}), TRACKED) == []


@pytest.mark.parametrize(
    ("key", "value", "listed"),
    [
        ("source_paths", ["scripts/wording.py"], ["scripts"]),
        ("do_not_mutate", ["scripts/wording.py"], None),
        ("do_not_mutate_patterns", ["return"], None),
        ("timeout_multiplier", 1, 15),
        ("timeout_constant", None, 1),
        ("also_copy", ["README.md", "tests", ".git", ".tools"], PLANTED["also_copy"]),
        (
            "pytest_add_cli_args",
            [*PLANTED["pytest_add_cli_args"], "--deselect", "tests/test_a.py::test_a"],
            PLANTED["pytest_add_cli_args"],
        ),
        (
            "pytest_add_cli_args",
            PLANTED["pytest_add_cli_args"][len(REMOVES) :],
            PLANTED["pytest_add_cli_args"],
        ),
        ("also_copy", None, PLANTED["also_copy"]),
    ],
)
def test_a_setting_that_differs_from_the_listed_one_is_named(
    tmp_path: Path, key: str, value: object, listed: object
) -> None:
    assert settings_problems(planted(tmp_path, {key: value}), TRACKED) == [
        f"[tool.mutmut] gives {key} as {value!r}, where this test lists {listed!r}"
    ]


def test_settings_that_only_mutmut_s_other_file_gives_are_named(tmp_path: Path) -> None:
    root = tree(
        tmp_path,
        {"pyproject.toml": "[tool.ruff]\n", "setup.cfg": "[mutmut]\nonly_mutate = scripts/a.py\n"},
    )
    problems = settings_problems(root, TRACKED)
    assert problems[:-1] == [
        f"[tool.mutmut] gives {key} as None, where this test lists {PLANTED[key]!r}"
        for key in sorted(PLANTED)
    ]
    assert problems[-1] == "setup.cfg gives mutmut settings of its own"


def test_another_memory_bound_is_named(tmp_path: Path) -> None:
    assert settings_problems(planted(tmp_path, {}), TRACKED, bound=4096) == [
        f"tests/conftest.py bounds a mutant's memory at 4096 bytes, where this test lists {BOUND}"
    ]


def test_a_session_of_mutmut_s_leaves_no_folder_for_a_mutant_s_process_to_remove(
    tmp_path: Path,
) -> None:
    writes = "def test_writes(tmp_path):\n    (tmp_path / 'file').write_text('x')\n"
    root = tree(tmp_path, {"kept/README": "", "tests/test_writes.py": writes})
    left = []
    for given in ([], added([])):
        subprocess.run(
            [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *given, "tests"],
            cwd=root,
            env={**os.environ, "PYTEST_DEBUG_TEMPROOT": str(root / "kept")},
            check=True,
        )
        left.append([path for path in (root / "kept").rglob("file") if not path.is_symlink()])
        shutil.rmtree(root / "kept")
        (root / "kept").mkdir()
    assert [len(files) for files in left] == [1, 0]


def test_a_person_s_own_files_under_claude_stay_out_of_the_copy() -> None:
    tracked = [".claude/skills/a/SKILL.md", ".claude/settings.json", ".claude/hooks/b.sh", "a.md"]
    assert copied(tracked) == [
        "a.md",
        ".claude/hooks",
        ".claude/skills",
        ".claude/settings.json",
        ".git",
        ".tools",
    ]


def test_git_ignores_mutmut_s_copy_before_it_exists() -> None:
    done = subprocess.run(["git", "check-ignore", "mutants"], cwd=ROOT, capture_output=True)
    assert done.stdout == b"mutants\n"


# --- The marks ----------------------------------------------------------------------------


def shared_lines(text: str) -> set[int]:
    """The lines where a `match` statement or one of its cases begins, whose changes reach the
    lines below them."""
    found = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Match):
            found |= {node.lineno, *(case.pattern.lineno for case in node.cases)}
    return found


def mark_problems(path: str, text: str) -> list[str]:
    """Each comment that mutmut reads as its mark and that is not of the gate's form, on a line
    that is a whole logical line of Python and begins no `match` statement and none of its
    cases, named by the file and the line."""
    problems = []
    shared = shared_lines(text)
    begins = 0
    comments: list[tokenize.TokenInfo] = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            if READ_AS_MARK.match(token.string):
                comments.append(token)
        elif token.type in (tokenize.NEWLINE, tokenize.ENDMARKER):
            for comment in comments:
                line = comment.start[0]
                if not mutation_gate.MARK.match(comment.string):
                    why = f"is not of the form {mutation_gate.FORM!r}"
                elif token.type != tokenize.NEWLINE or not begins == line == token.start[0]:
                    why = "stands on no whole logical line of Python"
                elif line in shared:
                    why = "begins a match statement or one of its cases, whose changes go below it"
                else:
                    continue
                problems.append(f"{path}:{line}: a mark of mutmut's {why}")
            begins, comments = 0, []
        elif token.type not in (tokenize.NL, tokenize.INDENT, tokenize.DEDENT) and not begins:
            begins = token.start[0]
    return problems


def test_every_mark_of_mutmut_s_answers_for_its_own_line_and_gives_its_reason() -> None:
    files = mutation_gate.changed_files(ROOT)
    assert files, "the check read no file"
    assert [
        problem
        for path in files
        for problem in mark_problems(path, (ROOT / path).read_text(encoding="utf-8"))
    ] == []


WHOLE = "stands on no whole logical line of Python"
SHARED = "begins a match statement or one of its cases, whose changes go below it"
NOT_OF_THE_FORM = f"is not of the form {mutation_gate.FORM!r}"


@pytest.mark.parametrize(
    ("text", "line", "why"),
    [
        ("x = 1  # pragma: no mutate\n", 1, NOT_OF_THE_FORM),
        ("x = 1  # pragma: no mutate - \n", 1, NOT_OF_THE_FORM),
        ("x = 1  # pragma: no mutate: why\n", 1, NOT_OF_THE_FORM),
        ("x = 1  # pragma:no mutate - why\n", 1, NOT_OF_THE_FORM),
        ("def f():  # pragma: no mutate block\n    return 1\n", 1, NOT_OF_THE_FORM),
        ("# pragma: no mutate start\nx = 1\n# pragma: no mutate end\n", 1, NOT_OF_THE_FORM),
        ("x = 1  # pragma: no cover - why  # pragma: no mutate - why\n", 1, NOT_OF_THE_FORM),
        ("# pragma: no mutate - why\nx = 1\n", 1, WHOLE),
        ("x = 1\n# pragma: no mutate - why\n", 2, WHOLE),
        ("x = f(  # pragma: no mutate - why\n    1,\n)\n", 1, WHOLE),
        ("x = f(\n    1,  # pragma: no mutate - why\n)\n", 2, WHOLE),
        ("x = f(\n    1,\n)  # pragma: no mutate - why\n", 3, WHOLE),
        ("match x:  # pragma: no mutate - why\n    case 1:\n        y = 1\n", 1, SHARED),
        ("match x:\n    case 1:  # pragma: no mutate - why\n        y = 1\n", 2, SHARED),
    ],
)
def test_a_mark_that_reaches_beyond_its_line_or_gives_no_reason_is_named(
    text: str, line: int, why: str
) -> None:
    assert (
        mark_problems("scripts/a.py", text)[0] == f"scripts/a.py:{line}: a mark of mutmut's {why}"
    )


@pytest.mark.parametrize(
    "text",
    [
        "x = 1  # pragma: no mutate - why\n",
        "def f():  # pragma: no mutate - why\n    return 1\n",
        "if x:\n    y = 1\nelse:  # pragma: no mutate - why\n    y = 2\n",
        "x = '# pragma: no mutate'\n",
        "x = 1  # a comment on what no mutate does\n",
        "# A line of its own.\nx = 1\n",
    ],
)
def test_a_mark_with_its_reason_on_its_own_line_passes_and_so_does_other_text(text: str) -> None:
    assert mark_problems("scripts/a.py", text) == []


def test_every_mark_of_a_file_is_named() -> None:
    text = "x = f(\n    1,  # pragma: no mutate - why\n    2,  # pragma: no mutate\n)\n"
    assert mark_problems("scripts/a.py", text) == [
        f"scripts/a.py:2: a mark of mutmut's {WHOLE}",
        f"scripts/a.py:3: a mark of mutmut's {NOT_OF_THE_FORM}",
    ]


# --- The files that the gate leaves out ---------------------------------------------------

# The folders whose Python the gate leaves out: the tests, which it runs, and the walking
# skeleton, which the coverage gate alone holds (DR-338).
NOT_HELD = ("tests", "skeleton")


def unheld(root: Path, tracked: Sequence[str]) -> list[str]:
    """Each file that Python runs, by its name or its first line, that git tracks, that this
    repository writes outside the folders of NOT_HELD, and that mutmut does not change."""
    changed = mutation_gate.changed_files(root)
    return [
        f"mutmut does not change {path}, which Python runs: name its folder in source_paths, or"
        " end its name in .py"
        for path in tracked
        if path.split("/")[0] not in NOT_HELD
        and path not in changed
        and not written_by_others(path)
        and runs_as_python(root / path)
    ]


def test_every_python_file_but_the_tests_and_the_skeleton_is_one_that_mutmut_changes() -> None:
    assert unheld(ROOT, tracked_files()) == []


@pytest.mark.parametrize(
    ("path", "text", "named"),
    [
        ("pr_cost/report.py", "A = 1\n", True),
        ("report.py", "A = 1\n", True),
        ("scripts/report", "#!/usr/bin/env python3\nA = 1\n", True),
        ("scripts/report.py", "A = 1\n", False),
        ("tests/test_report.py", "A = 1\n", False),
        ("skeleton/report.py", "A = 1\n", False),
        ("vendor/superpowers/report.py", "A = 1\n", False),
        ("docs/report.md", "A page.\n", False),
        ("scripts/report.sh", "#!/bin/sh\n", False),
    ],
)
def test_a_python_file_that_the_gate_would_never_run_is_named(
    tmp_path: Path, path: str, text: str, named: bool
) -> None:
    root = planted(tmp_path, {}, {path: text})
    assert [problem.split(",")[0] for problem in unheld(root, ["pyproject.toml", path])] == (
        [f"mutmut does not change {path}"] if named else []
    )


# A task that is still to do, by its number and its text.
TO_DO = re.compile(r"^- \[ \] ([0-9.]+) (.*)$", re.MULTILINE)


def later_problems(root: Path, later: Mapping[str, str]) -> list[str]:
    """Each file that the gate leaves for a later task and that mutmut does not change, and
    each that no task of that number that the build's change has still to do names."""
    changed = mutation_gate.changed_files(root)
    to_do = dict(TO_DO.findall((root / CHANGE_TASKS).read_text(encoding="utf-8")))
    return [
        f"the gate leaves {path} for a later task, and mutmut changes no such file"
        for path in later
        if path not in changed
    ] + [
        f"the gate leaves {path} for task {number}, and {BUILD_CHANGE} has no such task still to"
        " do that names it"
        for path, number in later.items()
        if f"`{path}`" not in to_do.get(number, "")
    ]


def test_each_file_that_the_gate_does_not_hold_yet_waits_for_a_task_that_is_still_to_do() -> None:
    assert later_problems(ROOT, mutation_gate.LATER) == []


@pytest.mark.parametrize(
    ("later", "problems"),
    [
        ({}, []),
        ({"scripts/a.py": "1.2"}, []),
        (
            {"scripts/b.py": "1.2"},
            ["the gate leaves scripts/b.py for a later task, and mutmut changes no such file"],
        ),
        *(
            (
                {"scripts/a.py": number},
                [
                    f"the gate leaves scripts/a.py for task {number}, and add-pr-cost-calculator"
                    " has no such task still to do that names it"
                ],
            )
            for number in ("1.1", "1.3", "1.4")
        ),
    ],
)
def test_a_file_that_waits_for_no_task_or_is_not_there_is_named(
    tmp_path: Path, later: dict[str, str], problems: list[str]
) -> None:
    root = tree(
        planted(tmp_path, {}),
        {
            "scripts/a.py": "A = 1\n",
            CHANGE_TASKS: (
                "- [x] 1.1 Done, `scripts/a.py`\n"
                "- [ ] 1.2 To do, `scripts/a.py` and `scripts/b.py`\n"
                "- [ ] 1.4 To do, `scripts/a.pyx`\n"
            ),
            "openspec/changes/other/tasks.md": "- [ ] 1.3 Another change's, `scripts/a.py`\n",
        },
    )
    assert later_problems(root, later) == problems


# --- CI's jobs of the gate ----------------------------------------------------------------

# How long a job of the gate may run, in minutes: well above what the slowest is estimated to
# take, and far below the six hours at which GitHub stops a job (DR-337).
MINUTES = 60


# What a job's command names the files of its matrix's entry by.
ENTRY = "${{ matrix.files }}"


def gate_runs(workflow: Any, held: Sequence[str]) -> list[tuple[str, list[str]]]:
    """Each run of the gate after the probe in a workflow, by its job, with the files that the
    command names, once for each entry of the job's matrix, or, where it names none, every one
    that the gate holds."""
    return [
        (name, words[2:] or [*held])
        for name, _, command, _ in pytest_steps(workflow)
        for entry in matrix(workflow["jobs"][name]).get("files", [""])
        for words in (part.replace(ENTRY, entry).split() for part in after_the_probe(command))
        if words[:2] == GATE.split()
    ]


def matrix(body: dict[str, Any]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = body.get("strategy", {}).get("matrix", {})
    return found


def job_problems(workflow: Any, held: Sequence[str]) -> list[str]:
    """Each file that the gate holds and that not one run alone of CI's runs it over, each file
    that a run names and the gate does not hold, and each job that sets no `timeout-minutes` or
    more than MINUTES, that stops the other entries of its matrix where one fails, or whose
    matrix has another key beside the lists of files, such as `include` or `exclude`, by which
    GitHub adds entries or leaves them out."""
    runs = gate_runs(workflow, held)
    named = [path for _, files in runs for path in files]
    jobs = {name: workflow["jobs"][name] for name, _ in runs}
    limits = {name: body.get("timeout-minutes") for name, body in jobs.items()}
    return [
        *(
            f"CI runs the gate over {path} {named.count(path)} times, not once"
            for path in held
            if named.count(path) != 1
        ),
        *(
            f"CI's job {name} runs the gate over {path}, which the gate does not hold"
            for name, files in runs
            for path in files
            if path not in held
        ),
        *(
            f"CI's job {name} runs the gate with timeout-minutes {limit}, not {MINUTES} or fewer"
            for name, limit in limits.items()
            if not isinstance(limit, int) or limit > MINUTES
        ),
        *(
            f"CI's job {name} stops the other entries of its matrix where the gate fails in one"
            for name, body in jobs.items()
            if matrix(body) and body["strategy"].get("fail-fast") is not False
        ),
        *(
            f"CI's job {name} has {key!r} in its matrix beside the lists of files, which can leave"
            " a file out"
            for name, body in jobs.items()
            for key in matrix(body)
            if key != "files"
        ),
    ]


def test_ci_s_jobs_of_the_gate_run_it_over_each_file_that_it_holds_once() -> None:
    held = mutation_gate.chosen(mutation_gate.changed_files(ROOT), [])
    assert job_problems(ci_workflow(), held) == []


def gate_workflow(*jobs: Sequence[str], limit: object = MINUTES) -> dict[str, Any]:
    """A workflow with a job of the gate for each list of files."""
    found = {}
    for number, files in enumerate(jobs, 1):
        command = " ".join([f"{PROBE} && {GATE}", *files])
        body = job(OUTSIDE, namespaced(command))["jobs"]["tests"]
        found[f"gate-{number}"] = body if limit is None else {**body, "timeout-minutes": limit}
    return {"jobs": found}


def gate_matrix(*entries: str, **strategy: object) -> dict[str, Any]:
    """A workflow with one job of the gate, whose matrix has these entries, each a list of files,
    and whose other entries go on where the gate fails in one, unless `strategy` differs."""
    workflow = gate_workflow([ENTRY])
    workflow["jobs"]["gate-1"]["strategy"] = {
        "fail-fast": False,
        "matrix": {"files": [*entries]},
        **strategy,
    }
    return workflow


HELD = ["scripts/a.py", "scripts/b.py"]


@pytest.mark.parametrize(
    ("workflow", "problems"),
    [
        (gate_workflow(HELD), []),
        (gate_workflow([]), []),
        (gate_workflow(["scripts/a.py"], ["scripts/b.py"]), []),
        (
            gate_workflow(["scripts/a.py"]),
            ["CI runs the gate over scripts/b.py 0 times, not once"],
        ),
        (
            gate_workflow(HELD, ["scripts/a.py"]),
            ["CI runs the gate over scripts/a.py 2 times, not once"],
        ),
        (
            gate_workflow(HELD, []),
            [f"CI runs the gate over {path} 2 times, not once" for path in HELD],
        ),
        (
            gate_workflow([*HELD, "scripts/c.py"]),
            ["CI's job gate-1 runs the gate over scripts/c.py, which the gate does not hold"],
        ),
        (
            gate_workflow(HELD, limit=None),
            ["CI's job gate-1 runs the gate with timeout-minutes None, not 60 or fewer"],
        ),
        (
            gate_workflow(HELD, limit=61),
            ["CI's job gate-1 runs the gate with timeout-minutes 61, not 60 or fewer"],
        ),
        (
            job(OUTSIDE, namespaced(f"{PROBE} && pytest"), f"{GATE} scripts/a.py scripts/b.py"),
            [f"CI runs the gate over {path} 0 times, not once" for path in HELD],
        ),
        (gate_matrix("scripts/a.py scripts/b.py"), []),
        (gate_matrix(*HELD), []),
        (
            gate_matrix("scripts/b.py"),
            ["CI runs the gate over scripts/a.py 0 times, not once"],
        ),
        (
            gate_matrix(*HELD, "scripts/a.py"),
            ["CI runs the gate over scripts/a.py 2 times, not once"],
        ),
        (
            gate_matrix("scripts/a.py scripts/b.py;true"),
            [
                "CI runs the gate over scripts/b.py 0 times, not once",
                "CI's job gate-1 runs the gate over scripts/b.py;true, which the gate does not"
                " hold",
            ],
        ),
        *(
            (
                gate_matrix(*HELD, **strategy),
                [
                    "CI's job gate-1 stops the other entries of its matrix where the gate fails"
                    " in one"
                ],
            )
            for strategy in ({"fail-fast": True}, {"fail-fast": None})
        ),
        *(
            (
                gate_matrix(matrix=planted),
                [
                    f"CI's job gate-1 has {key!r} in its matrix beside the lists of files, which"
                    " can leave a file out"
                ],
            )
            for key, planted in {
                "include": {"include": [{"files": "scripts/a.py"}]},
                "exclude": {"files": HELD, "exclude": [{"files": "scripts/b.py"}]},
            }.items()
        ),
    ],
)
def test_a_file_that_ci_does_not_run_once_and_a_job_with_no_time_limit_are_named(
    workflow: dict[str, Any], problems: list[str]
) -> None:
    assert job_problems(workflow, HELD) == problems


def test_a_later_run_of_a_pull_request_alone_replaces_the_one_in_progress() -> None:
    """A run of the default branch is replaced by none: its group is its commit's own."""
    assert ci_workflow()["concurrency"] == {
        "group": "ci-${{ github.event.pull_request.number || github.sha }}",
        "cancel-in-progress": True,
    }
