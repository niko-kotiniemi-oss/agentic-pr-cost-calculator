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

mutmut runs the tests from `mutants/`, a copy of the repository in which it rewrites each file that it changes so that a variable, `MUTANT_UNDER_TEST`, picks which version of each function runs. It runs pytest's sessions one after another in its own process before the first mutant, one of the whole suite, to learn which tests reach which function, one, with no mutant, of the tests that reach the files that it is given, and one of the whole suite up to the first test that fails, with each function that it changes raising an error, to see that a test can fail, and then starts a process of its own for each mutant, which runs only the tests that reach the mutant's function. In the trial of 2026-12-01 on 043938e with mutmut 3.8.1, and in the trials of 2026-12-23 with 3.10.0, the version that the lock holds, six things in the tests, and none in the scripts, stopped mutmut or made its results wrong:

1. mutmut names a mutant of `scripts/wording.py` `scripts.wording.x_<function>__mutmut_<n>` and switches it on only in the module of that name, while the tests import the script as `wording`, as pytest's `pythonpath` lets them, so it counted every mutant as reached by no test, and `tests/test_base_checks.py` loads `scripts/base_checks.py` from its file as `base_checks`, so none of its 326 mutants was reached.
2. Three tests read the scripts' own text, which mutmut's copy holds rewritten: the two of `tests/test_conventions.py` that read the characters and the Python names of every tracked file, and the one of `tests/test_printable_log.py` that plants a fault by editing a script's text.
3. pytest loads `tests/conftest.py` again in each session, while a test module keeps what it first imported, so the test that the network guard is on read the guard of an earlier session and failed.
4. mutmut copies into `mutants/` the folders that it changes and the tests, and nothing else unless its setting `also_copy` names it, while many tests read the whole repository and its git history. It copies a folder that `also_copy` names whole, with what git does not track, and a file that it names only into a folder that the copy already holds. `.claude/` holds, beside the settings, the hooks and the skills that git tracks, a person's own `settings.local.json` and the worktrees that Claude Code makes under `.claude/worktrees/`.
5. Five mutants made a loop append to a list without end, and the system stopped each with SIGKILL, between 12.7 and 61.0 seconds after it started. Run again the same day, with a thread of each mutant's process that sent the process SIGXCPU once it held more than 2 GiB, each of the five ended so, which mutmut counts as past its time limit, within 1.7 to 9.2 seconds, and 16 other mutants run with them kept their results. A process that mutmut starts for a mutant begins holding what mutmut's own process held, which has run the whole suite, since a process's resident memory counts the pages that it shares with the process that started it.
6. pytest keeps the temporary folders of a person's last three sessions, in one folder that all of that person's sessions share, and removes those of older ones as a session ends, so a mutant's process removed, as it ended, what mutmut's own first runs of the tests had left, and what the person's own runs before them had; and two mutants' processes that end at once can meet in that folder, where one can fail on what the other has just removed, as the threat review of what was built saw on Python 3.11, which gives a mutant that a test caught another status. On 2026-12-23, three mutants of `scripts/wording.py` that no test then caught, whose tests took 0.52 seconds, each ran for 22.7 seconds, until mutmut's time limit stopped it, which counts the mutant as caught. The same day, after a session of `tests/test_conventions.py` that left 12,022 files, a session of one small test took 0.51 to 0.71 seconds, and the one that removed those files 7.98. Run again with sessions that remove each test's folder once the test passes, each of the three mutants ran for 1.1 to 1.2 seconds and counted as surviving.

The review of what was built found one more, on 2026-12-24: some tests start a script as `python3`, which a person who started the gate by the path of the environment's Python, without activating the environment, has as another Python, with no mutmut. Each script of mutmut's copy imports mutmut, so those tests failed, and mutmut stopped before its first mutant.

## Decision

1. `tests/conftest.py` gives each script that a test imports by its bare name the module of its folder's name, such as `scripts.wording` for `wording`, by a finder on `sys.meta_path`, so that the two names are one module, and a test that loads a script from its file loads it under its folder's name. The scripts, and every command that runs one, stay as they are.
2. The three tests that read the scripts' text are left out of mutmut's run alone, by `--deselect` in `pytest_add_cli_args`, each listed with its reason in the test of mutmut's settings, and run in every other job.
3. The test that the guard is on reads the guard of the session that it runs in.
4. `also_copy` names every top-level file and folder that git tracks, outside the folders that mutmut changes, but `.claude`, which it names by the folders and the file that git tracks in it, the folders first, with git's history and `.tools/`, where ShellCheck is, and a test holds that list against what git tracks, so that a person's own settings and the worktrees under `.claude/` stay out of the copy.
5. In a process that runs a mutant's tests on Linux, `tests/conftest.py` reads the memory that the process holds when its session starts, and stops the process once it holds more than a limit of 2 GiB above that, by SIGXCPU, the signal by which mutmut stops one past its time limit, so that a mutant that takes memory without end counts as caught, as one that runs without end does, and leaves the run's other processes the memory that they need, rather than the system stopping one of them with SIGKILL, which DR-335 counts as not caught. The process writes for the gate first that the bound stopped it, since mutmut can send that signal to a process that it was not meant for (DR-335). The bound counts from where the session starts, since a bound that counted from nothing would stop a process that began large, as one that mutmut starts does, before its tests ran, and count its mutant as caught; the test of mutmut's settings lists the limit, and a test shows that a planted mutant's process that starts above it and whose test fails counts as caught by that failure.
6. mutmut's sessions of pytest remove a test's temporary folder once the test passes, by `tmp_path_retention_policy=failed` in `pytest_add_cli_args`, so that those before the first mutant leave a mutant's process at most the folder of a test that failed to remove, and a test shows a session with that setting whose tests pass leaving no file.
7. The gate gives mutmut's run a temporary folder of its own, in pytest's variable `PYTEST_DEBUG_TEMPROOT`, which it removes once the run ends, and `tests/conftest.py` gives each mutant's process a new one below it, so that no process of the run removes what a person's own runs left, or meets another mutant's.
8. The gate puts the folder of its own Python first on the `PATH` of what it runs, so that a test that starts a script as `python3` starts one that has mutmut, whoever starts the gate and however.
9. `[tool.mutmut]` gives mutmut's time limit by `timeout_constant` and `timeout_multiplier`, at the values that mutmut 3.10.0 takes where they are not given, so that mutmut and the gate, which tells by that limit whether its signal was meant for a process (DR-335), keep one limit whatever a later release takes.

## Alternatives

- Every test, and every script that imports another, rewritten to import `scripts.<name>`: every test file would change, and a script run as a command would need the repository's root on Python's path.
- The three tests rewritten to leave out the files that mutmut changes: they would read less in every run, not only in mutmut's.
- No bound on memory, counting a process stopped by any signal as caught: DR-335 gives why.
- A bound on the memory that the process holds in all: a limit near what a process that mutmut starts already holds would count every mutant as caught.
- A cap on the process's address space, so that Python raises `MemoryError`: on 2026-12-01, a Python under such a cap that appended to a list without end failed again while handling the error, and stopped with a fatal error, which the gate would name as not caught.
- A bound that mutmut sets: mutmut 3.10.0 bounds the time that a mutant's tests take, by the clock and in processor time, and has no setting that bounds their memory.
- `MUTANT_UNDER_TEST` taken out of the environment at the start of each session, as mutmut 3.8.1 needed: a script that a test ran as a process of its own, from a temporary folder, inherited it and failed looking for mutmut's settings there. With 3.10.0 such a script runs as written, since a mutant is on only in the module that its file's path names, which a script that Python runs by its path is not, and a function that finds no settings notes no use of itself. On 2026-12-23, without the change, mutmut gave `scripts/no_network.py` and `scripts/printable_log.py`, which tests run as processes, the results that the trial of 2026-12-01 gave.
- The same removal of temporary folders in every run of the tests: outside mutmut's run the folders cost nothing until a later session removes them, and a person can read what a test that passed left.

## Consequences

- Under mutmut the three tests do not run; every other job runs them.
- A script that a test runs as a process of its own, from mutmut's copy, imports mutmut, so a person who runs mutmut by hand activates the environment first, while the gate needs no such step.
- A process that runs a mutant's tests on a Mac has no such bound. What macOS does with a process that takes memory without end was not observed: where it slows the run's other processes past their time limits, the gate counts their mutants as caught there, and CI's run on Linux, which a merge waits for, holds them.
- mutmut run by hand gets no temporary folder of its own, so its processes share a person's, as before.
- A gate that a signal such as SIGTERM stops leaves its temporary folder where the system keeps such folders, and nothing here removes it.
- The limit holds for each of the processes that mutmut runs at once, as many as the machine has processors, so a run on a machine with more processors than CI's runner can take more memory in all.

## Scope

This covers what the tests do so that mutmut's run of them gives the results that a run of the tests alone would. What the gate counts as caught is DR-335 (The mutation gate is a script that fails on each mutant that no test caught).

## What reversing it would change

How hard it is to reverse: reversible. `tests/conftest.py`, the test of the guard, `tests/test_base_checks.py`'s loading of its script, `[tool.mutmut]` and the test of mutmut's settings, the memory bound's limit among them, would change.
