# DR-395: Two copies of the capture step share the store, and an earlier release takes a session over once the later one has missed two runs

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R4, R108, R145, R181, R191, R192, R362, R363, R364, R368, R369
- **Threats:** T44, T112, T123, T130, T136, T415, T419, T425, T426, T429
- **Replaces:** DR-206
- **Closed by:** none

## Context

A repository that turns the tool on registers the hook file for everyone who works in it, and a person who has the plugin runs it in every session that loads it (DR-197), so a terminal session in such a repository runs both, at the same events, in parallel. A person who adds the plugin both ways runs one copy of it (A69). The two copies can be of different releases, and two releases that write the same version of the store can still differ in which keys of the configuration file they know or in which calls they record, so that each could undo the other's work. DR-206 had them share the store, and had an earlier release leave each session to a later one that has run in it, for good.

A session can also change copies as it runs: a checkout brings the branch's own hook file and registration (A25). Under DR-206 a session that started with a later release recorded nothing on any branch cut before the update, and one that tried the update's branch recorded nothing once it was back, with nothing to say so (T419, issue 171). The owner chose on 2027-01-01 that the older copy takes the session back once the newer one has missed two runs in a row.

The first draft of the rule counted every run of the earlier copy that stood aside, and took the session over at the next one once a minute had passed since the first. The design-stage review of that day showed that this takes sessions from a later copy that misses nothing: the hooks of one event run in parallel, and so do those of tool calls made at once, so a run that comes right after the later copy's own says nothing of it.

The second draft had every release carry on one interval of the session, so a release that could not read the configuration file had to note from when it could not, for whichever one took over. The full review of that day found three ways in which such a note goes wrong: with a third release, with a later copy that comes back before the session is handed over, and with one that can itself no longer read the file. Each of them lost calls, or recorded some that were made while the tool may have been off.

## Decision

Every copy of the capture step that runs in a session works through the same store of each repository, under its lock, so that each call is recorded once, by its message id, and a run before a command for which another run has staged a ledger file stages nothing more, so that each commit gets one ledger file at most. A run that finds the store at a version that it does not know leaves it, and the session's calls there, to the copy whose release wrote it (DR-187). Every release that writes a version of the store keeps its path, its lock and its fields, and makes its fingerprint the same way, so a change of any of them is a new version. A test holds the fingerprint of a fixed set of files to the hash recorded for each version, and the checks fail when a change alters the hash recorded for a version that a published release wrote, whatever the major number.

The store notes, for each session, the release whose copy it is left to: that of the latest run that began an interval or carried one on and found no later release noted, or the one that the session was handed to since. A run of an earlier release leaves the session to that copy: it reads no transcript, and records, stages, takes back and puts back nothing for it. It acts as any run does on what every release reads alike, which is the person's own capture turned off, another fingerprint, a clock that moved back, and the tool turned off by a configuration file that is valid to it or by none.

Each release keeps intervals of its own in a session, those that its runs found both switches on for, and a call is placed by any of them. A run begins, carries on and ends its own release's alone, but ends every open one where it finds what every release reads alike. So a release that takes a session over has an interval of its own by then, records only calls between two runs that both found the tool on, and a file that one release cannot read ends nothing of another's. An interval that a release begins where another's was open until the session's last run begins at that run, so that a checkout from one release's branch to another's leaves no call out. Where a run that could not read the configuration file came after it, the interval begins at its own run, since the tool may have been off in between.

Where no run can read the configuration file of a branch, the tool may be off there, and the release that left the session does not know. So a run that finds the file not valid to it notes its time in each open interval of another release that had no run for more than a minute, and that release's next run, where it comes more than a minute after that time, ends the interval where it stood and begins another (R369).

A run of an earlier release that begins or carries on an interval, as each does that finds both switches on and its clock not behind (R166), counts a missed run where it comes more than a minute after the last run of the later release's last interval. Once two are counted, the next that comes more than a minute after the second hands the session to the latest of the releases whose interval is open and had a run since the later one's last by more than a minute, by their numbers, whichever one's that run is, and that release's copy reads on from where the later one stopped. Each run of the later release that finds both switches on clears the count.

The minute is the time within which each run ends: every hook's timeout stays below it, and a release that writes the same version of the store is registered at least at every event of the earlier ones. Both are limits of the store's first version, which the surface manifest names and no later release of that version changes.

A release stages the waiting calls that another one recorded, each checked again by its own rules: a name that its own price table does not list becomes `unknown`, as it would in a call that it recorded itself (R77), and only an entry of another form is dropped.

The owner picked, on a page of 2027-01-01 that gave each question its options, that the older copy takes the session over once the newer one has missed two runs in a row. What counts as a missed run, the minute after the second, the intervals of each release and what a release notes that cannot read the file are the change's.

## Alternatives

- The earlier copy never taking the session back, as DR-206 had it: every session that outlives an update records nothing on the branches cut before it, and nobody is told.
- The earlier copy taking the session back at its first run without the later one: where both run side by side, their runs of one event come in any order, so the session would change hands at every event.
- Asking Claude Code which hooks are registered: no hook's input says so.
- Counting every run that stood aside, as the first draft did: it takes sessions from a later copy that runs at every event.
- The run that comes third taking the session for its own release, as the second draft did: with three releases, the earliest then takes sessions beside one in the middle, as a first review of 2027-01-01 showed.
- An earlier copy taking back what the later one staged, so that no ledger file follows a checkout to the older branch: two copies side by side would then each judge when a command is over, by rules that can differ.
- A new version of the store with each security fix of the capture step, so that no affected copy takes a session over: it would make each such fix a major release, which reaches the branches later, and every session that starts on a branch without it runs the affected copy all the same (T426).
- An interval that begins at another release's last run even where a run that could not read the file came since: it saves the calls between two events once such a key goes, and in random sessions of a model of the rule it also recorded more of the calls made where the file turned the tool off.
- One interval for all releases, as the second draft had it, with a note of when one of them could not read the file: each further release, and each way back, asks for a rule of its own, and the full review found three that were missing.
- The plugin, or the hook file, standing down where the other runs: neither can tell from what it is given.
- A store for each copy: one call would be recorded twice, and two ledger files staged for one commit.

## Consequences

- On a branch cut before an update, or after going back from one, the calls are recorded again after a few git commands or turns and a few minutes. With a run every 20 seconds, the session goes over more than 160 and at most 180 seconds after the later copy's last run. A commit made before that carries none of those calls, but for those in a ledger file that was still staged at the checkout (T10), and the next one on the branch checked out then carries them all, those made on another branch in between among them (T415, T419).
- Where the later release wrote a version of the store that the earlier one does not know, nothing changes: the earlier copy leaves that clone's store alone until the branch holds the update (R55).
- An earlier release that takes a session over records by its own rules: a model that only the later one's price table lists becomes `unknown`, in the calls that wait too, and a fault that the later one mends is back on that branch (T426).
- A release that lengthens a timeout to a minute or more, or drops an event, needs a new version of the store.
- Where a branch's file can be read by no release that runs there, and none of their runs there comes both more than a minute after the later release's last and more than a minute before its next, as when a session's only runs there are those of the two checkouts, its interval goes on, and the calls that the agent made there can be recorded, however long it stayed (T425).
- Where a run that could not read the file came last before the one at which the release that has the session, or takes it, begins an interval, the calls between the two are left out and flagged, even where another release's runs saw the tool on at both ends (T419).
- DR-187 (The store states its format's version, a later release upgrades an earlier one, and an unknown one is left alone), DR-197 (The capture step also comes as a Claude Code plugin, beside the hook file that adopters copy), DR-203 and DR-208, which name DR-206, hold as they stand: what they rest on is that two copies share one store.
- R181 stays as it was. R4, R108, R145, R191 and R192 change, and R362, R363, R364, R368 and R369 come with this record. T44, T112, T123, T130, T136, T415 and T419 change with it.

## Scope

This covers how copies of the capture step in one session share its record. What the store holds of it, field by field, is DR-396 (The store's first format names each field, and knows a transcript by its file's name), and the fingerprint is DR-169.

## What reversing it would change

How hard it is to reverse: reversible with work. R191, R363, R364, R368 and R369 in `usage-capture` would change with their scenarios, and so would the store's format, its schema, the design's decisions 1 and 17, the threats that this record lists, the README's words on an older branch (task 4.4) and the sample sessions with two releases. Once a release has written the first version of the store, a change of the two limits is a new version.
