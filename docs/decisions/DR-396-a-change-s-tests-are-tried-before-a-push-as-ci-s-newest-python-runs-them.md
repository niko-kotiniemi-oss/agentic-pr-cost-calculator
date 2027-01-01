# DR-396: A change's tests are tried before a push as CI's newest Python runs them

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R356
- **Threats:** T365, T369, T422, T423, T424, T426
- **Replaces:** none
- **Closed by:** none

## Context

CI's job `python (3.x)` runs the tests on the newest Python, installed by `actions/setup-python`, with the lock installed into it and no virtual environment. A session runs them on its own Python, in the virtual environment that the README and the start hook make. Four pushes of pull requests 128, 157 and 160 failed in CI alone for that: a pytest that a test started read the whole installed Python, Python 3.15's `pdb` imported `asyncio`, and 3.15 read JSON nested 100,000 deep that earlier releases refuse, so that code never reached in a session ran in CI, and a test that ends in seconds on 3.13 ran on for minutes on 3.15. Each cost a run of CI. Shown this in the look back at pull requests 157 and 160, the owner asked on 2027-01-01 for a way to try a change as CI runs it before a push, and approved its design that day.

## Decision

`scripts/try_as_ci.py` gets the Python release that it pins (DR-395), installs the lock into it with pip's `--require-hashes` and `--only-binary :all:` and no virtual environment, and runs pytest with that Python over the tests that it is given, or, given none, the test files that the branch adds or changes since it left `main`, in the hard surroundings that every run has (DR-355). Before pytest it raises the stack's soft limit to CI's, as far as the hard one allows and no further, since Python 3.15 guards its recursion by the stack's real size, and a test that CI failed on pull request 157 passed with this machine's limit and failed as in CI with a larger one. CI's job printed its limits on pull request 174 as 16384 kilobytes soft and none hard, and a limit raised to none would leave a recursion that runs away to the machine's memory (T426). pip runs with `--isolated`, which reads no settings file or variable of pip's, and no cache, and pytest in a process group of its own, which ends with every process that it started, whether the tests end or the try is stopped by a signal that a program can catch; a second such signal, as a second Ctrl-C, waits until the group has ended. An error of the system, such as a program that cannot start or a folder that cannot be written, ends it with the status of a Python that could not be had, and its words say neither that it tried nothing nor that it ran the tests. pip and the tests run with that Python's folder first on `PATH` and no virtual environment named, so that a `python3` or `pytest` that a test starts by its name is the try's, and pytest keeps no cache and Python writes no compiled file in the clone.

It ends with pytest's status, and its last line names the Python as the release that it pins, the tests that it ran, and that CI's job may run a newer Python and runs every test, so that a pass does not read as CI's. Where it finds no test to run, or no point where the branch left `main`, it runs nothing and ends with a status of its own, so that a run of no test never reads as a pass.

`CLAUDE.md` asks for the try right before each push that holds a commit that changes a Python file, or a merge of `main`, and that the review's index say where no newer Python was tried.

## Alternatives

- The rule before the first push alone: two of the four failures came on later pushes of the same pull request.
- A run of every test on the pinned Python: the whole suite is a long run, which the owner has made on GitHub rather than in a session, and CI runs it anyway.
- A virtual environment of the pinned Python: CI's job has none, and one of the four failures came from that.
- No try, and CI alone: each failure then costs a run of CI and a push.

## Consequences

- Tests show, with a planted build and no network, what the script runs, in which folder and environment, what it says and with which status, that it leaves no process and no folder where its tests end or it is stopped, and that it chooses the tests as it says (R356).
- Tried on the commits of the four pushes, with the script laid over each, it failed, or ran on, where CI had and the session's virtual environment had not.
- The try says nothing of a newer Python than it pins, of a test that it did not run, or of how Windows or macOS behave (T424, B-027).

## Scope

This covers the try before a push. Where its Python comes from is DR-395 (The Python of the try before a push comes through the lock's uv, from a list of files and hashes that the script gives), what an agent does where it fails is DR-399 (An agent gets the try's Python only by its script, and stops where the script fails), and a run of the mutation gate over named tests, which counts no more as CI's, is DR-354 (The mutation gate can run with named tests alone, and says that such a pass is not the gate's).

## What reversing it would change

How hard it is to reverse: reversible. The script, its tests, its Renovate rule and the sentence of `CLAUDE.md` would go, with what T422, T424 and T425 say of it.
