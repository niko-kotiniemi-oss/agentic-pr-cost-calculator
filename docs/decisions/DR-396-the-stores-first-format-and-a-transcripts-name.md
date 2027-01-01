# DR-396: The store's first format names each field, and knows a transcript by its file's name

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R5, R11, R44, R55, R109, R149, R150, R151, R152, R153, R166, R170, R191, R192, R313, R359, R360, R363, R365, R368, R369
- **Threats:** T13, T44, T107, T109, T110, T112, T114, T314, T405, T410, T420
- **Replaces:** DR-382
- **Closed by:** none

## Context

Two copies of the capture step, of different releases, can share one store (DR-395), and each reads the other's notes as its own, so the store's fields are a format as the ledger's are. DR-382 gave its first version field by field. It knew a transcript by the hash of its path, and held that one that moves is read again from its start, at the cost of counting a line that cannot be read twice.

Claude Code itself moves a session's transcript, when the session enters or leaves a worktree or its directory changes, and it also shortens one (issues 161 and 169, DR-397). The owner picked on 2027-01-01 that a transcript is recognised by its session and its own name, whatever its folder, and that the store keeps a fingerprint of the last line read. An earlier release that takes a session over needs to know when the later one last ran (DR-395). No release has written a store yet, so its first version can still change.

## Decision

Version 1 of the store is as `docs/ledger-format.md` gives it, field by field, with each field's purpose and how long it is kept, and its schema is `docs/schemas/store-1.json`. What this record adds to DR-382's form:

- a session's transcripts are keyed by the hash of each file's name, in place of its path;
- each gives `read_before`, a hash of up to 4096 bytes right before the place where runs read on, `latest_line`, the latest time that a line gave, `decided_to`, what that time was when a run last read the transcript from its start again, and `not_over`, the hash of the id of the call that runs had read and left as not over yet;
- an interval gives the `release` whose runs keep it, and `unread`, when a run of another release first could not read the configuration file after that one's last run (R368, R369), and its `ended` is `clock` once a run has found its clock behind, since a call that is read later is placed in no such interval (R166), which `true` does not say;
- a session gives `release`, the release that it is left to, in place of the latest that ran there, or `false` while no run has begun an interval in it (R191), and `missed`, whether that one has missed one run or when it missed the second;
- the note of a staged file gives `agent`, the subagent that ran its command, since a turn's end stops the session's own agent and not every subagent (DR-399).

The rest is as DR-382 had it. The store holds `refused`, the refused calls due, with the hash of the call where a line gave one, the calls counted as refused in `taken`, and `commit` in the note of a staged file, for the step's own commit before a push, whose id the run notes before it moves the branch to it. The notes of a staged file and of a take-back give their time. A waiting call's entry, or a note's path, that is of another form costs that call or note alone, and any other departure from the form costs the whole store. A field that would be empty says so with `false`, or is left out, and `null` stands nowhere. The page gives the bytes that each hash is taken of, since two releases find each other's notes by it: a name is hashed in the bytes that the system gives for it, so that one that is no UTF-8 has a hash too, and in UTF-8 on Windows. The lock is `store.lock` in the store's folder, held by `flock` for the whole file where the system has it, and by `msvcrt.locking` on the first byte on Windows. A run that waited for the lock checks that the file that it locked is still the one in the folder, and otherwise starts again. On Windows, which removes no file that a run holds open, the run lets go of the lock first, and where another run has it open by then, that run removes it. A file system that keeps no modes, such as a Windows drive under the Windows Subsystem for Linux, is treated as Windows is.

The owner picked how a transcript is recognised, and that a fingerprint of the last line read says whether it still stands where it stood. That the hash is taken of up to 4096 bytes before the place, in place of that line, and every other field are the change's.

## Alternatives

- A transcript known by the hash of its first line, which moves with it: a transcript that Claude Code trims loses its first line, and the sessions branched from one share it.
- The last line read kept as a hash, as the page that the owner picked from put it: a line can be megabytes long, so the check would cost as much as the line at every run, while 4096 bytes always cost the same. A change further back than that, which leaves the bytes before the place as they were, is not seen, and then the lines behind the place are those that come next all the same.
- A note of the file's size and its time of change: both move at each line that is written, and neither tells that what was read is gone.
- The lock left where it is when the store is removed: the git common directory would keep a file of the tool's after an opt-out (DR-175).
- No store on a file system without modes: capture would record nothing there, to protect notes that lie as open as the repository around them.

## Consequences

- `read_before` is the one value in the store that is taken of a transcript's text, beside its ids and an entry's fields. Nothing can be read back from it, but whoever holds the transcript can tell that a run read it, and how far (T107, T109). It is kept on the person's machine alone, where capture needs it, and never published, so DR-173 (Capture keeps operational metadata on the person's machine only where it needs it, and never publishes it) and DR-178 (Capture keeps no transcript, and reprocessing transcripts is a change of its own) hold as they stand.
- Beside the plain values that DR-398 gives, the store holds a commit's id in plain, in the note of a staged file as in that of a take-back. It names no person and no work, and goes with its note.
- DR-176 holds as it stands on a file system that keeps modes. On one that does not, the store is as open as the git common directory, as the README says, and the check of its owner can say little too (T112).
- DR-175's window drops a refused call that is due as it drops a flag, an opt-out empties the store of it as of the rest (R109), and an upgrade keeps it (R55).
- Two sessions never share a transcript's key, since the store keeps transcripts under their session.
- A later field needs a new version of the store, which a release that does not know it leaves alone (DR-187).
- The requirements and threats that DR-382 lists rest on this record. R149 gives what the store holds of a session to R365, and R192's scenario on hashes names the file's name.

## Scope

This covers the store's form and its lock. What the store may keep at all is DR-173, when a transcript is read on is DR-397 (A transcript is read on only where it still holds what was read), and what a release does with another version is DR-187.

## What reversing it would change

How hard it is to reverse: reversible with work. The page, the schema and the capture step would change. Once a release has written version 1, a change is a new version of the store, which the surface manifest names (R122, R192).
