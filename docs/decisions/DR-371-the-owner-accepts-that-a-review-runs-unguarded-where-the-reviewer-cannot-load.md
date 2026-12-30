# DR-371: The owner accepts the high risk that a review runs unguarded where the reviewer's definition cannot load

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-30
- **Requirements:** R249, R342
- **Threats:** T393
- **Replaces:** none
- **Closed by:** none

## Context

The reviewer's definition holds a reviewer only where Claude Code loads it and runs its hook (DR-368, A73). The third full review of the change found that no project's cloud thread has loaded it before the merge, that Claude Code skips its hook in a folder that is not trusted, and that the session of the full form, which starts the reviewers, runs with no hook. So T393's risk stays at 6 there, and the owner had not been asked to accept it. The owner chose on 2026-12-30, on a card that asked how such a review counts, that it counts, marked unguarded, with this acceptance; and, on another card, that a review outside Claude Code counts as the index describes it.

## Decision

The owner accepts T393's high risk where the reviewer runs with no hook: a review where the definition does not load, and the full form's own session. Such a review counts, and the index marks it unguarded. A review where the definition loads and the reviewer's first command is not refused is not covered: it does not count, the owner is told, and it runs again, as the owner chose on 2026-12-30 on a card that asked how a guard that did not refuse counts. A review by a person, or outside Claude Code, counts as the index describes it.

T393 cites this record in its Acceptance and its Held by.

## Alternatives

- A review counts only where the definition loads, which would leave every review before the merge of the change that adds it with none that counts.
- A review outside Claude Code counts only where its tool holds no credential that can write.

## Consequences

- T393 carries an acceptance that cites this record, so the check of R249 passes it.
- The root `CLAUDE.md` says that such a review counts, marked unguarded, and that one whose guard loaded and did not refuse does not.

## Scope

This covers T393's unguarded reviews alone. T394's acceptance is DR-369, and what a high or critical risk needs is DR-255.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and the root's rule on unguarded reviews would change with it.
