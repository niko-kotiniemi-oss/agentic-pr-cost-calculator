# DR-397: A transcript is read on only where it still holds what was read

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R75, R165, R359, R360
- **Threats:** T8, T42, T108, T405, T420, T422, T424, T430
- **Replaces:** none
- **Closed by:** none

## Context

A run reads a transcript on from the byte where the last one stopped. Claude Code changes the file under it in three documented ways. It moves the transcript when the session enters or leaves a worktree or its directory changes (A1, issue 161). With a variable of the environment set, it removes from a long automated session's transcript what came before a compaction, and after an error in the middle of an answer it cuts the last line off (A37, issue 169). A run that read on regardless would start in the middle of a line, or past lines that were written since.

The owner chose on 2027-01-01 one rule for both issues: a transcript is known by its session and its own name, and read on only where it still is what was read. The design-stage review of that day showed what reading it again would do by itself: each call that runs had left out, for consent or as another repository's, would be judged anew, by what git and the switches say now (T420).

## Decision

A run knows a transcript by its session and its file's name, whatever folder holds it. It reads on from where the last run stopped only where the bytes right before that place are those that stood there then. Otherwise it reads the transcript from its start, and takes as decided what stands there up to the latest time that a line read before gave: a call with a line up to then gets no entry, flag or count, and neither does a line before the first later one that no run can read. So does each later run, since a second reading can take more runs than one. A call that a run reads again in the usual way, because a later one may answer a line before it, is not decided again either. A transcript that is not there changes nothing that the store notes of it.

A subagent's transcript is looked for beside its session's, and, as the subagent finishes, also where the hook's input names it, since no page says that it moves with its session's.

## Alternatives

- Reading on from the same byte whatever the file holds: after a cut, a run would skip the next lines or start inside one.
- Leaving a transcript that changed alone from then on: every later call of the session would be lost.
- Taking as decided only what stands before the earliest line that a waiting call may answer, as the first draft did: where Claude uses two tools at once, that line stays behind, and the calls after it that had been left out were recorded, as a first review of 2027-01-01 showed.
- Passing over only the calls that the lines up to then show as over: the line that showed it can be the one that was cut off.
- Reading it from its start and recording what no run had recorded: what runs had left out on purpose could be recorded, and a flag raised on another branch.
- Looking for a moved transcript in every folder of Claude Code's: the hook's input names the new one, and a run reads no file that none names.

## Consequences

- A move costs nothing: the next run reads on in the new folder.
- After a cut, a call with a line dated no later than one that a run had read is passed over with no flag, though no run had read it or it was not over yet. Where one process writes the transcript, none is: the line that is cut off is the last, and the call before it was over once that line was read.
- Calls that Claude Code removes before any run reads them are gone. A run before each compaction keeps them from that (DR-401).
- On Windows, a file that a run has open cannot be moved or cut, so a run keeps a transcript open no longer than it reads it (T424).
- R165 still has a call placed by the line that it answers, and now also says that no call is decided again as runs read those lines again. DR-168, which rests on it, holds as it stands.

## Scope

This covers from where a run reads a transcript. What the store keeps for it is DR-396, and which lines count is DR-392 (A line that may have held a call, and gives no entry, counts as a refused call).

## What reversing it would change

How hard it is to reverse: reversible with work. R359 and R360 in `usage-capture` would go, with their scenarios, `read_before`, `latest_line` and `decided_to` from the store's format, and T420, T422 and T424 would be rated anew. R75's words on a subagent's transcript, the design's decisions 1 and 15 and the samples of a moved and a shortened transcript would change too.
