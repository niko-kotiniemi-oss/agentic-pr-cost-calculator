# DR-365: A pull request's description gives no figure of one commit

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29
- **Requirements:** R342
- **Threats:** T391
- **Replaces:** none
- **Closed by:** none

## Context

An edit of a pull request's title or description starts all of CI again, and a push right after it stops that run, which GitHub then shows as failed. On pull request 128, the description was edited before each of five pushes to keep its figures true, and 10 of 22 runs were such (issue 134). CI cannot skip such a run, since the required check would then pass without having run (T70).

## Decision

A pull request's description says what the change does and why, and what holds for all of it. A figure of one commit, such as how many tests there are, goes in the comments on that commit and in the index comment, whose edits start nothing.

## Alternatives

- CI skipping a run that an edit starts, which T70's residual rules out.
- A description kept true by edits, as before, which restarts CI each time.

## Consequences

- The root `CLAUDE.md` gives the rule, and R342's test holds its sentence; no check reads a description for a figure of one commit.
- Figures move into comments, which T65's check does not read (T391).

## Scope

This covers what a description holds. What the check of a pull request's text reads is DR-361 (The check of a pull request's text is for a link that a tool adds in one piece, not for one split on purpose).

## What reversing it would change

How hard it is to reverse: reversible. The sentence in `CLAUDE.md` and R342's list would change.
