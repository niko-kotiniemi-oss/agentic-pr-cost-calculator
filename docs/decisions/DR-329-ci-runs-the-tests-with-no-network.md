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

Every test runs under a guard in `tests/conftest.py` that fails it on any connection, send to an address or lookup of a host's address, naming the address, on every system, even where the code under test caught the error that the guard raised in its place, as a client that retries does. Each step of CI that runs the tests runs them inside a network namespace of their own, with no network, as the same user, with `unshare --user --map-current-user --net`, after a probe in the same namespace that fails unless the loopback interface is the only one and a connection to each host to which the job first connects to install its tools, PyPI's, GitHub's and npm's, fails, so that no process that the tests start reaches a network over IP. The guard fails a test that reached for the network even where it is marked as expected to fail, and takes that mark off its report, since pytest counts no failure that keeps it, and it reports after every other plugin but one registered after it whose wrapper is `tryfirst` too, which no conftest of the tests holds. The `env` of a step that runs the tests, of its job and of its workflow sets no variable but `BASE_COMMIT`, neither the step nor the `defaults` of its job or its workflow give it a working directory, from which pytest would read another folder's settings, no step of its job has a command that names `GITHUB_ENV` or `GITHUB_PATH`, and the step's command runs after the probe no program but coverage.py, pytest or a Python, so that no assignment, `env` or `export` there sets a variable, since a variable such as `PYTEST_ADDOPTS` can leave this guard's conftest out; a step or a job that gives a shell of its own, which could set one too, fails R278's test. A step of CI runs the probe outside the namespace and requires it to fail, and a test reads the workflows for each step whose command names `pytest` (R325). GitHub's Ubuntu runner refuses a user such a namespace by AppArmor's setting `kernel.apparmor_restrict_unprivileged_userns`, so a step before lifts the setting with `sudo`, which the runner's user runs with no password: any process of the job could already lift it, and the runner holds that one job and is discarded after it.

## Alternatives

- The guard in the test process alone: the processes that tests start would be unguarded.
- A guard for each kind of process that tests start, such as a git configuration that refuses every transport: it covers only the kinds that someone thought of.
- A namespace alone: a contributor's machine would have no guard, and a failing test would not name its address.
- The namespace made by root, with `sudo unshare --net`, and the tests given back to the runner's user inside it: two changes of user, each a place to get the user, its groups or the step's variables wrong, in place of one setting.

## Consequences

- Task 1.6 adds both, the probe, `scripts/no_network.py`, and the tests that show a connection and a lookup failing and that read the workflows.
- A namespace needs a Linux kernel that lets a user make one. At CI's first run on 2026-11-29, GitHub's Ubuntu runner refused it, with `unshare: write failed /proc/self/uid_map: Operation not permitted`, before the step that lifts AppArmor's setting was added. On a runner where a user cannot make one, the step fails rather than running the tests with a network.
- The namespace holds IP alone: a Unix socket on the file system still reaches a process outside it, and a socket such as a container service's could lead on to a network (T330).
- The guard refuses a connection to a Unix socket too, whatever the address, so a pool of processes started by `forkserver`, which talks to its workers through one, fails a test that starts it: Python 3.15 starts a pool so on Linux, where 3.13 starts it by `fork`, seen on 2026-11-29. No test here starts a pool, and one that needs it would change the guard first, with a record.
- The test of the workflows reads what their own text sets: a job's container's `env`, an action that a step uses, a script that a step runs, a command that builds the name of `GITHUB_ENV` or `GITHUB_PATH`, and pytest's own settings, `addopts` in `pyproject.toml` or a `pytest.ini`, which pytest reads first, can still change what a step that runs the tests runs, and only the review sees them (T330, T331).
- Task 1.13's rules for where the hook and the report may connect build on the guard once their code exists.

## Scope

This covers the network during the tests. Where the tool itself may connect is R30 (The tool connects only where its documentation says), whose rules task 1.13 tests.

## What reversing it would change

How hard it is to reverse: reversible. R325 in `project-standards` and its scenarios would change, and so would task 1.6, `tests/conftest.py`, and the test steps of CI.
