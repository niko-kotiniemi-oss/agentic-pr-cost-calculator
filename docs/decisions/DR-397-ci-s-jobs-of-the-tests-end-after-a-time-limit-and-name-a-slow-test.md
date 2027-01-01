# DR-397: CI's jobs of the tests end after 30 minutes, and a test that runs for 10 names itself

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R357
- **Threats:** T422
- **Replaces:** none
- **Closed by:** none

## Context

On pull request 160, one test ran on in CI's job `python (3.x)` with no end, and a job's log can be read only once the job ends, so the run was stopped by hand to learn which test it was. The jobs `python` of `.github/workflows/ci.yml` had no time limit of their own, so such a job would run until GitHub's own limit. The owner asked on 2027-01-01 that CI name a test that runs too long.

## Decision

Each job `python`, and the job `windows-line-endings`, which runs the tests too, gives `timeout-minutes: 30`, and `pyproject.toml` gives pytest `faulthandler_timeout = 600`, so that a test that runs for 10 minutes writes its stack, with its name, while it still runs, and the job ends in time for its log to be read. Each job `python` and `windows-line-endings` of `main`'s last three passing runs of CI, measured on 2027-01-01, took less than 10 minutes; the jobs of the mutation gate, which run mutants, took longer, and keep their own limit (DR-337). A step before the tests prints the stack's soft and hard limits, which the try before a push raises (DR-396), so that its log says which CI has.

## Alternatives

- The time limit alone: the job ends, and its log says nothing of the test that held it.
- A time limit of each test, by a plugin: one more package in the lock, and a test that is slow on purpose would need a mark of its own.
- A shorter `faulthandler_timeout`: a slow test that is not stuck would write its stack in each run, and each of those jobs takes less than 10 minutes.

## Consequences

- A test fails where a job `python` gives no time limit, where `faulthandler_timeout` is missing or more than half of it, or where the step that prints the stack's limits does not come before the tests (R357), and a planted run shows that pytest names the test that ran too long.
- A job whose tests grow past 30 minutes fails until the limit is raised, in a diff that the owner reads.

## Scope

This covers the jobs of CI's tests. The try before a push is DR-396 (A change's tests are tried before a push as CI's newest Python runs them).

## What reversing it would change

How hard it is to reverse: reversible. The limit, pytest's setting, the step and their test would go.
