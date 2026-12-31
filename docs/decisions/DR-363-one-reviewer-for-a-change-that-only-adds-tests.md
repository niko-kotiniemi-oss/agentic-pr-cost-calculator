# DR-363: One reviewer may cover the four reviews of a change that only adds tests

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29
- **Requirements:** R342
- **Threats:** T388
- **Replaces:** none
- **Closed by:** none

## Context

Pull requests 100 and 101 each changed one test file, and one reviewer apart from the builder covered all four reviews; it found a real gap on 100 (issue 105). Issue 105 left the bound to the owner, and its design-stage review narrowed it: `tests/CLAUDE.md` steers, `tests/conftest.py` sets up every test, and a change to a test that the default branch holds can loosen it. That bound is the change's, from its design-stage review, and the owner approved the design that holds it on 2026-12-29.

## Decision

A change that only adds tests, in files under `tests/` other than `tests/CLAUDE.md` and `tests/conftest.py`, and changes or removes no line of a test that the default branch holds, may have one reviewer, apart from the builder, for all four reviews. The index says that it was the short form, and why. If a later review finds something serious that such a review missed, the rule goes. The owner approved this bound with the design on 2026-12-29.

## Alternatives

- A change to any file under `tests/`, as issue 105 proposed, which would let one reader judge a change to a file that steers or to the tests' set-up.
- Four reviewers for every change, as before.

## Consequences

- The root `CLAUDE.md` gives the rule, and R342's test holds its sentence.
- A change that adds tests alone costs one review in place of four.

## Scope

This covers one reviewer for the four reviews. The form of `/code-review` alone is DR-364 (The full form of `/code-review` goes by what a change does).

## What reversing it would change

How hard it is to reverse: reversible. The sentence in `CLAUDE.md`, R342's list and the contributing page's section would change.
