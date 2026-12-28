# DR-357: The base commit's own copy checks a pull request's title, body and branch name, for a pull request to any branch

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-28
- **Requirements:** R33, R321
- **Threats:** T65, T381
- **Replaces:** none
- **Closed by:** none

## Context

Tooling that opens pull requests can put a link to a session, project or thread into a pull request's public title or body (T65). R33 asks CI to check that text against the private patterns that tracked files are checked against. A check that the pull request's own code runs can be changed by the same pull request whose text it judges. The workflow of the base commit's checks already runs the default branch's own scripts on `pull_request_target`, on the events that change a pull request's text, with only `contents: read`, and the ruleset on `main` requires its job. It ran only for pull requests to `main`, so the design-stage review found that a pull request to another branch, such as one stacked on another, would have its text checked by nothing (T381). GitHub copies a pull request's branch name into the message of the merge commit that it writes.

## Decision

A step of the job `base-checks` runs `scripts/private_references.py` with `--pull-request-event`, which reads the title, the body and the head branch's name from the file that GitHub names in `GITHUB_EVENT_PATH`, never from an expression in a command. The workflow runs for pull requests to any branch; the step that checks the merge commit runs only for those to `main`, so that a pull request to another branch is not judged by `main`'s checks of the merge commit.

## Alternatives

- A job in CI's workflow, which runs the pull request's own copy of the check, so that one pull request could change the check together with the text that it judges, and which the job `ci` would read as failed on a push to the default branch, where it would be skipped.
- The workflow left for pull requests to `main` alone, which leaves a stacked pull request's text unchecked (T381).

## Consequences

- The pull request that brings the check is judged by the base's copy, which lacks it, so its own text is read by hand.
- R321's requirement and its scenario say that the workflow checks a merge commit only for pull requests to `main`, in place of running only for them, and its test reads the step's filter.
- The check runs only once the text is public, as T65's residual says.

## Scope

This covers how a pull request's text is checked. The patterns themselves are DR-069 (The public repository holds no private data), and the check of the commits is DR-358 (The tests read every commit beyond the base, with its author and committer).

## What reversing it would change

How hard it is to reverse: reversible. R33 and R321 in `project-standards` would change with their scenarios, and so would T65's and T381's answers, the step in `.github/workflows/base-checks.yml`, its test in `tests/test_repository.py` and task 1.14.
