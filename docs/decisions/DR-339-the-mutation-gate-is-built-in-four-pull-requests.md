# DR-339: The mutation gate is built in four pull requests, one for each of CI's jobs

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-23
- **Requirements:** R330
- **Threats:** T345, T346
- **Replaces:** none
- **Closed by:** none

## Context

The trial of 2026-12-01 left 834 mutants of `scripts/` to answer, each with a test, a mark and its reason, or simpler code (DR-335), and CI runs the gate as four jobs, each naming its files (DR-337). Whether a mark's reason holds, and whether a new test checks what a script does rather than its text, is for the review lanes and the owner to judge (T346). At the design-stage review, one reviewer rated that threat likely for a single pull request that holds every answer, since no review of that size reads each one closely, which makes its risk high, and the other rated it possible. On 2026-12-23, offered four pull requests, each turning on one of the four jobs together with the tests that catch its files' mutants, or one pull request with everything in it and a recorded acceptance of the high risk, the owner chose four.

## Decision

The gate is built in four pull requests, tasks 1.65 to 1.68, each with review lanes of its own. The first adds the lock's line for mutmut, what the tests change to run under it, the gate's script and its checks, and each of the four turns on one of CI's four jobs of the gate, by an entry of the matrix that they share (DR-337), with an answer to each mutant of that job's files that no test caught. Until the fourth, the gate's script lists each file of `scripts/` that it does not hold yet, with the task that brings it, and its output names them. A test fails where that list names a file that is not one of `scripts/`, one whose task is done or one that its task's text does not name, and the fourth pull request takes the list away. A file that the list does not name, such as a new script, is held from its first commit.

## Alternatives

- One pull request with every answer: its review would read the gate, its checks and 834 answers at once, and the owner would have to accept T346 as a high risk.
- One pull request for each script: a review of its own for each of twelve files, some with a handful of answers, and a job of CI to share out again in each.
- The four jobs at once, with those whose files are not answered yet let fail: a job that is let fail holds nothing, and R276 refuses one.

## Consequences

- Shared among the jobs by the times that their mutants took in the trial, the answers fall into parts of 134, 193, 267 and 240: `scripts/wording.py`, `scripts/printable_log.py` and `scripts/no_network.py` first, with the gate's own script; then `scripts/sweep_evidence.py` and `scripts/windows_line_endings.py`; then `scripts/base_checks.py`, `scripts/rewording.py`, `scripts/risk_register.py` and `scripts/install_shellcheck.py`; and last `scripts/conventions.py`, `scripts/spec_form.py` and `scripts/renovate_watch.py`.
- Until a file's pull request merges, a fault in it that no test notices is held by no gate, as before the first.
- T346 keeps its likelihood of possible, and its risk of 4, since each review reads the answers of one job's files alone.

## Scope

This covers how the gate's build is shared among pull requests. What the gate counts as caught is DR-335 (The mutation gate is a script that fails on each mutant that no test caught), and how CI runs its jobs is DR-337 (CI runs the mutation gate as four jobs side by side).

## What reversing it would change

How hard it is to reverse: reversible. Tasks 1.65 to 1.68, and the gate's list of the files that it does not hold yet with its test, would change until the fourth pull request merges, after which nothing rests on the split.
