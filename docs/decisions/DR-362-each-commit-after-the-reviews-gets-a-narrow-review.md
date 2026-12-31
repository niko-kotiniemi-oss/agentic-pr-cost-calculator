# DR-362: Each commit after the reviews gets a narrow review of its own

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25
- **Requirements:** R342
- **Threats:** T387, T392
- **Replaces:** none
- **Closed by:** none

## Context

`CLAUDE.md` asked for a review in a context apart from the builder's before the merge, and said nothing of the commits made after it, the answers to its findings among them. On the mutation gate's four pull requests, 14 reviews read such a commit alone, each by a reviewer who had not built it, and 13 of them found at least one fault (issue 94). The owner chose on 2026-12-25 to record it, and approved the design that builds it on 2026-12-29.

## Decision

A commit made after the reviews gets a narrow review of that commit alone, by the same rules and brief, unless it only applies what a review proposed in its own words and touches no file that steers, no test and not `scripts/reviewer_guard.py`, the program that judges a reviewer's calls, or merges the default branch. The index comment names the review of each such commit, and each commit that got none with the reason and the proposal that it applies. A review that finds nothing but wording ends the series, and that last review reads every commit since the last one that a review read. Only comments by the builder's account or the owner's count as a review's findings, its resolutions or the index. The owner asked for the outcome; the exceptions and the last review's reading of every commit are the change's, from its design-stage review.

## Alternatives

- No review of later commits, as before, which let the faults that issue 94 counts reach the default branch.
- A full review of the whole pull request again after each commit, at many times the cost for a commit of a few lines.

## Consequences

- The root `CLAUDE.md` gives the rule under Every change, and R342's test holds its sentences.
- A pull request with later commits carries more reviews, each small.

## Scope

This covers the commits after the reviews. The form of each review is DR-363 (One reviewer may cover the four reviews of a change that only adds tests) and DR-364 (The full form of `/code-review` goes by what a change does).

## What reversing it would change

How hard it is to reverse: reversible. The sentences in `CLAUDE.md`, R342's list and the contributing page's section would change.
