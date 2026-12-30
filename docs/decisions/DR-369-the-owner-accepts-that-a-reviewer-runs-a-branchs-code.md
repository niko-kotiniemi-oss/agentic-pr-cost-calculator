# DR-369: The owner accepts the high risk that a reviewer runs a branch's code with the owner's credentials

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-29
- **Requirements:** R249
- **Threats:** T394
- **Replaces:** none
- **Closed by:** none

## Context

The design-stage review of how a change is reviewed rated T394 at impact 3 and likelihood 2: a reviewer that starts in a clone of a branch runs its settings and start hook, and the review that runs the change runs its code, with the session's credentials, which act as the owner's account. Its answers are rules, and no setting found gives a reviewer read-only access. At risk 6, DR-255 asks for a further answer or the owner's acceptance. The owner chose on 2026-12-29, on the card that added the reviewer's definition, to accept the rest.

## Decision

The owner accepts T394's high risk. It rests on how the owner works: every session here acts as the owner's account, a contributor's code runs only in CI's jobs, and a branch that an agent here wrote already runs its own hooks in its builder's session (T224).

T394 cites this record in its Acceptance and its Held by.

## Alternatives

- A further answer: none found that keeps a reviewer from running a branch's code with the session's credentials.
- Reviews that run no code of a branch, which would leave the review that runs the change with nothing to drive.

## Consequences

- T394 is rated at impact 3, likelihood 2 and risk 6, raw 3, 3 and 9, and carries an acceptance that cites this record, so the check of R249 passes it.
- The changelog entry of each release names T394 while this acceptance stands (R251).

## Scope

This covers T394 alone. The high risks of DR-257, DR-266 and DR-333 stay as those records give them, and what a high or critical risk needs is DR-255.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and the check of R249 would fail on T394 until it had a further answer.
