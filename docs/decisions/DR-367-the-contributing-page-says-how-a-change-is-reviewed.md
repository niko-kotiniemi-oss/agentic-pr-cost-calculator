# DR-367: The contributing page says how a change is reviewed

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29
- **Requirements:** R346
- **Threats:** T389, T391, T392, T394
- **Replaces:** none
- **Closed by:** none

## Context

The owner asked on 2026-12-29 that how reviews run be written down in the repository, so that a contributor or a fork can follow it outside the project where the owner works and without Claude Code. `CLAUDE.md` named the four reviews, and `CONTRIBUTING.md` did not mention them.

## Decision

`CONTRIBUTING.md` has a section, How a change is reviewed, that describes in this repository's own words the threat reviews, what each of the four reviews looks for, when each runs and in which form, the narrow review of later commits, where findings go and which comments count, what a contributor from outside the project does, that their code runs only in CI's jobs, that a review needs only read access, that a comment is public at once, and what stays with the owner. It cites the rules and the brief as the sources, and restates in plain words only what a contributor meets of them, such as when the full form runs and the root's limits on a change that only adds tests, which its test holds.

## Alternatives

- A page of its own under `docs/`, which a contributor would find only from the contributing page.
- The rules in `CLAUDE.md` alone, which name Claude Code's commands and say nothing to a contributor without them.

## Consequences

- R346's test holds the section's sentences and links.
- A fork can follow the section with whatever reviewers it has.

## Scope

This covers the description for contributors. The rules are DR-362 to DR-366 and DR-368.

## What reversing it would change

How hard it is to reverse: reversible. The section and R346 would change.
