# DR-354: The mutation gate can run with named tests alone, and says that such a pass is not the gate's

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-27
- **Requirements:** R330
- **Threats:** T348, T369
- **Replaces:** none
- **Closed by:** none

## Context

`scripts/mutation_gate.py` runs every test in mutmut's copy of the repository before it plants a fault. On a machine where any test fails for a reason of its own it stops there, so a builder learned from CI alone whether the tests of a changed script catch the faults planted in it. On pull request 115 the gate stopped twice in CI on a new test that could not run in mutmut's copy, and it could not say that 40 of 289 planted faults passed the tests, which a reviewer found with a script of their own (issue 121).

## Decision

After the scripts that it is given, `scripts/mutation_gate.py` takes `--tests` and then test files or single tests, by their paths from the root as git tracks them. mutmut then runs those tests in place of all of them, and everything else that the gate checks stays, so that a fault that they miss fails it. A pass ends with a line that names the tests and says that it does not stand in for CI's gate, which runs every test.

mutmut takes the tests that it runs from its settings in `pyproject.toml` alone, so the gate starts it in a Python of its own that changes that one setting first. No workflow gives the option.

## Alternatives

- pytest's variable `PYTEST_ADDOPTS`: each pytest that a test starts would take the tests over too, and each mutant would run all of the named tests rather than those that reach it.
- A copy of `pyproject.toml` that names other tests: the gate's own check of mutmut's copy names a changed file, and tests read this one.
- A script of its own that plants the faults in memory, as the builder of pull request 115 used: it would judge by other rules than the gate.
- The option with no script named, and so over every script: each fault that only a test left out catches would be named, which says nothing of the change.

## Consequences

- In a trial on 2026-12-27, the 287 mutants of `scripts/characters.py` ran with the one test file in 41 to 44 seconds, and at `9dfc4bc` and `3b24d69`, the two commits of pull request 115 on which CI's gate had stopped, the option stopped within 14 seconds and named the test that had stopped it.
- A fault that only another test catches fails such a run, so a person names every test file that reaches the script.
- An agent can run it where its commands have a time limit, and a run that is stopped leaves mutmut's copy in the clone until the next one (T348).
- The option rests on the name of a setting inside mutmut, so an update of mutmut that renames it fails a test (A22).

## Scope

This covers which tests the gate runs where a person asks. What it judges is DR-335 (The mutation gate is a script that fails on each mutant that no test caught), and what CI runs is DR-337 (CI runs the mutation gate as four jobs side by side).

## What reversing it would change

How hard it is to reverse: reversible. The option in `scripts/mutation_gate.py`, its tests, its three scenarios of R330, the fact of A22 on mutmut's setting, and the parts of T348 and T369 that name it would go.
