# DR-387: The capture step runs only when its checksum matches, which stops a change of its file alone

- **Type:** security and privacy
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-31 and 2027-01-01
- **Requirements:** R88, R122, R179, R315, R348, R352
- **Threats:** T59, T143, T415, T416
- **Replaces:** DR-211
- **Closed by:** none

## Context

The registered command runs the hook file in the working tree around every git command and at every stop, and any pull request to an adopting repository can change that file (T59). DR-211 had the command run what it read only when that matches the checksum that the command carries, with each CRLF taken as LF, and rested on Claude Code keeping, for a whole session, the registrations that it read at the start, so that a branch checked out meanwhile could not change the command along with the file.

Claude Code does not keep them. Its documentation says that it reloads a settings file that changes and applies most edits, those to hooks among them, to the running session. In trials on 2027-01-01, with version 2.1.358 on Linux, a checkout that brought other hooks had them run at once, for the checkout's own `PostToolUse` event already, and so did the skills that it brought (A25). So a branch can register any command, and a session that checks it out runs that command, whether or not the repository uses the tool. It needs no settings file for that either: the front matter of a skill or a subagent can register hooks, Claude Code runs some lines of a skill before Claude reads it, and a script that the repository's own registration runs can change with the branch.

The owner was asked on 2026-12-31 what to do, and had the facts recorded and the remaining risk rated. On 2027-01-01 the owner first asked for a block, then, with the trials and the reviews of its design at hand, chose to have none (DR-388).

## Decision

The checksum stays as DR-211 had it. The registered command carries the SHA-256 of the hook file that the adopter copied, reads the file in the working tree once, and runs what it read only when that, with each CRLF taken as LF, matches. The plugin's command does the same with the plugin's capture step, in the plugin's own folder. A file that differs in any other byte, a lone carriage return among them, runs none of its code, and the command still exits with success.

The pages say what the checksum does: it stops a change of the hook file alone, and compares the file with its registration without judging either. What answers a branch that changes the registration is advice: the README tells people to review someone else's pull request from its diff, and not to check its branch out, in a worktree or not, where a Claude Code session runs or starts (R348).

The checksum is kept though a branch can get around it:

- A branch whose changed hook file is to run has to bring a registration with its checksum too, which its diff shows. Where that stands in one of the project's settings files, the report's comment names it at the merge (R93). Where it stands in the front matter of a skill or of a subagent, or in a script that a registration already runs, the comment does not.
- A reader of an update's diff compares the hook file and its registration at each event with the README at the release's commit, and reads a change of any other setting as no part of an update (R315, R352, T416).
- A file and a registration of two releases run nothing, where they could otherwise misread each other's store, and the comment says so (R202).
- Where Claude Code applies no change, as to a plugin that it copied, the check holds as DR-211 meant it.

## Alternatives

- A hook on Claude Code's event `ConfigChange` that blocks each change of a setting during a session. Three reviewers rated the risk the same with it as without it. In the trials, each save that Claude Code makes itself, as at a change of the model or an answer of "don't ask again", took the blocked settings in, and where the branch kept the block, its hooks then went on running after the session had gone back to its own branch. A skill in a folder below the top got past it. It would also hold back each ordinary change of a setting until a restart.
- No checksum, since a branch can register a command of its own anyway. That gives up what the list above says it does.
- Advice to review from another worktree, as DR-211 had it: a session that enters a worktree takes that worktree's settings.
- Comparing the bytes as they are, which stops capture with no flag wherever a checkout writes Windows line endings (T143).

## Consequences

- R88, R122 and R179 hold as they were but for R88's reason, which speaks now of a change of the file alone. R315 has the README compare the hook's registration at each event, and R348 and R352 are new.
- T59 is rated 6, and is accepted by the owner with T34, whose route by a checkout is as quick as its route by a session's start (DR-388).
- A hook file that changes alone stops capture until the file and its registration agree again, with no resume needed. The calls made meanwhile are recorded on the branch checked out then (T415).
- DR-022 (Adopters copy the hook file from a pinned commit), DR-197 (The capture step also comes as a Claude Code plugin, beside the hook file that adopters copy) and DR-216, whose command and checksum these are, hold as they stand, and so does DR-281, which cites DR-211 for the rule on CRLF. DR-081's rule holds too, though its context has a checkout take effect at `/clear` or a compaction, and it is at once, and its scope has the hook's checksum answer T59, and the checksum answers only the part of it that changes the hook file alone.

## Scope

This covers whether the registered command and the plugin's command run the capture step. How the command ends is DR-031 (The registered command ends in `; exit 0`), and what the comment says of a changed registration is DR-186.

## What reversing it would change

How hard it is to reverse: reversible with work. R88 and R179 would change with their scenarios, and so would R122, the command in the design's decisions 1 and 17, T59's and T143's answers, and tasks 2.3, 2.6 and 4.4. Since the command's form is part of the public surface, the change would be released as a new major version (DR-096).
