# Mutation Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, with superpowers:test-driven-development for each task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build task 1.65 of `add-pr-cost-calculator`, the first of the four pull requests of the mutation gate (DR-339): mutmut from the lock, tests that run under it as they run alone, a script that fails on each mutant that no test caught, the first of CI's four jobs of it, and an answer for each mutant of that job's files.

**Architecture:** mutmut runs the repository's own tests from a copy, `mutants/`, once for each mutant, and writes what became of each to a JSON file for each script. `scripts/mutation_gate.py` runs it, reads those files and decides, so mutmut's own exit status and summary decide nothing. `tests/conftest.py` makes the tests run there as they do alone: it gives a script one module under both of its names and bounds the memory of a process that runs a mutant's tests. `tests/test_mutation.py` holds what could turn the gate off unseen: mutmut's settings, its marks, the files that wait for a later task and CI's jobs. `tests/test_mutation_gate.py` holds the script, with a stand-in for mutmut in the tests' process, which mutmut can then mutate, and with the real mutmut in a process of its own over planted projects.

**Tech Stack:** Python 3.11 standard library for `scripts/`; mutmut 3.10.0, pytest, Hypothesis and PyYAML for the tests; `uv` to write the lock; util-linux's `unshare` in CI.

**Spec:** R324, R325, R330 and R331 in `openspec/changes/add-pr-cost-calculator/specs/project-standards/spec.md`; design decision 28; DR-334 to DR-339; T340 to T349.

## Global Constraints

- Every file that this repository writes holds printable ASCII and line feeds, this plan and every new test among them (R269).
- `scripts/` stays on the standard library of Python 3.11 and later, which the tool supports (DR-025), under full branch coverage (R328).
- No test uses the network, and the suite never runs with `GIT_INDEX_FILE` set.
- The lock is written only by the command of its header, `uv pip compile --universal --generate-hashes --exclude-newer=P14D --exclude-newer-package=pyyaml=2026-11-20T23:38:00Z --python-version=3.11 --output-file=requirements-dev.txt requirements-dev.in`, and installed only with `--require-hashes --only-binary :all: -r requirements-dev.txt`.
- Each check is seen to fail for the expected reason before the code or the setting that passes it, and every acceptance test traces to a scenario of R324, R325, R330 or R331.
- Each task ends with `pytest`, `ruff check`, `ruff format --check`, `python3 -m mypy`, `scripts/verify-openspec.sh` and the coverage gate passing, and a commit that stages each file by its path. Task 1.65 is ticked in the change's `tasks.md` with the last of them.

## Review Focus

- A mutant that the gate counts as caught though no test of the scripts noticed it: by pytest's internal error, by a test that pytest cannot find, by a signal, or by the memory bound where a process begins large.
- Something left out of the gate that nothing names: a file, a function, a test, a setting, a mark that reaches beyond its own line.
- A test that passes only because it runs in mutmut's copy, or fails only there.
- A file of the repository that the gate changes or leaves behind, on a run that ends early among them.
- An answer to a mutant that repeats the code's own text rather than what the code is for, or a mark whose reason is not true.

## Tasks

### Task 1: The lock

**Files:** Modify `requirements-dev.in`, `requirements-dev.txt`, `pyproject.toml` (pytest's options), `tests/test_lock.py`, `scripts/renovate_watch.py` and `tests/test_renovate_watch.py`.

**Interfaces:** in `tests/test_lock.py`, `MARKERS: dict[str, str]`, the marker that a tool may carry by the tool's normal name, mutmut's alone, and `PLUGINS = {"hypothesis"}`, the packages whose plugins pytest may load; `lock_problems` names a tool under another marker and a tool of `MARKERS` with none, as `requirements-dev.in` gives them. In `scripts/renovate_watch.py`, `PIN` takes the marker that may follow a tool's version, as `marker`.

- [x] Write the failing tests: `requirements-dev.in` names mutmut under its marker; a planted marker on another tool, another marker on mutmut and mutmut with none are each named; the plugins that pytest loads from installed packages are `PLUGINS` alone, and a planted package that registers one is named; the daily check reads a tool's line with its marker, and still refuses a line with anything else after the version.
- [x] Run them: each fails for its reason.
- [x] Add mutmut's line, write the lock by its header's command, install it into this session's environment by the setup's command, turn off the plugin of platformdirs in pytest's options, and read the marker in the daily check.
- [x] Read from uv's dry run of an install from the lock, wheels alone, what it installs for each supported Python on each system that the marker names, and on those that it leaves out, to see the lock install there.
- [x] Run the suite and the checks; commit.

### Task 2: The tests under mutmut

**Files:** Create `tests/test_under_mutmut.py`. Modify `tests/conftest.py`, `tests/test_no_network.py`, `tests/test_base_checks.py` and `pyproject.toml` (`pythonpath`).

**Interfaces, in `tests/conftest.py`:** `class ByFolder(MetaPathFinder, Loader)`, which gives a script or a module of the skeleton that is imported by its bare name the module `<folder>.<name>`; `MEMORY_BOUND = 2 * 1024**3`; `resident() -> int`, the bytes of memory that this process holds; `stop_past(limit: int) -> None`, which stops the process by SIGXCPU once it holds more; `runs_a_mutant(environ: Mapping[str, str], system: str) -> bool`, true on Linux where `MUTANT_UNDER_TEST` names a mutant; and `pytest_sessionstart`, which starts the watch there, in a thread of its own.

- [x] Write the failing tests: a script imported by its bare name is the module of its folder's name, and importing either first gives one module; the guard that the test of the guard reads is its own session's, in a second session of the same process too; `scripts/base_checks.py` is loaded as `scripts.base_checks`; a planted process that takes memory without end ends by SIGXCPU; one that begins above the bound, and whose test fails, ends by that failure; no watch starts where the variable names no mutant, or on another system.
- [x] Run them: each fails for its reason.
- [x] Write the finder and the watch, and change the two tests.
- [x] Run the suite and the checks; commit.

### Task 3: mutmut's settings and marks

**Files:** Create `tests/test_mutation.py`. Modify `pyproject.toml` and `.gitignore`.

**Interfaces, in `tests/test_mutation.py`:** `DESELECTED: dict[str, str]`, each test left out of mutmut's run with its reason; `settings_problems(root: Path, tracked: Sequence[str]) -> list[str]`, naming each key or value of `[tool.mutmut]` that differs from the one that the test gives, and a `setup.cfg` with a section `mutmut`; `copied(tracked: Sequence[str], changed: Sequence[str]) -> list[str]`, what `also_copy` must hold; `mark_problems(path: str, text: str) -> list[str]`, naming the file and the line of each comment that mutmut reads as its mark in any form but `# pragma: no mutate - ` and a reason, on a whole logical line on one physical line that begins no `match` statement and none of its cases.

- [x] Write the failing tests: the repository's settings, and planted ones that add a key, change a value, leave out a test with no reason, leave a tracked file out of `also_copy`, or stand in a `setup.cfg`; each planted form of a mark; `git check-ignore` names `mutants` where it does not exist.
- [x] Run them: each fails for its reason.
- [x] Write the settings and the line of `.gitignore`.
- [x] Run the suite and the checks; commit.

### Task 4: The gate's script

**Files:** Create `scripts/mutation_gate.py` and `tests/test_mutation_gate.py`. Modify `tests/test_mutation.py`.

**Interfaces, in `scripts/mutation_gate.py`:** `LATER: dict[str, str]`, each file that the gate does not hold yet, with the task that brings it; `class GateError(Exception)`, what stops the gate before it has results; `runs_on(system: str, machine: str) -> bool`; `changed_files(root: Path) -> list[str]`, each file that mutmut changes; `chosen(changed: Sequence[str], given: Sequence[str]) -> list[str]`, the files given or every one that the gate holds; `became(status: int | None) -> str`, what became of a mutant that no test caught; `untouched(source: str, lines: Collection[int]) -> list[tuple[int, str]]`, each function in which mutmut made no mutant and whose `def` line has no mark; `altered(root: Path, tracked: Sequence[str], changed: Sequence[str]) -> list[str]`; `Call = Callable[[Sequence[str], Path], tuple[int, str]]`, mutmut with its arguments at a folder; `main(argv: Sequence[str], call: Call = mutmut) -> int`, run at the repository's root with the files to run, or with none for every one that the gate holds.

- [x] Write the failing tests with a stand-in for mutmut: each status, a file with no results, a file not held, no file held, an earlier run's results, a changed copy, a function left out, a function inside another, mutmut stopping, a linked worktree, another system, and nothing left behind on each way out.
- [x] Write the failing tests with the real mutmut, in a process of its own over a planted project with this repository's settings and `tests/conftest.py`: a surviving mutant, then the test that catches it; pytest's internal error in a mutant's process alone; an earlier run's results that give a surviving mutant as caught; a function under a decorator.
- [x] Run them: each fails for its reason.
- [x] Write the script, and in `tests/test_mutation.py` the test of `LATER` against the change's `tasks.md`.
- [x] Run the suite and the checks; commit.

### Task 5: CI's first job

**Files:** Modify `.github/workflows/ci.yml`, `tests/test_no_network.py`, `tests/test_mutation.py` and `tests/test_repository.py` where a test names the jobs.

**Interfaces:** in `tests/test_mutation.py`, `job_problems(workflow: Any, held: Sequence[str]) -> list[str]`, naming a file that no job or more than one names, a file that a job names and the gate does not hold, and a job of the gate with no `timeout-minutes` or more than 60. In `tests/test_no_network.py`, a command that names `mutmut` or `scripts/mutation_gate.py` runs the tests, as one that names `pytest` does.

- [x] Write the failing tests over planted workflows, and over the repository's.
- [x] Run them: each fails for its reason.
- [x] Write the job, `ci`'s need of it, and the `concurrency` group of each pull request's own.
- [x] Run the suite and the checks; commit.

### Task 6: The answers

**Files:** Modify `scripts/wording.py`, `scripts/printable_log.py`, `scripts/no_network.py` and `scripts/mutation_gate.py` where simpler code or a mark is the answer, and the tests of each.

- [x] Run the gate over each file, and give each mutant that it names a test that fails on it, simpler code that has no such mutant, or a mark with a reason that is true.
- [x] Give each function in which mutmut makes no mutant code that it changes, or a mark with its reason.
- [x] Run the gate over the job's files with nothing named, the suite and the checks; commit.

### Task 7: The documentation

**Files:** Modify `README.md`, `CONTRIBUTING.md`, `docs/how-it-works.md`, `docs/patterns.md`, `docs/assumptions/python-tools-and-prices.md`, `CHANGELOG.md` where an adopter would notice the change, and the change's `tasks.md`.

- [x] Say where mutmut runs, how to run the gate, and that CI runs it for the other systems; bring the pages' facts to what the build showed; tick 1.65.
- [x] Run the suite again after the tick, and the checks; commit.

## What the build found in the spec

- **mutmut 3.10.0 (DR-334, DR-335, DR-336).** The design was written on 3.8.1, and by the time of the build 3.10.0 had passed the lock's 14 days, so the build locks it. A script that a test runs as a process of its own no longer fails where it inherits mutmut's variable, so the tests leave that variable alone; a mutant whose test pytest cannot find ends with 35, which the gate does not count as caught, rather than with 1; and a class with `typing.Protocol` among its bases has no mutants.
- **The functions that mutmut leaves out (R330, T347).** The design had a test list them by the kinds that mutmut's source gives. The gate reads instead which functions have no mutant on their lines, whatever left them out, and fails on each whose `def` line gives no reason, so that a kind that no list knows is named too.
- **The temporary folders (DR-336, T343).** Three mutants that no test caught counted as caught by the time limit, since each one's process, as it ended, removed the temporary folders that mutmut's first runs of the tests had left. mutmut's sessions now remove a test's folder once the test passes.
- **The time limit's status (R330, DR-335).** mutmut's table calls five statuses a timeout, -24, 24, 36, 152 and 255. The gate counts as caught the one that a process on Linux or macOS ends with where the signal stops it, -24, and fails on the others.
- **pytest's plugins (R331, T344).** The option that turns off the plugin of platformdirs is in this repository's settings, so a session that a test starts with other settings, as over a planted project, still loads it, which T344 says.
- **A module's two names (DR-336).** `tests/conftest.py` gives a script one module under both of its names, so the test of the coverage gate that plants a script now imports it by its folder's name.
- **The facts about mutmut (A22).** Each fact that the design took from mutmut's source has a test in `tests/test_mutmut.py`, over one run of mutmut on a planted project, but for those that no test here can show, which A22 names.
- **A test that fails by itself (R330, T349).** mutmut counts any test that fails in a mutant's process as catching the mutant. The threat review of what was built found a new test of the log's filter that failed by itself on a busy machine, so that it counted nearly every mutant of the filter as caught. The test no longer does, and the gate runs each test that caught a mutant again with no mutant on, and fails where one fails.
- **A person's temporary folders (R330, T343).** All of a user's sessions of pytest share one temporary folder, so a mutant's process also removed what the person's own runs had left. The gate gives mutmut's run a temporary folder of its own, and each mutant's process uses a new one below it.
- **What the gate leaves out (R330, T345).** The tests started from the files that mutmut's settings name, so the tool's package could have stayed outside them. One now starts from the Python files that git tracks.
- **A script edited while the gate runs (R330, T341).** The gate passed on the text from before the edit, and now fails and names the script.
- **The time limit's signal at the wrong time (R330, T343).** mutmut takes no time limit back as a mutant's process ends, so its signal can stop the process that has that number by then, and it reads the time from the system's clock, so a run that is paused goes past its limits. Either way the gate counted a mutant that no test caught as caught. It now counts the signal only where it came as the limit passed, or where the process wrote that the memory bound stopped it, and says which of the two it was.
- **Two runs in one clone (R330, T341).** Each removed the other's copy, and one could pass over a mutant that no test caught. The gate now takes a lock on the clone, and a second run says so and stops.
- **The Python that a test starts by its name (R330, DR-336).** Started by the path of the environment's Python, with the environment not activated, the gate stopped on a sound change, since some tests start a script as `python3`. What it runs now finds the environment's Python first.
- **A file with no mutant, and a package's own file (R330, DR-335).** mutmut stops with an error where it is given files with no mutant alone, which the gate took for a run with no results, and it names the mutants of a package's `__init__.py` by the package. The gate reads both as they are.
- **One job for the four (DR-337).** The plan had each pull request write out a job of its own. The four are the entries of one job's matrix, so each later pull request adds a line.
- **A lone carriage return (R276).** The glossary's reader took a carriage return with no line feed after it as a line break, which the other checks do not, and reads its text as they do now that it decodes the bytes that git would stage.
