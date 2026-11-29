# DR-329: CI runs the tests where no process that they start reaches a network

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R325
- **Threats:** T330
- **Replaces:** none
- **Closed by:** none

## Context

No test uses the network, and a test that opens a connection fails (DR-090). A guard inside the test process sees only that process's connections, while many tests run git and the repository's scripts as separate processes, and such a process could reach a network with no test failing.

## Decision

Every test runs under a guard in `tests/conftest.py` that fails it on any connection or lookup of a host's address, naming the address, on every system. CI also runs the tests inside a network namespace of their own, with no network, as the same user, so that no process that they start reaches a network, and the step first runs a connection that must fail there, so that a namespace that has a network fails the step before any test runs (R325).

## Alternatives

- The guard in the test process alone: the processes that tests start would be unguarded.
- A guard for each kind of process that tests start, such as a git configuration that refuses every transport: it covers only the kinds that someone thought of.
- A namespace alone: a contributor's machine would have no guard, and a failing test would not name its address.

## Consequences

- Task 1.6 adds both, and the tests that show a connection and a lookup failing.
- A namespace needs a Linux kernel that lets a user make one. On a runner that does not, the step fails rather than running the tests with a network.
- Task 1.13's rules for where the hook and the report may connect build on the guard once their code exists.

## Scope

This covers the network during the tests. Where the tool itself may connect is R30 (The tool connects only where its documentation says), whose rules task 1.13 tests.

## What reversing it would change

How hard it is to reverse: reversible. R325 in `project-standards` and its scenarios would change, and so would task 1.6, `tests/conftest.py`, and the test steps of CI.
