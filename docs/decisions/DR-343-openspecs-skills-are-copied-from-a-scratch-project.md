# DR-343: OpenSpec writes its skills into a scratch project, and CI compares plain copies of them

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25
- **Requirements:** R252, R333, R334
- **Threats:** T35, T351, T353, T354, T355, T356, T358, T359, T360
- **Replaces:** none
- **Closed by:** none

## Context

OpenSpec is pinned, and CI writes its skills again and fails when they differ from the ones that git tracks (DR-042), since a changed skill changes what the agents that load it do (T35). The script that did so had OpenSpec write the `openspec-*` skills in the repository itself.

From its second major version on, OpenSpec writes its skills to `.agents/skills/`, with a symbolic link to each in `.claude/skills/`, adds an eighth skill named `openspec`, which sends a request to the others and which a pattern of `openspec-*` misses, and writes the skills to the person's home folder, for every project of theirs, where nothing names the project as their place. Version 1.16.1 brings cross-spawn 7.0.6, for which `npm audit` lists three advisories, and 2.4.1 brings 7.1.2, for which it lists none, both read on 2026-12-25. The owner asked for the move to version 2 on 2026-12-25, and approved plain files rather than links that day.

## Decision

`scripts/verify-openspec.sh`, which CI runs on every push, has the pinned OpenSpec write its skills into an empty scratch project, copies them to `.claude/skills/` as plain files, and fails when the skill `openspec` or an `openspec-*` skill differs from what git tracks, or when OpenSpec writes a file that the script does not list.

## Alternatives

- The links as OpenSpec writes them: the rule against tracked links (R252) would need an exception for each of the eight, which also holds its target, since a link can point at any folder; the text that steers agents would lie in a folder that no check here reads; and in a clone whose git writes no links, as git on Windows can be set, each skill would be a small text file that holds a path, so that none would load.
- `openspec update` in the repository, as the script had it: from version 2 on it makes the links, and a file that it writes beside the skills lands in the working tree of whoever runs the check.
- The older version kept, with cross-spawn overridden: the three advisories would close, and the move would still have to be made for any later release.
- A pattern of `openspec*` for the skills' folders: a skill named `openspecs`, which no OpenSpec writes, would pass as one of its own.

## Consequences

- DR-042 still holds, and this record adds to it: OpenSpec stays pinned and locked, and CI still writes its skills again and compares them. What DR-042 says of how the script does so, that it empties each skill in the repository and has OpenSpec write it there, and that only a scratch folder for settings keeps a person's own apart, no longer describes it. R333 and R334 hold what it does.
- The files that others write, whose characters and line endings DR-274 and DR-275 hold, now include those of the skill `openspec`, and the list of visible characters gains the right single quotation mark, for Markdown alone, which the owner approved on 2026-12-25.
- The script gives each call of OpenSpec a home folder of its own and folders of its own for its settings, data and state, so that a person's own settings cannot change what it writes and it writes nothing among them; git keeps the person's settings.
- The script stops, and changes nothing, where a skill's folder is a link or holds a file that git does not track. It names the command that brings the plain files back.
- A new version of OpenSpec reaches the repository only as a pull request that the owner reviews (T35), and one that writes its skills otherwise, or writes another file beside them, fails the check until that pull request also carries what it writes, or the script's list.
- `openspec update` and `openspec init`, which the skill `openspec` names, turn the plain files into links when they are run by hand (T359), so the root `CLAUDE.md` says to refresh the skills by the script alone.
- An agent that reads its skills from `.agents/skills/` alone finds none here, and git tracks no such folder (R252, T353).

## Scope

This covers how the skills that OpenSpec generates are written, kept and compared. Which OpenSpec runs here, and that CI compares its skills, is DR-042 (OpenSpec is pinned and its skills are regenerated in CI), OpenSpec's telemetry is DR-071 (Development tools report nothing about how they are used), the vendored Superpowers is DR-041 (Superpowers is vendored and compared with upstream in CI), the override of a package that OpenSpec brings is DR-344 (An npm package's version is overridden only while the reason that a test gives holds), OpenSpec's configuration is DR-348 (OpenSpec's configuration holds only what a test lists), and how an update is refreshed is DR-332 (Renovate proposes no newer development Python, reads the lock through one manager, merges nothing on its own, and notes how an update of OpenSpec or Superpowers is refreshed).

## What reversing it would change

How hard it is to reverse: reversible. `scripts/verify-openspec.sh` would change with its tests, and so would R333 and R334, the patterns that name the files that others write, the answers of the threats above, the row on OpenSpec in `docs/how-it-works.md` and the root `CLAUDE.md`'s lines on the generated skills. OpenSpec is used only in development and is outside the public surface, so the change would not be a breaking one for adopters.
