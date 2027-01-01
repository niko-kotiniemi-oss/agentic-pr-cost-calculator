# DR-392: A line that may have held a call, and gives no entry, counts as a refused call

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R350, R355
- **Threats:** T39
- **Replaces:** none
- **Closed by:** none

## Context

The form of a transcript's lines is Claude Code's own and changes between its versions (A2). The owner approved on 2027-01-01 the design of the sample sessions with the rule that a line of a kind that capture does not know records nothing and hides no call. Claude Code writes several such kinds that hold no call, so the rule counted nothing for any of them.

The review before the merge showed what that leaves open. Where a later version writes a call's line under a new kind, that call is gone with nothing to say so, which is T39's harm and what DR-135 turned down for a usage field. The specs also did not say what becomes of a line that is no JSON object, or of an assistant's line whose message gives no id, while a line too long to read already counts as a refused call (R44).

## Decision

Capture reads a call from lines of the kind `assistant` alone, and passes over every other kind but `user`, whose lines a call answers. Each of these counts as one refused call and gives no entry:

- a call whose message id and usage a line of another kind gives, and which no assistant's line gives once the call is over, as when a later call follows it or its agent has stopped (R350);
- an assistant's line whose message is no object, or gives no id that is text (R355);
- a line that is no JSON object, or that Python's JSON reader refuses (R355).

The first two name a folder and a time, so each is refused as a call of that folder and time. One made in another repository, or outside the intervals when both switches were on, is left out without a count, as any other call is, since a count would tell how much was done there (DR-200). The third tells neither, so it goes the way of a line too long to read, into the session's next ledger file here (R44). A blank line counts nothing.

The other calls are recorded, but for one that answers a line which is no JSON object, or reaches the line that it answers only through one: nothing shows when that call was asked for (R144). A chain that passes through a line of another kind, or through an assistant's line without an id, is followed.

## Alternatives

- Count nothing for a line of an unknown kind, whatever it holds, as the first form of the rule had it: a call could vanish without a trace.
- Count such a line as soon as it is read: where the call's own line came later, the call would be counted as refused already, and would never be recorded.
- Count every line of an unknown kind: the lines that hold no call would be counted too, so the number would say nothing.
- Record a call from a line of any kind that gives a usage: what the other kinds mean is not known, so a summary or a repeat could be counted as a call.
- A list of the kinds that capture knows and passes over: it would have to follow Claude Code's versions, and the rule needs none.

## Consequences

- The comment's count of refused calls can hold a line that held no call, such as one that a fault of the disk cut, so it says what may be missing, not what is.
- The rule that the owner approved still holds in both its halves: a line of an unknown kind gives no entry, and hides no call.
- DR-135 holds as it stands, for a usage field in a line that capture reads.

## Scope

This covers a line that capture reads to its end and takes no call from. A last line still being written waits for the next run, and a line too long for a run is R44. A call whose values capture refuses, such as a count that is no whole number, was refused and counted before this record.

## What reversing it would change

How hard it is to reverse: reversible with work. R350 and R355 would change with their scenarios, and so would T39's answer, the samples of task 1.1 and task 2.1. The ledger's format stays as it is, since its count of refused calls is there already.
