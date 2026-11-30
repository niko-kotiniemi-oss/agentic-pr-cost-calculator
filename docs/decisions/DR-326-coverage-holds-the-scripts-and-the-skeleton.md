# DR-326: Full branch coverage holds the scripts and the skeleton as well as the tool's code

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-11-29
- **Requirements:** R328
- **Threats:** T331
- **Replaces:** DR-086
- **Closed by:** none

## Context

DR-086 holds the tool's code to 100% branch coverage, and a check that examined nothing fails (DR-089). When the build started, the tool had no code, so a gate over the tool's code alone would have had nothing to measure. The repository's own checks, in `scripts/`, and the walking skeleton, in `skeleton/`, are code that CI and the owner rely on, and before this record nothing measured how much of them the tests run. On 2026-11-29, offered a gate over stubs of the tool's package, one switched on later, or one that also measures the scripts and the skeleton, the owner chose the last.

## Decision

**Branch coverage is 100%** of `scripts/`, `skeleton/` and the tool's package once it exists (coverage.py), counting the scripts that the tests run as separate processes, on the oldest supported Python and on the newest release. Any line or branch left out carries its reason beside it (R328).

## Alternatives

- The tool's code alone, with the stubs of its package brought forward from task 1.4, so that the gate has code to measure from the first pull request of the build: it leaves the repository's own checks unmeasured.
- A gate built and shown to fail on planted defects, but switched on only once the tool's package exists: nothing would be held in between.

## Consequences

- Task 1.5 adds the gate, with the tests that the scripts and the skeleton still need, and shows it failing on a planted uncovered branch and on an exclusion with no reason (DR-089). `tests/CLAUDE.md` says that the scripts and the skeleton keep it too.
- The gate's tests also fail on a line left out by a longer spelling of the pattern that coverage.py reads, with no reason, or by a match of the pattern that spans more than one line, in any file of the measured folders that Python runs, by its name or its first line; on a file that coverage.py would read in place of `pyproject.toml`'s settings, of those that coverage.py itself lists; on any variable but `BASE_COMMIT` that the `env` of the gate's step, its job or its workflow sets, on a working directory that the step or the `defaults` of its job or its workflow give it, and on a step of its job whose command names `GITHUB_ENV` or `GITHUB_PATH`, since a variable of coverage.py's or pytest's, such as `PYTEST_ADDOPTS`, changes what the gate runs while its command reads as written; on a test's copy of a script whose path the gate would count toward another script; and on a file of the measured folders that Python runs and coverage.py would not report unrun (T331).
- The walking skeleton is removed before the first release (R238), and leaves the gate with it.
- DR-086 is closed, and this record holds what it decided. No requirement or threat rested on it; the design's decision 8 and `tests/CLAUDE.md` cite this record in its place, and records that name DR-086 keep their text.

## Scope

This covers how much of the code the tests must run. Whether they would notice a fault in what they run is DR-327 (Mutation testing holds the scripts and the skeleton as well as the tool's code).

## What reversing it would change

How hard it is to reverse: reversible. R328 in `project-standards` and its scenarios would change, and so would task 1.5, the coverage step of CI, `tests/CLAUDE.md` and the design's decision 8. DR-327, whose mutants need the lines that this gate shows run, would be revisited.
