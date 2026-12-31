# DR-371: The owner accepts the high risk that a review runs unguarded where no hook of this repository runs

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-30
- **Requirements:** R249, R342
- **Threats:** T393, T397
- **Replaces:** none
- **Closed by:** none

## Context

A hook of `.claude/settings.json` holds a reviewer only where Claude Code runs it and loads the reviewer's definition (DR-368, A73). A project's cloud thread runs no hook of a repository (A61), and each review of this change so far ran in one. The session of the full form, which starts the reviewers, is not held. So T393's risk stays at 6 there. The owner chose on 2026-12-30, on a card that asked how a review counts where the reviewer's definition cannot load, that it counts, marked unguarded, with this acceptance, and, on another card, that a review outside Claude Code counts as the index describes it. The owner's measurement of the same day showed that a guard in the definition did not run in a cloud session either, and the owner then chose, on a card that asked how reviewers are to be guarded, that the guard holds the sessions opened on the repository, and that reviews in the owner's project's threads still count, marked unguarded.

## Decision

The owner accepts T393's high risk where a reviewer runs with no hook: a review in a project's cloud thread, a review where the definition does not load, and the full form's own session. Such a review counts, and the index marks it unguarded. A review in any other session whose reviewer's first command is not refused is not covered: it does not count, the owner is told, and it runs again, as the owner chose on 2026-12-30 on a card that asked how a guard that did not refuse counts. A review by a person, or outside Claude Code, counts as the index describes it.

T393 cites this record in its Acceptance and its Held by.

## Alternatives

- A review counts only where the hook runs, which would leave no review in a project's cloud thread that counts, each one of this change among them.
- Reviewers with no shell, which the definition's tools hold in a project's thread too, given the diff, the logs and the tests' output in files, which the owner did not choose on 2026-12-30.
- A review outside Claude Code counts only where its tool holds no credential that can write.

## Consequences

- T393 carries an acceptance that cites this record, so the check of R249 passes it.
- The root `CLAUDE.md` says that such a review counts, marked unguarded, and that one in any other session whose first command was not refused does not.

## Scope

This covers T393's unguarded reviews alone. T394's acceptance is DR-369, and what a high or critical risk needs is DR-255.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and the root's rule on unguarded reviews would change with it.
