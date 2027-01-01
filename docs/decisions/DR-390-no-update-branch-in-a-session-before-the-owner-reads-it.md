# DR-390: No session starts on, or checks out in its folder, a dependency-update branch before the owner has read its diff

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R261
- **Threats:** T34, T35, T66
- **Replaces:** DR-145
- **Closed by:** none

## Context

An update to a development tool, to OpenSpec or to the vendored Superpowers arrives as a pull request on a branch of its own, which Renovate opens (`renovate.json`). DR-145 kept a session from starting on such a branch until the owner had reviewed its diff, since a session takes the hooks, skills and settings that it loads from the branch it starts on, and a cloud session's start hook installs the development tools that the branch locks with the owner's account (T35, T66).

It took the start to be the only moment at which a branch's files reach a session. Claude Code applies a changed settings file, skill or subagent's definition to the running session, so a checkout in the session's own folder brings the branch's hooks and skills at once (A25), and the start hooks run again at `/clear` and after a compaction, from what is then checked out (A5).

## Decision

Before the owner has read a dependency-update branch's diff as refreshed, no session starts on it, and it is checked out in no session's folder, a worktree that a session enters included. The branch's vendored or generated files are refreshed, before that and after, only in a working tree outside those folders, as DR-332 has it.

## Alternatives

- Leave DR-145 as it was, with the checkout named in `CLAUDE.md` alone: the record and the rule would say different things, and the threats and the assumptions that cite the record would give the narrower rule.
- Forbid any checkout of such a branch anywhere: the refresh needs a working tree of the branch.

## Consequences

- A dependency update is read by the owner before any session here runs it, whichever way its files would reach the session, on top of the pins, hashes and CI checks that answer T35 and T66.
- Only `CLAUDE.md` holds the rule, and no check sees a session that breaks it.
- What DR-126 (Development dependencies are locked with hashes) and DR-332 rest on DR-145 for holds as before, and reaches a checkout too. The note that DR-332 has Renovate put on an update of OpenSpec or Superpowers says so as well (R261).
- DR-345 (Vulnerabilities are found through Renovate's two feeds, GitHub's alerts, private reporting, the threat model and a security review of each pull request) rests on DR-145 for the owner's reading of an update of Superpowers, which holds as before. DR-028, DR-080 and DR-081 leave sessions on an update branch to DR-145, and now find the rule here.

## Scope

This covers when a session may start on, or check out, a branch that updates a dependency. Branches that outside contributors wrote are DR-081 (Outside pull requests are reviewed from `main`), and when Renovate proposes an update is DR-028 (Renovate waits 14 days, and proposes vulnerability fixes at once) and DR-111 (Major updates wait for the owner's approval).

## What reversing it would change

How hard it is to reverse: reversible. The sentence on dependency-update branches in `CLAUDE.md`'s section "What an agent never does here" would change, with the answers of T34, T35 and T66, R261's scenario and the note that Renovate writes, and the facts of A5, A15, A16, A25 and A30 that name this record. No part of the public surface is involved.
