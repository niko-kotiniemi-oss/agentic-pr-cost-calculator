# DR-400: The owner accepts the high risk that an agent gets the try's Python another way

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2027-01-01
- **Requirements:** R249
- **Threats:** T425
- **Replaces:** none
- **Closed by:** none

## Context

The threat review at the design of the try before a push, in a context apart from the builder's, found T425: where the try's script cannot get its Python, an agent that means to meet the rule before a push gets one another way, with the owner's credentials. It rated its impact 3 and its likelihood 2, with the rule and the script's refusal in place, so its risk is 6, which is high, and DR-255 asks for a further answer or the owner's acceptance. In a project's cloud thread, the owner's usual way of working, no hook of this repository runs (A61), so no check can refuse such an install there, as for T334. Two options were put to the owner on 2027-01-01, with the design: accept it as T334 is accepted, or seek a further answer first. The owner chose to accept it.

## Decision

The owner accepts T425's high risk. It rests on agents following the root and the script's refusal, which say to get the try's Python only by its script and to stop and tell the owner where the script fails (DR-399), as T334 rests on the root's rule on the lock (DR-333).

T425 cites this record in its Acceptance and its Held by.

## Alternatives

- A further answer first, such as a check that refuses any other Python: a project's cloud thread runs no hook of this repository, so it would hold only in other sessions, where the risk is already lower.
- No rule before a push, so that no agent has a reason to get a Python: the failures that CI alone finds would go on costing a run of CI each (DR-396).

## Consequences

- T425 is rated at impact 3, likelihood 2 and risk 6, raw 3, 3 and 9, and carries an acceptance that cites this record, so the check of R249 passes it.
- The changelog entry of each release names T425 while this acceptance stands (R251).

## Scope

This covers T425 alone. T334's acceptance stays as DR-333 (The owner accepts the high risk that an agent installs a development tool around the lock) gives it, and what a high or critical risk needs is DR-255.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and the check of R249 would fail on T425 until it had a further answer.
