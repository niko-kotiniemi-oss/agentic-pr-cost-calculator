# DR-364: The full form of `/code-review` goes by what a change does

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29
- **Requirements:** R342
- **Threats:** T388, T396
- **Replaces:** none
- **Closed by:** none

## Context

At its level `max`, `/code-review` starts several reviewers, a checker for each finding and a last look for what they missed; started inside a reviewer, it can start none and is one pass by one reader (issue 132). The full form ran on pull request 59, where it confirmed 31 findings, 16 of them important, and on pull request 128, a change to this repository's own tests and checks, where it confirmed 15 that the four reviews had not given, one of them important: a record that named the owner as the decider of what the build chose. The owner chose on 2026-12-29 to set the form by what a change does.

## Decision

A change gets the full form of `/code-review max`, from a session of its own that can start its reviewers, where it builds a part of the tool, its code, its hook file, its plugin or the workflow that adopters call, changes a requirement of any capability but `project-standards`, or changes a file that steers, a workflow, `scripts/base_checks.py` or `scripts/reviewer_guard.py`. That `scripts/base_checks.py` gets it too, since its R345 holds the reviewer's files, is the change's, from the third full review, and the resolutions of that review told the owner on 2026-12-30; that `scripts/reviewer_guard.py` does is the change's too, since the guard's program moved there from a file that steers (DR-368). Any other change may have one reader, whose brief asks whether each new record's decider is what the owner stated or picked. The index says of each review whether it ran in full or as one reader, and why, its kind of session, the head that it read, the brief's commit and whether it ran to its end, and a full form that stops before its end counts as one reader. The owner may ask for the full form on any change. The owner chose the bound by what a change does; that files that steer and workflows get the full form too is the change's, from its design-stage review, and the owner was told before approving it.

## Alternatives

- The full form on every change, at many times the cost of one reader for each.
- One reader always, and the full form only on the owner's ask, as before.

## Consequences

- The root `CLAUDE.md` gives the rule, and R342's test holds its sentences.
- Small points of the kind that the full form found on pull request 128 can merge under the short form (T388).

## Scope

This covers the form of `/code-review`. One reviewer for all four reviews is DR-363 (One reviewer may cover the four reviews of a change that only adds tests).

## What reversing it would change

How hard it is to reverse: reversible. The sentences in `CLAUDE.md`, R342's list and the contributing page's section would change.
