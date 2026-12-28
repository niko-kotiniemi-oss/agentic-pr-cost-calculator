# Hard Surroundings Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, with superpowers:test-driven-development for each task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build task 1.72 of `add-pr-cost-calculator`: a test or a script that rests on its machine fails where it is written, the code is read as on Windows too, and new tests can be tried against planted faults before a push (issues 90, 121 and 85).

**Architecture:** `tests/conftest.py` gives every run of the tests the same surroundings before pytest reads a test's file: a temporary folder under an awkward name, a path in it to the tests' own Python, a stand-in for git that words git's messages otherwise, and variables that ask for colour, name a proxy and are Claude Code's. One option of pytest's turns them off, and one job of CI uses it. mypy reads the code a second time as on Windows, and ruff refuses what Windows cannot import. `scripts/mutation_gate.py` can start mutmut with the tests that it is given.

**Tech Stack:** Python 3.11 standard library, pytest, a POSIX `sh` with `sed` for the stand-in, mypy, ruff, mutmut 3.10.0. No new package.

**Spec:** R339, R340 and R330's scenarios on named tests in `openspec/changes/add-pr-cost-calculator/specs/project-standards/spec.md`; design decision 31; DR-353 to DR-355; T348 and T365 to T374. The owner approved the design on 2026-12-27.

## Global Constraints

- Every file that this repository writes holds printable ASCII and line feeds, so a letter beyond ASCII is written by its escape (R269).
- `scripts/` stays on the standard library of Python 3.11 and later (DR-025), under full branch coverage (R328) and the mutation gate (R330).
- The set-up of the tests stays in `tests/conftest.py` alone, since five test files copy or import that file by itself.
- No test is dropped, weakened or skipped to pass, other than on Windows for a name that Python lacks there, or for a shell script, which is no program there.
- Each check is seen to fail for the expected reason before the code that passes it, and each commit leaves the suite passing. The suite never runs with `GIT_INDEX_FILE` set.
- Each commit stages each file by its path.

## Review Focus

- A git command that reads its standard input, or writes bytes that are no text: what goes in and comes out is the same to the byte.
- A session that can write only below its own `TMPDIR`: everything that the surroundings make lies there.
- A shell that already asks for no colour, names its own proxy or holds Claude Code's variables: none of them reaches a test.
- A shell that misreads a path at one of the signs of the awkward name: the path that it reads lies where no other user of the machine can write.
- Failing runs, many times a day: pytest clears their folders as it does today, and nothing lies elsewhere.

## Tasks

### Task 1: What must hold

**Files:** Modify the change's `specs/project-standards/spec.md`, `design.md` and `tasks.md`, `docs/requirements.md`, `docs/features/project-standards.md`, `docs/threat-model.md`, `docs/risk-register.md` (written by its script), `docs/decisions/README.md` and `CHANGELOG.md`. Create DR-353, DR-354 and the record of the surroundings, which DR-355 has closed since.

- [x] Write R339 (the surroundings), R340 (the code read as on Windows), R330's scenarios on named tests, design decision 31, the three records, T365 to T371 with the ratings that the two reviews of the design gave, T348's new text, and task 1.72.
- [x] Run the tests of the documents (`test_spec_form`, `test_decisions`, `test_threat_model`, `test_documentation`, `test_glossary`, `test_assumptions`) and `scripts/verify-openspec.sh`; commit.

### Task 2: The surroundings

**Files:** Modify `tests/conftest.py` and `tests/test_under_mutmut.py`, of which two tests pass in the surroundings alone. Create `tests/test_surroundings.py`.

**Interfaces, in `tests/conftest.py`:** `AWKWARD = "it's \u00f8$x"`, the name of the folder that holds the temporary folder of each test; `PROXY = "http://user:secret@127.0.0.1:9"`; `GIVEN: dict[str, str]`, each variable that has the same value in every run; `PLAIN = "--plain-surroundings"`; `STAND_IN: str`, the text of the stand-in for git; `is_taken(name: str) -> bool`, whether a variable of the session's goes; `surround(config: pytest.Config) -> None`, called as the session starts, after a mutant's process has its own folder.

- [x] Write the failing tests, each in a session of pytest of its own under a copy of `tests/conftest.py`:
  - one weak test for each of the space, the apostrophe, the dollar sign, the letter beyond ASCII, git's words, colour, the proxy and Claude Code's variables fails, and passes with `PLAIN`;
  - whatever the session holds, a test and a process that it starts get exactly the values of `GIVEN` and planted folders, and with `PLAIN` none of the variables and the session's own `TMPDIR`;
  - `tmp_path`, `tempfile` and `mktemp` lie below the session's own `TMPDIR`, in a folder named AWKWARD in the one that pytest makes for the run, and five failing runs leave three of those and nothing beside them;
  - git's status, its standard input and output to the byte, and an empty message come through, and each vowel of a message is a capital, with a letter beyond ASCII at each line's end;
  - a git that stands before the stand-in and runs the one found before it by its whole path, and one after it that runs the next on `PATH`, run once;
  - `PLAIN` in a settings file or in `PYTEST_ADDOPTS` stops the run with pytest's status for a wrong use, 4;
  - a plain run's last line says so, on a pass and on a failure, and a failing run names `PLAIN`;
  - this very run has the surroundings, or none of them where it is a plain run.
- [x] Run them: each fails for its reason.
- [x] Write the code. The stand-in takes its own folder off `PATH`, runs the git that was found as the session started by its whole path, and is not written on Windows.
- [x] Run them again: they pass, on Python 3.13 here and on 3.11 and the newest in CI. Commit after Task 3.

### Task 3: The 52 older tests

**Files:** Modify `scripts/base_checks.py`, `scripts/mutation_gate.py`, and the 11 test files that fail in the surroundings: `test_base_checks`, `test_conventions`, `test_coverage`, `test_decisions`, `test_mutation_gate`, `test_printable_log`, `test_rewording`, `test_session_hook`, `test_skeleton_capture`, `test_vendor_sync` and `test_verify_openspec`.

- [x] With Task 2's code in the working tree, see each of the 80 cases fail, and mend it for its reason:
  - git's words: the test asks git for them, by the same command, and compares; or it reads git's status;
  - a path in a command or in a program that the test writes: `shlex.quote`;
  - colour: the test runs pytest with `--color=no`, and ruff with `--output-format=json`;
  - a letter beyond ASCII in what is compared: the test says what the filter or the check makes of it.
- [x] `scripts/base_checks.py` names the ref and the address that it could not fetch itself, and `scripts/mutation_gate.py` has its own pytest print without colour, since it writes what pytest says to a log. A test of each, seen to fail first.
- [x] Run each file with and without the surroundings; commit the mends, then Task 2.

### Task 4: The scripts' temporary folders

**Files:** Modify `scripts/sync-superpowers.sh`, `scripts/verify-openspec.sh`, `scripts/rewording.py` (its usage) and `tests/test_shellcheck.py`.

- [x] Write the failing test: a shell script that this repository writes and that calls `mktemp` with no folder named is named with its line; the two scripts today are.
- [x] Have each write `mktemp -d "${TMPDIR:-/tmp}/tmp.XXXXXXXXXX"`; run the tests of both scripts; commit.

### Task 5: The code read as on Windows

**Files:** Modify `pyproject.toml`, `.github/workflows/ci.yml`, `scripts/mutation_gate.py`, `tests/conftest.py`, `tests/test_conventions.py`, `tests/test_characters.py`, `tests/test_mutation_gate.py`, `tests/test_printable_log.py`, `tests/test_spec_form.py` and `tests/test_under_mutmut.py`. Create `tests/test_read_as_on_windows.py`.

- [x] Write the failing tests: a planted file that imports each module that Windows lacks, as DR-353 lists them, at its top is named by ruff with this repository's settings, and one that does so in a function or under a test of the system is not; CI's job `python` that leaves out `mypy --platform win32` is named.
- [x] Add `TID253` with those modules, guard or skip each of the 16 uses that mypy names, with its reason, and add the step to CI.
- [x] Run `mypy`, `mypy --platform win32` and `mypy --platform darwin`; commit.

### Task 6: The gate with named tests

**Files:** Modify `scripts/mutation_gate.py`, `tests/test_mutation_gate.py`, `tests/test_mutation.py` and `docs/assumptions/python-tools-and-prices.md` (A22).

**Interfaces, in `scripts/mutation_gate.py`:** `parted(argv: Sequence[str]) -> tuple[Sequence[str], Sequence[str]]`, the scripts and the tests that a command names; `NAMED: str`, the code by which a Python of its own sets mutmut's tests before it starts mutmut; `mutmut(arguments, root, tests=())`.

- [x] Write the failing tests: `--tests` with no script before it, no test after it, or a path that git does not track stops the gate before mutmut runs; a pass names the tests and says that CI's gate runs every test; the pinned mutmut runs the named tests alone, and names a fault that they miss; a workflow that gives the option fails.
- [x] Write the code; run the gate over `scripts/characters.py` with `--tests tests/test_characters.py`, and at `9dfc4bc` and `3b24d69`; commit.

### Task 7: CI and the pages

**Files:** Modify `.github/workflows/ci.yml`, `tests/test_conventions.py`, `CONTRIBUTING.md`, `CLAUDE.md`, `tests/CLAUDE.md`, `docs/how-it-works.md`, `docs/patterns.md` (Held by, Rests on and Where we stand of "Tests are hermetic"), `docs/assumptions/`, `tests/test_surroundings.py` and `tests/test_read_as_on_windows.py`. The glossary holds the tool's own words alone, so it gains none.

- [x] Write the failing test: the job `windows-line-endings` runs `pytest --plain-surroundings`, and any other step of a workflow that gives the option is named.
- [x] Change the job, and write the pages.
- [x] Run every check of `CLAUDE.md`; tick task 1.72; commit.

### Task 8: The pull request

- [x] Push, open it as a draft, and read what CI's Python 3.15 says.
- [x] Have the threats looked for again, against what was built, in a context apart from this one, one reviewer for each boundary.
- [x] Answer what they found, tests first:
  - `scripts/sync-superpowers.sh` compares the vendored copy by its path from the root, since some versions of `diff`, CI's among them, put a folder's hard name in quotes;
  - the tests get their Python by a path in the folder with the hard name, and the six older tests that rested on its path quote it;
  - the tests that a path is absent look for a part of it in printable ASCII, and those of the surroundings start pytest with nothing of the session that it does not need;
  - the use and the imports that Windows lacks are planted in each folder of code, and each example of the gate's command names files that git tracks;
  - the link to Python has a name that starts with a dot, since a pytest that a test starts would otherwise look for tests through it, as the check of these answers and CI found;
  - the gate stops at a name after `--tests` that is in no test file, `scripts/rewording.py` names the page that it could not read, and a test holds the sentence of `CLAUDE.md` that neither option counts.
- [x] Run the four review lanes in contexts of their own, and post their findings.
- [x] Answer what they found, tests first:
  - the folder with the hard name lies in the one that pytest makes for the run, where the first build put that name into the name of pytest's folder for the person: a path that a shell misreads stays where no other user can write, a run with `--basetemp` has every surrounding, and nothing asks for the account's name, so the test of an account without one goes with the code that asked;
  - the test by which a run finds its own surroundings names a variable and prints no value, and pytest adds no colour of its own to what it prints of a failure;
  - the gate's tests are skipped on Windows with their reason, and CI's job on Windows line endings reads the code as on Windows too;
  - the gate stops with pytest's own words where a named test is not in its file, `scripts/rewording.py` writes what git says as printable ASCII, and `scripts/sync-superpowers.sh` finds its temporary folder by its whole path;
  - the records say what mypy's list of types gives on Windows, which imports ruff passes and what the stand-in for git starts.
- [x] Have a context apart read those answers, and answer what it and CI's Python 3.15 found, tests first:
  - of two such paths in one command with no quotes, a shell read the last as one at the root of the disk, so the hard name has no space before its dollar sign;
  - an older test that compared the whole environment compares it by name, and the tests of the stand-in for git are skipped on Windows, which gets none;
  - the planted run as on Windows has the system's name of Windows only while it gets its surroundings, since pytest imports Python's debugger, and that of Python 3.15 imports asyncio, which on Windows asks for modules that Windows alone has;
  - the requirements, the threats, the records and an assumption say what they leave: the colour in what a program wrote, a run of chosen test files, and what mypy's list of types gives on Windows.

The reports of the reviews, what answers each finding and the list of open points stand on the pull request, which the owner reviews and merges.
