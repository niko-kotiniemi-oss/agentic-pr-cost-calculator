# DR-335: The mutation gate is a script that fails on each mutant that no test caught

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R330
- **Threats:** T340, T341, T342, T343, T346, T347, T348
- **Replaces:** none
- **Closed by:** none

## Context

DR-327 has a surviving mutant fail CI unless its line is marked as making no difference, with the reason. Read in mutmut 3.8.1's source on 2026-12-01, `mutmut run` exits with 0 whatever its mutants did, and writes each file's results to `mutants/<file>.meta`, a JSON file whose `exit_code_by_key` gives each mutant the exit status of the process that ran its tests: 1 where a test failed, and also where pytest, in the mutant's process, could not find a test that mutmut's first run recorded; 3 where pytest met an internal error; 0 where every test passed; 5 or 33 where no test reached its code; `null` where it was not checked; 2 where it was interrupted; 34 where it was skipped; 35 where mutmut found it suspicious; 37 where a type check caught it; a negative number where a signal stopped the process; and -24, 24, 36, 152 or 255 where the tests ran past mutmut's time limit. mutmut counts 1, 3 and those of its time limit as caught; its own summary names a process stopped by SIGKILL or SIGSEGV a segfault, and counts it as neither caught nor survived, and any value that it does not list as suspicious. Its time limit is the time that the calls of the tests that reach the mutant's function took in its first run, plus a second, times 15, or twice that in processor time, so that a test's setup and pytest's collection in the mutant's process count for nothing in it. It reads as its mark any comment that holds both `# pragma:` and `no mutate`: one that goes on with `block`, `start` or `end` leaves out a whole block or every line up to its end, and any other leaves out each change of an expression or a statement that begins on its line, those that reach the lines below it among them, such as the dropping of an argument of a call that runs onto them or of a case of a `match` statement. It makes no mutant of a function or a method that carries a decorator other than a lone `staticmethod` or `classmethod`, of one named `__getattribute__`, `__setattr__` or `__new__`, or of an enum's `__init__` or `_generate_next_value_`, and, inside any function, none of a call to `len` or `isinstance`, of a type annotation, or of a default value other than a name, a number or a string. At 043938e, 3 of the 191 functions and methods of `scripts/`, at the top level or in a top-level class, have none so: `pattern` in `scripts/wording.py`, under `functools.cache`, and `Rated.risk` and `Rated.raw` in `scripts/risk_register.py`, under `property`. mutmut reads its settings from `[tool.mutmut]` in `pyproject.toml`, or from a `[mutmut]` section of `setup.cfg` where `pyproject.toml` has no such table, and leaves its copy, `mutants/`, in the working tree when it ends. In the trial of 2026-12-01 on 043938e, mutmut changed only code inside functions and methods, no mutant's process ended with 3, and 5 of the 6,218 mutants of `scripts/` ended with SIGKILL before mutmut's time limit, each one whose change made a loop append to a list without end.

## Decision

`scripts/mutation_gate.py`, with Python's standard library alone, like the other scripts, fails before mutmut runs where `.git` is not a folder, as in a linked worktree, whose index and branch mutmut's copy of that file would share; removes `mutants/`, so that it reads only what its own run writes; runs `mutmut run` over the files that it is given, or over every file that it holds; reads each file's results; and removes `mutants/` again once it has read them and shown each change, so that no copy of the repository, of its context files and skills among them, stays in the working tree, while `.gitignore` names `/mutants/` for a run stopped before its end:

- A mutant is caught where a test failed or the tests ran past mutmut's time limit. Every other result fails the gate, which names the mutant and what became of it: one that survived, that no test reached, left unchecked, skipped, caught by a type check, which the settings turn off, ended by pytest's internal error, stopped by a signal, or with a result that the gate does not know. The gate also names, without failing on them, the mutants that the time limit caught, with how long their tests took and how long mutmut expected, so that the review sees each catch that no test's failure made.
- The gate fails where it holds no file, finds no results, or finds no file of results for a file that it holds or was given. A file of results that holds no mutant, as mutmut writes for a file with no function, passes, since the tests of marks and of the functions that mutmut leaves out hold what a file may leave out.
- After the run, it fails where a file that git tracks differs, in mutmut's copy of the repository, from the same file in the repository, other than a file that mutmut changes, since a mutant that wrote there could change what every later mutant's tests read.
- CI's log shows the change that each mutant not caught makes, as `mutmut show` gives it, so that a contributor who cannot run mutmut (DR-334) sees it.
- A line whose mutants can make no difference carries `# pragma: no mutate - ` and its reason, and a test reads every comment that mutmut would read as its mark and fails on one in any other form, a block's, a start's and an end's among them, and on one on a line that is not a whole logical line of Python, or that begins a `match` statement or one of its cases, so that each mark answers for the changes of its own line alone.
- A test lists each function and method of the files that the gate holds that mutmut leaves out whole, by a decorator or by its name, with its reason, and fails on one that it does not list, naming the file, the line and the function, so that the review sees a function taken out of the gate as it sees a mark.
- A test lists `[tool.mutmut]` whole, its keys and their values, and fails on a `setup.cfg` with a `mutmut` section, so that no setting can leave a folder, a file, a pattern of lines or a test out of the run, change the time limit, or mutate only the lines that coverage ran, unseen.
- A test runs mutmut and the gate on a planted project whose test runs a function without checking what it returns, with the repository's own `tests/conftest.py` beside the planted test, so that the code that runs in a mutant's process alone runs there too, and shows the gate failing on that function's mutants, and passing once a planted test checks what it returns (DR-089). Another plants an earlier run's results that give a surviving mutant as caught, and shows the gate failing on it.

## Alternatives

- mutmut's own exit status: it is 0 whatever survives.
- mutmut's `export-cicd-stats`: it gives counts rather than mutants' names, and leaves out a file that has no results.
- pytest's internal error counted as caught, as mutmut counts it: no hook of `tests/conftest.py` calls a script, so that status comes from the tests' own code, and a defect in code of theirs that runs in a mutant's process alone, such as the memory bound of DR-336, would count every mutant as caught.
- A process stopped by a signal counted as caught, as a time limit is: the system also sends SIGKILL when memory runs out, and can send it to another process than the one that took the memory, so the tests cap a mutant's memory instead (DR-336), and a signal fails the gate.
- A score below 100%: DR-327 makes every surviving mutant fail CI.
- Coverage's marks taken as mutmut's: mutmut reads them only with `mutate_only_covered_lines`, which runs the whole suite under coverage once more, and a line left out of coverage is not thereby one whose mutants can make no difference.
- Keeping `mutants/` between runs, which mutmut can reuse: a result that an earlier run wrote could stand for code or tests that have since changed.
- Keeping `mutants/` after the run, for `mutmut show` or `mutmut apply`: ruff and a search of the repository would read mutmut's rewritten files, and Claude Code could load the copy's context files and skills once another commit is checked out; a person who wants to look into a mutant runs mutmut itself.
- Every function that mutmut leaves out whole rewritten so that it changes it, with no list: a function that must keep its decorator, such as a cached one, would have no answer.

## Consequences

- Each mutant of `scripts/` that the trial did not catch gets a test, a mark with its reason, or simpler code, in task 1.65: the 517 that survived; the 499 that no test reached, of which the 326 of `scripts/base_checks.py` left 144 surviving once the tests reached them, as DR-336 has them do, in a run of that file on 2026-12-01, and the other 173 are those of `scripts/windows_line_endings.py` and `scripts/printable_log.py`, whose tests run them only as processes of their own; and the 5 that the system stopped, which the memory bound of DR-336 catches. That leaves 834 to answer. Each function that mutmut leaves out whole is rewritten so that mutmut changes it, or listed with its reason.
- mutmut changes neither a module's own lines, such as a constant's value, nor a function that it leaves out whole, nor, inside a function, a call to `len` or `isinstance`, a type annotation or a default value other than a name, a number or a string, so a fault there is caught only by the tests that coverage and the review hold; the test of the functions that it leaves out shows each of those in the review.
- A file of the folders that mutmut changes needs a file of results to pass, so a new script is held from its first commit.
- A person who wants to look into a mutant after the gate's run runs mutmut itself, whose copy stays in the working tree, where git ignores it.

## Scope

This covers what the gate counts as caught and how it reads mutmut's results. How the tests run under mutmut is DR-336 (The tests run under mutmut as they run alone), and where CI runs the gate is DR-337 (CI runs the mutation gate as four jobs side by side).

## What reversing it would change

How hard it is to reverse: reversible. `scripts/mutation_gate.py` and its tests, R330's scenarios, `[tool.mutmut]` and the test that lists it, the test of the functions that mutmut leaves out, the line of `.gitignore`, and the marks in the scripts would change.
