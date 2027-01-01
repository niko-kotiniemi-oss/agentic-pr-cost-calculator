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

The owner was asked on a card of 2027-01-01: "Accept that a public ledger shows how many AI sessions someone ran, and their order?" The card said that readers can see session counts, their order and pauses over 5 minutes, but no names or times. It did not say that subagents can be told apart as sessions can, that the order is also that of the activity types, or that whoever can read a private repository, such as an employer, reads the same there, all of which T413 says.

## Decision

The owner accepts T413's high risk, by the choice "Accept it, and say so plainly". The card gave two reasons. The one that holds is that an exact cost needs each call's own token counts, and those counts are what link the calls. The other, that commit times in git already show when someone worked, does not answer this risk, since it says nothing of how many sessions ran or in which order. The pages say what the counts tell before anyone opts in: the format's page and the feature pages of the ledger and of the opt-in now, and the README from task 4.4 on.

T413 cites this record in its Acceptance and its Held by.

## Alternatives

- Look for a way to hide it, as a backlog item: rounded counts, or one line for each commit, would take away the exact cost or the guard against counting a call twice (DR-385).

## Consequences

- T413 carries an acceptance that cites this record, so the check of R249 passes it.
- A person who does not want this known by those who can read a repository, which is anyone at a public one and an employer or a team at a private one, has to leave their capture off there, which the pages let them decide before they opt in.

## Scope

This covers what the counts of a ledger tell together. That an entry holds no session value is DR-385 (An entry records no session value, and its counts still tell one session's calls from another's).

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and T413 would need a further answer, such as another form of the ledger.
