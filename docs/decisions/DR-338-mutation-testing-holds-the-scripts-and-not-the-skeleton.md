# DR-338: Mutation testing holds the scripts and the tool's code, and not the walking skeleton

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-01
- **Requirements:** R330
- **Threats:** none
- **Replaces:** DR-327
- **Closed by:** none

## Context

DR-327, which the owner chose on 2026-11-29, has mutmut hold `scripts/`, `skeleton/` and the tool's package once it exists. In the trial of 2026-12-01 on 043938e, mutmut made 1,518 mutants of `skeleton/`: the tests caught 251, 70 survived, and no test reached 1,197, since the tests run `skeleton/capture.py` and `skeleton/shape.py` only as processes of their own, as Claude Code runs a hook. No release holds the walking skeleton (R238), the build grows the tool's code from it, and the build's gates hold that code from its first commit (DR-249). On 2026-12-01, offered `skeleton/` left out of the mutation gate, or kept in it with the tests that it would need, the owner chose to leave it out.

## Decision

**Mutation testing** (mutmut) changes the code of `scripts/` and of the tool's package once it exists one small fault at a time, and expects a test to fail each time. A surviving mutant fails CI, unless it is marked as making no difference, with the reason (R330). `skeleton/` stays under the coverage gate (DR-326) and outside the mutation gate.

## Alternatives

- The skeleton too, as DR-327 has it: task 1.65 would also write a second set of tests that call the skeleton's functions in the test's own process, for 1,267 mutants of code that no release holds.

## Consequences

- DR-327 is closed, and this record holds what still stands of it. No requirement or threat rested on DR-327. The design's decisions 8 and 27, task 1.65, `tests/CLAUDE.md`, the guide's entry on testing, assumption A22 and the plan of the test tooling's pull request cite this record in its place, and the records that name DR-327 keep their text.
- The code of the tool that grows from the skeleton is held by the mutation gate as it is written in the tool's package.

## Scope

This covers which code the mutation gate holds. How much of the code the tests run is DR-326 (Full branch coverage holds the scripts and the skeleton as well as the tool's code), and what the gate counts as caught is DR-335 (The mutation gate is a script that fails on each mutant that no test caught).

## What reversing it would change

How hard it is to reverse: reversible. R330 and the settings in `[tool.mutmut]` would name `skeleton/` again, and task 1.65 would hold the second set of tests that it needs.
