# DR-360: A workflow uses no container image until a check of images is built

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-28
- **Requirements:** R34
- **Threats:** T63
- **Replaces:** none
- **Closed by:** none

## Context

DR-068 has every container image pinned by a digest that a tag of its source names. A digest's tag is read from a container registry, not from git, so its check needs code of its own for each registry. No workflow used a container image or an action that runs from a container registry on 2026-12-28.

## Decision

The pin check refuses every `container` and `services` image and every action that runs from a container registry, saying that the check of images is not built, so that the first workflow to use one brings its check with it. The owner chose this on 2026-12-28 when approving the design of tasks 1.9, 1.14 and 1.15.

## Alternatives

- A check of digests against the registries now, for images that no workflow uses, which is code with nothing real to check.

## Consequences

- R34 says that a container image fails the check, in place of a check of its digest, and DR-068's consequence on images waits for the change that brings the first image.

## Scope

This covers container images in this repository's workflows. Actions are DR-359 (Each pin is checked against the tags of a repository on the check's list, from the base commit's copy).

## What reversing it would change

How hard it is to reverse: reversible. R34's clause and scenario on container images would change, and the change that reverses it would build the check of digests that DR-068 asks for.
