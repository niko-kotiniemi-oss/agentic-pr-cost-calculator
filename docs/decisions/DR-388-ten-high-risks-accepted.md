# DR-388: The owner accepts ten high risks that no further answer can lower

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-11-19 and 2027-01-01
- **Requirements:** R249
- **Threats:** T2, T7, T16, T32, T33, T34, T59, T61, T62, T128
- **Replaces:** DR-257
- **Closed by:** none

## Context

DR-257 recorded the nine high risks that the owner accepted on 2026-11-19. For T34, a session on a contributor's branch, it gave as the reason that the acceptance rests on no session ever starting on such a branch. A checkout during a running session does the same, at once (A25, DR-387), so that reason leaves out the quicker route, and T59, the same danger in an adopting repository, which was rated 3 on the strength of the hook file's checksum, is rated 6.

The owner was asked on a card of 2027-01-01: "Drop the block after all? Reviewers rate the risk the same with it as without it". The choice was "No block, accept the risk", whose line said: "Two high risks are recorded as accepted by you, for adopters and for this repository. The README tells adopters to read the diff first. Nothing warns someone who checks the branch out anyway." The card gave as its reason that the block adds weaknesses of its own (DR-387). Earlier that day the owner had written that the tool should create no vulnerabilities in its users' machines, settings or setup, and that, as a cost reporting tool, it should not bear the responsibility of how they use their AI agents otherwise.

## Decision

The owner accepts these ten high risks. Two are of 2027-01-01:

- T59, for adopters: checking out someone else's branch where a session runs can run that branch's commands. The owner's reason is that how people use their agents beyond the tool is not a cost reporting tool's to answer for.
- T34, for this repository: starting a session on someone else's branch, or checking it out where a session runs, can run that branch's commands. The card gave no reason of the owner's for this one. The risk rests on no session doing either with an outside contributor's branch, as `CLAUDE.md` says, since a branch controls what such a session loads.

Eight stand as the owner accepted them on 2026-11-19:

- T2, calls made from a session in this repository while it works on another are published here: the owner chose to tell a call's repository by its working directory alone (DR-199), and only the person working can avoid it.
- T7, a call counted from a partial line: in one shape of subagent transcript Claude Code writes no usage at a call's end, and the comment says that the cost is a lower bound.
- T16, a ledger file edited by hand: the ledger is self-reported and nothing that the report trusts signs it, so only a reviewer of the diff sees an edited count; the figure is an estimate, not a bill.
- T32, private data in this public repository: a private name that no pattern knows is seen only by its author or by the owner reading the diff.
- T33, text in the repository steering an agent: no check tells text that instructs from text that describes, so it rests on agents following `CLAUDE.md` and on the owner's merge.
- T61, a bug report that carries private data: an issue is public once it is posted, so it rests on the reporter heeding the form's warning.
- T62, a code-owner rule that invites a bypass: it rests on two settings that only the owner keeps, code-owner review off and no bypass actor on the default branch's ruleset.
- T128, calls made from a folder that holds the repository left out: the owner chose to leave such calls out and flag them with no count (DR-199, DR-200).

Each of the ten cites this record in its Acceptance and its Held by.

## Alternatives

- A small block with a warning, in this repository alone, which the same card offered, and which would have left both risks high and accepted.

## Consequences

- Each of the ten threats carries an acceptance that cites this record, and the check of R249 passes them.
- The changelog entry of each release names each of the ten while it stands (R251).
- DR-318 (The comment names the attributes that can hide the ledger, as git reads them from the repository alone) and DR-377 (A ledger file can hold its first line alone, to say that calls were left out or refused) rest on DR-257 for the acceptances of T16 and of T128, which stand here unchanged, so both hold as they are. DR-266, DR-333 and DR-369 leave the high risks of DR-257 to that record, and now find them here.
- A further answer found later for one of them replaces its acceptance, and a record that closes this one restates the acceptances that still hold.

## Scope

This covers the ten high risks named here. The others that the owner accepted stay as their own records give them: T232 in DR-266, T334 in DR-333, T393 in DR-371 and DR-372, T394 in DR-369, T413 in DR-386 and T40 in DR-389. What a high or critical risk needs is DR-255.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptances, and the check of R249 would fail on each threat until it had a further answer.
