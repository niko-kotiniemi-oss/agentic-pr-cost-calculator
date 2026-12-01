# DR-327: Mutation testing holds the scripts and the skeleton as well as the tool's code

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** closed
- **Decided by:** the owner, 2026-11-29
- **Requirements:** none
- **Threats:** none
- **Replaces:** DR-087
- **Closed by:** DR-338

## Context

DR-087 has mutmut change the tool's code one small fault at a time and expect a test to fail each time. When the build started, the tool had no code. On 2026-11-29 the owner chose that the gates also measure `scripts/` and `skeleton/` (DR-326). Measured that day, mutmut makes 7,518 mutants of those two folders. In a sample of `scripts/risk_register.py`, 58 of 889 mutants survived, and in `skeleton/build_zip.py` 9 of the 45 that tests reached survived, while mutmut counted 35 as reached by no test, since the tests run that script only as a separate process. mutmut also needs the tests to import the scripts by their folder, and a copy of the repository's git history, since many tests read git. The owner then chose that the mutation gate has a pull request of its own, right after the first one.

## Decision

**Mutation testing** (mutmut) changes the code of `scripts/`, `skeleton/` and the tool's package once it exists one small fault at a time, and expects a test to fail each time. A surviving mutant fails CI, unless it is marked as making no difference, with the reason.

## Alternatives

- The tool's code alone, as DR-087 had it: the repository's own checks would keep faults that no test notices.
- The gate in the first pull request of the build, beside the coverage gate: it holds every new test that the surviving mutants need, which makes that pull request much larger to review.

## Consequences

- Task 1.65 adds the gate, in the pull request that follows the one of tasks 1.5 to 1.8, with a test for each surviving mutant or its mark and reason, and shows the gate failing on a planted surviving mutant (DR-089).
- The tests import the scripts by their folder, and the gate runs where a copy of the repository's history is at hand.
- DR-087 is closed, and this record holds what it decided. No requirement or threat rested on it; the design's decision 8, task 1.65 and `tests/CLAUDE.md` cite this record in its place, and records that name DR-087 keep their text.

## Scope

This covers whether the tests notice a fault in the code that they run. How much of it they run is DR-326 (Full branch coverage holds the scripts and the skeleton as well as the tool's code).

## What reversing it would change

How hard it is to reverse: reversible. Task 1.65, the mutation step of CI, `tests/CLAUDE.md` and the design's decision 8 would change. DR-326, whose lines this gate mutates, would be revisited.
