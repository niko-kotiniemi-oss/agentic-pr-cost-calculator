# DR-377: A ledger file can hold its first line alone, to say that calls were left out or refused

- **Type:** technical
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-31
- **Requirements:** R81, R155, R157, R158, R305
- **Threats:** T31, T106, T115, T128, T404
- **Replaces:** none
- **Closed by:** none

## Context

Where a commit takes calls, its ledger file also says whether other calls were left out, and counts those that capture refused (DR-200). R81 staged no file where no call waited, so where every call of a pull request's work was left out, nothing said so, and the comment said that no agent usage was recorded. Two scenarios of R155 expected a file there all the same. A project's cloud thread, whose calls can all name the folder that holds its clones, is where this can happen, and the owner accepted on 2026-11-19 that such calls are left out because they are flagged (DR-257, T128).

## Decision

Where a commit would get a ledger file but no call waits for it, and a flag or a refused call is due there, the step stages a file that holds its first line alone, by the same rules as any other ledger file. Neither a flag nor a refused call makes the step commit before a push: each waits for the agent's next commit. The report reads such a file as any other, and the comment then says that calls were left out and that the figures are lower bounds.

The owner picked on 2026-12-31 that calls left out alone give such a file, over no such file and over a commit of the step's own. That a refused call alone gives one too, and that neither a flag nor a refused call makes the step commit before a push, are the change's. The review of the built format found the same day, after the owner had picked, that such a file can show that someone used Claude Code while their own capture was off, as the Consequences say.

## Alternatives

- No such file, with R155's two scenarios changed: fewer files, and nothing published where no call was recorded, but a reader takes a cost that is not known for no cost.
- A commit of the step's own before a push for a flag alone: a commit in the person's history that holds no usage.

## Consequences

- Some commits gain a file of about 140 bytes. In a public repository it shows that a person who opted in used Claude Code there, with no count, time or other fact about the calls left out. That holds for calls that were made while the person's own capture was off, too: where they turn it on again and commit, the commit publishes that calls were left out there (T106).
- A copy of such a file under another name counts its refused calls again, since it holds no entry by which the report could tell the copy. The count then says too many, never too few.
- DR-200 holds as it stands: a flag still goes to the next ledger file of its worktree and branch. DR-257's reason for accepting T128 now holds in every case that a commit reaches.

## Scope

This covers whether a ledger file may hold no entry. Which calls are flagged, and how, is DR-200 (A ledger file flags calls left out, with no count).

## What reversing it would change

How hard it is to reverse: reversible with work. R81 and the scenarios that name such a file would change, with the step and `docs/ledger-format.md`. Reports would go on reading the files that were written.
