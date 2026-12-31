# DR-366: The reviewer's standing brief is one skill, given from the default branch

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29
- **Requirements:** R342, R343, R345
- **Threats:** T386, T389, T390, T393, T395
- **Replaces:** none
- **Closed by:** none

## Context

Each review starts from a written brief. On the mutation gate's four pull requests, 20 briefs were written by hand, and in the later ones about half of the words stood in an earlier brief, so the same rules were written again each time, and one could be left out unseen (issue 95). A session loads the skills of the branch that it starts on (A5), so a pull request could weaken the brief by which it is reviewed.

## Decision

`.claude/skills/review-brief/SKILL.md` holds the standing part of every reviewer's brief: what to read first, what a review never does, where it works, the rules that only the settings enforce, what a public report never holds, the form of a finding and its ratings, what the index says of a review, and the questions that every review asks. A brief gives the rest, and the skill's text as the default branch holds it, from the commit that the index names. A pull request that changes the skill, or any other in `.claude/skills/` but those that OpenSpec writes, or a command in `.claude/commands/`, the reviewer's definition or the program that judges a reviewer's calls, `scripts/reviewer_guard.py`, changes nothing else but its tests and records, held by the base commit's checks (R345). Those are, by the check's list: `tests/test_reviewer_definition.py`, `tests/test_reviewer_guard.py`, `tests/test_reviews.py` and `tests/test_context_files.py`; a page in `docs/decisions/`, `docs/assumptions/` or `docs/backlog/`; `docs/threat-model.md`, `docs/risk-register.md`, `docs/requirements.md`, `docs/features/project-standards.md`, `docs/how-it-works.md` and `docs/roadmap.md`; `CONTRIBUTING.md` and `CHANGELOG.md`; and a change's proposal, design, tasks, metadata and `project-standards` spec, active or archived, and that capability's main spec. The list is the change's. The skill names no person and no repository, so that a fork can take it as it is.

## Alternatives

- Briefs written by hand, as before.
- A page under `docs/`, which describes and never steers, so a reviewer would not load it.

## Consequences

- The context files' rule admits the skill by its one path, and R343's test holds its form.
- A change to the brief comes in a pull request of its own, which the owner reads as a file that steers.

## Scope

This covers the brief. The reviewer's definition, which loads it, and the hook that holds a reviewer are DR-368 (A hook of the shared settings refuses a reviewer's push and write to GitHub).

## What reversing it would change

How hard it is to reverse: reversible. The skill, R343, R345's check of it, the context files' rule and the sentences in `CLAUDE.md` would change.
