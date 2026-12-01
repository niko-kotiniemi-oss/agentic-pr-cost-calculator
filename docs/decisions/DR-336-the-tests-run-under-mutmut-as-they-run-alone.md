# DR-336: The tests run under mutmut as they run alone

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R325, R330
- **Threats:** T340, T343, T348
- **Replaces:** none
- **Closed by:** none

## Context

mutmut 3.8.1 runs the tests from `mutants/`, a copy of the repository in which it rewrites each file that it changes so that a variable, `MUTANT_UNDER_TEST`, picks which version of each function runs. It runs pytest's sessions one after another in its own process, the whole suite twice before the first mutant, once to learn which tests reach which function and once with no mutant, and then starts a process of its own for each mutant, which runs only the tests that reach the mutant's function. In the trial of 2026-12-01 on 043938e, six things in the tests, and none in the scripts, stopped mutmut or made its results wrong:

1. mutmut names a mutant of `scripts/wording.py` `scripts.wording.x_<function>__mutmut_<n>` and switches it on only in the module of that name, while the tests import the script as `wording`, as pytest's `pythonpath` lets them, so it counted every mutant as reached by no test, and `tests/test_base_checks.py` loads `scripts/base_checks.py` from its file as `base_checks`, so none of its 326 mutants was reached.
2. A script that a test runs as a process of its own, from a temporary folder, inherited `MUTANT_UNDER_TEST` and failed looking for mutmut's settings there.
3. Three tests read the scripts' own text, which mutmut's copy holds rewritten: the two of `tests/test_conventions.py` that read the characters and the Python names of every tracked file, and the one of `tests/test_printable_log.py` that plants a fault by editing a script's text.
4. pytest loads `tests/conftest.py` again in each session, while a test module keeps what it first imported, so the test that the network guard is on read the guard of an earlier session and failed.
5. mutmut copies into `mutants/` the folders that it changes and the tests, and nothing else unless its setting `also_copy` names it, while many tests read the whole repository and its git history. It copies a folder that `also_copy` names whole, with what git does not track, and a file that it names only into a folder that the copy already holds. `.claude/` holds, beside the settings, the hooks and the skills that git tracks, a person's own `settings.local.json` and the worktrees that Claude Code makes under `.claude/worktrees/`.
6. Five mutants made a loop append to a list without end, and the system stopped each with SIGKILL, between 12.7 and 61.0 seconds after it started. Run again the same day, with a thread of each mutant's process that sent the process SIGXCPU once it held more than 2 GiB, each of the five ended so, which mutmut counts as past its time limit, within 1.7 to 9.2 seconds, and 16 other mutants run with them kept their results. A process that mutmut starts for a mutant begins holding what mutmut's own process held, which has run the whole suite twice, since a process's resident memory counts the pages that it shares with the process that started it.

## Decision

1. `tests/conftest.py` gives each script that a test imports by its bare name the module of its folder's name, such as `scripts.wording` for `wording`, by a finder on `sys.meta_path`, so that the two names are one module, and a test that loads a script from its file loads it under its folder's name. The scripts, and every command that runs one, stay as they are.
2. At the start of each pytest session, `tests/conftest.py` takes `MUTANT_UNDER_TEST` out of the environment, so that a process that a test starts runs the scripts as written, while the copy of the name that mutmut keeps in the test's own process keeps the mutant on.
3. The three tests that read the scripts' text are left out of mutmut's run alone, by `--deselect` in `pytest_add_cli_args`, each listed with its reason in the test of mutmut's settings, and run in every other job.
4. The test that the guard is on reads the guard of the session that it runs in.
5. `also_copy` names every top-level file and folder that git tracks, outside the folders that mutmut changes, but `.claude`, which it names by the folders and the file that git tracks in it, the folders first, with git's history and `.tools/`, where ShellCheck is, and a test holds that list against what git tracks, so that a person's own settings and the worktrees under `.claude/` stay out of the copy.
6. In a process that runs a mutant's tests on Linux, `tests/conftest.py` reads the memory that the process holds when its session starts, and stops the process once it holds more than a limit of 2 GiB above that, by SIGXCPU, the signal by which mutmut stops one past its time limit, so that a mutant that takes memory without end counts as caught, as one that runs without end does, and leaves the run's other processes the memory that they need, rather than the system stopping one of them with SIGKILL, which DR-335 counts as not caught. The bound counts from where the session starts, since a bound that counted from nothing would stop a process that began large, as one that mutmut starts does, before its tests ran, and count its mutant as caught; the test of mutmut's settings lists the limit, and a test shows that a planted mutant's process that starts above it and whose test fails counts as caught by that failure.

## Alternatives

- Every test, and every script that imports another, rewritten to import `scripts.<name>`: every test file would change, and a script run as a command would need the repository's root on Python's path.
- The three tests rewritten to leave out the files that mutmut changes: they would read less in every run, not only in mutmut's.
- No bound on memory, counting a process stopped by any signal as caught: DR-335 gives why.
- A bound on the memory that the process holds in all: a limit near what a process that mutmut starts already holds would count every mutant as caught.
- A cap on the process's address space, so that Python raises `MemoryError`: on 2026-12-01, a Python under such a cap that appended to a list without end failed again while handling the error, and stopped with a fatal error, which the gate would name as not caught.
- A bound that mutmut sets: mutmut 3.8.1 bounds a mutant's processor time, and has no setting that bounds its memory.

## Consequences

- Under mutmut the three tests do not run; every other job runs them.
- A script that a test runs as a process of its own, from mutmut's copy, imports mutmut, so the job runs the tests with the lock's Python first on the `PATH`, as CI's setup of Python gives it.
- A process that runs a mutant's tests on a Mac has no such bound. What macOS does with a process that takes memory without end was not observed: where it slows the run's other processes past their time limits, the gate counts their mutants as caught there, and CI's run on Linux, which a merge waits for, holds them.
- The limit holds for each of the processes that mutmut runs at once, as many as the machine has processors, so a run on a machine with more processors than CI's runner can take more memory in all.

## Scope

This covers what the tests do so that mutmut's run of them gives the results that a run of the tests alone would. What the gate counts as caught is DR-335 (The mutation gate is a script that fails on each mutant that no test caught).

## What reversing it would change

How hard it is to reverse: reversible. `tests/conftest.py`, the test of the guard, `tests/test_base_checks.py`'s loading of its script, `[tool.mutmut]` and the test of mutmut's settings, the memory bound's limit among them, would change.
