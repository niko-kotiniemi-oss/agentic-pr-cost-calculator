# DR-359: Each pin is checked against the tags of a repository on the check's list, from the base commit's copy

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R34
- **Threats:** T63, T326, T376, T377, T378, T383, T385
- **Replaces:** none
- **Closed by:** none

## Context

DR-068 has every action pinned to a commit that a tag of its repository names, and task 1.15 adds the check. Each pin's comment named a major tag, `v7`, which upstream moves at each release (T326). The design-stage review found that a pull request could change the check together with a pin (T376), move a pin to a look-alike repository that tags its own commit (T377), and that the ruleset on `main`, which has no bypass, would keep a check that refused every new repository from ever letting one in (T378). A session's environment can give git configuration that sends a read elsewhere (T385).

## Decision

`scripts/pinned_actions.py`, with the standard library alone, reads each workflow line by line in the plain block form of YAML that the workflows are written in, skipping block scalars, and fails on every other line, where a YAML reader could find a key that it would not, on a local action, whose own uses it would not read, and on a path that leaves its repository; requires each `uses:` to name a repository on its list and a full commit, with a comment that names a full release tag of three numbers, and reads that repository's tags with `git ls-remote` over HTTPS, in an environment built from nothing and an empty folder, above which git looks for no repository, requiring the tag to name the commit, peeled where it is annotated. It fails and says so where GitHub cannot be reached, and where it found no action. On a pull request to `main` the base commit's copy, run by `scripts/base_checks.py`, judges the merge commit's workflows; CI's job `pins` runs the pull request's own copy on every pull request and every push to `main`. Each pin's comment names the full release tag.

## Alternatives

- Accepting any repository that the base's workflows already use, which no pull request that brings a new action could pass (T378).
- Reading tags through GitHub's API, which needs a token for more than a few calls an hour from a runner's address.
- The pull request's own copy alone, which the same pull request can change (T376).

## Consequences

- A new action takes two pull requests: one that adds its repository to the list and uses it nowhere, then one that uses it.
- A release tag that upstream moves or deletes fails CI until Renovate's update of the pin, as T326's residual says.
- The tests read local repositories, never the network, through an option that a test holds no workflow gives.

## Scope

This covers how pins are checked. Which pins are allowed is DR-068 (Every action is pinned to a commit that its repository tagged), and container images are DR-360 (A workflow uses no container image until a check of images is built).

## What reversing it would change

How hard it is to reverse: reversible. R34 in `project-standards` would change with its scenarios, and so would T63's, T376's, T377's, T378's, T383's and T385's answers, `scripts/pinned_actions.py` and its tests, the job `pins` and the step of the base commit's checks, and task 1.15.
