# DR-399: A call with no stop reason is read from its last line once a later call or a hook says that it is over

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R42, R87, R95, R170, R356, R357
- **Threats:** T7, T8, T423
- **Replaces:** DR-032
- **Closed by:** none

## Context

A transcript does not always give a call's whole usage. In one shape of subagent transcript almost no call has a line that gives a stop reason, and such a call's lines give the usage of its start, with too few output tokens and server-side tool requests (T7). DR-032 had such a call read from its last line once a later call follows it or its agent has stopped.

It did not say what tells that a subagent has stopped where no run comes as it finishes, so that the last call of such a subagent was never read, and a ledger file staged for its command stayed until the session's end. The built-in subagent that fetches a web page never gets such a run (issue 168). Claude Code gives the run as Claude finishes responding the list of the session's background tasks, with a type for each, and the session's end says that nothing of the session's runs on. The owner picked on 2027-01-01 that such a call is recorded once no subagent can still be running, which is when Claude's turn ends and Claude Code's list of background work names none, or when the session ends.

## Decision

A call none of whose lines gives a stop reason is read from its last line once a later call follows it or its agent has stopped, and the comment then calls the token cost a lower bound. Capture counts such a call in the ledger, and the comment gives the count, rather than estimating what the line leaves out.

An agent has stopped at a run that comes as it finishes, before its conversation is compacted, as its turn ends in an API error or as its session ends. Claude Code compacts a conversation between two calls of its agent, and can then remove the last one's lines, so a run that left that call for later could leave it for good (DR-401). The input of a subagent's own compaction names the subagent, so such a run stops no other agent. A subagent has stopped too at a run as Claude finishes responding whose list of background tasks holds no task of another type than `shell`, `monitor`, `MCP task` and `cloud session`. Where the list is missing, or names any other type, the run takes no subagent for stopped. The same rule tells that a stopped agent's command is over, for taking its ledger file back, for which the file's note says which agent ran it.

A call that was recorded so and still waits is recorded again from a line that gives a stop reason, once a run reads one, for the worktree and the branch that it was recorded for.

When the last call of a subagent that no hook reports as finished is recorded is the owner's pick. That a list with a type that is not known tells nothing, that a compaction is a stop, that a command of a stopped agent is over by the same rule, and that a line read later takes the place of the first are the change's.

## Alternatives

- Waiting for a line that gives a stop reason, which never comes for such a call, so that the call would be left out (T7).
- Taking the answer to the tool call that started the subagent as its end, as issue 168 asked: most subagents run in the background, where that answer comes as they start.
- A list of the types that are agents, with every other one taken for none: a new kind of agent would be taken for none, and its last call read while it works.
- A time after which a silent subagent counts as stopped: a long tool call looks the same.

## Consequences

- The token cost stays short by what such calls' lines leave out, as DR-032 had it (T7, DR-388).
- A session's end by `/clear` or `/resume`, or a pause of a cloud machine, can leave a subagent at work. Its last call is then read from what its transcript holds, and what it does after that is read only by a later run that finds its transcript (T8).
- The list came with Claude Code 2.1.145. On an older one, such a call waits for the session's end. Before 2.1.311, the hook for a subagent's end could run while the subagent worked, so the README asks for that release or a later one (DR-404).
- The list speaks for one process. Where two run one session, one can take the other's subagent for stopped (T423).
- Claude Code has changed the label of a type before, so a renamed one makes calls wait until the session's end, and none is read early.
- DR-124 (What the price table does not price is named, never guessed) and DR-135 (A call with an unknown usage field is counted from the fields capture knows), which name DR-032 for such calls, hold as they stand. R42 and R95 stay, R87 takes the same rule, R170 lets the note name the agent, and T7 and T8 change with this record.

## Scope

This covers a call none of whose lines gives a stop reason, and when an agent counts as stopped. It does not cover calls refused for a malformed value or for final lines that disagree, or model calls that Claude Code makes for its own tools without writing them to the transcript.

## What reversing it would change

How hard it is to reverse: reversible with work. R42, R356 and R357 in `usage-capture` and R95's clause in `report-comment` would change, with their scenarios, and so would the ledger format, which holds the count, and is part of the public surface (DR-096). The design's decision 1, T7, T8 and T423, the feature pages of usage-capture and report-comment, and tasks 2.1 and 4.1 would change too.
