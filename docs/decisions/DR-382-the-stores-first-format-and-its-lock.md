# DR-382: The store's first format names each field, its lock and what a file system without modes gives

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible with work
- **Status:** closed
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R5, R11, R44, R55, R109, R149, R150, R151, R152, R153, R170, R192, R313
- **Threats:** T13, T44, T109, T110, T112, T114, T314, T405, T410
- **Replaces:** none
- **Closed by:** DR-396

## Context

Two copies of the capture step, of different releases, can share one store (DR-206), and each reads the other's notes as its own, so the store's fields are a format as the ledger's are. The threat reviews of 2026-12-31 found what the list of design decision 15 leaves out: the commit that the step makes before a push, without which no later run can take it back (R313); the refused calls that wait for a ledger file (R5, R41, R44); what keeps a refused call from being counted twice; and which kind of lock two releases must share, since two kinds of lock on one file do not exclude each other, as a trial of `flock` and `lockf` on Linux showed that day.

## Decision

Version 1 of the store is as `docs/ledger-format.md` gives it, field by field, with each field's purpose and how long it is kept, and its schema is `docs/schemas/store-1.json`. It gains `refused`, the refused calls due, with the hash of the call where a line gave one; the calls counted as refused in `taken`; and `commit` in the note of a staged file, for the step's own commit before a push. The notes of a staged file and of a take-back give the time at which they were made, which the retention window counts from. The run notes the id of its own commit before it moves the branch to it. A waiting call's entry, or a note's path, that is of another form costs that call or note alone, and any other departure from the form costs the whole store, as if it had been removed. A field that would be empty says so with `false`, or is left out, and `null` stands nowhere. The page gives the bytes that each hash is taken of, since two releases find each other's notes by it: a transcript's path keeps the separators that the hook gave it, and a name that is no UTF-8 its own bytes. The lock is `store.lock` in the store's folder, held by `flock` for the whole file where the system has it, and by `msvcrt.locking` on the first byte on Windows. A run that waited for the lock checks that the file that it locked is still the one in the folder, and otherwise starts again, since a run that empties the store removes the folder with the lock. On Windows, which removes no file that a run holds open, the run lets go of the lock first, and where another run has it open by then, that run removes it. A file system that keeps no modes, such as a Windows drive under the Windows Subsystem for Linux, is treated as Windows is: the run writes the store, and does not refuse it for its mode.

## Alternatives

- The lock left where it is when the store is removed: the git common directory would keep a file of the tool's after an opt-out (DR-175).
- No store on a file system without modes: capture would record nothing there, and say so at every run, to protect notes that lie as open as the repository around them.
- Transcripts known by something that moves with them, such as their first line: a transcript that a person moves is read again from its start, no call is recorded twice, and only a line too long to read in it could count again.

## Consequences

- Beside the plain values that DR-174 gives, the store holds a commit's id in plain, in the note of a staged file as it did in the note of a take-back. It names no person and no work, and goes with its note.
- DR-176 holds as it stands on a file system that keeps modes. On one that does not, the store is as open as the git common directory, as the README says.
- DR-175's window drops a refused call that is due as it drops a flag, an opt-out empties the store of it as of the rest (R109), and an upgrade keeps it (R55).
- On a file system that keeps no modes the check of the store's owner can say little too, since such a system can give every file one owner (T112).
- A later field needs a new version of the store, which a release that does not know it leaves alone (DR-187).

## Scope

This covers the store's form and its lock. What the store may keep at all is DR-173 (Capture keeps operational metadata on the person's machine only where it needs it, and never publishes it), and what a release does with another version is DR-187 (The store states its format's version, a later release upgrades an earlier one, and an unknown one is left alone).

## What reversing it would change

How hard it is to reverse: reversible with work. The page, the schema and the capture step would change. Once a release has written version 1, a change is a new version of the store, which the surface manifest names (R122, R192).
