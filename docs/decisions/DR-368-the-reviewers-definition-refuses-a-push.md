# DR-368: The reviewer's definition refuses a push and a write to GitHub

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-29
- **Requirements:** R344, R345
- **Threats:** T393
- **Replaces:** none
- **Closed by:** none

## Context

Every session here acts on GitHub as the owner's own account, and the design-stage review rated at 6, high, the threat that a reviewer pushes, posts, approves or merges against its brief (T393). The owner asked on 2026-12-29 for a further answer beyond rules. A project's cloud thread loads no hook from `.claude/settings.json` (A61), but Claude Code lets a subagent's definition carry a `PreToolUse` hook in its own front matter (A73). The owner chose on 2026-12-29 to add such a definition, measured in a session of the owner's own before the merge.

## Decision

`.claude/agents/reviewer.md` defines the reviewer that a session here starts for a review. Its tools are Read, Grep, Glob and Bash, so it starts no reviewer and has no connector's tools, it loads the brief's skill, and its hook on Bash refuses each command that pushes, writes through `gh`, or reaches the network by `curl`, `wget`, `nc`, `ssh`, `scp` or a like program, and refuses what it cannot read. Its program is written in the hook's command, since a project's cloud thread starts in a folder above the clone, and the command refuses where `python3` cannot run it. A change to it comes alone (R345). That the hook is written in its command, and what it refuses, are the change's.

## Alternatives

- Rules alone, with the owner's acceptance of T393's high risk.
- A hook in `.claude/settings.json`, which a project's cloud thread does not load (A61).

## Consequences

- R344's tests run the hook's command as the definition gives it.
- A reviewer that hides a write in another program, as `python3 -c` can, gets past it, and it holds only reviewers started by that type, not the helpers that `/code-review max` starts in its full form (T393's residual).

## Scope

This covers the reviewer's definition. The brief that it loads is DR-366 (The reviewer's standing brief is one skill, given from the default branch).

## What reversing it would change

How hard it is to reverse: reversible. The definition, R344, R345 and T393's further answer would change.
