# DR-386: The owner accepts the high risk that the counts in a ledger tell one session's calls from another's

- **Type:** security and privacy
- **Boundary:** outgoing
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2027-01-01
- **Requirements:** R159, R249
- **Threats:** T413
- **Replaces:** none
- **Closed by:** none

## Context

With prompt caching a call mostly reads from the cache what the call before it read and wrote, so the counts of one session's calls add up from one to the next (DR-385). The full review of pull request 157 found that T413 was rated as a low impact though its answer, which is what the pages say, publishes nothing less. At a medium impact the risk is high, and a high risk needs a further answer or the owner's acceptance (R249).

## Decision

The owner accepts T413's high risk: whoever can read a repository's ledger can tell how many sessions and subagents someone ran, the order of their calls and activity types and where one paused for longer than the cache lasts, with no name and no time of day. The format's page and the pages on the ledger and on the opt-in say so before anyone opts in, and the README says so from task 4.4 on. The owner chose it on 2027-01-01, on a card that gave the two choices.

T413 cites this record in its Acceptance and its Held by.

## Alternatives

- Look for a way to hide it, as a backlog item: rounded counts, or one line for each commit, would take away the exact cost or the guard against counting a call twice (DR-385).

## Consequences

- T413 carries an acceptance that cites this record, so the check of R249 passes it.
- A person who does not want this known has to leave their capture off in a public repository, which the pages let them decide before they opt in.

## Scope

This covers what the counts of a ledger tell together. That an entry holds no session value is DR-385 (An entry records no session value, and its counts still tell one session's calls from another's).

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and T413 would need a further answer, such as another form of the ledger.
