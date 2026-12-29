# DR-368: The reviewer's definition refuses a push and a write to GitHub

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-29
- **Requirements:** R344, R345
- **Threats:** T393, T397, T398, T399, T400
- **Replaces:** none
- **Closed by:** none

## Context

Every session here acts on GitHub as the owner's own account, and the design-stage review rated at 6, high, the threat that a reviewer pushes, posts, approves or merges against its brief (T393). The owner asked on 2026-12-29 for a further answer beyond rules. A project's cloud thread loads no hook from `.claude/settings.json` (A61), but Claude Code lets a subagent's definition carry a `PreToolUse` hook in its own front matter (A73). The owner chose on 2026-12-29 to add such a definition, measured in a session of the owner's own on the repository before the merge; a project's cloud thread loads a definition only from the default branch, so the first review there after the merge measures that kind of session (A73).

## Decision

`.claude/agents/reviewer.md` defines the reviewer that a session here starts for a review. Its tools are Read, Grep, Glob and Bash, so it starts no reviewer, and it loads the brief's skill. Its hook matches every tool, runs in bash, blocks the call where it fails or takes over 30 seconds, and refuses each tool but those four, a connector's among them, and each Bash command that pushes, writes through `gh`, or reaches the network, in the forms that its test lists. It reads a command as the shell would, judges the word in the place of a command, and refuses expansions there and in a command of git or `gh`, and what it cannot read. Its program is written in the hook's command, since a project's cloud thread starts in a folder above the clone, and the command refuses where `python3` cannot run it. Its body has the reviewer's first command be one that the hook refuses, and has it stop where it is not refused, since Claude Code skips the hook where the folder is not trusted. A change to it comes with only its tests and records (R345). That the hook is written in its command, and what it refuses, are the change's; the implementation-stage reviews widened it after they passed the first program with plain pushes.

## Alternatives

- Rules alone, with the owner's acceptance of T393's high risk.
- A hook in `.claude/settings.json`, which a project's cloud thread does not load (A61).

## Consequences

- R344's tests run the hook's command as the definition gives it.
- A command that a program runs for the reviewer, such as a script that it starts, git's configuration that it wrote or `python3 -c`, gets past it, and it holds only reviewers started by that type, not the helpers that `/code-review max` starts in its full form (T393's residual).
- A reviewer writes a read in another way where the hook refuses one, such as a pattern in a command of `gh` (T400).

## Scope

This covers the reviewer's definition. The brief that it loads is DR-366 (The reviewer's standing brief is one skill, given from the default branch).

## What reversing it would change

How hard it is to reverse: reversible. The definition, R344, R345 and T393's further answer would change.
