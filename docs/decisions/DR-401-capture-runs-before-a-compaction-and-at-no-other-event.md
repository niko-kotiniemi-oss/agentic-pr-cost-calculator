# DR-401: Capture reads the transcripts through hooks at nine events, one of them before a compaction, and at no other

- **Type:** architecture
- **Boundary:** incoming
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-10-17, 2026-11-02 and 2027-01-01
- **Requirements:** R7, R13, R44, R90, R148, R362
- **Threats:** T8, T14, T38, T40, T42, T421, T428
- **Replaces:** DR-172
- **Closed by:** none

## Context

Claude Code writes each session's transcript, with every call's model and usage, as JSON lines on the session's machine, and it runs hooks at set points of the session, each given the transcript's path. A cloud session's machine is thrown away when the session ends, and reading transcripts afterwards proved slow for a long pull request. DR-172 registered capture for eight events, and had the run at a session's start begin an interval and read nothing (DR-168).

Two questions came up since. Claude Code 2.1.335 and later also run hooks as a turn is interrupted (issue 170). And with a variable of the environment set, Claude Code removes what came before a compaction from the transcript of a long automated session, so that calls of a turn with no git command could be gone before any run read them, which the design-stage review of 2027-01-01 found. On that day the owner chose to leave the event of an interruption out for now, and to have capture run before a compaction.

A settings file that names an event which the person's Claude Code does not know costs them something: from 2.1.101 on, a warning at each start of a terminal session, and before that the whole file, its permission rules among it (A39).

## Decision

Capture is one script that Claude Code runs as a hook while the session runs, registered for `SessionStart`, `Stop`, `SubagentStop`, `StopFailure`, `PreCompact` and `SessionEnd`, and for `PreToolUse`, `PostToolUse` and `PostToolUseFailure` on Bash commands, and for no other event. Every run but a start run, the run at `SessionStart`, reads the session's transcript, and its subagents' transcripts, on from where the previous run stopped. A start run reads no transcript and prints nothing: it takes back and puts back what is due, as any run does, and, when it finds both switches on and no store whose version it does not know, begins the session's interval. Nothing depends on a start run.

Nothing runs at `Interrupt`. The next run does what one there would: it records the interrupted turn's calls, and takes back a ledger file that its command left staged.

The owner picked both: to leave the event of an interruption out for now and say so on the feature page, and to add the run before a compaction. What the run does there, as at any other event, and the rest of the registration are the change's or stand as DR-172 had them.

## Alternatives

- Registering `Interrupt` too: each person on an older Claude Code would get the warning at each start, for a gain that the next run brings anyway.
- Leaving the compaction out and saying so in the README: the comment of a long automated session could be far too low, with nothing in it to say so.
- The event after a compaction: what was removed is gone by then.
- Reading transcripts after the session through an API, which is slow and depends on access that a CI job does not have.
- Reading the transcript in a start run too, which would hold up Claude's first response for as long as the reading takes.

## Consequences

- The run before a compaction can hold it up for as long as the run's time budget, and a hook there could block it or add to its instructions, so it exits with success and prints nothing, as every run does (R13, T14).
- `PreCompact` came with Claude Code 1.0.48 and `StopFailure` with 2.1.78, so the new event asks for no later release than the others do.
- Each event of the registration is part of the public surface (R122), so adding one after the first release, `Interrupt` among them, takes a raised major number, and each adopter registers the hook anew.
- The hook runs inside the person's session, where a run that failed or took long could block a commit, send the agent back to work or hold the session up. The registered command always exits with success (DR-031), and each run stops at a time budget and leaves the rest for a later run (R90).
- Claude Code writes the transcript asynchronously, so a run reads only the lines that end in a line break (R44, T42). The call that runs the agent's last commit on a branch may not yet read as over when that commit's run reads the transcript, and it then reaches no pull request (T8).
- Capture sees only what the transcripts hold, so model calls that Claude Code makes for its own tools without recording them there are left out, and the comment and the README say so (T40).
- Where no start run comes, a session's interval begins at its first run that finds both switches on, and the calls before it are left out and flagged (DR-168 and DR-180; T38).
- The requirements and threats that DR-172 lists rest on this record, and R7, T8 and T14 change with it. The records that DR-172 names hold as they stand.

## Scope

This covers where and when capture reads usage, and when a session's first run comes. Which Bash commands start it is DR-030 (The Bash hooks run only for commands that run git), how its command ends is DR-031 (The registered command ends in `; exit 0`), delivering the script as a copied file is DR-022 (Adopters copy the hook file from a pinned commit), which calls the switches let through is DR-168, and that each hook's timeout stays below a minute is DR-395.

## What reversing it would change

How hard it is to reverse: reversible with work. R7, R13, R44, R90, R148 and R362 in `usage-capture` would change, with their scenarios, and so would the hook registration that tasks 2.3 and 4.4 document in the README. The events are part of the public surface, so the change would be a breaking one for adopters (DR-096). The design's decisions 1 and 6, the answers of the threats that this record lists, the capture flow in `docs/how-it-works.md`, the usage-capture feature page and tasks 2.1 and 2.3 would change too, and DR-030, DR-031, DR-128 and DR-130 would be revisited.
