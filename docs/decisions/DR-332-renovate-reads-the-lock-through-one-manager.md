# DR-332: Renovate proposes no newer development Python, reads the lock through one manager, merges nothing on its own, and notes how an update of OpenSpec or Superpowers is refreshed

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-11-19, 2026-11-20 and 2026-11-29
- **Requirements:** R259, R260, R261, R262, R324
- **Threats:** T28, T34, T35, T66, T231
- **Replaces:** DR-265
- **Closed by:** none

## Context

DR-265 decided what Renovate proposes and merges here, and how an update of OpenSpec or Superpowers is refreshed, for backlog item B-003. Its rule that nothing in Renovate's configuration sets `enabled` but the package rule for `pyenv` (R259) met the development lock of DR-328 when the build of the test tooling started. The lock, `requirements-dev.txt`, is written again by Renovate's `pip-compile` manager, which reads `requirements-dev.in` and takes the lock as its lock file, while Renovate's plain `pip_requirements` manager reads a file named as the lock is as plain requirements. A dry run of the extraction of Renovate 44.256.0 on this repository on 2026-11-29 showed both managers reading the lock, each with every package that the lock holds, so that an update could be proposed twice, once by a manager that edits the lock outside `uv pip compile`, which writes it for every Python and every system. Renovate's page on the `pip-compile` manager, read that day, says to turn off the managers that read its source files, so that they do not run twice, and gives `"pip_requirements": {"enabled": false}` as its example; with that setting, the same dry run showed the plain manager reading nothing and the `pip-compile` manager reading the same packages. On 2026-11-29 the owner approved the design that turns the plain manager off (design decision 27).

## Decision

Renovate's configuration has one package rule that matches the `pyenv` manager alone, which reads `.python-version`, and turns its updates off, and nothing else in it, at any depth, sets `enabled`, `ignoreDeps` or `enabledManagers`, the keys that turn updates on or off by name, but the plain `pip_requirements` manager's own `enabled`, set to `false`, which leaves the lock to the `pip-compile` manager (R259, R324), so that Renovate proposes no newer development Python while CI still tests the newest release beside the oldest. Nothing in it, at any depth, sets `includePaths` or `allowedVersions`, which narrow the files that Renovate reads and the versions that it proposes, or `packageFiles` or `ignoreNodeModules`, the older names that Renovate rewrites into `includePaths` and `ignorePaths`, and it sets `ignorePaths` only at its top level, to the list that its test holds, so that such a setting fails CI rather than resting on the owner's reading of the diff (R262). The configuration sets no key whose name begins with `automerge` to anything but `false`, at any depth, and extends, at any depth, no preset but those that its test lists, a preset written as one string included, since a preset that another repository serves can turn merging on later with no diff here, so that every update waits for the owner's merge (R260). A package rule that matches OpenSpec's npm package and Superpowers' repository by name, and by nothing else, gives each pull request that updates either a note: the owner reads its diff first; its generated or vendored files are then refreshed on its branch from a working tree outside any agent session's folder, and the owner reads the refreshed diff before merging; and no agent session starts on the branch before the owner has read its refreshed diff; nothing in the configuration sets a `prBodyTemplate`, which could leave the note out (R261). The root `CLAUDE.md` says that an agent refreshes such a branch's vendored or generated files only from a working tree outside its session's folder, so that the branch's context files and skills do not load into the session and its hooks do not run there, and that no session starts on the branch before the owner has read its diff as refreshed.

## Alternatives

- The plain `pip_requirements` manager left on: an update of a package in the lock could be proposed twice, and one of the two pull requests would edit the lock outside `uv pip compile`.
- A package rule that turns the plain manager off for the lock alone: Renovate would still read the lock as plain requirements, and the manager's own switch is the setting that Renovate's page on the `pip-compile` manager gives.
- The lock under a name that the plain manager does not read, such as `requirements-dev.lock`: records that the default branch holds name `requirements-dev.txt`, and the switch is one line.
- CI that refreshes the generated or vendored files and commits them to the update's branch: workflow tokens are read-only but for releases and the report's comment (DR-067), and a job that pushed would run the update's code with a token that can write.
- Renovate left to propose each newer Python, closed by hand: each would be a pull request that fails, which someone must read to close.
- A rule that turns off more, by a package's name, a file or an update type: it could silence updates that should come, which the test refuses.
- Merging left to the ruleset alone: the ruleset requires no approval, so an update set to merge itself would wait only for `ci`.
- A check of `enabled` in the package rules alone: a top-level `ignoreDeps` or `enabledManagers`, or a later rule that turns a manager on again, would get past it.
- Settings that narrow what Renovate proposes left to the owner's review of each diff of `renovate.json`, which R134 keeps visible: such a setting shows only in that diff, and the updates that it keeps back never show at all.
- A check of every setting that can hold back or narrow what Renovate proposes: Renovate has many more, such as its schedule, `minimumReleaseAge`, `rangeStrategy`, `dependencyDashboardApproval` and a package rule's `followTag`, `versioning` or `registryUrls`, which stay with the owner's review; the test holds the three that the owner named, and the older names that Renovate rewrites into two of them.
- A list of the presets that may not be extended: a preset that another repository serves can turn merging on later with no diff here, so the test lists those that may be.

## Consequences

- DR-265 is closed, and this record holds what it decided, with the plain manager's switch added. R259 allows that switch, with a scenario that passes it, and R260 to R262 are as they were; the answers of T28, T34, T35, T66 and T231 cite this record in its place, and so do the design, `docs/how-it-works.md`, the assumption that DR-265 relied on, `renovate.json` and the tests; records that name DR-265 keep their text.
- With the plain manager off, a requirements file that it alone would read, if one is added, gets no update from Renovate until the `pip-compile` manager's file patterns name it as a lock; the development lock is the only such file today.
- The `pip-compile` manager turns lock file maintenance on by its own default, as Renovate 44.256.0's source gives it, read on 2026-11-29, and the preset `config:best-practices` schedules that maintenance for early Monday mornings, so Renovate also proposes, each week, a pull request that writes the lock again by its header's command, which takes each package that the tools bring to its newest release at least 14 days old. It waits for the owner's merge, as every update does (R260).
- DR-145 still holds, and this record adds to it: a session starts on a dependency-update branch only once the owner has read its diff as refreshed, and the note repeats it on the pull request that the owner reads.
- The refresh runs the new version of OpenSpec or Superpowers with the credentials of whoever runs it, once the owner has read the update's diff and Renovate's wait has passed. The folder outside the session keeps the branch's context files, skills and hooks out of the session, not the new version from running (T66).
- DR-111 and DR-028 still hold: a major update waits for the owner's approval on the dependency dashboard, and minor and patch updates and vulnerability fixes are proposed as before.
- An update of OpenSpec or Superpowers is refreshed by running `scripts/verify-openspec.sh` or `scripts/sync-superpowers.sh` on its branch in a working tree outside any agent session's folder, and the refreshed files reach the pull request in a push that the owner reads before merging.
- A test reads Renovate's configuration for each of the three rules, the plain manager's switch and the list of paths that it skips, and fails on a file that gives a key twice, which Renovate refuses, so that no test reads a value that Renovate would not.
- A real need to narrow what Renovate proposes, such as holding back a tool whose later release drops Python 3.11, changes the test in the same diff as the configuration. Renovate's other settings that hold back or narrow what it proposes, such as its schedule, stay with the owner's review of the diff of `renovate.json` (T28), and so does what the preset `config:best-practices` brings, which Renovate expands as it runs, from presets that its own releases change (A30). A setting that widens what Renovate proposes, such as a package rule's `replacementName`, or `registryUrls` that name another registry, stays with that review too, and each update that it brings still arrives as a pull request that only the owner merges (R260, DR-080).

## Scope

This covers what Renovate proposes and merges, and how an update of OpenSpec or Superpowers is refreshed. How the lock is written and installed is DR-328 (The development lock is written for every supported Python and every system), when a session may start on a dependency-update branch is DR-145 (A session starts on a dependency-update branch only after the owner reviews its diff), and when the oldest supported Python rises is DR-134 (The oldest supported Python rises only near its end of life or for a security fix).

## What reversing it would change

How hard it is to reverse: reversible. The three rules, the plain manager's switch and the list of paths that Renovate skips are lines of `renovate.json`, held by R259 to R262 and R324 and their tests, beside a sentence of the root `CLAUDE.md`, and the answers of T28, T34, T35, T66 and T231 would change.
