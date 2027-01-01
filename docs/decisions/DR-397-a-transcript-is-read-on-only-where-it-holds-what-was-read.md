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

The owner picked on 2027-01-01 that a transcript is recognised by its session and its own name, whatever its folder, and read on, and that a run checks that the last line read still stands where it stood, and otherwise starts from the beginning, both as one rule. The design-stage review of that day showed what reading it again would do by itself: each call that runs had left out, for consent or as another repository's, would be judged anew, by what git and the switches say now (T420).

## Decision

A run knows a transcript by its session and its file's name, whatever folder holds it. It reads on from where the last run stopped only where the bytes right before that place are those that stood there then. Otherwise it reads the transcript from its start, and takes as decided what stands there up to the latest time that a line read before gave: a call with a line up to then gets no entry, flag or count, and neither does a line before the first later one that no run can read. So does each later run, since a second reading can take more runs than one. One call of those lines is not yet decided: the one that earlier runs had read and left as not over yet. Its id's hash stands in the store, so that it is recorded once it is over, and a call that waits without a stop reason is still recorded again from a line that gives one. A call that a run reads again in the usual way, because a later one may answer a line before it, is not decided again either. A transcript that is not there, or that the run cannot open, changes nothing that the store notes of it.

A subagent's transcript is looked for beside its session's, where that one is there, and, as the subagent finishes, also where the hook's input names it, since no page says that it moves with its session's. So a run that comes late, with the path that the session's transcript has left, reads nothing beside it. A run that opens its session's transcript notes its path for each ledger file staged for that session, so that a later session's run finds it.

That one rule serves both, and that no earlier call is decided again, are the change's: the page that the owner picked from said only that no call is counted twice.

## Alternatives

- Reading on from the same byte whatever the file holds: after a cut, a run would skip the next lines or start inside one.
- Leaving a transcript that changed alone from then on: every later call of the session would be lost.
- Taking as decided only what stands before the earliest line that a waiting call may answer, as the first draft did: where Claude uses two tools at once, that line stays behind, and the calls after it that had been left out were recorded, as a first review of 2027-01-01 showed.
- Passing over only the calls that the lines up to then show as over: the line that showed it can be the one that was cut off.
- Reading it from its start and recording what no run had recorded: what runs had left out on purpose could be recorded, and a flag raised on another branch.
- Looking for a moved transcript in every folder of Claude Code's: the hook's input names the new one, and a run reads no file that none names.

## Consequences

- A move costs nothing: the next run reads on in the new folder.
- After a cut, a call with a line dated no later than one that a run had read is passed over with no flag, though no run had read it. Where one process writes the transcript, there is none but the one that was not over, which the store names.
- After a cut, a line that no run can read and that stands before the first line with a later time is not counted, though it may be new: nothing tells it from one that was counted before. Counting it would say twice that a call is missing where one is, in every transcript that is read again, and this says too little only where such a line is the first that is written after a cut (T405, T420).
- Calls that Claude Code removes before any run reads them are gone. A run before each compaction keeps them from that (DR-401).
- On Windows, a file that a run has open cannot be moved, replaced or removed, so a run keeps a transcript open no longer than it reads it (T424). Another program can still write to it and shorten it meanwhile (A53).
- R165 still has a call placed by the line that it answers, and now also says that no call is decided again as runs read those lines again. DR-168, which rests on it, holds as it stands.

## Scope

This covers from where a run reads a transcript. What the store keeps for it is DR-396, and which lines count is DR-392 (A line that may have held a call, and gives no entry, counts as a refused call).

## What reversing it would change

How hard it is to reverse: reversible with work. R359 and R360 in `usage-capture` would go, with their scenarios, `read_before`, `latest_line`, `decided_to` and `not_over` from the store's format, and T420, T422 and T424 would be rated anew. R75's words on a subagent's transcript, the design's decisions 1 and 15 and the samples of a moved and a shortened transcript would change too.
