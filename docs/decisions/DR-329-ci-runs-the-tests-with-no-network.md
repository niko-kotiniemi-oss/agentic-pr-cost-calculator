# DR-329: CI runs the tests in a namespace with no network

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

Every test runs under a guard in `tests/conftest.py` that fails it on any connection, send to an address or lookup of a host's address, naming the address, on every system, even where the code under test caught the error that the guard raised in its place, as a client that retries does. Each step of CI that runs the tests runs them inside a network namespace of their own, with no network, as the same user, with `unshare --user --map-current-user --net`, after a probe in the same namespace that fails unless the loopback interface is the only one and a connection to each host from which the job installed its tools, PyPI's and GitHub's, fails, so that no process that the tests start reaches a network over IP. A step of CI runs the probe outside the namespace and requires it to fail, and a test reads the workflows for each step that runs `pytest` (R325). GitHub's Ubuntu runner refuses a user such a namespace by AppArmor's setting `kernel.apparmor_restrict_unprivileged_userns`, so a step before lifts the setting with `sudo`, which the runner's user runs with no password: any process of the job could already lift it, and the runner holds that one job and is discarded after it.

## Alternatives

- The guard in the test process alone: the processes that tests start would be unguarded.
- A guard for each kind of process that tests start, such as a git configuration that refuses every transport: it covers only the kinds that someone thought of.
- A namespace alone: a contributor's machine would have no guard, and a failing test would not name its address.
- The namespace made by root, with `sudo unshare --net`, and the tests given back to the runner's user inside it: two changes of user, each a place to get the user, its groups or the step's variables wrong, in place of one setting.

## Consequences

- Task 1.6 adds both, the probe, `scripts/no_network.py`, and the tests that show a connection and a lookup failing and that read the workflows.
- A namespace needs a Linux kernel that lets a user make one. At CI's first run on 2026-11-29, GitHub's Ubuntu runner refused it, with `unshare: write failed /proc/self/uid_map: Operation not permitted`, before the step that lifts AppArmor's setting was added. On a runner where a user cannot make one, the step fails rather than running the tests with a network.
- The namespace holds IP alone: a Unix socket on the file system still reaches a process outside it, and a socket such as a container service's could lead on to a network (T330).
- Task 1.13's rules for where the hook and the report may connect build on the guard once their code exists.

## Scope

This covers the network during the tests. Where the tool itself may connect is R30 (The tool connects only where its documentation says), whose rules task 1.13 tests.

## What reversing it would change

How hard it is to reverse: reversible. R325 in `project-standards` and its scenarios would change, and so would task 1.6, `tests/conftest.py`, and the test steps of CI.
