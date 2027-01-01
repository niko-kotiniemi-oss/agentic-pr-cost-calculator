## Purpose

Keep the tool usable on the Python and git that adopters already have, raise the oldest supported Python and take major updates only on the owner's decision, and release it in versions whose numbers say what an adopter must do, each with a bill of materials.

Scenarios below that run the capture step follow the conventions that `usage-capture` states for its own scenarios.

## ADDED Requirements

### Requirement: The tool runs on the oldest supported Python and on every later release

The hook and the report SHALL run on Python 3.11, the oldest version this change supports, and on every later release, with the standard library only. CI SHALL run the tests on the oldest supported version and on the newest release, and a test SHALL fail where CI's matrix lacks either.

#### Scenario: The tests run on the oldest supported Python

- **WHEN** CI runs on a pull request
- **THEN** the tests run on Python 3.11 and on the newest Python release, and the `ci` check fails if either fails

#### Scenario: Code that needs a newer Python fails on the oldest

- **WHEN** a change uses a feature of the standard library or of the language that Python 3.11 lacks
- **THEN** CI fails on the oldest version's job, or ruff or mypy reports it

#### Scenario: A CI matrix without the newest release fails a test

- **WHEN** the CI matrix lacks the newest Python release
- **THEN** a test fails and names the CI matrix

### Requirement: Every copy of the oldest supported Python agrees with its one source

`requires-python` in `pyproject.toml` SHALL be the one source of the oldest supported version (see "The tool runs on the oldest supported Python and on every later release"): a test SHALL fail when any other copy of it disagrees, among them the versions that ruff and mypy check against, the CI matrix, `.python-version`, the bill of materials, the hook's own guard, and the documents that state it.

#### Scenario: Declared versions that disagree are reported

- **WHEN** a setting or a document names an oldest supported Python other than the one `requires-python` gives, or the CI matrix lacks the oldest version
- **THEN** a test fails and names the copy that differs

### Requirement: The oldest supported Python and major updates change only on the owner's decision

The oldest supported Python SHALL rise only when its version nears its end of life, or when a security fix needs a newer one, and the change SHALL be recorded as a decision with its reason. Dependency updates SHALL be proposed freely for minor and patch versions and for vulnerability fixes, and a major update SHALL wait for the owner's approval on Renovate's dependency dashboard.

#### Scenario: A major update waits for the owner

- **WHEN** Renovate finds a major update of a dependency or a pinned tool
- **THEN** it lists the update on the dependency dashboard and opens no pull request until the owner approves it there

#### Scenario: A minor or patch update is proposed

- **WHEN** Renovate finds a minor or patch update that has been out for the wait the configuration sets
- **THEN** it opens a pull request without waiting for approval

#### Scenario: An update whose release date Renovate does not know waits

- **WHEN** Renovate finds an update of a package from the Python Package Index or the npm registry that fixes no known vulnerability, and learns no date for its release, as when the index's JSON does not answer
- **THEN** it opens no pull request for the update, and moves no open one to it, until it learns the date and the wait has passed, or the owner asks for the update on the dependency dashboard

#### Scenario: A configuration that would propose an undated update fails CI

- **WHEN** Renovate's configuration holds no package rule that matches the data sources `pypi` and `npm` alone and sets `minimumReleaseAgeBehaviour` to `timestamp-required`, sets that key in any other place below its top level, or sets `internalChecksFilter`, whose default keeps back what waits, in any place
- **THEN** a test fails and names what is missing, or the setting by its path

#### Scenario: A vulnerability fix is not held back

- **WHEN** Renovate finds an update that fixes a known vulnerability, whatever its type
- **THEN** it opens a pull request without waiting for approval or for the release age

### Requirement: Releases are made from a tag that matches the version and the changelog

A release SHALL be made only by pushing a tag `vMAJOR.MINOR.PATCH` that names a commit in the default branch's first-parent history, and the release workflow SHALL check the tag's form before any other step, and SHALL refuse a tag whose version differs from that in `pyproject.toml` or in the plugin that the tag builds, or that has no entry in `CHANGELOG.md`. The release's own text SHALL name the tag and the commit in the workflow's fixed words, and SHALL carry the changelog entry after them.

#### Scenario: A tag that matches the version and the changelog is released

- **WHEN** a tag `v1.2.0` is pushed for a commit on the default branch whose `pyproject.toml` says `1.2.0` and whose changelog has an entry for `1.2.0`
- **THEN** a GitHub release `v1.2.0` is published that names the commit and carries the changelog entry

#### Scenario: A tag that does not match the version is refused

- **WHEN** a tag `v1.2.0` is pushed for a commit whose `pyproject.toml`, or the plugin that it builds, gives another version, or whose changelog has no entry for `1.2.0`
- **THEN** no release is published and the workflow says which of them disagrees

#### Scenario: A tag on a commit outside the default branch's first-parent history is refused

- **WHEN** a release tag names a commit that is not in the default branch's first-parent history, such as a commit from inside a merged pull request or one that only a fork holds
- **THEN** no release is published

#### Scenario: A tag that is not a semantic version stops the workflow first

- **WHEN** a pushed tag is not `v` followed by a semantic version, such as one holding shell characters
- **THEN** the workflow fails before any other step and publishes nothing

### Requirement: A release's guide was read for it, and its text names the gaps that adopters rely on

The release workflow SHALL refuse a tag whose guide, `docs/patterns.md`, does not say that its entries were last read for that tag's version, or gives a gap under Security, Privacy, Identity and credentials, or Supply chain and releases whose backlog item the tag's entry in `CHANGELOG.md` does not name, so that each release's guide was read for it and its text, which carries that entry, tells adopters of each such gap.

#### Scenario: A release whose guide was read for it, and whose changelog names its gaps, goes on

- **WHEN** a tag `v1.2.0` is pushed whose guide says that its entries were last read for release 1.2.0, and whose changelog entry for `1.2.0` names the backlog item of each gap that the guide gives under those concerns
- **THEN** the check of the guide passes, and the release goes on to its other checks

#### Scenario: A release whose guide was not read for it is refused

- **WHEN** a tag `v1.2.0` is pushed whose guide says that its entries were last read for another release, or for an assessment
- **THEN** no release is published, and the workflow says that the guide was not read for that release

#### Scenario: A release whose changelog leaves out a gap that adopters rely on is refused

- **WHEN** a tag's guide gives, under Security, Privacy, Identity and credentials, or Supply chain and releases, a gap whose backlog item the tag's changelog entry does not name
- **THEN** no release is published, and the workflow names the entry and the item

### Requirement: Versions are semantic, and their numbers say what an adopter must do

The version SHALL raise its major number for a change that existing adopters must act on, which is any change to the public surface (see "The public surface is kept in a manifest"). It SHALL raise its minor number for a change that adds behaviour without breaking any part of that surface, and its patch number for a fix alone. A changelog entry that lists a breaking change SHALL come with a raised major number and a `### Breaking` section.

#### Scenario: A breaking change raises the major version

- **WHEN** the changelog entry for a release lists a breaking change and the release does not raise the major number over the previous release
- **THEN** no release is published and the workflow says why

### Requirement: The public surface is kept in a manifest

The public surface SHALL be the hook file's path and registration, the plugin's name and hooks, each by event, matcher, condition and command form, not checksum; the marketplace's name, the opt-in's key, files, values and agents, the ledger's path, the ledger, store and comment block formats, schemas and limits, the activity types, the store's fingerprint, the configuration file, keys and values, the reusable workflow's path, inputs and permissions, and the Python and git floors, in a manifest.

#### Scenario: The surface manifest names the whole public surface

- **WHEN** the surface manifest in the repository is read
- **THEN** it names each part of the public surface

#### Scenario: The surface manifest names the hook's registration whole

- **WHEN** the surface manifest in the repository is read
- **THEN** it names each hook event, matcher and condition that the hook file's registration names, and its command's form

#### Scenario: The surface manifest names the plugin whole

- **WHEN** the surface manifest in the repository is read
- **THEN** it names the plugin's name, each hook event, matcher and condition that the plugin's hooks name, and their command's form, and the marketplace's name

#### Scenario: The surface manifest names the configuration's keys

- **WHEN** the surface manifest in the repository is read
- **THEN** it names each key that the configuration's format documents, and the values that each takes, and no other key or value of the configuration

#### Scenario: A configuration reader that differs from the manifest fails a test

- **WHEN** the configuration's reader takes as valid a key or a value that the surface manifest does not name, or refuses a key or a value of the configuration that the manifest names
- **THEN** a test fails

#### Scenario: The surface manifest names each agent that the opt-in records

- **WHEN** the surface manifest in the repository is read
- **THEN** it names each agent whose calls the release records under the opt-in, so that a release that adds one changes the public surface

#### Scenario: The surface manifest names each activity type

- **WHEN** the surface manifest in the repository is read
- **THEN** it names each activity type that the release gives a call, so that a release that adds one, whose lines an earlier report refuses, changes the public surface

#### Scenario: The surface manifest names what turns the opt-in on

- **WHEN** the surface manifest in the repository is read
- **THEN** it names the opt-in's key, each git configuration file that the release reads it from and each value that turns capture on, and a test fails when the release reads another

#### Scenario: The surface manifest names each format's schemas and limits

- **WHEN** the surface manifest in the repository is read
- **THEN** it names, for each version of the ledger's, the store's and the comment block's formats, the hash of each schema and each limit that no schema holds, such as the size bound and the retention window, and a test fails when one differs from what the format's page gives

#### Scenario: The surface manifest names how a program finds the report's block

- **WHEN** the surface manifest in the repository is read
- **THEN** it names the report's marker, the identity that the report's workflow posts as and the language of the block's fence, and a test fails when one differs from what the block's page gives or from what the report writes

### Requirement: The release workflow compares the surface manifest with the previous release's

The release workflow SHALL compare the surface manifest (see "The public surface is kept in a manifest") between the previous release's commit and the tag (see "Releases are made from a tag that matches the version and the changelog"). A release whose surface manifest changed SHALL come with a raised major number and a `### Breaking` section.

#### Scenario: A changed public surface needs a major version

- **WHEN** the surface manifest at the tag differs from the one at the previous release's commit, and the changelog entry has no `### Breaking` section or the major number does not rise
- **THEN** no release is published, and the workflow names what changed

### Requirement: Every release carries a software bill of materials

Each release SHALL carry a CycloneDX JSON software bill of materials, written by a standard-library Python script in this repository from the tagged tree, never a working tree. It SHALL name the tool, its version, commit and licence, the oldest supported Python from `requires-python`, the SHA-256 of the hook file and of the plugin's zip, each action the reusable workflow uses at its pinned commit, and the vendored and generated parts as development-only components with their source and licence.

#### Scenario: The bill of materials describes the release

- **WHEN** a release is published
- **THEN** a CycloneDX JSON file is attached that names the tool, the release's version and commit, the tool's licence by the expression that `pyproject.toml` gives, the oldest supported Python, the hook file's checksum, the plugin zip's checksum, each action the reusable workflow uses, and the development-only components

#### Scenario: The bill of materials is written from the tagged tree

- **WHEN** the bill of materials is written for a tag while the working tree holds a file that the tagged tree does not, and a hook file that differs from the tagged one
- **THEN** the bill of materials names nothing of that file and no path of the working tree, and gives the SHA-256 of the hook file as the tagged tree holds it

### Requirement: The hook file, the plugin and the bill of materials name the tool's licence alike

The lines right after the hook file's first line SHALL give `SPDX-License-Identifier:` with the licence expression that `pyproject.toml` gives, and the address of this repository's `LICENSE` at the tag of the release that the first line names, so that a copy of the file says on what terms it was given. The plugin's manifest and the bill of materials SHALL give the same expression.

#### Scenario: The hook file says on what terms it is given

- **WHEN** the hook file is read
- **THEN** the lines right after its first give `SPDX-License-Identifier:` with the licence expression that `pyproject.toml` gives, and the address of this repository's `LICENSE` at the tag of the release that the first line names

#### Scenario: The plugin's manifest and the bill of materials give the hook file's licence

- **WHEN** the plugin and the bill of materials that a commit builds are read
- **THEN** the manifest's licence and the bill's licence for the tool are the expression that the hook file gives

#### Scenario: A licence that the hook file does not follow fails CI

- **WHEN** a pull request changes the licence expression in `pyproject.toml`, and leaves the hook file's lines as they were
- **THEN** CI fails and names the file

### Requirement: A release is not published when its bill of materials is missing or fails a check

A release SHALL NOT be published when its bill of materials cannot be written, when its reusable workflow uses an action that the bill of materials does not list, when the hook file's or the plugin zip's checksum in it differs from the file's or the README's, or when the private-reference check (see "Pull request text carries no private reference" in `project-standards`) finds a match in it or in the release's text.

#### Scenario: An action missing from the bill of materials stops the release

- **WHEN** the reusable workflow uses an action that the bill of materials does not list, or the hook file's or the plugin zip's checksum in it differs from the file's or the README's
- **THEN** no release is published

#### Scenario: A release without a bill of materials is not published

- **WHEN** writing the bill of materials fails
- **THEN** no release is published

#### Scenario: A private reference in a release stops it

- **WHEN** the private-reference check finds a match in the bill of materials or in the release's text
- **THEN** no release is published

### Requirement: Each release carries the plugin as a zip that its tag rebuilds

Each release SHALL carry the plugin as a zip built from its tag's files alone, as git's objects hold them, holding only the plugin's manifest, its hooks, the capture step and the licence, stored uncompressed with every header field fixed, so that every build on any system gives the same bytes. CI SHALL fail when the zip built from a pull request's tree has another SHA-256 than the README there gives, and the release workflow SHALL publish no release whose zip does.

#### Scenario: The plugin's zip is the same on every build

- **WHEN** the plugin's zip is built twice from one tag, at different times, once on Linux and once on Windows from a clone whose files git wrote with CRLF line endings, as a `.git/info/attributes` that gives `eol=crlf` makes it write them, with different umasks
- **THEN** the two zips are the same, byte for byte

#### Scenario: A pull request that leaves the zip's checksum behind fails CI

- **WHEN** a pull request changes a file that the plugin's zip holds and leaves the SHA-256 that the README gives for the zip as it was
- **THEN** CI fails, and says that the zip built from the pull request's tree has another SHA-256 than the README gives

#### Scenario: A zip whose checksum differs from the README's stops the release

- **WHEN** the zip built from a tag has another SHA-256 than the README at the tag's commit gives
- **THEN** no release is published, and the workflow says that the two differ

#### Scenario: The zip holds only the plugin

- **WHEN** a release's zip is read
- **THEN** it holds the plugin's manifest, its hooks, the capture step and the licence, each stored uncompressed, and nothing else

### Requirement: The plugin declares nothing but its hooks

The plugin that a commit builds SHALL have a manifest that holds no key but its name, version, description, author, licence and repository, hooks that are all command hooks, and the hook file, byte for byte, as its capture step, whatever the marketplace's plugin folder holds. CI SHALL fail on a pull request whose tree builds a plugin where any of these does not hold, and the release workflow SHALL publish no release where any does not.

#### Scenario: A plugin that declares anything but its hooks fails CI and stops the release

- **WHEN** the plugin that a pull request's tree builds has a manifest that holds another key, such as `hooks`, `mcpServers`, `monitors` or `dependencies`, or a hooks file that holds a hook of another type than a command, such as an HTTP hook
- **THEN** CI fails and names the key or the hook, and no release is published from a tag where it holds

#### Scenario: A capture step in the plugin that differs from the hook file fails CI

- **WHEN** the capture step in the plugin that a pull request's tree builds differs from the hook file by any byte
- **THEN** CI fails, and no release is published from a tag where it differs

#### Scenario: A plugin that declares only the allowed keys and command hooks passes

- **WHEN** the plugin that a pull request's tree builds has a manifest that holds its name, version, description, author, licence and repository and no other key, hooks that are all command hooks, and the hook file, byte for byte, as its capture step
- **THEN** these checks pass, and do not stop a release from a tag where this holds

#### Scenario: A changed hook file is not compared with the marketplace's folder

- **WHEN** a pull request changes the hook file, while the marketplace's plugin folder holds an earlier release's plugin, whose capture step is the earlier hook file
- **THEN** the plugin that the pull request's tree builds, with the changed hook file as its capture step, passes these checks, and the marketplace's folder is compared only with its release

### Requirement: A release is published only once its files are attached and checked

The release workflow SHALL create each release as a draft, attach its plugin's zip and its bill of materials, download each attached file again and check its size and SHA-256 against the file that it built, and only then publish the release. It SHALL publish nothing when an attachment fails or differs.

#### Scenario: A release is published only after its files are checked

- **WHEN** the release workflow runs for a tag that passes every check
- **THEN** the release is created as a draft, takes the zip and the bill of materials, and is published only once each attached file, downloaded again, has the size and SHA-256 of the file that the workflow built

#### Scenario: A release whose attached file differs stays a draft

- **WHEN** attaching a file fails, or a file downloaded again from the draft has another size or SHA-256 than the file that the workflow built
- **THEN** the release stays a draft, the workflow fails and names the file, and nothing is published

### Requirement: The marketplace serves only a release's plugin

The folder that the root marketplace file names SHALL hold the plugin as a published release's tag builds it, with that release's version in its manifest. CI SHALL fail when, compared by path, mode and content, the folder differs from what that tag's own build script builds, holds anything but regular files, or gives a version that no published release, found by its tag's full name in the default branch's first-parent history, has, or a lower one than at the base.

#### Scenario: A marketplace folder that differs from its release fails CI

- **WHEN** the marketplace's plugin folder holds a file that the plugin built from its release's tag does not hold, lacks one that it holds, or holds one with other content or another mode
- **THEN** CI fails and names the file

#### Scenario: A marketplace folder is compared with what its tag's own build script builds

- **WHEN** a pull request changes the script that builds the plugin and the marketplace's plugin folder together, so that the changed script builds what the folder holds
- **THEN** CI builds the plugin with the build script at the release's tag, run with `python3 -I`, and fails because the folder differs from what that script builds

#### Scenario: A submodule or a link in the marketplace folder fails CI

- **WHEN** the marketplace's plugin folder holds a submodule, a symbolic link or anything else that is not a regular file
- **THEN** CI fails and names it

#### Scenario: A marketplace folder whose version no published release has fails CI

- **WHEN** the plugin's manifest in the marketplace's folder gives a version whose tag names no published release, as the tag of a release that the workflow refused does not, or that only a branch named like that tag gives
- **THEN** CI fails, and reads no ref by the version's short name

#### Scenario: A marketplace folder whose release's tag is off the default branch's first-parent history fails CI

- **WHEN** the plugin's manifest in the marketplace's folder gives a version that a published release has, and that release's tag, read by its full name, names a commit that is not in the default branch's first-parent history, such as one from inside a merged pull request
- **THEN** CI fails

#### Scenario: A marketplace folder that moves back to an earlier release fails CI

- **WHEN** a pull request changes the marketplace's plugin folder to an earlier published release's plugin than the one at its base
- **THEN** CI fails, and says that the version is lower than the base's

### Requirement: The root marketplace file names only the tool's plugin, and changes alone

The root marketplace file SHALL hold only the marketplace's name, its owner and one entry that gives the tool's plugin's name and its folder. CI SHALL fail when the file, parsed, holds any other key, value or entry, or when a pull request that adds, changes or removes the root marketplace file, or changes the folder that it names, changes anything else, and the release workflow SHALL refuse a tag whose root marketplace file lists any plugin but the tool's.

#### Scenario: The root marketplace file lists only the tool's plugin

- **WHEN** the root marketplace file lists a plugin other than the tool's, or lists the tool's from another folder than the marketplace's plugin folder
- **THEN** CI fails

#### Scenario: A root marketplace entry that declares anything else fails CI

- **WHEN** the root marketplace file's entry gives the plugin hooks, commands, agents, skills, MCP servers, `strict` or `defaultEnabled`, or the file holds any key or value that the expected file does not
- **THEN** CI fails and names the key

#### Scenario: A pull request that changes the marketplace and anything else fails CI

- **WHEN** a pull request adds, changes or removes the root marketplace file, or changes the plugin folder that it names, and also any other file, such as the script that builds the plugin, the check that compares the folder or a workflow
- **THEN** CI fails, and names the files beside the marketplace's that the pull request changes

#### Scenario: A release tag whose root marketplace file lists another plugin is refused

- **WHEN** a release's tag names a commit whose root marketplace file lists a plugin other than the tool's, as the file that loads the vendored Superpowers does
- **THEN** the release workflow publishes no release and says why

### Requirement: The capture step does nothing below its floors

The capture step SHALL check, before anything else, that it runs under Python 3.11 or later, and, before its first other git command, that git is 2.43 or later, the oldest git that CI tests. Below either floor it SHALL record nothing, stage nothing, print nothing and exit with success.

#### Scenario: An older Python is refused quietly

- **WHEN** the capture step starts under a Python older than 3.11
- **THEN** it records and stages nothing, prints nothing, and exits with success

#### Scenario: An older git is refused quietly

- **WHEN** the capture step finds a git older than 2.43
- **THEN** it records and stages nothing, prints nothing, and exits with success

### Requirement: A release is refused while a critical risk stands, and its text names its high risks

The release workflow SHALL refuse a tag while the threat model at the tag, or at the default branch's tip, gives a threat a critical risk with its answer in place, or a raw risk of 9 whose further answer is a plan (DR-255), or cannot be read, and SHALL refuse a tag whose `CHANGELOG.md` entry does not name, by ID and title in text that the roadmap's rule allows, each threat at the tag that is high with its answer in place and carries an acceptance, or a further answer that is a plan.

#### Scenario: A tag whose threat model holds a critical risk is refused

- **WHEN** a tag is pushed whose threat model gives a threat a risk of 9 with its answer in place
- **THEN** no release is published, and the workflow names the threat

#### Scenario: A critical risk that the default branch holds after the tag refuses the tag

- **WHEN** a tag is pushed whose own threat model holds no critical risk, while the default branch's tip gives a threat a risk of 9 with its answer in place
- **THEN** no release is published, and the workflow names the threat and the commit that holds it

#### Scenario: A critical raw risk answered further only on paper is refused

- **WHEN** a tag's threat model gives a threat a raw risk of 9 and a further answer that cites a backlog item, whatever else it cites
- **THEN** no release is published, and the workflow names the threat and the item

#### Scenario: A threat model that the check cannot read refuses the tag

- **WHEN** the threat model at the tag or at the default branch's tip is missing, is not a regular file, holds no threat, or gives a threat a rating that the check cannot read
- **THEN** no release is published, and the workflow names the commit and the threat or the file

#### Scenario: A release whose changelog leaves out a high risk is refused

- **WHEN** a tag's threat model gives a threat a risk of 6 with its answer in place and an acceptance, or a further answer that cites a backlog item, and the tag's changelog entry does not name the threat, or names it only by its ID, or only in text that the roadmap's rule forbids, such as an HTML comment
- **THEN** no release is published, and the workflow names the threat

#### Scenario: A release whose changelog names its high risks goes on

- **WHEN** a tag's threat model holds no critical risk, and its changelog entry names each high risk that carries an acceptance or a further answer that cites a backlog item, by its ID and its title
- **THEN** this check passes the tag, and the release goes on to its other checks

### Requirement: Renovate keeps the development Python at the oldest supported release

Renovate SHALL propose no update of `.python-version`, which keeps the development Python at the oldest supported release (see "Every copy of the oldest supported Python agrees with its one source"), by one package rule that matches the manager `pyenv` alone and turns its updates off, and nothing else in its configuration, at any depth, SHALL set `enabled`, `ignoreDeps` or `enabledManagers`, but the plain `pip_requirements` manager's own `enabled`, set to `false`. Tests SHALL fail otherwise.

#### Scenario: A configuration that would update `.python-version` fails CI

- **WHEN** Renovate's configuration holds no package rule that matches the manager `pyenv` and sets `enabled` to `false`
- **THEN** a test fails and says that Renovate would propose a newer Python for `.python-version`

#### Scenario: A rule that turns off more than `.python-version` fails CI

- **WHEN** a package rule that sets `enabled` to `false` matches another manager than `pyenv`, or matches by anything else, such as a package's name, a file or an update type
- **THEN** a test fails and names the rule

#### Scenario: Another setting that turns updates on or off fails CI

- **WHEN** anything else in Renovate's configuration, at any depth, sets `enabled`, as a second rule that turns updates off, a later package rule that turns `pyenv` on again or a manager's own `enabled` other than the plain `pip_requirements` manager's, set to `false`, does, or sets `ignoreDeps` or `enabledManagers`
- **THEN** a test fails and names the setting by its path

#### Scenario: The rule for `.python-version` alone passes

- **WHEN** the only setting of `enabled` in Renovate's configuration is a package rule that matches the manager `pyenv` alone and sets it to `false`
- **THEN** the test passes it

#### Scenario: The plain `pip_requirements` manager turned off passes

- **WHEN** beside that rule, the only setting of `enabled` in Renovate's configuration is the plain `pip_requirements` manager's own, set to `false`, which leaves the development lock to the `pip-compile` manager
- **THEN** the test passes it

### Requirement: Renovate skips only the paths that its test lists, with no `includePaths` or `allowedVersions`

Renovate's configuration SHALL set `ignorePaths` only at its top level, to the list that its test holds, and SHALL set `includePaths` and `allowedVersions` nowhere, at any depth, nor `packageFiles` or `ignoreNodeModules`, the older names that Renovate rewrites into `includePaths` and `ignorePaths`, since each sets the files that Renovate reads or the versions that it proposes, and an update that one keeps back never shows. Tests SHALL fail otherwise.

#### Scenario: An `includePaths`, an `allowedVersions` or another list of paths to skip fails CI

- **WHEN** Renovate's configuration sets `includePaths` or `allowedVersions` at any depth, as a package rule that caps a tool's versions does, or `packageFiles` or `ignoreNodeModules`, or sets `ignorePaths` anywhere but its top level, as in a manager's own settings, or holds at its top level no `ignorePaths`, or one other than the list that its test holds, such as one that adds `.github/**`
- **THEN** a test fails and names the setting by its path

#### Scenario: The list of paths that Renovate skips passes

- **WHEN** Renovate's configuration sets `ignorePaths` only at its top level, to the list that its test holds, and sets `includePaths`, `allowedVersions`, `packageFiles` and `ignoreNodeModules` nowhere
- **THEN** the test passes it

### Requirement: Renovate never merges on its own

Renovate's configuration SHALL set no key whose name begins with `automerge` to anything but `false`, at its top level or in any object within it, and SHALL extend, at any depth, no preset but those that its test lists, a preset written as one string included, since a preset that another repository serves can turn merging on later with no diff here, so that every update that it proposes waits for the owner's merge. Tests SHALL fail otherwise.

#### Scenario: A setting that would let Renovate merge fails CI

- **WHEN** Renovate's configuration sets a key whose name begins with `automerge` to anything but `false` at any depth, as `automerge` to `true` in a package rule, in `vulnerabilityAlerts` or in `lockFileMaintenance`, or `automergeMinor` to `true`, or extends, at any depth, a preset that its test does not list, such as `:automergeMinor`, one that another repository serves, or one written as a string
- **THEN** a test fails and names the setting or the preset

#### Scenario: A configuration that merges nothing passes

- **WHEN** no key of Renovate's configuration whose name begins with `automerge` is set to anything but `false`, and each preset that it extends is one that its test lists
- **THEN** the test passes it

### Requirement: An update of OpenSpec or Superpowers says how its files are refreshed

Renovate SHALL give each pull request that updates the pinned OpenSpec or the vendored Superpowers, by a package rule that matches its package by name and by nothing else, the note that the scenario gives, word for word, so that whoever reads it learns that the owner reads the update's diff, then its files refreshed on its branch from a working tree outside any agent session's folder, and that no agent session starts on the branch, or checks it out, before then. Tests SHALL fail otherwise.

#### Scenario: An update of OpenSpec or Superpowers without its note fails CI

- **WHEN** Renovate's configuration holds, for the package `@fission-ai/openspec` or `obra/superpowers`, no package rule that matches it by name, holds no other key but its description, and gives it, as the only text of `prBodyNotes`, the note "Before this merges, the owner reads this diff. Its generated or vendored files are then refreshed on this branch from a working tree outside any agent session's folder, by `scripts/verify-openspec.sh` for OpenSpec, which writes the generated skills again, or by `scripts/sync-superpowers.sh` for Superpowers, and the owner reads the refreshed diff before merging. Before the owner has read that refreshed diff, no agent session starts on this branch or checks it out where it works.", or Renovate's configuration sets a `prBodyTemplate` at any depth
- **THEN** a test fails and names each package that lacks it, or the template by its path

### Requirement: A daily check warns the owner when Renovate stops proposing updates

A workflow SHALL run every day and on demand, with a token that only reads, and SHALL fail, naming each finding, when a minor or patch release of a tool that `requirements-dev.in` or `package.json` pins or overrides is newer than its pin, more than 17 days old, Renovate's wait of 14 days and 3 days of grace, and proposed by no pull request of Renovate's in its major line, or when Renovate has done nothing for more than 5 days, or when it cannot read what it needs. Tests SHALL fail otherwise.

#### Scenario: An update that Renovate has not proposed in time fails the check

- **WHEN** a release of a pinned tool, or of a package that `package.json` overrides, with the same first number as its pin and a higher version, neither a pre-release nor withdrawn, was published more than 17 days before the check's time, and no pull request that `renovate[bot]` opened, open or closed, proposes that version, or a later one with the same first number, by a title that names the tool and the version
- **THEN** the run fails and names the tool, its pin, the version and the day that it was published

#### Scenario: An update inside its wait, a major update or one already proposed passes

- **WHEN** every newer release of a pinned tool was published 17 days or less before the check's time, has another first number, is a pre-release or withdrawn, or is the version, or older than the version, that a pull request of Renovate's proposes for the same first number
- **THEN** the check names no finding for that tool

#### Scenario: Five quiet days fail the check

- **WHEN** the newest time at which `renovate[bot]` opened a pull request, or authored the newest commit of one of its open pull requests, is more than 5 days, of 24 hours each, before the check's time, whatever anyone else has done on its pull requests or its dashboard since
- **THEN** the run fails and names that time

#### Scenario: A check that cannot read fails

- **WHEN** a request to the Python Package Index, the npm registry or GitHub fails, is redirected to another host or away from HTTPS, gives its next page on another host or away from HTTPS, or returns what the check cannot read, or a registry lists no release of the pinned version that the check can compare, or a pin is not one exact version of numbers, or `GITHUB_REPOSITORY` is not an owner and a name, or the check finds no pinned tool, no pull request of Renovate's or no open dependency dashboard that Renovate opened, or fails in any other way
- **THEN** the run fails and names what it could not read, and never passes; a registry that it could not read is named for its tool, and the other tools and the quiet days are still checked

#### Scenario: A check run as at another time reads only what existed then

- **WHEN** the check is given a day, which it reads as that day's start in UTC, and Renovate opened a pull request or authored a commit after that time
- **THEN** the check leaves that pull request and that commit out

#### Scenario: Text from a response never reaches the run's commands or summary

- **WHEN** a response holds a title, a version or any other text that is not a time, a version of numbers and dots, or a name that the pins give
- **THEN** none of it reaches the run's log or summary, and the day that a run started by hand is given reaches the script only through its environment

#### Scenario: The check's wait and its workflow agree with what is designed

- **WHEN** a package rule of Renovate's configuration sets a wait other than 14 days for minor or patch updates, or the workflow runs on no daily schedule, cannot be started by hand, runs on any other event, grants the workflow anything but `contents: read` or its job anything but `contents: read`, `pull-requests: read` and `issues: read`, gives its job no time limit of 15 minutes or less, or checks out the code keeping its credentials
- **THEN** a test fails and names the difference

### Requirement: Each security fix ships as a release with a security advisory

Each fix of a vulnerability in released code SHALL reach the default branch without a public pull request, through the temporary private fork of its repository security advisory, with an entry under `### Security` in the changelog that the owner writes, and SHALL ship in a release, after which the owner publishes the advisory, which SHALL name the affected releases and the commit that fixes it. The release workflow SHALL publish no release whose `### Security` entry names no advisory.

#### Scenario: A security line that names no advisory stops the release

- **WHEN** a tag's changelog entry holds an entry under `### Security` that names no `GHSA-` identifier
- **THEN** the release workflow publishes no release, and names the entry

#### Scenario: A security line that names its advisory passes

- **WHEN** each entry under `### Security` in a tag's changelog entry gives its advisory's identifier in full, in text that the release page shows, linked to this repository's advisory page
- **THEN** the release workflow's check of the security lines passes

### Requirement: A security entry names its advisory in full, and is checked before the tag

Each entry under `### Security` SHALL give, in text that the release page shows, its advisory's identifier in full, `GHSA-` and three groups of four lowercase letters or digits joined by `-`, linked to this repository's page of that advisory. The release workflow, and CI on each pull request that changes the changelog's `## [Unreleased]` section, SHALL fail and name the entry otherwise.

#### Scenario: A malformed advisory identifier stops the release and fails CI

- **WHEN** an entry under `### Security` gives `GHSA-TODO`, an identifier of another form, or an identifier linked to another repository's advisory page
- **THEN** the release workflow publishes no release and names the entry, and CI on a pull request that adds that entry under `## [Unreleased]` fails and names it

#### Scenario: An identifier only in a link's address stops the release

- **WHEN** an entry under `### Security` holds its advisory's identifier only in a link's address, while the link's text shows something else
- **THEN** the release workflow publishes no release, and names the entry

#### Scenario: A pull request that leaves the Unreleased section alone is not checked for it

- **WHEN** a pull request changes no line of the changelog's `## [Unreleased]` section
- **THEN** the check of the security entries passes on it

### Requirement: A version that a refused tag gave is never released

The changelog on the default branch SHALL keep, for each version whose tag the release workflow refused, a heading that gives that version and `[REFUSED]`, which the owner adds when the tag is deleted, and the release workflow SHALL publish no release of a version that the default branch's changelog marks so. The workflow SHALL say whether it refused a tag, and a run that fails without refusing one SHALL spend no version.

#### Scenario: A version that a refused tag gave is not released

- **WHEN** the default branch's changelog gives `## [1.2.0] [REFUSED]`, after the release workflow refused a tag `v1.2.0` that was then deleted, and a tag `v1.2.0` is pushed again
- **THEN** no release is published, and the workflow says that the version was refused before

#### Scenario: A run that failed without a refusal spends no version

- **WHEN** a run for a tag `v1.2.0` fails because its runner failed, without the workflow refusing the tag, and the tag is pushed again
- **THEN** the workflow checks the tag as it checks any other, and says nothing of a refusal
