# DR-373: A reviewer runs the change in place of `/verify`, which only a person can start

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-30
- **Requirements:** R342, R343, R344, R346
- **Threats:** T232, T401
- **Replaces:** none
- **Closed by:** none

## Context

Every change is reviewed by `/simplify`, `/security-review`, `/code-review` and `/verify` in a context apart from the builder's (DR-093). Claude Code lets only a person start its `/verify` (A5), and in the owner's session of 2026-12-30 it refused a reviewer that tried (design decision 32). So where an agent did the review under that name, it was a reviewer who ran the change by hand, and the rules did not say so.

## Decision

A reviewer runs the change in place of `/verify`: it drives what was built, at its command line or in CI's logs, and checks that it does what its scenarios say. The root's rules, the brief, the index and a message that hands over a pull request call it the review that runs the change. The owner can start `/verify` on a pull request too, and no merge waits for it. The owner chose this on 2026-12-30, on a card that asked who does that review; the words of the rule and of the brief are the change's.

## Alternatives

- The owner starts `/verify` in a session on the pull request's branch before each merge, which would have each pull request wait for that.
- Three reviews, with nothing that runs the change.

## Consequences

- DR-093 still holds, and this record adds to it: a change gets the four reviews in a context apart from the builder's, and this says who does the fourth and how. What DR-093 says of `/verify`, and what DR-262 says of the lanes, that each is Claude Code's own command, no longer describe the fourth. The rest of both holds.
- The reviewer's hook passes no skill named `verify`, which is the change's: no reviewer needs it, Claude Code refuses its own to a reviewer, and one of that name from elsewhere would be someone else's (T232, T401).
- A message that hands over a pull request says that a reviewer ran the change, and not that `/verify` ran.

## Scope

This covers the fourth of DR-093's reviews. The form of the others is DR-364 and DR-363, and the brief that each reviewer gets is DR-366.

## What reversing it would change

How hard it is to reverse: reversible. The sentence on the reviews in `CLAUDE.md`, the brief's words, the hook's list of skills and the sentence in `CONTRIBUTING.md` would change.
