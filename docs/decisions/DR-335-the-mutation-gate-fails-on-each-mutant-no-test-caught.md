# DR-335: The mutation gate is a script that fails on each mutant that no test caught

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R330
- **Threats:** T340, T341, T342, T343, T346
- **Replaces:** none
- **Closed by:** none

## Context

DR-327 has a surviving mutant fail CI unless its line is marked as making no difference, with the reason. Read in mutmut 3.8.1's source on 2026-12-01, `mutmut run` exits with 0 whatever its mutants did, and writes each file's results to `mutants/<file>.meta`, a JSON file whose `exit_code_by_key` gives each mutant the exit status of the process that ran its tests: 1 where a test failed, 3 where pytest met an internal error, 0 where every test passed, 5 or 33 where no test reached its code, `null` where it was not checked, 2 where it was interrupted, 34 where it was skipped, 35 where mutmut found it suspicious, 37 where a type check caught it, a negative number where a signal stopped the process, and -24, 24, 36, 152 or 255 where the tests ran past mutmut's time limit, which mutmut counts as caught. mutmut's own summary names a process stopped by SIGKILL or SIGSEGV a segfault, and counts it as neither caught nor survived, and any value that it does not list as suspicious. It reads as its mark any comment that holds both `# pragma:` and `no mutate`: one that goes on with `block`, `start` or `end` leaves out a whole block or every line up to its end, and any other leaves out its own line. It reads its settings from `[tool.mutmut]` in `pyproject.toml`, or from a `[mutmut]` section of `setup.cfg` where `pyproject.toml` has no such table. In the trial of 2026-12-01 on 043938e, mutmut changed only code inside functions and methods, and 5 of the 6,218 mutants of `scripts/` ended with SIGKILL before mutmut's time limit, each one whose change made a loop append to a list without end.

## Decision

`scripts/mutation_gate.py`, with Python's standard library alone, like the other scripts, removes `mutants/`, so that it reads only what its own run writes, runs `mutmut run` over the files that it is given, or over every file that it holds, and reads each file's results:

- A mutant is caught where a test failed, pytest met an internal error or the tests ran past mutmut's time limit. Every other result fails the gate, which names the mutant and what became of it: one that survived, that no test reached, left unchecked, skipped, caught by a type check, which the settings turn off, stopped by a signal, or with a result that the gate does not know.
- The gate fails where it holds no file, finds no results, or finds none for a file that it holds or was given.
- After the run, it fails where a file that git tracks differs, in mutmut's copy of the repository, from the same file in the repository, other than a file that mutmut changes, since a mutant that wrote there could change what every later mutant's tests read.
- CI's log shows the change that each mutant not caught makes, as `mutmut show` gives it, so that a contributor who cannot run mutmut (DR-334) sees it.
- A line whose mutants can make no difference carries `# pragma: no mutate - ` and its reason, and a test reads every comment that mutmut would read as its mark and fails on one in any other form, a block's, a start's and an end's among them, so that each mark answers for one line.
- A test lists `[tool.mutmut]` whole, its keys and their values, and fails on a `setup.cfg` with a `mutmut` section, so that no setting can leave a folder, a file, a pattern of lines or a test out of the run, change the time limit, or mutate only the lines that coverage ran, unseen.
- A test runs mutmut and the gate on a planted project whose test runs a function without checking what it returns, and shows the gate failing on that function's mutants, and passing once a planted test checks what it returns (DR-089).

## Alternatives

- mutmut's own exit status: it is 0 whatever survives.
- mutmut's `export-cicd-stats`: it gives counts rather than mutants' names, and leaves out a file that has no results.
- A process stopped by a signal counted as caught, as a time limit is: the system also sends SIGKILL when memory runs out, and can send it to another process than the one that took the memory, so the tests cap a mutant's memory instead (DR-336), and a signal fails the gate.
- A score below 100%: DR-327 makes every surviving mutant fail CI.
- Coverage's marks taken as mutmut's: mutmut reads them only with `mutate_only_covered_lines`, which runs the whole suite under coverage once more, and a line left out of coverage is not thereby one whose mutants can make no difference.
- Keeping `mutants/` between runs, which mutmut can reuse: a result that an earlier run wrote could stand for code or tests that have since changed.

## Consequences

- Each of the 517 mutants of `scripts/` that survived in the trial, the 499 that no test reached, and the 5 that the system stopped gets a test, a mark with its reason, or simpler code, in task 1.65.
- mutmut changes only code inside functions and methods, so a fault in a module's own lines, such as a constant's value, is caught only by the tests that coverage and the review hold.
- A file of the folders that mutmut changes needs results to pass, so a new script is held from its first commit.

## Scope

This covers what the gate counts as caught and how it reads mutmut's results. How the tests run under mutmut is DR-336 (The tests run under mutmut as they run alone), and where CI runs the gate is DR-337 (CI runs the mutation gate as four jobs side by side).

## What reversing it would change

How hard it is to reverse: reversible. `scripts/mutation_gate.py` and its tests, R330's scenarios, `[tool.mutmut]` and the test that lists it, and the marks in the scripts would change.
