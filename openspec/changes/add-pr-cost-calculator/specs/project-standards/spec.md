## Purpose

Hold the whole tool to the standards that make it safe to adopt: documentation that names everything it does and says how each feature is validated, connections only where that documentation says, rated threats, pull request text without private references, action pins that their repositories tagged, a record of each decision, kept so that each can be reversed on its own, the assumptions that the design rests on, a glossary of the words its documents use, specs that OpenSpec reads as they are written, and a golden set of figures that every version reproduces.

## ADDED Requirements

### Requirement: The documentation names everything the tool does

The repository SHALL keep a register of every requirement, with its kind, one page for each feature, and one page that explains the tool as a whole. That page SHALL name every credential and permission the tool uses, as a table per workflow and per job, every connection it makes to the outside world, with where to, by which protocol and why, and every flow, each drawn as a diagram. Tests SHALL fail when a flow has no diagram.

#### Scenario: A flow without a diagram fails CI

- **WHEN** a flow has no diagram
- **THEN** a test fails

### Requirement: The register matches the specs, and every requirement is on a feature page

Tests SHALL fail when the register (see "The documentation names everything the tool does") misses a requirement in the specs or names one they do not hold, and when a requirement belongs to no feature page.

#### Scenario: A requirement missing from the register fails CI

- **WHEN** a spec gains a requirement that the register does not list
- **THEN** a test fails and names the requirement

#### Scenario: A requirement without a feature fails CI

- **WHEN** a requirement belongs to no feature page
- **THEN** a test fails and names the requirement

### Requirement: Workflows are checked against the documented permissions, actions and images

Tests SHALL fail when a workflow, whether its file ends in `.yml` or `.yaml`, grants a permission in any job that the table of the page that explains the tool as a whole (see "The documentation names everything the tool does") does not give for that job, or the table gives one that the job is not granted, when a workflow grants a write permission or `write-all` at its top level, and when a workflow runs an action or a container or service image that the page does not name.

#### Scenario: An undocumented permission or action fails CI

- **WHEN** a job of any workflow is granted a permission that the page's table does not give for that job, or the table gives a job a permission it is not granted, or a workflow runs an action or an image that the page does not name
- **THEN** a test fails and names the workflow, the job and the permission, or the action or image

#### Scenario: A write permission granted to a whole workflow fails CI

- **WHEN** a workflow grants a write permission, or `write-all` as a string, in its top-level `permissions`, rather than to the one job that the page's table gives it to
- **THEN** a test fails and names the workflow and the permission

### Requirement: The tool connects only where its documentation says

The hook SHALL open no network connection. The report SHALL connect only to GitHub, over HTTPS, with the workflow's own `GITHUB_TOKEN`: to its REST API, at the address that the workflow's `GITHUB_API_URL` gives, and by git to the tool's own repository and the repository it reports on. Prices SHALL be read from the price table at the tool's own commit and never fetched.

#### Scenario: The hook opens no connection

- **WHEN** the hook runs, in any of its events
- **THEN** it opens no network connection

#### Scenario: The report connects only to GitHub

- **WHEN** the report runs
- **THEN** every connection it opens goes over HTTPS, to the host in `GITHUB_API_URL` or, by git, to the tool's own repository or the repository it reports on, and a connection anywhere else fails the test

#### Scenario: Prices are never fetched

- **WHEN** the report prices a pull request
- **THEN** it reads the price table from the tool's own commit and opens no connection for prices

### Requirement: Every threat is rated for impact and likelihood

Every threat in the threat model SHALL carry an impact and a likelihood, each from 1 to 3 with the level's name, and a risk that is their product, and the risk matrix SHALL place each threat in the one cell its ratings name, and the list below it SHALL name each threat whose risk is 6 or more, with that risk. The threat model SHALL be revisited by a review independent of the design's author before a change's design is approved, and by a review of what was built before its pull request merges.

#### Scenario: A threat without both ratings fails CI

- **WHEN** a threat lacks an impact or a likelihood, or carries a risk that is not their product
- **THEN** a test fails and names the threat

#### Scenario: A threat outside its matrix cell fails CI

- **WHEN** the risk matrix leaves a threat out, places it twice or in another cell than its ratings name, or names a threat that does not exist
- **THEN** a test fails and names the threat

#### Scenario: A threat with a risk of 6 or more that the list leaves out fails CI

- **WHEN** the list below the risk matrix leaves out a threat whose risk is 6 or more, names one twice, names a threat whose risk is lower or that does not exist, gives a threat another risk or title than its ratings and its heading give, or lists the threats out of the order of their numbers
- **THEN** a test fails and names the threat, or says that the list is out of order

### Requirement: Pull request text carries no private reference

CI SHALL check a pull request's title, body and branch name against the private patterns and name hashes of tracked files, and SHALL fail when one matches, as written or spelt as its scenarios give, naming the pattern and where and quoting none of the text, or when it reads no title. The base's own copy of the check SHALL run when a pull request to any branch is opened, edited, reopened or updated, read the text from the event's file alone, and share its patterns' module with the tests.

#### Scenario: A private reference spelt otherwise than a page shows it fails CI

- **WHEN** a pull request's text spells a private reference with a host in capitals, a sign escaped by its code or by Markdown, a whole tag of HTML's or a comment that holds text inside it, a character that no one sees, or a letter of another width
- **THEN** the check fails as it does for the reference as a page shows it

#### Scenario: A pull request body with a private reference fails CI

- **WHEN** a pull request's title or body holds a text that one of the private patterns or name hashes matches
- **THEN** the check fails, names the pattern, and quotes none of the text

#### Scenario: An edited body is checked again

- **WHEN** a pull request's body is edited to add such a text
- **THEN** the check runs again and fails

#### Scenario: A pull request's branch name with a private reference fails CI

- **WHEN** the name of the branch that a pull request merges holds a text that one of the private patterns or name hashes matches
- **THEN** the check fails, names the pattern and the branch name as where, and quotes none of the text

#### Scenario: A pull request to another branch has its text checked

- **WHEN** a pull request whose base is a branch other than the default branch is opened or edited
- **THEN** the base commit's check of its title, body and branch name runs

#### Scenario: A check of pull request text that reads no title fails

- **WHEN** the event's file is missing, is not JSON, or holds no pull request or no title
- **THEN** the check fails and says what it could not read

### Requirement: Every pinned action is a commit its repository tagged

Every action that a workflow uses SHALL come from a repository on the check's list and be pinned to a full commit, with a comment naming the full release tag of that repository, such as `v7.0.1`, that names it, peeled where annotated. CI SHALL fail on any other pin, such as a fork's commit, a comment naming another tag, a container image, a local action, a use it cannot read, or GitHub out of reach. On a pull request to the default branch, the base commit's copy of the check SHALL judge.

#### Scenario: An action pinned to an untagged commit fails CI

- **WHEN** a workflow pins an action to a commit that no tag of its repository names
- **THEN** CI fails and names the action and the pin

#### Scenario: A pin whose comment names another tag fails CI

- **WHEN** a workflow pins an action to a full commit, and the comment beside the pin names a tag that resolves to another commit, or to none
- **THEN** CI fails and names the action, the pin and the tag

#### Scenario: A pin whose comment names a moving major tag fails CI

- **WHEN** the comment beside a pin names a major tag, such as `v7`, that names the pinned commit today
- **THEN** CI fails, names the action and the pin, and asks for the full release tag

#### Scenario: A pin whose comment names an annotated release tag of its commit passes

- **WHEN** the comment beside a pin names a full release tag that is annotated, and that names the pinned commit once peeled
- **THEN** the check of that pin passes

#### Scenario: An action from a repository that the list does not name fails CI

- **WHEN** a workflow uses an action from a repository that the check's list does not name, such as one named like a listed one, or a pull request adds a repository to the list and uses it
- **THEN** CI fails, names the action and says that its repository is not on the list, which on a pull request to the default branch is the base's

#### Scenario: A pull request that only adds a repository to the list passes

- **WHEN** a pull request adds a repository to the check's list and no workflow uses it yet
- **THEN** the pin check and the tests pass

#### Scenario: A use or an image in a form that the check does not read fails

- **WHEN** a line of a workflow, outside a block scalar, is not a plain key with its value on its line, nor an item of a sequence, as where it gives a key in a flow mapping or a pair in a flow sequence, quoted, with an anchor, an alias or a tag, as an explicit key, or a value that runs on to the next line
- **THEN** the pin check fails, names the workflow and the line, and asks for each key plain, on a line of its own, with its value

#### Scenario: A use or an image on the line after its key fails the pin check

- **WHEN** a workflow gives a `uses`, a `container` or a `services` key a block scalar, such as `uses: >-` with the action on the next line
- **THEN** the pin check fails and names the workflow and the key's line

#### Scenario: A workflow line with a character beyond printable ASCII fails the pin check

- **WHEN** a line of a workflow, a comment or a line of a block scalar too, holds a character that is not printable ASCII, such as a lone carriage return or a line separator, at which one YAML reader ends the line and another does not
- **THEN** the pin check fails and names the workflow and the line

#### Scenario: The pin check passes no use that a YAML reader finds

- **WHEN** the tests give an unlisted action or an image in every combination of the spellings of its key, its colon, its value and its place that they hold, and PyYAML reads it as one
- **THEN** the pin check fails on it, and the test fails where PyYAML reads none of the combinations of a spelling

#### Scenario: A pin whose comment touches it fails CI

- **WHEN** a workflow gives a full commit with the `#` of its comment right after it, which YAML reads as part of the action's name
- **THEN** CI fails and says that the action is not pinned to a full commit

#### Scenario: A line made to stall the pin check fails in time

- **WHEN** a workflow holds a line that a pattern of the check could match in many ways, such as one of many commas or of many spaces after a `[`
- **THEN** the pin check reads it in less than a second and fails

#### Scenario: A workflow that git cannot read fails the pin check

- **WHEN** the check reads a commit whose tree names a workflow that git cannot give
- **THEN** the pin check fails and names the workflow, rather than read it as an empty one

#### Scenario: A local action fails the pin check

- **WHEN** a workflow uses an action or a reusable workflow from this repository's own folder
- **THEN** the pin check fails, names the workflow and the action, and says that its check is not built

#### Scenario: A pin whose path leaves its repository fails

- **WHEN** a workflow names an action of a listed repository by a path that holds `..` or `.`
- **THEN** the pin check fails, names the action and says that its path leaves its repository

#### Scenario: A container image fails the pin check

- **WHEN** a workflow gives a job a `container` or a `services` image, or uses a `docker://` action
- **THEN** CI fails, names the workflow and the image, and says that the check of images is not built

#### Scenario: A pin check that cannot reach GitHub fails

- **WHEN** reading a repository's tags fails or takes longer than the check allows
- **THEN** the check fails, says that GitHub could not be reached, and names the repository

#### Scenario: The pin check follows no git configuration

- **WHEN** a configuration that the environment, the person, the clone or a repository around the temporary folder gives git would send a read of a repository's tags elsewhere
- **THEN** the check reads the tags from GitHub alone

#### Scenario: A pin check that finds no action fails

- **WHEN** the workflows that the check reads use no action
- **THEN** it fails and says that it checked nothing

### Requirement: The commits since the base carry no private reference

The tests SHALL check the message, author, committer, paths and files of every commit beyond each base that the records' check uses, a file or path that a later commit removes and a path that only a merge brings among them, against the private patterns and name hashes, naming the commit and where and quoting none of the text. They SHALL fail when they read fewer messages than git lists, reading HEAD's message alone where HEAD is every base, and start from the head that CI names.

#### Scenario: A commit message with a private reference fails a test

- **WHEN** a commit beyond a base has a message that one of the private patterns or name hashes matches
- **THEN** a test fails, names the commit and its message as where, and quotes none of the text

#### Scenario: A file that a later commit removes is still read

- **WHEN** a commit beyond a base adds a file or a path that holds a private reference, and a later commit removes or changes it
- **THEN** a test fails and names the commit that added it

#### Scenario: A path that only a merge brings is read

- **WHEN** a merge commit beyond a base adds a path that holds a private reference, under a file that an earlier commit already holds
- **THEN** a test fails and names the merge commit, without printing the path

#### Scenario: A commit's author with a private reference fails a test

- **WHEN** the name or the email of a commit's author or committer holds a private reference
- **THEN** a test fails and names the commit and its author or committer as where

#### Scenario: A clone whose HEAD is every base reads HEAD's message

- **WHEN** HEAD is every base, as in a fresh clone of the default branch
- **THEN** the check reads HEAD's message alone, says so in what it reports having read, and passes where it holds no private reference

#### Scenario: Bases whose ranges overlap read each commit once

- **WHEN** one base lies beyond another, as for a pull request stacked on another
- **THEN** the test reads and names each commit that both ranges hold once

#### Scenario: A push to the default branch reads the pushed commits once

- **WHEN** one base is HEAD and another is the commit that a push replaced
- **THEN** the test reads each pushed commit once

#### Scenario: A check of the commits that reads fewer messages than git lists fails

- **WHEN** the commits that the test read hold fewer messages than git lists beyond the bases
- **THEN** the test fails and gives both counts

### Requirement: Each feature's page matches its spec

Each spec SHALL have one page in `docs/features/`, named for it, listed in the folder's index, that names every requirement it holds and no other and says how the feature is validated. Tests SHALL fail on a spec without a page, a page named for another spec or for one the register does not hold, a page that leaves out a requirement of its spec or names another, a page with a missing or empty section on validation, and an index that leaves out a page or links one that does not exist.

#### Scenario: A page out of step with its spec fails CI

- **WHEN** a feature page leaves out a requirement that its spec holds, or names one that another spec holds or that the register does not hold
- **THEN** a test fails and names the requirement

#### Scenario: A spec without its own page fails CI

- **WHEN** a spec has no feature page, its page is not named for it, or a page names a spec that the register does not hold
- **THEN** a test fails and names the spec

#### Scenario: A page that does not say how its feature is validated fails CI

- **WHEN** a feature page has no section saying how the feature is validated, or an empty one
- **THEN** a test fails and names the page

#### Scenario: A page missing from the index fails CI

- **WHEN** the feature index does not link a page, or links a page that does not exist
- **THEN** a test fails and names the page

### Requirement: Each proposal says how its outcome is validated

A change's proposal SHALL list every capability that the change's specs hold, and SHALL say how each is validated, in a row of its own in a section on how the outcome is validated. Tests SHALL fail when a proposal leaves out a capability that its change's specs hold, lists one that they do not hold, or gives one no row, or an empty one, in that section.

#### Scenario: A proposal out of step with its specs fails CI

- **WHEN** a change's proposal leaves out a capability that the change's specs hold, or lists one that they do not hold
- **THEN** a test fails and names the capability

#### Scenario: A capability without its validation fails CI

- **WHEN** a change's proposal gives one of its capabilities no row, or an empty one, in its section on how the outcome is validated
- **THEN** a test fails and names the capability

### Requirement: The tests of the specs' form read every spec that OpenSpec reads

Tests SHALL read as specs each `spec.md` in a folder at any depth below `openspec/specs/`, or below the `specs/` folder of each folder in `openspec/changes/` but `archive`, that no folder whose name starts with a dot holds, and SHALL fail when a file or a folder in `openspec/` outside `openspec/changes/archive/` is a symbolic link, which they never follow, or when a file is named `spec.md` in any case and is not one of those specs.

#### Scenario: A spec in a deeper folder is read

- **WHEN** a spec two folders below `openspec/specs/` or below a change's `specs/` folder, or in a change that has no proposal, holds a scenario with no THEN line
- **THEN** a test fails and names that spec

#### Scenario: A spec that the tests do not read fails CI

- **WHEN** a file named `spec.md` in any case stands in `openspec/`, outside `openspec/changes/archive/`, where the tests do not read it, as at the top of a `specs/` folder, in a change's own folder or in a folder whose name starts with a dot
- **THEN** a test fails and names the file

#### Scenario: A symbolic link among the specs fails CI

- **WHEN** a file or a folder in `openspec/`, outside `openspec/changes/archive/`, is a symbolic link
- **THEN** a test fails and names it, and no test reads what it points to

### Requirement: Each requirement's text keeps OpenSpec's form

Tests SHALL fail when a requirement that a spec they read gives under `## Requirements`, `## ADDED Requirements` or `## MODIFIED Requirements` has no scenario, or has text, between its heading and its first scenario, that holds neither SHALL nor MUST as a word, is longer than 500 characters, measured on its lines that are not blank, each trimmed and joined by line breaks, or holds a line that starts with a bold label and a colon, and when they read no requirement or no scenario.

#### Scenario: A requirement with no SHALL or MUST fails CI

- **WHEN** a requirement's text holds neither SHALL nor MUST as a word, as when it gives them in lower case or in its heading alone
- **THEN** a test fails and names the spec and the requirement

#### Scenario: A requirement longer than 500 characters fails CI

- **WHEN** a requirement's text is longer than 500 characters, whether a main spec gives it or a change adds or modifies it
- **THEN** a test fails and names the spec, the requirement and its length

#### Scenario: A requirement with no scenario fails CI

- **WHEN** a requirement that a main spec gives, or that a change adds or modifies, has no scenario
- **THEN** a test fails and names the spec and the requirement

#### Scenario: A label line in a requirement's text fails CI

- **WHEN** a requirement's text holds a line that starts with a bold label and a colon, such as `**Note**:`, which OpenSpec leaves out of the text when other lines remain
- **THEN** a test fails and names the spec, the requirement and the line

#### Scenario: A requirement that a change removes or renames is not read for its text

- **WHEN** a change removes a requirement, giving its heading with its reason and its migration and no scenario, or renames one
- **THEN** the test passes it

#### Scenario: A test that reads no requirement or no scenario fails

- **WHEN** the test finds no spec, or specs that give no requirement or no scenario
- **THEN** it fails and says what it did not read

### Requirement: Each scenario of the specs keeps OpenSpec's form

Tests SHALL fail when a scenario in a spec that they read holds other than one `- **WHEN**` line and then one `- **THEN**` line, each followed by any `- **AND**` lines, when it has the name of another scenario in that spec, and when a requirement's text holds a line that starts as a scenario's lines do.

#### Scenario: A scenario out of form fails CI

- **WHEN** a scenario has no `- **WHEN**` line or no `- **THEN**` line, gives one of them twice or its THEN first, or holds another line, such as a later scenario's heading made plain text or bold
- **THEN** a test fails and names the spec, the requirement, the scenario and the line

#### Scenario: A scenario that takes another's name fails CI

- **WHEN** two scenarios in one spec have the same name, under one requirement or under two
- **THEN** a test fails and names the spec and the name

#### Scenario: A scenario's line in a requirement's text fails CI

- **WHEN** a `- **WHEN**`, `- **THEN**` or `- **AND**` line stands in a requirement's text, as when its first scenario's heading is made plain text
- **THEN** a test fails and names the spec and the line

#### Scenario: A scenario with AND lines passes

- **WHEN** a scenario gives `- **AND**` lines after its WHEN line and after its THEN line
- **THEN** the test passes it

### Requirement: Each heading and line of the specs is read as GitHub shows it

Tests SHALL fail when a spec that they read gives text other than a title before its sections; a heading other than that title, the sections that OpenSpec reads, and `### Requirement:` and `#### Scenario:` headings with a name, the second under a requirement; another line that, after any spaces, tabs or list or quote markers, starts with `#` or three backticks or tildes, or holds only `=` or `-` signs and spaces or tabs; or a line before the first requirement of a section that gives their text.

#### Scenario: A heading out of form or out of place fails CI

- **WHEN** a requirement's or a scenario's heading is at another level, or lacks `Requirement:` or `Scenario:` or its name, a scenario's heading stands before any requirement, or a spec gives a title after its first section, a section that OpenSpec does not read or any other heading
- **THEN** a test fails and names the spec and the line

#### Scenario: A line that OpenSpec or GitHub alone reads as a fence or a heading fails CI

- **WHEN** a line, after any spaces, tabs or list or quote markers, starts with three backticks or three tildes, as a fence's opening line or a code span does, inside an HTML comment or not, starts with `#` and is not a heading in form, such as `###Requirement:` with no space or `- ### Requirement:` in a list item, or holds only `=` or `-` signs and spaces or tabs, with which GitHub makes the line above it a heading
- **THEN** a test fails and names the spec and the line

#### Scenario: A line before a section's first requirement fails CI

- **WHEN** a line stands before the first requirement of a section that gives their text, as when that requirement's heading is made plain text
- **THEN** a test fails and names the spec and the line

#### Scenario: A line before a spec's first section fails CI

- **WHEN** a line of text other than a title stands before a spec's first section, where GitHub shows it and OpenSpec reads no text
- **THEN** a test fails and names the spec and the line

#### Scenario: A spec in OpenSpec's own form passes

- **WHEN** a main spec opens with the title that archiving a change gives it, then `## Purpose` and `## Requirements`, and a change's spec gives the sections of OpenSpec's template
- **THEN** the test passes it

### Requirement: The specs hold only text that GitHub shows as it is

Tests SHALL fail when a spec that they read holds a character other than printable ASCII and line breaks, a run of backticks that no run as long closes on its line, or, outside inline code, a `<`, an `&`, a backslash, a `|`, a `](`, a `]:`, a `$` or a `~`, with which GitHub would show the spec otherwise than OpenSpec and agents read it.

#### Scenario: Text that GitHub would hide or show otherwise fails CI

- **WHEN** a spec holds a character other than printable ASCII and line breaks, such as a lone carriage return, a byte-order mark or a line separator, bytes that are not UTF-8, inline code that does not close on its line, or, outside inline code, an HTML comment, a character reference, an escaped character, a table, a link, a link reference definition, a mathematical expression or struck-through text
- **THEN** a test fails and names the spec, the line and what it holds

#### Scenario: Inline code may hold those marks

- **WHEN** a spec gives `<`, `&`, `|`, `](`, `]:`, `$`, `~` or a backslash inside inline code that closes on its line
- **THEN** the test passes it

### Requirement: CI checks that the tests read each spec as OpenSpec does

CI SHALL fail when the specs and changes that the tests of the specs' form read, or the requirements that they read from each, in order, each with its operation in a change, its name, its text and its scenarios' names and lines, differ from what the pinned OpenSpec CLI lists and shows for them, and when it compares none.

#### Scenario: A spec that the tests read otherwise than OpenSpec fails CI

- **WHEN** the pinned OpenSpec CLI lists a spec or a change that the tests do not read, or the other way round, or shows a requirement's operation, name, text or scenarios otherwise than the tests read them, as for a requirement that a fence hides from OpenSpec
- **THEN** CI fails and names the spec and the first difference

#### Scenario: A comparison of nothing fails CI

- **WHEN** the comparison finds no requirement to compare
- **THEN** CI fails and says so

#### Scenario: Readings that agree pass

- **WHEN** the tests and the pinned CLI read the same specs and changes, and the same requirements in each
- **THEN** the comparison passes

### Requirement: Each decision has a record of its own, in a fixed form

Each decision about what the tool is, how it works or how it is built SHALL have a record of its own in `docs/decisions/`, holding one choice and named for its number, and the records SHALL be numbered from DR-001 without a gap or a repeat. A record SHALL give its type, status, decider, requirements, threats, the records it replaces and the one that closed it, then its context, decision, alternatives, consequences, scope and what reversing it would change, each once, in that order, none empty.

#### Scenario: A record out of form fails CI

- **WHEN** a record is named or headed outside its form, lacks a field or a section, has one twice or out of order, leaves a section empty, or gives a field a value outside its form
- **THEN** a test fails and names the record

#### Scenario: A decider outside its three forms fails CI

- **WHEN** a record's "Decided by" gives anything but the owner with the dates of the decision, the change that made it, or that change with the dates on which the owner asked for what it decided
- **THEN** a test fails and names the record

#### Scenario: A record that names the owner and gives a part to the change fails CI

- **WHEN** the "Decided by" of a record numbered DR-374 or higher names the owner alone, and the record's text has "is", "are", "was" or "were" right before "the change's", in any case, over a line break or with emphasis
- **THEN** a test fails, names the record, and says to name the change, as the owner asked, or to give that part a record of its own where the owner has to be the decider, or to say it otherwise where the change has no part

#### Scenario: A link, a quotation or an identifier in the decider fails CI

- **WHEN** a record's "Decided by" gives one of its three forms with a link, a quotation or an identifier added to it
- **THEN** a test fails and names the record

#### Scenario: A gap or a repeat in the record numbers fails CI

- **WHEN** two records share a number, or a number between DR-001 and the highest has no record
- **THEN** a test fails and names the number

#### Scenario: A record numbered in other digits fails CI

- **WHEN** a record's file name writes its number in digits other than ASCII, or with a leading zero that padding to three does not need, or padded to fewer than three digits
- **THEN** a test fails and names the file

### Requirement: The index lists every record as the record has it

`docs/decisions/README.md` SHALL list every record once, in the order of their numbers, linking each and giving its title, type, status, decider, requirements and threats as the record gives them, and SHALL list nothing else, every line of its table, which runs to its first blank line, being a row in that form and no later line holding `|`.

#### Scenario: An index out of step with the records fails CI

- **WHEN** the index leaves a record out, lists one twice or out of order, lists one that does not exist, links a record to another file, gives a value that the record does not, holds a line in its table that is not a row in its form, or holds `|` on a line after its table
- **THEN** a test fails and names the record

### Requirement: A decision record names only what exists

Each requirement and threat that a record names SHALL be held or retired, each record, change, design decision and task that it names SHALL exist, and each date that it gives SHALL be a real one, no later than the day the tests run. A closed record SHALL name the record that closed it, which SHALL name it among those it replaces, no record SHALL name itself, and an accepted record SHALL NOT rest only on retired requirements.

#### Scenario: A record that names nothing fails CI

- **WHEN** a record names a requirement or a threat that is neither held nor retired, a record, a change or a task that does not exist, or a date that is not one or is later than the day the test runs
- **THEN** a test fails and names what it named

#### Scenario: A design decision or a task named without its change is looked for in every change

- **WHEN** a record names a design decision or a task by its number without naming its change
- **THEN** the test looks for it in every change, active or archived, passes when exactly one holds it, and fails and names it when none does or more than one does

#### Scenario: A closed record and its closer that do not name each other fail CI

- **WHEN** a closed record names no record that closed it, an accepted one names one, a record names itself, or a record and the one that it names as its closer, or as one it replaces, do not name each other
- **THEN** a test fails and names the records

#### Scenario: An accepted record that rests only on retired requirements fails CI

- **WHEN** every requirement that an accepted record cites is retired
- **THEN** a test fails and names the record

### Requirement: No document follows a closed record

Every record and design decision that a tracked file outside `vendor/` and `tests/`, or a context file, names, and every requirement, threat, change and task that a Markdown file there names, SHALL exist, a requirement or a threat as held or retired. A parenthesis right after a record's ID SHALL give that record's title, and only the records, their index, the changelog, archived changes and the mapping of B-022 SHALL name a closed record, since a closed record holds nothing.

#### Scenario: A mention of nothing fails CI

- **WHEN** a tracked file names a record or a design decision that does not exist, or a Markdown file names a requirement or a threat that is neither held nor retired, or a change or a task that does not exist
- **THEN** a test fails and names the file and what it named

#### Scenario: A pattern in a data file is not read as a mention

- **WHEN** a tracked file other than Markdown holds text in the form of a requirement's or a threat's ID, a change or a task, as a lock file's hashes can
- **THEN** the test does not resolve it

#### Scenario: A record named by another title fails CI

- **WHEN** a tracked file follows a record's ID with a parenthesis that does not give that record's title
- **THEN** a test fails and names the file, the record and its title

#### Scenario: A mention of a closed record fails CI

- **WHEN** a tracked file other than a record, the index, the changelog, an archived change or the mapping of B-022 names a closed record
- **THEN** a test fails and names the file and the record

#### Scenario: A context file under `tests/` is read

- **WHEN** `tests/CLAUDE.md` names a record that does not exist, or a closed one
- **THEN** a test fails and names the file and the record, while the other files under `tests/` stay unread

#### Scenario: The mapping of B-022 may name a closed record

- **WHEN** `docs/evidence/B-022-mapping.md` names a closed record in the text that it quotes
- **THEN** the test does not report it, and still reports a record that it names and that does not exist

### Requirement: A decision record holds plain text

A record and the index SHALL hold only printable ASCII characters and line breaks, with no `&`, backslash or `@`, no fenced block, no web address, no link reference definition, no `<` or `][` outside inline code and no link but from a record's ID to that record's file, and a record SHALL hold no `|` outside inline code and no line but its headings that starts with `#`, so that a reviewer reads what an agent reads.

#### Scenario: A record that hides text or links elsewhere fails CI

- **WHEN** a record or the index holds a character other than printable ASCII or a line break, `&`, a backslash, `@`, a fenced block, a web address, a link reference definition, `<` or `][` outside inline code, or a link but from a record's ID to that record's file, or a record holds `|` outside inline code or a line other than its headings that starts with `#`
- **THEN** a test fails and names the file

### Requirement: An accepted record changes only to be closed

Tests SHALL fail when a commit removes, renames or moves a record that the base commit holds, or changes it except to close it, by its status set to closed and its closer named, after which any line of text under its sections may become `[removed]`, or as the next two requirements allow. They SHALL compare git trees with where HEAD left the default branch and with any base commit that CI names, and SHALL fail when either cannot be found, or holds the records' folder with no record in it.

#### Scenario: A record removed, renamed or changed fails CI

- **WHEN** a commit removes, renames or moves a record that the base holds, puts a link or another mode in its place, or changes anything in it but what closing it allows
- **THEN** a test fails and names the record

#### Scenario: A record closed, or cleared once closed, passes

- **WHEN** a commit changes a record's status from accepted to closed and names its closer, or replaces lines of text under a closed record's sections with `[removed]`
- **THEN** the test passes

#### Scenario: A base that cannot be found fails CI

- **WHEN** the base commit that CI names is not a full commit ID or is not in the clone, or no merge base with the default branch can be found
- **THEN** a test fails, says which, and gives the command that fetches what is missing

#### Scenario: A base whose records' folder holds no record fails CI

- **WHEN** a base commit holds `docs/decisions/` and no file in it that the tests read as a record
- **THEN** a test fails and names the base

#### Scenario: A comparison whose bases hold no records' folder fails CI

- **WHEN** no base that the test compares with, neither where HEAD left the default branch nor a base commit that CI names, holds `docs/decisions/`
- **THEN** a test fails and says that no base holds the records' folder, rather than skipping
- **AND** when only the base commit that CI names holds `docs/decisions/`, the test compares with it and fails on a change to a record that it holds

#### Scenario: A tag never stands in for the default branch

- **WHEN** a tag carries the default branch's name
- **THEN** the test compares with the remote-tracking branch, or fails when the clone lacks it

#### Scenario: A pull request is compared with the default branch as well

- **WHEN** CI names a pull request's base commit
- **THEN** the test compares with it and with where HEAD left the default branch, and fails on a change to a record that either holds

#### Scenario: CI names the base for each event

- **WHEN** CI runs the tests for a pull request, for a change of its base, or for a push to the default branch
- **THEN** it clones the whole history and names the pull request's base commit, or the commit that the push replaced

### Requirement: A field added to every record leaves the rest of each record as it was

A commit MAY change the records that the base commit holds by adding to every one of them the lines of the fields Boundary and Reversibility that its copy lacks, each in its place, and nothing else, a record that it closes included. Tests SHALL fail when such a commit adds another field, adds them to some of those records and not to others, or changes any other line of a record beyond what closing it allows.

#### Scenario: A field added to every record passes

- **WHEN** a commit adds to each record that the base holds the lines of Boundary and Reversibility that its copy lacks, and changes nothing else in it, or only closes it as well
- **THEN** the test passes

#### Scenario: A field added together with another edit fails CI

- **WHEN** a commit adds such a field to a record that the base holds and also changes, adds or removes another line of it
- **THEN** a test fails and names the record

#### Scenario: A field that the form does not give fails CI

- **WHEN** a commit adds to a record that the base holds a line of a field other than Boundary and Reversibility, or a field line that the base's copy already has
- **THEN** a test fails and names the record

#### Scenario: A field added to some held records and not to others fails CI

- **WHEN** a commit adds Boundary and Reversibility to some of the records that the base holds and leaves others without them
- **THEN** a test fails and names a record left without them

### Requirement: A record number held twice is mended by renumbering the later record

When each base commit other than HEAD holds two records with one number, a commit MAY move the one that the base's first-parent history added later to the number after the base's highest, changing only its heading's number, and replace the old number with the new one, mention by mention, in the records that the same commit of that history added and in the Closed by of each record that it replaces. Tests SHALL fail on any other removal or renaming, and on a repeat that this cannot mend.

#### Scenario: The later of two records with one number renumbered passes

- **WHEN** the base holds two records with one number, and a commit moves the one that the base's first-parent history added later to the number after the base's highest, changing only its heading's number, and changes the other records added with it only by that number
- **THEN** the test passes

#### Scenario: The earlier of two records with one number renumbered fails CI

- **WHEN** the base holds two records with one number, and a commit moves the one that the base's first-parent history added earlier
- **THEN** a test fails and names the record

#### Scenario: A renumbering that changes more fails CI

- **WHEN** a commit moves the later record but changes its text beyond its heading's number, takes another number than the one after the base's highest, or changes a record added with it in another way
- **THEN** a test fails and names the record

#### Scenario: A record renumbered when no number is held twice fails CI

- **WHEN** the base holds no number twice and a commit moves a record that it holds to another number, or only a base that the pull request chose holds it twice
- **THEN** a test fails and names the record

#### Scenario: The later record renumbered, with each record that it closed naming it anew, passes

- **WHEN** the moved record replaces records that another merge added, and the commit changes only their Closed by from the old number to the new one
- **THEN** the test passes

#### Scenario: A mend merged to the default branch passes there

- **WHEN** a push to the default branch merges such a mend, so that HEAD, one of the bases, no longer holds the repeat
- **THEN** the test passes

#### Scenario: A repeat that renumbering cannot mend fails CI

- **WHEN** a base holds a number three times, two numbers twice each, or two records with one number that one commit of its first-parent history added
- **THEN** a test fails, names the records and says that the owner decides how to mend them

### Requirement: IDs that the default branch holds stay held or retired

Tests SHALL fail when a requirement, threat or assumption ID that the base commit's register, threat model or assumptions' index holds or retires is neither held nor retired at HEAD, so that no record or threat comes to cite another requirement, threat or assumption.

#### Scenario: An ID that vanishes fails CI

- **WHEN** a commit drops a requirement, a threat or an assumption, or a retired ID, that the base holds, without retiring it
- **THEN** a test fails and names the ID

### Requirement: A record and the threats it lists name each other

Each threat that an accepted record lists SHALL name that record among what holds its answer, so that the change that closes the record meets the threat, and when a threat names a record that the base commit does not hold among what holds its answer, that record SHALL list the threat among its threats, so that whoever wrote the record agreed that it holds the answer.

#### Scenario: A threat that leaves out a record listing it fails CI

- **WHEN** an accepted record lists a threat whose Held by line does not name it
- **THEN** a test fails and names the record and the threat

#### Scenario: A new record that leaves out a threat citing it fails CI

- **WHEN** a threat's answer is held by a record that the base does not hold, and the record does not list the threat
- **THEN** a test fails and names the threat and the record

#### Scenario: A threat's field that runs onto another line fails CI

- **WHEN** a line of a threat is not one of its fields, as when its Held by line runs onto a second line
- **THEN** a test fails and names the threat

### Requirement: A removed threat's ID is retired, never used again

The threat model SHALL number its threats from T1 in order, and a threat that a change removes SHALL keep its number out of use in the threat model's list of retired IDs, naming that change.

#### Scenario: A gap or a reused ID in the threats fails CI

- **WHEN** the threats skip a number that no retired ID explains, a retired ID is still a threat's, or a retired ID names no change or one that does not exist
- **THEN** a test fails

### Requirement: The records' folder holds only the records and their index

`docs/decisions/` SHALL hold only the records and their index, each a file of git's mode 100644 and not a link or an executable file, with no folder in it, and no file elsewhere SHALL be named as a record, so that every record is one that the checks read.

#### Scenario: A file out of place fails CI

- **WHEN** `docs/decisions/` holds a folder, a link, or a file that is neither a record nor the index, or a file elsewhere is named as a record
- **THEN** a test fails and names the file

#### Scenario: A record committed as executable fails CI

- **WHEN** HEAD's tree or the index gives a file in `docs/decisions/` a mode other than 100644
- **THEN** a test fails and names the file and its mode

### Requirement: No attribute hides the diff of a record, the README, a file that steers, the guide, the threat model, a change's tasks or what the marketplace serves, or changes the plugin's checkout

No attribute that the repository sets SHALL make git show as binary, or GitHub hide as generated, the diff of a record, the index, the README, a file that steers or a test that holds one, the guide, the threat model, a change's `tasks.md`, the root marketplace file or a file in the plugin folder that it names, so that whoever merges reads each change to them, nor make git's checkout of the hook file or of a file in that folder write more than other line endings.

#### Scenario: An attribute that hides a record's diff fails CI

- **WHEN** the repository's attributes give a record or the index `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides the marketplace's diff fails CI

- **WHEN** the repository's attributes give the root marketplace file, or a file in the plugin folder that it names, `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides the README's diff fails CI

- **WHEN** the repository's attributes give `README.md` `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides the guide's diff fails CI

- **WHEN** the repository's attributes give `docs/patterns.md` `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides the threat model's diff fails CI

- **WHEN** the repository's attributes give `docs/threat-model.md` `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides `CLAUDE.md`'s diff fails CI

- **WHEN** the repository's attributes give `CLAUDE.md` `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides a folder file's diff fails CI

- **WHEN** the repository's attributes give `docs/CLAUDE.md` or `tests/CLAUDE.md` `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides the diff of another file that steers fails CI

- **WHEN** the repository's attributes give `.claude/settings.json`, a file under `.claude/hooks/` or `.claude/skills/`, a workflow, `renovate.json`, `tests/test_context_files.py` or `tests/test_repository.py` `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that hides a change's tasks' diff fails CI

- **WHEN** the repository's attributes give a change's `tasks.md`, active or archived, `binary`, `diff` or `linguist-generated`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute that changes the plugin's checkout fails CI

- **WHEN** the repository's attributes give the hook file, or a file in the plugin folder that the root marketplace file names, `working-tree-encoding`, `ident` or `filter`, in any state
- **THEN** a test fails and names the file and the attribute

#### Scenario: A person's own attributes are not read

- **WHEN** a person's global attributes file gives the records such an attribute
- **THEN** the test does not read it

### Requirement: The assumptions the design rests on are written down

The repository SHALL keep the assumptions that the specs, design, threat model and records rest on, each with what rests on it, by ID, and what changes if it is wrong, and each fact with where it is relied on, its check, by a test, an observation, documentation, or not yet, with the task that will check it or why none will, and under `Handled by` any test of the tool's handling of it. A threat that rests on an assumption SHALL name it, and the assumption the threat. Tests SHALL fail otherwise.

#### Scenario: An assumption without its check fails CI

- **WHEN** an assumption names nothing that rests on it or does not say what changes if it is wrong, or one of its facts does not say where it is relied on or how it is checked, or names a task that is done as the one that will check it
- **THEN** a test fails and names the assumption

#### Scenario: An assumption that holds a field of another name fails CI

- **WHEN** an assumption's entry holds a line that is not one of its fields, `Rests on it`, `If it is wrong` and `Fact`, or of a fact's, `Relied on`, `Checked` and `Handled by`, such as one that says how to change what it assumes
- **THEN** a test fails and names the assumption

#### Scenario: A citation of nothing fails CI

- **WHEN** an assumption or one of its facts names a requirement, a threat, a record or a task that does not exist, or a test that is not collected or that a mark skips or expects to fail
- **THEN** a test fails and names the assumption and what it names

#### Scenario: An assumption that names what does not rest on it fails CI

- **WHEN** an assumption names a requirement, a threat or a record, in what changes if it is wrong or in a fact, that it does not name as resting on it, or names as resting on it one that none of its facts is relied on by
- **THEN** a test fails and names the assumption and what it names

#### Scenario: A subject without its page fails CI

- **WHEN** a subject that the design gives a page of its own, such as Claude Code or GitHub, has no page under `docs/assumptions/`
- **THEN** a test fails and names the page

#### Scenario: An assumption and a threat that do not name each other fail CI

- **WHEN** a threat names an assumption that does not name the threat, or an assumption names a threat that does not name the assumption
- **THEN** a test fails and names both

#### Scenario: A threat that names its assumptions in prose fails CI

- **WHEN** a threat's field `Assumptions` holds text that is not an assumption's ID
- **THEN** a test fails and names the threat

### Requirement: Each fact's check can be followed

A fact whose subject no test may reach, such as Claude Code or GitHub, SHALL NOT be checked by a test alone. An observation SHALL name the file under `tests/` that reproduces what was seen, the date, and the program, version and build it was seen on, and never whose work it was seen in. Documentation SHALL be linked by its address, as a vendor's page on a host or a file at a full commit of a GitHub repository that the test lists, with the date it was read. Tests SHALL fail otherwise.

#### Scenario: A fact that no test can reach, checked by a test alone, fails CI

- **WHEN** a fact whose subject no test may reach, such as Claude Code or GitHub, gives a test as its only check
- **THEN** a test fails and names the assumption and the fact

#### Scenario: An observation that cannot be followed fails CI

- **WHEN** a fact checked by observation names no file under `tests/` that exists and holds a test that no mark skips or expects to fail, gives no date or one later than the day the test runs, or does not name the program, the version that it prints and its build
- **THEN** a test fails and names the assumption and the fact

#### Scenario: A documented fact that links elsewhere fails CI

- **WHEN** a fact checked by documentation links anything but an `https` address of a page on a vendor's documentation host that the test lists, or of a file at a full commit of a GitHub repository that it lists by a path with no `.` or `..` segment, shows link text other than its address, or gives no date or one later than the day the test runs
- **THEN** a test fails and names the assumption and the link

#### Scenario: An assumption that names a private source fails CI

- **WHEN** a page of the assumptions, or a file that a fact names as reproducing what was seen, holds a path under a home folder or a session identifier
- **THEN** a test fails and names the file and the line, and quotes neither

### Requirement: The assumptions give no other web address

No page of the assumptions SHALL give a web address but in the check of a fact checked by documentation, so that a link that no check reads cannot lead an agent elsewhere. Tests SHALL fail otherwise.

#### Scenario: A web address outside a documented check fails CI

- **WHEN** a page of the assumptions holds a web address anywhere but in the check of a fact checked by documentation
- **THEN** a test fails and names the file and the line

### Requirement: The assumptions with the most at stake come first

The assumptions SHALL be listed by the highest impact among the threats that rest on them, then the least checked first, an assumption as checked as its least checked fact, from `not yet` through `documented` and `observed` to `tested`, then by the highest risk among those threats, with those that no threat rests on last. Each index line SHALL give that impact beside that risk. Tests SHALL fail when the order differs, or a line does not give both ratings as the threat model does.

#### Scenario: An assumption out of order fails CI

- **WHEN** a threat's rating or a fact's check changes, and an assumption no longer stands in the order that they give
- **THEN** a test fails and names the assumption

#### Scenario: An assumption behind a threat of higher impact comes first

- **WHEN** one assumption rests on a threat of impact 3 and likelihood 1, and another only on threats of lower impact and higher risk
- **THEN** the first stands before the second, or a test fails and names it

#### Scenario: An assumption is ranked by its least checked fact

- **WHEN** two assumptions rest on threats of the same highest impact and the same highest risk, the first with one fact checked `tested` and one `not yet`, the second with every fact checked `observed`
- **THEN** the first stands before the second, or a test fails and names it
- **AND** of two such assumptions whose least checked facts are `documented` and `observed`, the one with `documented` stands first, or a test fails and names it

#### Scenario: An index line without the impact fails CI

- **WHEN** a line of the assumptions' index gives an assumption's risk without the highest impact among the threats that rest on it, or gives a rating that differs from the threat model's
- **THEN** a test fails and names the assumption

### Requirement: The specs and pages use the glossary's words

The repository SHALL keep a glossary of each term's meaning and its words to avoid. Tests SHALL fail when a tracked Markdown file uses a word to avoid outside code, naming the file, the line and the term to use, and when they cannot read such a file whole, naming it. They SHALL NOT read decision records, archived changes, released changelog entries, vendored or generated files, or titles that an accepted record quotes, which keep their words, and SHALL fail when such a title leaves the specs.

#### Scenario: An avoided word fails CI

- **WHEN** a spec, a change's proposal, design or tasks, or another Markdown page that the repository tracks uses a word that the glossary says to avoid
- **THEN** a test fails and names the file, the line and the term to use

#### Scenario: A decision record keeps its words

- **WHEN** a decision record, an archived change, a released changelog entry, or a vendored or generated file uses a word that the glossary says to avoid
- **THEN** no test fails for it

#### Scenario: A word to avoid in code is left as written

- **WHEN** a tracked Markdown file gives a word that the glossary says to avoid inside inline code or a fenced code block
- **THEN** no test fails for it there, while the same word in the prose of that line fails

#### Scenario: A title that a record quotes keeps its words

- **WHEN** a requirement's or a scenario's title that an accepted record quotes is changed or removed in the specs
- **THEN** a test fails and names the record and the title

#### Scenario: A title that only a new record quotes is read

- **WHEN** a pull request adds a record whose status says accepted and that quotes a title holding a word to avoid
- **THEN** a test fails and names the file, the line and the term to use, since only the records that the default branch holds keep the titles that they quote

#### Scenario: A page that the test cannot read whole fails CI

- **WHEN** a tracked Markdown file that the test reads is a symbolic link, is not UTF-8, opens a fenced code block that never closes, or holds a line that GitHub reads in a fence or after it depending on whether a list item holds that fence
- **THEN** a test fails and names the file

#### Scenario: A page whose path is not UTF-8 fails CI

- **WHEN** git tracks a file that the test reads by its extension, and its path holds bytes that are not UTF-8
- **THEN** a test fails and names the file, rather than stopping on an error that names none

#### Scenario: A wording check that reads nothing fails CI

- **WHEN** the glossary gives no word to avoid, or the test finds no file to read
- **THEN** a test fails

### Requirement: Each term is defined once

Tests SHALL fail when a glossary row gives no meaning, when two rows give the same term or the same word to avoid, and when a word that the glossary says to avoid is found in one of its terms or is the plural of one.

#### Scenario: A glossary row without a meaning fails CI

- **WHEN** a glossary row gives a term and no meaning
- **THEN** a test fails and names the term

#### Scenario: A term defined twice fails CI

- **WHEN** two glossary rows give the same term or the same word to avoid, or a word to avoid is found in a term or is a term's plural
- **THEN** a test fails and names the word

### Requirement: Every version reproduces the golden set

The repository SHALL hold a golden set of synthetic sessions, each with the pull request it is reported for, a price table of its own, each call of its transcripts by message ID with its entry or the scenario that leaves it out, and the figures as the comment shows them, worked out by hand from the specs with the working beside each. Tests SHALL run each session in its own repository, and fail when capture or the report gives another entry or figure, or a figure does not follow from its working.

#### Scenario: A result that differs from the golden set fails CI

- **WHEN** the capture step writes an entry, or the comment that the report writes shows a figure, for a session in the golden set other than the one worked out by hand
- **THEN** a test fails and names the session and the entry or the figure

#### Scenario: A golden figure that its working does not give fails CI

- **WHEN** a hand-worked figure in the golden set does not follow from the working beside it
- **THEN** a test fails and names the session and the figure

#### Scenario: A golden call that no entry or cited scenario accounts for fails CI

- **WHEN** a golden session leaves a call of its transcripts unlisted, lists one with neither a hand-worked entry nor a scenario that leaves it out, or cites a scenario that does not exist
- **THEN** a test fails and names the session and the call

#### Scenario: A golden call listed by anything but its message ID fails CI

- **WHEN** a golden session lists a call of its transcripts by anything but its message ID, or by a message ID that its transcripts do not hold
- **THEN** a test fails and names the session and the call

#### Scenario: A golden pull request can hold ledger lines that no capture step wrote

- **WHEN** a golden session's pull request adds, removes, changes or restores ledger files, some of them holding lines that the capture step does not write
- **THEN** the test runs the report on it without the capture step, and fails when a figure, or a count that the comment gives of what the report did not count, differs from the hand-worked one

#### Scenario: A rule of the report that no golden session holds fails CI

- **WHEN** task 1.21 of `add-pr-cost-calculator` is ticked, and a threat under a heading of Boundary 3, whose Answer cites a requirement of `ledger`, `report-comment`, `ci-minutes` or `pricing`, cites no folder under `tests/golden/` in its Held by line
- **THEN** a test fails and names the threat

#### Scenario: The golden set leaves the clone that runs it alone

- **WHEN** the golden tests run from inside a clone of this repository whose tool is on, with the person running them opted in and a Claude Code session's calls waiting in its store
- **THEN** that clone's store, the entries of its index and its working tree are as they were before

#### Scenario: A version that does not reproduce the golden set is not released

- **WHEN** a release tag is pushed and a test of the golden set fails or is still marked as an expected failure
- **THEN** no release is published

### Requirement: A golden figure changes only with the spec that gives it

A pull request that changes an entry, a figure or a working that the golden set at its base holds SHALL either change a spec or change nothing outside the golden set, and when the latest release's tag holds that session, SHALL name the session in the changelog's unreleased section. Tests SHALL fail otherwise.

#### Scenario: A golden session changed beside other files without its spec fails CI

- **WHEN** a pull request changes an entry, a figure or a working of a session that the golden set at its base holds, and changes files outside the golden set but no spec
- **THEN** a test fails, names the session, and says that a golden figure changes with the spec that gives it or in a pull request of its own

#### Scenario: A golden session changed alone or with a spec passes

- **WHEN** a pull request changes a golden session and nothing else, or changes it together with a spec
- **THEN** no test fails for the change to the golden set

#### Scenario: A released golden figure changed without a changelog line fails CI

- **WHEN** a pull request changes or removes an entry or a figure of a golden session that the latest release's tag holds, and the changelog's unreleased section does not name the session
- **THEN** a test fails and names the session

### Requirement: The documentation says what stays published after an opt-out and what a hash does not hide

The README, the opt-in's feature page and the ledger's SHALL say that an opt-out or a removed ledger file or store leaves pushed ledger files in their branch's history, clones, forks and posted comments, and those not yet pushed for a push to publish, that a force-push does not remove what GitHub keeps for pull requests that referenced a commit, that a hashed id does not hide whose record it is, and that the counts tell sessions apart. The glossary SHALL list `anonymous` as a word to avoid.

#### Scenario: A page that calls an entry `anonymous` fails the wording test

- **WHEN** a spec or a page, in its prose, calls the ledger, a ledger file or an entry `anonymous`
- **THEN** the wording test fails, naming the file and the line

#### Scenario: The opt-in's pages say what stays published

- **WHEN** the README's section on the opt-in, the opt-in's feature page and the ledger's feature page are read
- **THEN** each says that an opt-out, a removed ledger file or a removed store leaves pushed ledger files in their branch's history, in clones, forks and posted comments, that a later push publishes those in commits not yet pushed, that a force-push does not remove what GitHub keeps for the pull requests that referenced them, that a hashed id does not hide whose record it is, and that the counts of the calls tell one session's from another's and show their order, though no time of day

### Requirement: The documentation says where an opt-in applies

The README and the opt-in's feature page SHALL say that one opt-in covers every repository that turns the tool on, those that adopt it later among them, with no notice in any of them, and with the plugin each one where the person's sessions work or commit, whether or not it registers the hook; that a repository's own setting that turns capture off holds only in that clone; and how a person turns capture off for a folder with git's own conditional includes, and where that stops.

#### Scenario: The opt-in's pages say where an opt-in applies

- **WHEN** the README's section on the opt-in and the opt-in's feature page are read
- **THEN** each says that one opt-in covers every repository that turns the tool on, later ones too, with no notice, and with the plugin each one where the person's sessions work or commit, whether or not it registers the hook, that a repository's own setting that turns capture off holds only in that clone, and how to turn capture off for a folder and where that stops: in a linked worktree there whose repository lies elsewhere, for a folder named through a symbolic link, and when the file that the include names is missing

### Requirement: The documentation says how capture covers a project's cloud threads

The README and the capture's feature page SHALL say that a project's cloud threads run capture only through the plugin, give the setup script's line, which opts in each session in that environment in every repository that turns the tool on, and say that calls from the folder that holds the clones are left out and flagged, that a call from a clone counts there whatever clone it works on, how to keep a session in a repository, and that a machine not resumed loses calls that no commit took.

#### Scenario: The pages say how a cloud thread is covered

- **WHEN** the README's section on cloud threads and the capture's feature page are read
- **THEN** each says that a project's cloud threads run capture only through the plugin, which is added in the project's settings and loads into the threads that start afterwards, gives the setup script's line and says that it opts in each session in that environment, in every repository that turns the tool on, says that calls made from the folder that holds the clones are left out and flagged, that a call made from one clone counts there whatever clone it works on, so that a project that holds a repository that turns the tool on should hold no repository whose work must stay private, says how to keep a session inside a repository, and that one `cd` into a clone does not keep it there, since Claude's current directory can go back to the thread's folder, and says that a machine that cannot be resumed loses the calls that no commit took

### Requirement: The documentation says how to turn capture off in a session that is running, and how to check it

The README SHALL say that removing the setup script's line, or using another environment, reaches only the sessions that start, or whose machines are rebuilt, afterwards; that `git config --global pr-cost.capture false` in a session turns capture off there, and the variables `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=pr-cost.capture` and `GIT_CONFIG_VALUE_0=false` on an environment from each session's next restore; what can undo each; and how to see a session's opt-in.

#### Scenario: The README says how to turn capture off in a running session

- **WHEN** the README's section on turning capture off is read
- **THEN** it says that removing the setup script's line, or using another environment, reaches only sessions that start, or whose machines are rebuilt, afterwards, gives `git config --global pr-cost.capture false` for a running session and the three `GIT_CONFIG_` variables for an environment, which each of its sessions reads at its next restore, says that the first holds until something writes the opt-in again, as the setup script does on a machine that is rebuilt and an organization's hook can at a session's start or resume, or after `/clear` or a compaction, and the variables unless a settings file that the session loads sets `GIT_CONFIG_COUNT` itself, says that the three are for an environment that sets no other `GIT_CONFIG_` variable and how one that does adds the pair, gives `git config --show-origin --get-all pr-cost.capture` to see each value of a session's opt-in and where it comes from, says that `git config --global --get pr-cost.capture` shows only the global file's value, gives `/hooks` to see the hooks that run, and says that a repository whose `.claude/settings.json` sets `remote.defaultEnvironmentId` chooses the environment of the cloud sessions that `claude --cloud` starts from its clone, over the person's own pick, which the person keeps with the same key in the clone's `.claude/settings.local.json`

### Requirement: The documentation says how an organization turns capture on for its members

The README SHALL say how an organization turns the plugin on for its members, with no `ref`, and puts the opt-in's line in a shared environment, which sessions it reaches, that sharing an environment shares its line, that a member cannot change it, how managed settings opt members in only in cloud sessions and what a hook without that limit leaves, that it tells members first and what is published, how a member sees and stops capture, and that Team and Enterprise plans have no Projects yet.

#### Scenario: The README says what an organization's option does

- **WHEN** the README's section on organizations is read
- **THEN** it says how an organization turns the plugin on for its members, registering this repository's marketplace with no `ref`, since a release's own tag holds the release before it, and puts the opt-in's line in a shared environment, which sessions each reaches, that a member who has not picked an environment uses the organization's default, that sharing an environment, or making it the default, shares the line in its setup script with every member who uses it and with a Claude Tag channel's sessions, so that an Owner takes their own line out first, that a member sees a shared environment read-only, so that an opt-out in a session there holds only until its machine is rebuilt and a member refuses the line for good only by working in an environment of their own, and keeps an agent that a later release adds out only by turning all capture off, since no opt-in leaves one agent out, that the organization's managed settings can also opt members in, with a hook that writes the opt-in only when `CLAUDE_CODE_REMOTE` is `true`, which it is in cloud sessions alone, and `git config --global --get pr-cost.capture` does not already give `true`, since the hook runs again after `/clear` and a compaction, and a write of the person's global configuration ends every interval, that a hook without the first condition writes the opt-in into a member's own git configuration on their own computer, where it stays after the hook goes and after they leave, and records each agent that later releases add, so that an organization that stops tells its members to turn capture off on each computer, that the organization tells its members first what is then published, and that its opt-in also records each agent that a later release adds, with no step of theirs, that a person's own line belongs in an environment of their own, how a member sees what turns capture on, with git's `--show-origin` and `/hooks`, and turns it off, and that Projects are not offered on Team or Enterprise plans yet

### Requirement: The documentation gives both ways to install the plugin, the zip first

The README SHALL give the release's zip first, with the command that checks its SHA-256 against the README at the release's commit, then this repository as a marketplace, saying when its updates arrive and that nothing needs accepting once one has synced, that a fixed release comes from its zip, since a release's tag holds an earlier plugin, that a zip follows no address, that a plugin loaded in place runs whatever its folder holds, and that a repository still copies the hook file.

#### Scenario: The README gives the zip first and the marketplace second

- **WHEN** the README's section on installing the plugin, and its section on adopting the tool, are read
- **THEN** the section on installing the plugin gives the release's zip first, with the command that checks its SHA-256, then the repository as a marketplace, on claude.ai or with Claude Code's command, says that a marketplace's update arrives when the person checks for updates, or by itself once they turn on syncing, with nothing to accept once it has synced, that a fixed release comes from its zip and not from a marketplace pinned to the release's tag, which holds an earlier release's plugin or none, since the marketplace's folder moves only after a release, that a zip follows no address, that the plugin is installed only from a release's zip or from this repository's GitHub address, since one loaded in place runs whatever its folder holds, and that a repository still copies the hook file, and the section on adopting the tool names the plugin and points to that section

### Requirement: The documentation says which release of the plugin runs, and what that changes

The README SHALL say that the release of the plugin that a session runs, not the repository's pinned report, writes that session's ledger files, what a later or an earlier plugin then does, as an earlier copy leaving a session or a store to a later one, that a repository keeps its pin current and a person keeps their plugin current, that one copy of a plugin's name runs its hooks, how to see which, and that a tag with no published release is not a version.

#### Scenario: The README says which release of the plugin runs

- **WHEN** the README's section on installing the plugin is read
- **THEN** it says that the plugin's release, not the repository's pinned report, writes the ledger files of the sessions that run it, what a later plugin's ledger files do to an earlier report and what an earlier plugin does beside a later copy or store, that a repository keeps its pin current and a person keeps their plugin current, that only one copy of a plugin's name runs its hooks, how to see which one in a terminal session and what a cloud session shows, and that a tag with no published release is not a version to pin or install

### Requirement: The documentation says where the plugin leaves a staged ledger file

The README SHALL say that a plugin run meets a repository only through the project directory, Claude's directory or a git command run there, and outside the repository that holds the project directory takes back another session's file only where its own session runs git, so that a ledger file that a refused commit staged in a repository that the session then leaves stays staged until a later run of that session meets it, or a session runs git there, and how to look for one and take it back.

#### Scenario: The README says how to find a ledger file left staged in a repository that a session left

- **WHEN** the README's section on installing the plugin is read
- **THEN** it says that a ledger file that a refused commit staged in a repository that the session then left stays staged until a later run of that session meets that repository, or a session runs git there, and how to look for one with `git status` and take it back

### Requirement: The README opens with a short start

The README SHALL open, after its first paragraph and its status, with a short start of at most 200 words outside code, with no HTML, that says how a repository turns the tool on, pinned to a published release, how a person opts in, also in a cloud environment only they use, and adds the plugin for a project's cloud threads, from a release's zip checked against its README or from this repository's marketplace, how an organization opts its members in, and how to stop, linking each step's detail.

#### Scenario: The README opens with its short start

- **WHEN** the README is read from its top
- **THEN** the first section after its first paragraph and its status is the short start, which holds no HTML and at most 200 words outside code, counted as the runs of letters or digits, with any apostrophe or hyphen inside them, that are left once its heading, its code blocks, its inline code and each link's brackets and target are taken out, and says how a repository turns the tool on, pinned to a published release, how a person opts in on each machine, that a cloud environment that only they use takes the same line in its setup script, that a project's cloud threads also need the plugin, added in the project's settings, from the latest release's zip after checking its checksum against that release's README, or from this repository's marketplace, named by its address, whose updates need no approval, that an organization tells its members, then turns the plugin on and opts them in, and how to stop, on each machine and in each running session, and in a setup script or with another environment, and that an organization that opted a person in can do so again, linking for each step the README's section that gives its detail

#### Scenario: A short start that grows, moves, holds HTML or links elsewhere fails a test

- **WHEN** the short start holds more than 200 words outside code, counted as the runs of letters or digits, with any apostrophe or hyphen inside them, that are left once its heading, its code blocks, its inline code and each link's brackets and target are taken out, a section comes before it, the `.github` folder holds a README, which GitHub shows on the repository's page in place of this one, it holds HTML, such as a `<details>` element, an HTML comment or any other element, or one of its links names anything but a heading of the README or this repository's latest release by its full address
- **THEN** a test fails and names what it found

#### Scenario: A command of the short start that the detail or the specs do not give fails a test

- **WHEN** a command in the short start's code is not given, as written, in the README's section that the short start links for that step, its opt-in's line in both the section on the opt-in and the section on cloud threads, its opt-in is not `git config --global pr-cost.capture true`, its way to stop is not `git config --global pr-cost.capture false`, or the marketplace's address that it gives is not the one that the section on installing the plugin gives
- **THEN** a test fails and names the command

### Requirement: The README's short start says what an opt-in records and publishes

Before any step that opts anyone in, the short start SHALL say that the tool records only opted-in people's sessions, that one opt-in covers every repository that turns the tool on and every agent, later ones too, that a call counts in the repository it is made from, whatever it works on, and that what a session spends is committed with its work, traceable to the person, published once pushed, even after an opt-out, and stays published, and SHALL tell an organization to tell its members first.

#### Scenario: The short start says what an opt-in records and publishes

- **WHEN** the README's short start is read as GitHub shows it
- **THEN** before any step that opts anyone in, it says that turning the tool on in a repository records only the sessions of people who are opted in, that one opt-in covers every repository that turns the tool on and every agent that the tool records, later ones too, that a call counts in the repository that it is made from, whatever repository it works on, that what a session spends is committed with its work and can be traced to the person, that pushing that work publishes it, even after an opt-out, and that it stays published, and its step for an organization says to tell its members before it opts them in

#### Scenario: A short start that leaves out what an opt-in publishes, or says it late, fails a test

- **WHEN** the README's short start, as GitHub shows it, leaves out that turning the tool on records only the sessions of people who are opted in, that one opt-in covers every repository that turns the tool on and every agent that the tool records, later ones too, that a call counts in the repository that it is made from, whatever repository it works on, that what a session spends is committed with its work and can be traced to the person, or that it is published when pushed, even after an opt-out, and stays published, gives one of these only after a step that opts anyone in, or tells an organization to tell its members only after it opts them in
- **THEN** a test fails and names what is missing or late

### Requirement: The README folds the detail that follows its short start

The README's sections on adopting the tool, on the opt-in, on installing the plugin, on a project's cloud threads, on organizations and on turning capture off SHALL follow its short start, each with its heading shown and its text folded until a reader opens it, so that the README shows first its short start and a list of what the detail covers, and the README SHALL hold only printable ASCII and line breaks, and no other text that GitHub hides.

#### Scenario: The detail is folded under headings that show

- **WHEN** the README is read as GitHub shows it
- **THEN** its sections on adopting the tool, on the opt-in, on installing the plugin, on a project's cloud threads, on organizations and on turning capture off come after the short start, each heading shows, and the text of each section is inside a `<details>` element that stays closed until a reader opens it

#### Scenario: A section of detail that shows its text, or text that GitHub hides, fails a test

- **WHEN** one of those sections holds text, other than its heading, outside a `<details>` element, gives that element or its `<summary>` element an attribute, such as `open`, or comes before the short start, or the README holds a character other than printable ASCII and a line break, such as a zero-width space, a bidirectional control or a variation selector, a code block whose opening fence gives anything but a language on the test's list, which holds none that GitHub draws as a diagram, a map, a model or mathematics, such as `mermaid` or `math`, or, outside code, a `<` that does not open or close one of the `<details>` and `<summary>` elements that fold those sections, as in an HTML comment, any other element, a processing instruction, a declaration or a CDATA section, a `]:`, as in a link reference definition or a footnote's definition, a character reference, a mathematical expression, an image, a link with a title, or a link whose target holds a query or a fragment that names no heading of the README
- **THEN** a test fails and names the section, or the line and what it holds

### Requirement: The README sends people only to this repository and to addresses that its test lists

Every link, autolink and web address in the README, prose and code alike, and every repository that it names as `owner/repo`, SHALL name a heading of the README, a file of this repository by a relative path, an address on a list that its test keeps, or, on GitHub, only this repository, its latest release, or a release, a release's file, a file or a folder at a release's tag or a placeholder, since GitHub also serves under this repository's address what others write.

#### Scenario: The README's addresses are this repository's or on the test's list

- **WHEN** every link, autolink, web address and `owner/repo` in the README is read, in its opening, its short start, its folded detail and its code, an `owner/repo` being read where a `uses:` line, a marketplace's command or setting, or a `gh` command names a repository
- **THEN** each names a heading of the README, a file of this repository by a relative path, an address on the test's list, or, at `github.com` or `raw.githubusercontent.com`, this repository, its latest release, or a release, a release's file, a file or a folder at a tag of the form `vMAJOR.MINOR.PATCH` or at a placeholder, such as `<commit>`

#### Scenario: An address elsewhere, or a commit named by its ID, fails a test

- **WHEN** the README gives, anywhere in it, a link, an autolink, a web address or an `owner/repo` that names another repository or site that the test's list does not hold, or anything else under this repository's address, such as a commit by its ID, a branch, a pull request's ref, such as `refs/pull/1/head`, a pull request, an issue or a comparison
- **THEN** a test fails and names the address

### Requirement: The README's section on adopting the tool takes the tool from a published release's commit

The README's section on adopting the tool SHALL say to take the hook file, its registration and the calling workflow from the README at the commit that a published release names, SHALL give the calling workflow with its pin left for that commit, and SHALL say that a tag with no published release is not a version to pin, so that a pin, an update bot's included, is taken only once a published release names its commit.

#### Scenario: The section on adopting the tool takes the tool from a published release's commit

- **WHEN** the README's section on adopting the tool is read
- **THEN** it says to take the hook file, its registration and the calling workflow from the README at the commit that a published release names, gives the calling workflow with a placeholder for its pin and says to fill it with that commit, and says that a tag with no published release is not a version to pin, so that a pin, an update bot's included, is taken only once a published release names its commit

#### Scenario: A calling workflow pinned in the README, or a section that leaves out where the tool comes from, fails a test

- **WHEN** the README's calling workflow gives a commit, a tag or a branch for its pin in place of the placeholder, or the section on adopting the tool leaves out that the hook file, its registration and the calling workflow come from the README at a published release's commit, or that a tag with no published release is not a version to pin
- **THEN** a test fails and names what it found

### Requirement: The README leaves each opt-in to the person, or to their organization

The README's sections on the opt-in, on a project's cloud threads and on organizations SHALL say that a person sets their own opt-in, or their organization does once it has told them, and that an agent that sets the tool up turns capture on for no one, in a git configuration file, a setup script, an environment's variables or managed settings, and leaves the opt-in to whoever asked it.

#### Scenario: The README leaves the opt-in to the person

- **WHEN** the README's sections on the opt-in, on cloud threads and on organizations are read
- **THEN** each says that a person sets their own opt-in, or their organization does once it has told them, and that an agent that sets the tool up turns capture on for no one, in a git configuration file, a setup script, an environment's variables or managed settings, and leaves the opt-in to whoever asked it

### Requirement: The README's status says when this repository's marketplace does not serve the plugin yet

While this repository's root marketplace file is missing, or holds no entry for the tool's plugin, the README's status SHALL say that this repository's marketplace does not serve the plugin yet.

#### Scenario: The README's status says that the marketplace does not serve the plugin yet

- **WHEN** this repository's root marketplace file is missing, or holds no entry for the tool's plugin, and the README is read
- **THEN** its status says that this repository's marketplace does not serve the plugin yet

#### Scenario: A status that leaves out that the marketplace does not serve the plugin fails a test

- **WHEN** this repository's root marketplace file is missing, or holds no entry for the tool's plugin, as the file that lists the vendored Superpowers holds none, and the README's status does not say that this repository's marketplace does not serve the plugin yet
- **THEN** a test fails and names the root marketplace file

### Requirement: The roadmap says what is now, next and later

The repository SHALL keep a roadmap, `docs/roadmap.md`, linked from the README's list of documentation, with the sections Now, Next, Later, Known limitations and Known bugs in that order. It SHALL open by saying that it describes, that an item on it is neither a promise nor a date, and that it is not a request to start work, and Now SHALL end with one line on the build that links the change's proposal and tasks. Tests SHALL fail otherwise.

#### Scenario: The roadmap gives its sections in order

- **WHEN** the README's list of documentation and `docs/roadmap.md` are read
- **THEN** the list links the roadmap, the roadmap opens by saying that it describes, that an item is neither a promise nor a date and that it is not a request to start work, its sections are Now, Next, Later, Known limitations and Known bugs, in that order, and Now ends with the line on the build

#### Scenario: A roadmap without its link, its opening, a section or the line on the build fails a test

- **WHEN** `docs/roadmap.md` is missing, it does not open with what it says of its items, a section is missing or out of order, the README's list of documentation does not link it, or Now does not end with the line on the build
- **THEN** a test fails and names what is missing

### Requirement: Each backlog item says how far it is from being built

Each backlog item SHALL give one of five statuses: `Open to feedback and contributions`, `Planned`, `In progress`, `Done` or `Dropped`. An item that is `In progress` or `Done` SHALL name at least one pull request, and an item that is `Dropped` SHALL have a section that says why. Tests SHALL fail otherwise.

#### Scenario: Each item gives one of five statuses

- **WHEN** the backlog items are read
- **THEN** each gives one of the five statuses, each that is `In progress` or `Done` names a pull request, and each that is `Dropped` says why

#### Scenario: An item without one of the five statuses fails a test

- **WHEN** an item gives no status, or a status other than the five, such as `Planned.` with a stop or `Agreed`
- **THEN** a test fails and names the item

#### Scenario: An item in progress or done that names no pull request fails a test

- **WHEN** an item that is `In progress` or `Done` gives `none` in its field Pull requests, or an item that is `Dropped` has no section that says why
- **THEN** a test fails and names the item

### Requirement: Every risk of the design is listed as a known limitation

Each risk that the risks and trade-offs of any change's design give, active or archived, SHALL be listed, by its title as that design gives it, under the roadmap's Known limitations or in the section on known limitations and the roadmap of a page in `docs/features/` that is named for a spec. Each such page SHALL have that section, linking the roadmap, and Known limitations SHALL say that it is a short list and link each of those sections. Tests SHALL fail otherwise.

#### Scenario: Every risk is listed

- **WHEN** the risks and trade-offs of every change's design, the roadmap's Known limitations and the feature pages are read
- **THEN** each risk's title, as its design gives it, is listed in at least one of them, and Known limitations says that it is a short list and links each feature page's section

#### Scenario: A risk that no page lists fails a test

- **WHEN** a risk of a design is listed neither under the roadmap's Known limitations nor on any feature page, a feature page has no section on known limitations and the roadmap, that section does not link the roadmap, or Known limitations does not link it
- **THEN** a test fails and names the risk or the page

#### Scenario: A listed title that no design gives fails a test

- **WHEN** the roadmap's Known limitations or a feature page lists as a risk of the design a title that no change's design gives
- **THEN** a test fails and names the page and the title

#### Scenario: The risks are read from an archived change too

- **WHEN** the change whose design gives a risk is archived
- **THEN** the risk is still read from its archived design, and a page that no longer lists it fails a test

### Requirement: The roadmap and the backlog link only this repository's own files

Every link, image, autolink, web address, host and `owner/repo` in the roadmap, `docs/backlog/` and each feature page's section on known limitations and the roadmap, prose and code alike, SHALL name a heading of its own page or, by a relative path inside this repository, a tracked file of it that others do not write. They SHALL name issues and pull requests by number alone, and give no `@`, commit ID, fenced or indented code, or space in inline code. Tests SHALL fail otherwise.

#### Scenario: The roadmap's and the backlog's links stay within this repository's files

- **WHEN** every link, autolink, web address and `owner/repo` in the roadmap, in the files in `docs/backlog/` and in those sections is read, each link from its `](` whatever its text holds, in prose and in inline code alike
- **THEN** each names a heading of its own page, or a tracked file that this repository writes by a relative path that, resolved from the page's folder, stays inside the repository

#### Scenario: A link elsewhere fails a test

- **WHEN** the roadmap, a file in `docs/backlog/` or such a section gives a web address, a host such as `example.org`, in prose or in inline code, that is not a tracked file's path or a name that the test lists as not a host, among them, in prose, one that emphasis marks split, as `evil.*example*` is, which GitHub shows as one name, and four numbers joined by dots, as an IP address is, an image, an `@`, an `owner/repo`, a commit ID, read as seven or more hexadecimal digits that hold both a digit and a letter, a fenced or indented code block, inline code that holds a space, as a command such as `git config --global pr-cost.capture true` does, a relative path that leaves the repository or names no tracked file, as `../../../issues/15` does, or a link to a file that others write, such as one under `vendor/superpowers/`
- **THEN** a test fails and names the file and the line

#### Scenario: A name that only looks like a host passes when the test lists it

- **WHEN** the roadmap, a file in `docs/backlog/` or such a section gives, in prose or in inline code, a name that reads as a host, as two or more labels joined by dots whose last is made of letters, and that the test lists, with its reason, among the names that are not hosts, such as the git configuration key `core.autocrlf`
- **THEN** the test passes it, and fails on that name once it is taken off the list

### Requirement: The roadmap, the backlog and the feature pages' roadmap sections hold no hidden text

The roadmap, each file in `docs/backlog/`, and each feature page's section on known limitations and the roadmap, SHALL hold only printable ASCII and line feeds, and nowhere, inline code included, a `<`, a `&`, a backslash, a `]:`, a `|` or a link with a title, so that what GitHub shows of them is all that an agent reads. Tests SHALL fail otherwise.

#### Scenario: Text that GitHub hides fails a test

- **WHEN** the roadmap, a file in `docs/backlog/` or such a section holds a character other than printable ASCII and a line feed, such as a lone carriage return, a zero-width space or a bidirectional control, or, inline code included, a `<`, as in an HTML comment, a `&`, as in a character reference, a backslash, as in an escape, a `]:`, as in a link reference definition, a `|`, as in a table whose row holds a cell more than its header, or a link with a title
- **THEN** a test fails and names the file, the line and what it holds

### Requirement: A backlog item has its form

Each backlog item SHALL be a file `docs/backlog/B-NNN-words.md`, numbered from B-001 without a gap or a repeat, and the folder SHALL hold nothing else but `README.md`, which gives the form. An item SHALL open with `# B-NNN: title` and the fields Status, Last changed, Brief, Rests on, Issue and Pull requests, in that order, and then give the sections Problem, What done looks like and Postponed points, each once and in that order. Tests SHALL fail otherwise.

#### Scenario: Each backlog item has its form

- **WHEN** the files in `docs/backlog/` are read
- **THEN** each but `README.md` is an item named `B-NNN-words.md`, numbered from B-001 without a gap, with its heading, its six fields in order, a date as `YYYY-MM-DD` in Last changed, a brief of one to three sentences, IDs or `none` in Rests on, a number or `none` in Issue and numbers or `none` in Pull requests, and its sections in order

#### Scenario: An item out of form fails a test

- **WHEN** an item's file name, heading, fields or sections are missing, repeated, out of order or in another form, its brief holds more than three sentences, its date is not a date, the numbers have a gap or a repeat, or the folder holds another file, a folder or a symbolic link
- **THEN** a test fails and names the file and what is wrong

### Requirement: The README briefs developers on how work flows

The README's section on working here SHALL open, before its setup, with a briefing: anyone may open an issue with no approval needed; an issue is public at once and holds nothing private; what it proposes is not planned or committed to; and a backlog item changes only by a pull request that the owner merges. It SHALL give the stages of work in one table, which no other Markdown file gives, and `CONTRIBUTING.md` and `docs/backlog/README.md` SHALL link the section. Tests SHALL fail otherwise.

#### Scenario: The README opens its section on working here with the briefing

- **WHEN** the README's section on working on this repository is read
- **THEN** before its setup it says that anyone may open an issue with no approval needed, that an issue is public at once and holds nothing private, a security problem going to `SECURITY.md` instead, that what an issue proposes is neither planned nor committed to, and that a backlog item changes only through a pull request that the owner merges, and it gives the table of stages, with the columns Step, Where it lives, What it holds and Who writes it, and the rows An idea or a bug, Agreed work, Order, Delivery and Result, in that order, each row linking a page of this repository

#### Scenario: A briefing out of form, or a second copy of its table, fails a test

- **WHEN** the briefing is missing or follows the setup, leaves out one of those statements, its table lacks a column or a row, or gives them out of order, a row links no page, another tracked Markdown file gives the table's header, or `CONTRIBUTING.md` or `docs/backlog/README.md` does not link the section
- **THEN** a test fails and names what is wrong

### Requirement: The roadmap is the index of the open backlog items

Now, Next and Later SHALL give one line for each backlog item that is `Open to feedback and contributions`, `Planned` or `In progress`, in the order of the work, linking its file and giving its ID, title, status, date and brief as the item gives them, and no line for an item that is `Done` or `Dropped`. Now SHALL list only items that are `Planned` or `In progress`, and each item listed under Next or Later SHALL name at least one ID in Rests on. Tests SHALL fail otherwise.

#### Scenario: The roadmap lists each open item as the item gives it

- **WHEN** the roadmap's Now, Next and Later and the backlog items are read
- **THEN** each item that is `Open to feedback and contributions`, `Planned` or `In progress` is listed once, by a line that links its file and gives its ID, title, status, date and brief as the item gives them, and no item that is `Done` or `Dropped` is listed

#### Scenario: A line that differs from its item fails a test

- **WHEN** a line under Now, Next or Later gives a title, a status, a date or a brief that differs from its item's, links no backlog item's file, or is in another form
- **THEN** a test fails and names the line

#### Scenario: An open item missing or listed twice, or a closed one still listed, fails a test

- **WHEN** an item that is `Open to feedback and contributions`, `Planned` or `In progress` is listed in none of Now, Next and Later, or more than once, or an item that is `Done` or `Dropped` is listed
- **THEN** a test fails and names the item

#### Scenario: An item under Now that is not agreed fails a test

- **WHEN** an item listed under Now is `Open to feedback and contributions`
- **THEN** a test fails and names the item

#### Scenario: An item under Next or Later that rests on nothing fails a test

- **WHEN** an item listed under Next or Later gives `none` in its field Rests on
- **THEN** a test fails and names the item

### Requirement: Later says how work on an item starts

Later SHALL open by saying that work on an item that is open to feedback and contributions starts with an issue, that an item is built only once it is `Planned`, which only a pull request that the owner merges makes it, and that some items need a spec, a threat review and the owner's decision first. Each record that the README's list of what the first version does not support links SHALL be named in Rests on by an item listed under Later. Tests SHALL fail otherwise.

#### Scenario: Later opens with how work on an item starts

- **WHEN** the roadmap's Later is read
- **THEN** it opens, before its first line, with its sentence on how work on an item starts, and each record that the README's list of what the first version does not support links is named in Rests on by an item listed under Later

#### Scenario: Later without its opening fails a test

- **WHEN** Later does not open, before its first line, with its sentence on how work on an item starts
- **THEN** a test fails and names the section

#### Scenario: A record that the README leaves out and Later does not name fails a test

- **WHEN** the README's list of what the first version does not support links a record that Rests on of no item listed under Later names
- **THEN** a test fails and names the record

### Requirement: A backlog item names only what exists, and is not stale

Rests on SHALL hold only `none` or requirements (`R` and digits), records (`DR-` and three digits), threats (`T` and digits), assumptions (`A` and digits), backlog items (`B-` and three digits) and tasks (`task`, its number, `of` and its change's name as code), each of which SHALL exist, in active and archived changes alike. No item SHALL name a closed record, and an open item SHALL name no tasks that are all ticked. Tests SHALL fail otherwise.

#### Scenario: An item that names what does not exist fails a test

- **WHEN** an item's Rests on holds anything but `none` and those forms, or names a requirement that the register does not hold, a record that `docs/decisions/` does not hold, a threat that the threat model does not hold, an assumption that `docs/assumptions/` does not hold, a backlog item that `docs/backlog/` does not hold, or a task by a change and number that no change's `tasks.md`, active or archived, holds
- **THEN** a test fails and names the item and what it names

#### Scenario: A stale item fails a test

- **WHEN** an item names a closed record, or an item that is neither `Done` nor `Dropped` names tasks that are all ticked in their change's `tasks.md`
- **THEN** a test fails and names the item

### Requirement: A backlog item keeps its file, and its date moves with its text

Compared with the base commit that the records' check uses, no backlog item SHALL be removed, renamed or moved, an item whose text a branch changes SHALL give a later date in Last changed than the base's copy, or the same date when that is the day on which the test runs, and no item SHALL give a date later than that day, in UTC. Tests SHALL fail otherwise.

#### Scenario: An item changed without a new date fails a test

- **WHEN** a branch changes an item's text and leaves its date before the date that the base commit's copy gives, or at that date when it is not the day on which the test runs, or an item gives a date later than that day
- **THEN** a test fails and names the item

#### Scenario: A second change to an item on the day of the first passes

- **WHEN** the base commit's copy of an item gives the day on which the test runs, and a branch changes the item again and gives the same date
- **THEN** no test fails for its date

#### Scenario: An item removed or renamed fails a test

- **WHEN** the base commit holds an item that the branch removes, renames or moves
- **THEN** a test fails and names the item, so that every link to an item still leads to it once it is done or dropped

### Requirement: The backlog's page says what an item is and is not

`docs/backlog/README.md` SHALL give an item's form, link the roadmap, and say that an item describes, that it is neither a promise nor a date, that it is not a request to start work, what each of the five statuses means, and that `Done` means that its pull requests have merged to the default branch, while `CHANGELOG.md` names the release that holds it. Tests SHALL fail otherwise.

#### Scenario: The backlog's page says what an item is and is not

- **WHEN** `docs/backlog/README.md` is read
- **THEN** it links the roadmap, gives the form, and says that an item describes, is neither a promise nor a date and is not a request to start work, what each status means, and that `Done` means merged, with `CHANGELOG.md` naming the release

#### Scenario: A backlog page that leaves one out fails a test

- **WHEN** `docs/backlog/README.md` is missing, does not link the roadmap, or leaves out one of those statements or a status
- **THEN** a test fails and names what is missing

### Requirement: An item becomes agreed only by a change to its status

Compared with the base commit that the records' check uses, an item that the base does not hold SHALL be `Open to feedback and contributions` or `Planned`, and an item that the base gives as `Open to feedback and contributions` or `Dropped` SHALL NOT become `In progress` or `Done`, so that an item is agreed by its status line before it is built. Where no base holds `docs/backlog/`, the check SHALL fail and say so. Tests SHALL fail otherwise.

#### Scenario: An item that skips agreement fails a test

- **WHEN** a branch adds an item that is `In progress`, `Done` or `Dropped`, or moves an item that the base gives as `Open to feedback and contributions` or `Dropped` to `In progress` or `Done`
- **THEN** a test fails and names the item and the two statuses

#### Scenario: A run with no base that holds the backlog fails

- **WHEN** no base commit holds `docs/backlog/`
- **THEN** the check of status changes fails and says that no base holds `docs/backlog/`, so nothing was compared

### Requirement: The guide says how the project builds, concern by concern

A guide, `docs/patterns.md`, SHALL be linked from the README's list of documentation, and `CLAUDE.md` SHALL give the sentence on the guide's rank that the first scenario gives. The guide SHALL open with the text that the scenario gives, word for word, and a last line that names the assessment, by its date, or the release, by its version, for which its entries were last read, and SHALL then give the sections that the scenario names, each holding one or more entries. Tests SHALL fail otherwise.

#### Scenario: The guide opens with its text and gives its concerns in order

- **WHEN** the README's list of documentation, `CLAUDE.md` and `docs/patterns.md` are read
- **THEN** the list links the guide; `CLAUDE.md` gives the sentence "The guide is not one of the pages that only describe, but it steers below the specs and this file: where it differs from either, they win, so tell the owner, and it never widens what this file lets you do."; the guide opens, before its first section, with these lines, word for word, each followed by a blank line: "# How the project builds", "This guide says how the project builds, concern by concern: the principles that the project follows, each with the pattern that it applies and the anti-patterns that it steers clear of, what holds it, and where the project stands.", "The specs decide what the tool does, `CLAUDE.md` what an agent may do, and this guide how the project builds. Where the guide differs from the specs or `CLAUDE.md`, they win, and the owner is told. It never widens what `CLAUDE.md` lets an agent do, and an entry cites the requirement or the rule of `CLAUDE.md` that it rests on rather than stating it again. Where an entry and a step of a Superpowers skill differ, the step is followed, and the owner is told.", "The guide steers as the default branch holds it: an entry that a branch adds or changes is a proposal until the owner merges it, and a principle is added, removed, changed or moved to another concern only when the owner asks for it, in a pull request that changes nothing outside `docs/`, `openspec/`, the context files and `CHANGELOG.md`. It speaks to work on this repository, not to setting the tool up, which is the README's section on adopting it: an agent that sets the tool up turns capture on for no one.", "Where we stand gives where the default branch stands, and a release's guide is the copy at its tag. It opens with `Followed.` when the default branch's code and checks hold the principle, `Designed.` when its specs and tasks hold it before it is built, `Knowingly accepted.` with the record that gives the reason, or `Gap.` with the backlog item that closes it, as `Gap. Before the build.` when the owner asked for it to be closed before the build." and "A gap is not, by being there, a request to start work: it closes only through the backlog item that it names, and work outside that item leaves what the gap concerns as it stands. A principle knowingly accepted is accepted only where its record says."; then a last line that is "The entries are read again at each assessment and before each release, and were last read for " followed by "the assessment of " and a date as `YYYY-MM-DD`, or by "release " and a version as `MAJOR.MINOR.PATCH`, and a full stop; and its sections are Architecture and integration, Security, Privacy, Identity and credentials, Supply chain and releases, Testing, Decisions and documentation, Working with agents, and Conventions, in that order, each holding one or more entries

#### Scenario: A guide without its links, its opening or a concern fails a test

- **WHEN** `docs/patterns.md` is missing, the README's list of documentation does not link it, `CLAUDE.md` does not give that sentence, the text before the guide's first section differs from that text or names no assessment or release in its last line, or a section is missing, repeated, out of order or holds no entry
- **THEN** a test fails and names what is missing, or the first line that differs

### Requirement: Each entry of the guide gives its principle and where the project stands

Each entry SHALL be a `###` heading that names a principle, followed by the fields Statement, Rationale, Implications, Pattern, Anti-patterns, Held by, Rests on and Where we stand, each once, in that order, and nothing else, an entry under Working with agents citing `CLAUDE.md` in Held by. Where we stand SHALL open with `Followed.`, `Designed.`, `Knowingly accepted.` or `Gap.`, as "Where the guide says the project stands is held true" holds them. Tests SHALL fail otherwise.

#### Scenario: Each entry gives its fields in order

- **WHEN** the guide's entries are read
- **THEN** each is a `###` heading followed by the fields Statement, Rationale, Implications, Pattern, Anti-patterns, Held by, Rests on and Where we stand, each once, in that order, none of them empty, and each section holds its entries and nothing else

#### Scenario: An entry out of form fails a test

- **WHEN** an entry leaves out a field, repeats one, gives them out of order or leaves one empty, or a section holds text outside its entries
- **THEN** a test fails and names the entry, or the section and the line

#### Scenario: An entry that does not say where the project stands fails a test

- **WHEN** an entry's Where we stand opens with none of `Followed.`, `Designed.`, `Knowingly accepted.` and `Gap.`
- **THEN** a test fails and names the entry

#### Scenario: An entry on working with agents that does not cite `CLAUDE.md` fails a test

- **WHEN** an entry under Working with agents does not cite `CLAUDE.md` in its Held by, so that an entry there could stand in for a rule of `CLAUDE.md`
- **THEN** a test fails and names the entry

### Requirement: The guide links only this repository's own files and holds no hidden text

The guide SHALL hold to the rules that "The roadmap and the backlog link only this repository's own files" and "The roadmap, the backlog and the feature pages' roadmap sections hold no hidden text" give the roadmap, apart from inline code with a space in its opening, which is fixed word for word, and SHALL give no `$` and no `~` outside inline code and cite no file that others write, or its folder, in Held by, so that it leads no one to what others write or hide. Tests SHALL fail otherwise.

#### Scenario: A link elsewhere in the guide fails a test

- **WHEN** the guide gives a web address, a host such as `example.org`, in prose or in inline code, that is not a tracked file's path or a name that the test lists as not a host, among them, in prose, one that emphasis marks split and four numbers joined by dots, an image, an `@`, an `owner/repo`, a commit ID, a fenced or indented code block, inline code that holds a space after its opening, a relative path that leaves the repository or names no tracked file, or a link to a file that others write, or an entry's Held by cites one, or a folder that holds one
- **THEN** a test fails and names the line

#### Scenario: The guide's opening keeps its fixed words in inline code

- **WHEN** the guide's opening, which is fixed word for word, gives `Knowingly accepted.` and `Gap. Before the build.` in inline code
- **THEN** the test passes them, and fails on inline code that holds a space anywhere after the opening

#### Scenario: Text that GitHub hides in the guide fails a test

- **WHEN** the guide holds a character other than printable ASCII and a line feed, or, inline code included, a `<`, a `&`, a backslash, a `]:`, a `|` or a link with a title, or, outside inline code, a `$` or a `~`, with which GitHub shows mathematics or struck-through text
- **THEN** a test fails and names the file, the line and what it holds

### Requirement: Each entry of the guide gives its source, what holds it and what it rests on

An entry's Pattern SHALL give its recognised name and, after `Source:`, its source by author or body and work. Held by SHALL cite what holds the entry as the threat model's Held by does, or say after `Review:` what review checks, or both. Rests on SHALL hold IDs, in the forms of a backlog item's Rests on, that exist and name no closed record. Clean Code, PEP 8, OWASP's secure coding practices and OpenSSF's Scorecard SHALL each be named in a Pattern. Tests SHALL fail otherwise.

#### Scenario: Each entry gives its source, what holds it and what it rests on

- **WHEN** the guide's entries are read
- **THEN** each Pattern gives text after `Source:`, each Held by cites scenarios, tasks, decisions, records or files that exist, or gives text after `Review:`, or both, each Rests on names one or more requirements, records, threats, assumptions, backlog items or tasks that exist and no closed record, and Clean Code, PEP 8, OWASP's secure coding practices and OpenSSF's Scorecard are each named in an entry's Pattern

#### Scenario: An entry with no source fails a test

- **WHEN** an entry's Pattern gives no `Source:` or nothing after it
- **THEN** a test fails and names the entry

#### Scenario: An entry whose Held by holds nothing that resolves fails a test

- **WHEN** an entry's Held by cites a scenario, a task, a design decision, a record or a file that does not exist, or neither cites anything nor gives text after `Review:`
- **THEN** a test fails and names the entry and what it cites

#### Scenario: An entry that rests on nothing, or on what does not exist, fails a test

- **WHEN** an entry's Rests on gives `none` or an ID in another form, or names a requirement that the register does not hold, a record that `docs/decisions/` does not hold or that is closed, a threat that the threat model does not hold, an assumption that `docs/assumptions/` does not hold, a backlog item that `docs/backlog/` does not hold, or a task by a change and number that no change's `tasks.md`, active or archived, holds
- **THEN** a test fails and names the entry and what it names

#### Scenario: A named practice left out of the guide fails a test

- **WHEN** no entry's Pattern names one of Clean Code, PEP 8, OWASP's secure coding practices and OpenSSF's Scorecard
- **THEN** a test fails and names the practice

### Requirement: Where the guide says the project stands is held true

`Followed.` SHALL be given only while every task that the entry's Held by cites is ticked, and `Designed.` only while one is not. `Knowingly accepted.` SHALL name an accepted record, and `Gap.` a backlog item that is not `Done` or `Dropped`. Under Security, Privacy, Identity and credentials, and Supply chain and releases, a record so named SHALL give the owner as its decider, and an item so named SHALL be `Planned` or `In progress`. Tests SHALL fail otherwise.

#### Scenario: A principle followed or designed as its tasks give passes

- **WHEN** an entry's Where we stand opens with `Followed.` and every task that its Held by cites is ticked, or with `Designed.` and one of them is not
- **THEN** the test passes it

#### Scenario: A principle said to be followed before it is built fails a test

- **WHEN** an entry's Where we stand opens with `Followed.` and its Held by cites a task that is not ticked, or with `Designed.` and its Held by cites no task that is not ticked
- **THEN** a test fails and names the entry, and the task that is not ticked

#### Scenario: A principle knowingly accepted without its record fails a test

- **WHEN** an entry's Where we stand opens with `Knowingly accepted.` and names no record, or names only records that `docs/decisions/` does not hold or that are closed
- **THEN** a test fails and names the entry

#### Scenario: A gap without an open backlog item fails a test

- **WHEN** an entry's Where we stand opens with `Gap.` and names no backlog item, or it names a backlog item that `docs/backlog/` does not hold or that is `Done` or `Dropped`
- **THEN** a test fails and names the entry and the item, so that the pull request that finishes or drops an item says again where the project stands

#### Scenario: A risk that adopters rely on, accepted without the owner, fails a test

- **WHEN** an entry under Security, Privacy, Identity and credentials, or Supply chain and releases opens Where we stand with `Knowingly accepted.`, and a record that it names does not give the owner in Decided by
- **THEN** a test fails and names the entry and that record

#### Scenario: A gap that adopters rely on, without an agreed item, fails a test

- **WHEN** an entry under Security, Privacy, Identity and credentials, or Supply chain and releases opens Where we stand with `Gap.`, and names a backlog item that is not `Planned` or `In progress`
- **THEN** a test fails and names the entry and that item

### Requirement: A gap to close before the build holds the build back

While an entry's Where we stand opens with `Gap.` and names a backlog item that the roadmap lists under Now, no task of `add-pr-cost-calculator` numbered 1.1 to 1.9, 1.13 to 1.15 or 1.21, or in a section after the first, SHALL be ticked in that change's `tasks.md`, active or archived, so that what the owner asked to be fixed before the build is fixed first, and an entry that opens with `Gap. Before the build.` SHALL name such an item. Tests SHALL fail otherwise.

#### Scenario: A gap to close before the build, with its item under Now, passes

- **WHEN** an entry's Where we stand opens with `Gap. Before the build.` and names an item that the roadmap lists under Now, and no task of `add-pr-cost-calculator` numbered 1.1 to 1.9, 1.13 to 1.15 or 1.21, or in a section after the first, is ticked
- **THEN** the test passes it

#### Scenario: A gap to close before the build whose item is not under Now fails a test

- **WHEN** an entry's Where we stand opens with `Gap. Before the build.` and names no item that the roadmap lists under Now
- **THEN** a test fails and names the entry and the items that it names

#### Scenario: A build task ticked while a gap to close before it is open fails a test

- **WHEN** an entry's Where we stand opens with `Gap.` and names an item that the roadmap lists under Now, whether or not it goes on with `Before the build.`, and a task of `add-pr-cost-calculator` numbered 1.1 to 1.9, 1.13 to 1.15 or 1.21, or in a section after the first, is ticked
- **THEN** a test fails and names the entry, the item and the task

### Requirement: A principle of the guide changes alone

Compared with the base that the records' check uses, a pull request that adds or removes a guide entry, moves one to another concern, or changes an entry's Statement, Rationale, Implications, Pattern or Anti-patterns, SHALL change no file outside `docs/`, `openspec/`, the context files and `CHANGELOG.md`, so that one diff cannot both weaken a principle and add the work that the principle forbade. Where no base holds the guide, the check SHALL fail and say so. Tests SHALL fail otherwise.

#### Scenario: A principle changed beside other work fails a test

- **WHEN**, compared with the base, a pull request adds or removes an entry of the guide, or changes an entry's Statement, Rationale, Implications, Pattern or Anti-patterns, and also changes a file outside `docs/`, `openspec/`, the context files and `CHANGELOG.md`
- **THEN** a test fails and names the entry and the file

#### Scenario: An entry moved to another concern beside other work fails a test

- **WHEN**, compared with the base, a pull request moves an entry of the guide from one concern to another, as from Security, where only a record that the owner decided accepts it, to Conventions, and also changes a file outside `docs/`, `openspec/`, the context files and `CHANGELOG.md`
- **THEN** a test fails and names the entry, both concerns and the file

#### Scenario: A principle changed alone passes

- **WHEN**, compared with the base, a pull request that changes a principle so changes no file outside them, or one that changes no principle changes an entry's Held by, Rests on or Where we stand beside other work
- **THEN** the test passes it

#### Scenario: A principle changed beside a folder file's rules passes

- **WHEN**, compared with the base, a pull request changes a principle of the guide and, outside `docs/`, `openspec/` and `CHANGELOG.md`, changes only the root `CLAUDE.md` and `tests/CLAUDE.md`
- **THEN** the test passes it

#### Scenario: A run with no base that holds the guide fails (changes to the guide's principles)

- **WHEN** no base commit holds `docs/patterns.md`
- **THEN** the check of changes to the guide's principles fails and says that no base holds `docs/patterns.md`, so nothing was compared

### Requirement: A gap given to an agreed item changes that item

Compared with the base that the records' check uses, a pull request that makes an entry of the guide name as a gap a backlog item that the base gives as `Planned` or `In progress` SHALL change that item's What done looks like, so that what an agreed item takes on shows in its own text, which changes only on the owner's words. Where no base holds the guide, the check SHALL fail and say so. Tests SHALL fail otherwise.

#### Scenario: A gap given to an agreed item without a change to that item fails a test

- **WHEN**, compared with the base, an entry comes to name as a gap a backlog item that the base gives as `Planned` or `In progress`, and that item's What done looks like is as the base gives it
- **THEN** a test fails and names the entry and the item

#### Scenario: A gap given to an agreed item with a change to that item passes

- **WHEN**, compared with the base, an entry comes to name as a gap a backlog item that the base gives as `Planned` or `In progress`, and that item's What done looks like differs from the base's, or it comes to name an item that the base gives with another status or does not hold
- **THEN** the test passes it

#### Scenario: A run with no base that holds the guide fails (gaps given to agreed items)

- **WHEN** no base commit holds `docs/patterns.md`
- **THEN** the check of gaps given to agreed items fails and says that no base holds `docs/patterns.md`, so nothing was compared

### Requirement: A gap of the guide closes only with its item

Compared with the base that the records' check uses, a pull request in which an entry of the guide, known by its heading, stops being a gap, or its gap stops naming a backlog item that the base's gap names, SHALL leave that item `Done` or `Dropped`, so that a gap closes, or passes to other work, only through its item, and not in the pull request whose work it holds back. Where no base holds the guide, the check SHALL fail and say so. Tests SHALL fail otherwise.

#### Scenario: A gap closed while its item is open fails a test

- **WHEN**, compared with the base, an entry that the base gives as `Gap.` no longer opens Where we stand with `Gap.`, and a backlog item that the base's gap names is neither `Done` nor `Dropped`, or `docs/backlog/` does not hold it
- **THEN** a test fails and names the entry and the item

#### Scenario: A gap that stops naming its open item fails a test

- **WHEN**, compared with the base, an entry that the base gives as `Gap.` still opens Where we stand with `Gap.`, but no longer names a backlog item that the base's gap names, and that item is neither `Done` nor `Dropped`, or `docs/backlog/` does not hold it
- **THEN** a test fails and names the entry and the item

#### Scenario: A gap closed with its item done or dropped passes

- **WHEN**, compared with the base, each backlog item that the base's gap names is `Done` or `Dropped`, or is still named by the entry's gap, whatever other items the gap comes to name
- **THEN** the test passes it

#### Scenario: A run with no base that holds the guide fails (gaps closed)

- **WHEN** no base commit holds `docs/patterns.md`
- **THEN** the check of gaps closed fails and says that no base holds `docs/patterns.md`, so nothing was compared

### Requirement: This repository holds no switch and no ledger file before its own capture is turned on

This repository SHALL track no `.pr-cost.json` and no file under `.pr-cost/` at its root, whatever the case of their letters, while task 7.1 of `add-pr-cost-calculator`, which turns the tool on here, is not ticked in that change's `tasks.md`, active or archived, so that no capture records here before then. A test SHALL fail and name the file otherwise.

#### Scenario: A switch or a ledger file here before task 7.1 fails a test

- **WHEN** task 7.1 of `add-pr-cost-calculator` is not ticked, and this repository tracks `.pr-cost.json` or a file under `.pr-cost/` at its root, whatever the case of their letters, since a file system that ignores case opens such a file by those names
- **THEN** a test fails and names the file

#### Scenario: A switch and ledger files here after task 7.1 pass

- **WHEN** task 7.1 of `add-pr-cost-calculator` is ticked, and this repository tracks `.pr-cost.json` and files under `.pr-cost/` at its root
- **THEN** that test passes them

#### Scenario: A switch or a ledger file below the root passes before task 7.1

- **WHEN** task 7.1 of `add-pr-cost-calculator` is not ticked, and this repository tracks `.pr-cost.json` or files under `.pr-cost/` only in a folder below its root, as a golden session in `tests/golden/` can
- **THEN** that test passes them

### Requirement: This repository holds no reusable workflow before the one that refuses other events

No tracked file under `.github/workflows/` SHALL declare `workflow_call` while task 4.3 of `add-pr-cost-calculator`, which adds the reusable workflow that refuses every event but a push to the default branch, is not ticked in that change's `tasks.md`, active or archived, so that no workflow here can be called from another repository before that guard exists. A test SHALL fail and name the file otherwise.

#### Scenario: A reusable workflow here before task 4.3 fails a test

- **WHEN** task 4.3 of `add-pr-cost-calculator` is not ticked, and a tracked file under `.github/workflows/` declares `workflow_call`
- **THEN** a test fails and names the file

#### Scenario: A reusable workflow after task 4.3 passes this test

- **WHEN** task 4.3 of `add-pr-cost-calculator` is ticked, and the reusable workflow that it adds declares `workflow_call`
- **THEN** that test passes it, and the checks of task 4.3 hold its events and permissions

### Requirement: Each change's tasks are read as GitHub shows them

Each change's `tasks.md`, active or archived, SHALL give each task once, on a line that opens with `- [ ]` or `- [x]`, a space, its number and a space, and SHALL hold no other line with a checkbox, no fenced code, front matter, byte-order mark or carriage return without a line feed after it, no `<` before a letter, `/`, `!` or `?` outside inline code on its line, and no line that opens with `$$` after any spaces, so that the checks read what GitHub shows the owner. Tests SHALL fail otherwise.

#### Scenario: A task list read as GitHub shows it passes

- **WHEN** each line of a change's `tasks.md` that holds a checkbox is a task as the checks read it, no task is given twice, and the file holds none of the text that GitHub does not show in a task list
- **THEN** the test passes it

#### Scenario: A checkbox that the checks do not read as a task fails a test

- **WHEN** a line of a change's `tasks.md` holds a checkbox, `[ ]`, `[x]` or `[X]`, and is not a task as the checks read it, such as one indented, given with another bullet, with two spaces or a tab after its box, with its number in bold or followed by a colon, or numbered in three parts or in digits other than 0 to 9
- **THEN** a test fails and names the file and the line

#### Scenario: Text that GitHub does not show in a task list fails a test

- **WHEN** a change's `tasks.md` holds a `<` before a letter, `/`, `!` or `?`, at the start of a line or after other text, that is not in inline code that opens and closes on its line, with which Markdown starts HTML, such as a comment, that can hide the lines after it; fenced code, in which GitHub shows a tick as code; a line that opens with `$$` after any spaces, with which GitHub starts a math block; front matter, which a first line of `---` opens; a byte-order mark; or a carriage return without a line feed after it, which Markdown reads as the end of a line where the checks read none
- **THEN** a test fails and names the file and the line

#### Scenario: A task given twice fails a test

- **WHEN** a change's `tasks.md` gives one task number on two lines, ticked or not
- **THEN** a test fails and names the file, the task and both lines

### Requirement: The documentation says which agents an opt-in records

The README's section on the opt-in and the opt-in's feature page SHALL name each agent that the release records, and say that one opt-in also records each agent that a later release adds, with no further step, and that no opt-in leaves one agent out, so that a person who does not want an added agent recorded turns capture off where they use it. Tests SHALL fail otherwise.

#### Scenario: The opt-in's pages say which agents an opt-in records

- **WHEN** the README's section on the opt-in and the opt-in's feature page are read
- **THEN** each names each agent that the surface manifest says the release records, and says that one opt-in also records each agent that a later release adds, with no further step, and that no opt-in leaves one agent out, so that a person who does not want an added agent recorded turns capture off where they use it

#### Scenario: An opt-in's page that does not say which agents it records fails a test

- **WHEN** the README's section on the opt-in or the opt-in's feature page leaves out an agent that the surface manifest says the release records, says that it records an agent that the manifest does not name, or leaves out that one opt-in also records each agent that a later release adds, with no further step, that no opt-in leaves one agent out, or that a person who does not want an added agent recorded turns capture off where they use it
- **THEN** a test fails and names the page and what is missing

### Requirement: Each ledger format that a release wrote keeps its golden figures

For each ledger format that a release's capture step wrote, the golden set SHALL keep sessions whose entries are as that release wrote them, with the figures that the report must give for them, for as long as the report reads that format. Tests SHALL fail when the report gives another figure for them.

#### Scenario: An earlier release's entries give their hand-worked figures

- **WHEN** the report reads a golden session's entries in a ledger format that an earlier release's capture step wrote
- **THEN** it gives the figures worked out by hand for them, or a test fails and names the session, the format and the figure

#### Scenario: A format that the report reads keeps a golden session

- **WHEN** a pull request removes the last golden session of a ledger format that a release wrote and the report still reads
- **THEN** a test fails and names the format

### Requirement: Nothing here registers the walking skeleton

No tracked file under `.claude/`, `.claude-plugin/` or `.github/` SHALL hold the word `skeleton`, whatever the case of its letters, so that no setting, hook script, marketplace or workflow here registers, installs or runs the walking skeleton, whatever way it names `skeleton/`. A test SHALL fail and name the file otherwise.

#### Scenario: A file that names the skeleton where it could register it fails a test

- **WHEN** a tracked file under `.claude/`, `.claude-plugin/` or `.github/`, such as a settings file, the session-start hook script, a marketplace file or a workflow, holds `skeleton` in any case, as `./skeleton`, `skeleton/` or `Skeleton`
- **THEN** a test fails and names the file

#### Scenario: The skeleton's own files pass

- **WHEN** only files outside `.claude/`, `.claude-plugin/` and `.github/` name `skeleton/`
- **THEN** that test passes

### Requirement: The walking skeleton records only with its own switch and the opt-in

The walking skeleton's capture SHALL record a call only for a repository whose top-level `.pr-cost.json` holds `enabled` and `walking_skeleton` both `true`, while git gives its own opt-in, `pr-cost-skeleton.capture`, never the tool's, as `true` from the person's global files alone, read without the session's git variables or `XDG_CONFIG_HOME`, never a repository's own; and SHALL keep a call only when its line's working directory lies in that repository's working tree. Tests SHALL drive each way.

#### Scenario: A switch without the skeleton's key records nothing

- **WHEN** the skeleton's capture runs in a repository whose `.pr-cost.json` holds `enabled` set to `true` and no `walking_skeleton` set to `true`, and the person has opted in
- **THEN** it writes no store, stages no ledger file and exits with success

#### Scenario: No switch means the skeleton records nothing

- **WHEN** the skeleton's capture runs where no repository holds a `.pr-cost.json`, or where one's `enabled` is not `true`, and the person has opted in
- **THEN** it writes no store, stages no ledger file and exits with success

#### Scenario: No opt-in means the skeleton records nothing

- **WHEN** the skeleton's switch is on, and git, reading the person's global configuration files, does not give `pr-cost-skeleton.capture` as `true`, though the repository's own configuration does, or the session's `GIT_CONFIG_` or `XDG_CONFIG_HOME` variables do, or though the tool's own opt-in, `pr-cost.capture`, is `true`
- **THEN** it writes no store, stages no ledger file and exits with success

#### Scenario: A call made in another repository is not recorded

- **WHEN** the switch and the opt-in are on, and the transcript holds a call whose line gives a working directory outside the repository's working tree, or in another repository inside it, or none
- **THEN** no ledger file that the skeleton stages holds that call

### Requirement: The walking skeleton never stalls or steers the agent

Each hook command of the walking skeleton's plugin SHALL run its capture script with `python3 -I` and end in `; exit 0`, and the script SHALL print nothing on standard output, whatever it meets, so that no run of it blocks a command, sends the agent back to work or gives Claude text. A test SHALL fail otherwise.

#### Scenario: A missing or failing capture script still exits with success

- **WHEN** a hook command of the skeleton's plugin runs while its capture script is missing, or while the script raises an error
- **THEN** the command exits with success and prints nothing on standard output

#### Scenario: A hook command without its guard fails a test

- **WHEN** a hook command in the skeleton's plugin does not run `python3 -I` or does not end in `; exit 0`
- **THEN** a test fails and names the hook

### Requirement: The walking skeleton stages only for a commit it recognises

The walking skeleton SHALL stage a new ledger file of random name only before a command whose parts, joined by two ampersands, are `cd` to a written path or `git add` with written paths, then a `git commit` with only `-m` and a quoted message, which may repeat, `-a` or `-q`, in the repository of each `git add`, each git with at most one written `-C`, and only when the commit would commit something without the file; and SHALL take back a file that the command did not commit, its calls waiting.

#### Scenario: A recognised commit after calls holds one ledger file

- **WHEN** the switch and the opt-in are on, calls made in the repository wait, and the agent runs `cd` to the clone, `git add` with a path and `git commit -m` with a message, joined by two ampersands
- **THEN** the commit holds the agent's change and one ledger file with those calls' counts by model, and no text of the transcript but the model's name

#### Scenario: The skeleton's ledger file has a name of its own

- **WHEN** the skeleton stages a ledger file in each of two clones of one repository, for the same calls of the same transcript, on a branch of the same name
- **THEN** the two files' names differ, and neither holds a call's message id or its SHA-256 hash

#### Scenario: A commit in another form gets no ledger file

- **WHEN** the agent commits with any other command, such as one with `--amend`, a pathspec, a pipe or a semicolon
- **THEN** the skeleton stages nothing, and the calls wait

#### Scenario: A commit with nothing to commit stays empty

- **WHEN** the agent runs a recognised `git commit` with no `git add` before it, no `-a`, and nothing staged
- **THEN** the skeleton stages nothing, and the commit fails as it would without it

#### Scenario: A commit in another repository than its adds gets no ledger file

- **WHEN** the agent runs `git add` in one repository and, in the same command, `git commit` in another
- **THEN** the skeleton stages nothing, and the calls wait

#### Scenario: A commit with repeated messages gets its ledger file

- **WHEN** the agent's recognised commit gives `-m` with a quoted message more than once, as for trailer lines
- **THEN** the commit holds one ledger file

#### Scenario: A file that a commit did not take is taken back

- **WHEN** the skeleton staged a ledger file and the command then failed, or succeeded without committing the file
- **THEN** the file is gone from the index and the working tree, and its calls wait for a later commit

### Requirement: The kept transcript shape holds no values

Each transcript shape kept from the skeleton's run, a tracked file under `tests/` whose name begins with `transcript-shape`, SHALL hold only field names at a line's top level that the recorder's list names, in its `message` and in `message.usage`, each with its JSON type, and every other object and array as its type alone; each name of letters, digits and underscores, at most 40 long, not of an identifier's form. A test SHALL fail and name the entry otherwise, and the recorder write nothing.

#### Scenario: A value in the kept shape fails a test

- **WHEN** an entry of a kept shape gives anything but a field path and a JSON type name, or a name with a character other than a letter, a digit or an underscore, or longer than 40 characters
- **THEN** a test fails and names the file and the entry

#### Scenario: A name below another object fails a test

- **WHEN** an entry of a kept shape gives a field name below an object other than the line, its `message` object and `message.usage`, as below `message.content`, a tool's input, a tool's result or a map keyed by identifiers
- **THEN** a test fails and names the file and the entry

#### Scenario: A top-level name outside the recorder's list fails a test

- **WHEN** an entry of a kept shape gives a name at a line's top level that the list shared by the shape recorder and its check does not name
- **THEN** a test fails and names the file and the entry

#### Scenario: A name of an identifier's form fails a test

- **WHEN** an entry of a kept shape gives a name that is a lower-case prefix, an underscore and a token of 8 or more letters and digits that holds a digit or an upper-case letter, so that a field name such as `stop_sequence` is not taken for one
- **THEN** a test fails and names the file and the entry

#### Scenario: A shape of names and types passes

- **WHEN** every entry of each kept shape gives a path of names at those levels only, and a JSON type name
- **THEN** that test passes

#### Scenario: The shape recorder keeps names only at the line's top level, in `message` and in `message.usage`

- **WHEN** the shape recorder reads a transcript whose lines hold objects below `message.content`, in a tool's input and in a map keyed by identifiers, and a top-level name that its list does not name
- **THEN** the shape that it writes gives each of those objects and arrays as its type alone, and leaves that top-level name out

#### Scenario: A shape recorder whose output fails its check writes nothing

- **WHEN** the shape recorder reads a transcript whose `message.usage` holds a name of an identifier's form, or one longer than 40 characters
- **THEN** the recorder writes no shape

#### Scenario: No kept shape after the run fails a test

- **WHEN** task 1.36 of `add-pr-cost-calculator` is ticked, and no tracked file under `tests/` has a name that begins with `transcript-shape`
- **THEN** a test fails and says that the shape is missing

### Requirement: The skeleton's workflow can do no more than post its comment

The skeleton's workflow, `skeleton/workflow.yml`, SHALL run only on a push to `main`, ask only to read contents and write pull requests, use no action but `actions/checkout` pinned to a full commit, given only its ref, the paths that the report reads and `persist-credentials: false`, fetch no commit but the push's `before` and `after`, run no command but the report's, hold no `secrets`, put no `${{` inside a `run:`, and set `timeout-minutes`. A test SHALL fail and name what differs otherwise.

#### Scenario: Another event, permission or action in the skeleton's workflow fails a test

- **WHEN** `skeleton/workflow.yml` runs on an event other than a push to `main`, asks for a permission other than reading contents and writing pull requests, or uses an action other than `actions/checkout` or one that a full commit does not pin
- **THEN** a test fails and names what differs

#### Scenario: A secret, a kept credential, an expression in a command or no time limit fails a test

- **WHEN** `skeleton/workflow.yml` reads a secret, checks out without `persist-credentials: false`, puts `${{` inside a `run:`, fetches a ref other than the push's `before` and `after`, or sets no `timeout-minutes`
- **THEN** a test fails and names what differs

#### Scenario: Another checkout input, folder or command, or the word `secrets`, fails a test

- **WHEN** `skeleton/workflow.yml` gives `actions/checkout` an input other than its ref, its path and `persist-credentials`, checks out into a folder other than the two that the report reads, `before` and `after`, runs a command other than the report's, or holds the word `secrets` anywhere
- **THEN** a test fails and names what differs

#### Scenario: The skeleton's workflow as designed passes

- **WHEN** `skeleton/workflow.yml` runs only on a push to `main`, with those two permissions, `actions/checkout` alone pinned to a full commit, given only its ref, the report's path and no kept credentials, the push's two commits fetched by SHA, no command but the report's, no word `secrets`, no expression in a command and a time limit
- **THEN** that test passes

### Requirement: The skeleton's report counts one merged pull request's calls once, at a test price

Only when GitHub's API gives exactly one merged pull request for a push and its `before` is not all zeros, the skeleton's report SHALL read the ledger files that the push added, following no link, count each call's key once, take as counts only whole numbers below a bound, sum each model's tokens at the test price in `skeleton/`, and write the figure, said to be at a test price, not a real cost, to the job summary and one comment; else it SHALL post no comment and say why in the job summary.

#### Scenario: One call in two ledger files is counted once

- **WHEN** two ledger files that the push added hold the same call's key
- **THEN** the report counts that call once

#### Scenario: A ledger file that is a link, or a count out of bounds, is not counted

- **WHEN** a ledger file that the push added is a symbolic link, or a line of one gives as a count anything but a whole number from zero to below the report's bound
- **THEN** the report reads nothing through the link and counts none of that file, counts a line out of bounds as unread, and its job summary still says what it did

#### Scenario: A merge, a squash and a rebase give the figure of the files that the push added

- **WHEN** a pull request is merged by a merge commit, by squash, or by rebase of two commits that each add a ledger file
- **THEN** the report reads every ledger file that the push added and none that the default branch held before it

#### Scenario: A push with no single merged pull request posts no comment

- **WHEN** the push's `before` is all zeros, or GitHub's API gives no merged pull request for `after`, or more than one
- **THEN** the report posts no comment, and its job summary says why

#### Scenario: The comment says that its figure is not a real cost

- **WHEN** the report posts its figure
- **THEN** the comment and the job summary say that it is at a test price and is not a real cost

### Requirement: The walking skeleton says what it is

Each file under `skeleton/` that can hold a comment SHALL open with one that says it is the walking skeleton and not the tool or a release, the plugin's manifest SHALL say so in its `description`, and while `skeleton/` exists the README's status SHALL name it as the walking skeleton and say that it is not the tool. A test SHALL fail and name the file otherwise.

#### Scenario: A skeleton file that does not say what it is fails a test

- **WHEN** a Python or YAML file under `skeleton/` does not open with a comment that says that it is the walking skeleton and not the tool, or the plugin's manifest's `description` does not say so
- **THEN** a test fails and names the file

#### Scenario: A README silent on the skeleton fails a test

- **WHEN** `skeleton/` exists, and the README's status does not name it as the walking skeleton
- **THEN** a test fails

### Requirement: The skeleton's plugin declares nothing but its command hooks

The walking skeleton's plugin manifest SHALL hold only its name, `pr-cost-skeleton`, a version and a description, and its hooks SHALL all be command hooks; its zip SHALL hold only the manifest, the hooks file and the capture script, and SHALL be built the same, byte for byte, from the same commit. A test SHALL fail and name what differs otherwise.

#### Scenario: A plugin that declares more fails a test

- **WHEN** the skeleton's manifest holds another key, as one naming an MCP server, or a hook of another type than a command, or the zip holds another file, as an `.mcp.json`
- **THEN** a test fails and names it

#### Scenario: Two builds of one commit give the same zip

- **WHEN** the skeleton's zip is built twice from one commit
- **THEN** the two zips are the same, byte for byte

### Requirement: No release holds the walking skeleton

The release workflow SHALL refuse a tag whose tree holds a `skeleton/` folder, so that the build removes the walking skeleton before the first release and no adopter takes it for the tool.

#### Scenario: A tag that holds the skeleton is refused

- **WHEN** a tag's tree holds a `skeleton/` folder
- **THEN** the release workflow refuses it and names the folder

#### Scenario: A tag without the skeleton passes this check

- **WHEN** a tag's tree holds no `skeleton/` folder
- **THEN** this check of the release workflow passes it

### Requirement: Every threat is also rated as if its answer were not built

Every threat in the threat model SHALL carry, beside its ratings with its answer in place, a raw impact and a raw likelihood, each from 1 to 3 with the level's name as the threat model's method defines them, rated as if what its Answer, its Held by and any further answer cite were not built, and a raw risk that is their product. Neither raw rating SHALL be lower than its rating with the answer in place. Tests SHALL fail otherwise.

#### Scenario: A threat without its raw ratings fails CI

- **WHEN** a threat lacks a raw impact or a raw likelihood, gives either without its level's name or with another level's name, or carries a raw risk that is not their product
- **THEN** a test fails and names the threat

#### Scenario: A raw rating below the rating with the answer in place fails CI

- **WHEN** a threat's raw impact is lower than its impact, or its raw likelihood is lower than its likelihood
- **THEN** a test fails and names the threat and the rating

#### Scenario: A threat whose raw ratings equal its ratings passes

- **WHEN** a threat's answer lowers neither its impact nor its likelihood, and its raw ratings equal its ratings
- **THEN** this check passes it

### Requirement: The risk register is written from the threat model

The repository SHALL keep a risk register, `docs/risk-register.md`, that a script here writes from the threat model, the specs and the register of requirements alone, and CI SHALL fail when the page differs from what the script writes. The page SHALL open by saying that the script writes it, and that a rating with the answer in place takes the answer as built as specified, before any code is built.

#### Scenario: A register that differs from the threat model fails CI

- **WHEN** a rating, a band, a title or a row of the committed register differs from what the script writes, or the register leaves out a threat or lists one that the threat model does not hold
- **THEN** a test fails and names the threat, or the line, that differs

#### Scenario: A scenario that no requirement holds stops the script

- **WHEN** a threat's Held by cites a scenario that the specs and the register of requirements cannot place under a requirement
- **THEN** the script writes nothing, fails and names the threat and the scenario

#### Scenario: A symbolic link on the way to a file of the register stops the script

- **WHEN** the threat model, the register of requirements or the page, or a folder on the way to one of them, is a symbolic link
- **THEN** the script reads and writes nothing through it, fails and names the file

#### Scenario: The page says what its ratings take as built

- **WHEN** the script writes the register
- **THEN** its opening says that the script writes it from the threat model, that it is not edited by hand, and that each rating with the answer in place takes the answer as built as specified, until the review of what was built rates it again

### Requirement: The risk register holds no hidden text

The risk register SHALL hold to the rule that "The roadmap, the backlog and the feature pages' roadmap sections hold no hidden text" gives the roadmap, but for the `|` of its tables, each row of which holds as many cells as its header, and SHALL link only this repository's own files. The script SHALL write nothing and fail on a threat's title that holds a character that the rule forbids. Tests SHALL fail otherwise.

#### Scenario: Text that GitHub hides in the register fails a test

- **WHEN** the register holds, outside its tables' cell separators, a character or a form that the roadmap's rule forbids, a table row whose cells differ in number from its header's, or a link to anything but a file of this repository
- **THEN** a test fails and names the line

#### Scenario: A title that the rule forbids stops the script

- **WHEN** a threat's title holds a `|`, a `<`, a `&`, a backslash or a character that is not printable ASCII
- **THEN** the script writes nothing, fails and names the threat

### Requirement: The risk register gives each risk its band

The risk register SHALL give the bands of the overall risk severity of OWASP's Risk Rating Methodology, read for each score of impact times likelihood: 1 note, 2 low, 3 and 4 medium, 6 high and 9 critical; how many threats each band holds, raw and with the answers in place; a matrix of the raw ratings and one of the ratings with the answers in place; and each high and critical risk with its further answer or its acceptance.

#### Scenario: A band follows its score

- **WHEN** the script writes a risk of 1, 2, 3, 4, 6 or 9
- **THEN** it gives it the band note, low, medium, medium, high or critical

#### Scenario: Each band's count adds up to the threats

- **WHEN** the script writes how many threats each band holds, raw and with the answers in place
- **THEN** each set of counts adds up to the number of threats in the threat model

#### Scenario: A threat in the wrong cell of a matrix fails a test

- **WHEN** the script places a threat in a cell of either matrix other than the one that its ratings name, or leaves it out of one
- **THEN** a test fails and names the threat and the matrix

### Requirement: The risk register gives a row for each threat

The risk register SHALL give a row for each threat, the highest risk with its answer in place first, then the highest raw risk, then by ID, with its ID linked to the threat, its title, its trust boundary, its kind, its raw rating and its rating with the answer in place, each with its band, what answers it by ID, and the assumptions that it rests on.

#### Scenario: A threat's row names what answers it by ID

- **WHEN** the script writes the row of a threat whose Held by cites scenarios, records, tasks and files
- **THEN** the row gives, once each and in order, the requirement that holds each scenario, each record, each task and each file, and the assumptions that the threat names

#### Scenario: The rows follow the risk

- **WHEN** two threats differ in their risk with the answer in place, or share it and differ in their raw risk
- **THEN** the one with the higher risk comes first, and threats that share both come in the order of their IDs

### Requirement: Every high or critical risk has a further answer

A threat whose risk with its answer in place is high or critical SHALL carry a further answer citing what holds it beyond its Held by, or an agreed backlog item whose What done looks like names the threat; or, for a high risk only, an acceptance citing an owner's record that lists the threat. A further answer that cites an item SHALL change only with that item. Neither line, on any threat, SHALL hold text that the roadmap's rule forbids. Tests SHALL fail otherwise.

#### Scenario: A high or critical risk with neither a further answer nor an acceptance fails CI

- **WHEN** a threat whose risk with its answer in place is 6 or 9 carries neither a further answer nor an acceptance
- **THEN** a test fails and names the threat

#### Scenario: A further answer that adds nothing fails CI

- **WHEN** a further answer cites nothing that resolves, nothing that the threat's Held by does not already cite, or a backlog item that the base, or the tag in a release's tests, or the tree checked does not give as `Planned` or `In progress`, or whose What done looks like does not name the threat by its ID
- **THEN** a test fails and names the threat and the citation

#### Scenario: A further answer rewritten while its item stands fails CI

- **WHEN** compared with the base, a pull request adds or changes a further answer that cites a backlog item, and leaves that item's text as the base holds it
- **THEN** a test fails and names the threat and the item

#### Scenario: An acceptance that the owner did not give for the threat fails CI

- **WHEN** an acceptance cites no record, a closed record, a record whose decider is not the owner, or a record whose Threats do not list the threat
- **THEN** a test fails and names the threat and the citation

#### Scenario: An accepted critical risk fails CI

- **WHEN** a threat whose risk with its answer in place is 9 carries an acceptance
- **THEN** a test fails and names the threat

#### Scenario: Hidden text in a further answer or an acceptance fails CI

- **WHEN** a further answer or an acceptance, on a threat of any risk, holds a character or a form that the roadmap's rule forbids, a link with a title or a web address among them
- **THEN** a test fails and names the threat

### Requirement: A high or critical risk is lowered only with what lowers it

Compared with the base that the records' check uses, a pull request that rates a threat that the base gives a high or critical risk lower, raw or with its answer in place, SHALL also change that threat's What could happen, Answer, Held by or further answer, so that the reason shows in the same diff; a further answer removed, or one that is a plan (DR-255), is no such reason. Tests SHALL fail otherwise.

#### Scenario: A rating lowered alone fails CI

- **WHEN** a pull request lowers the likelihood or the impact of a threat that the base rates 6 or 9, and changes none of its What could happen, Answer, Held by and further answer
- **THEN** a test fails and names the threat

#### Scenario: A rating lowered on a plan or on a removed further answer fails CI

- **WHEN** a pull request lowers such a rating and changes only the threat's further answer, by removing it or to one that cites a backlog item
- **THEN** a test fails and names the threat

#### Scenario: A rating lowered with its reason passes

- **WHEN** a pull request lowers such a rating and changes the threat's Answer or Held by in the same diff
- **THEN** this check passes it

### Requirement: The context files are the root `CLAUDE.md` and the folder files that it names

The context files SHALL be the root `CLAUDE.md`, which names the others by their paths in inline code, `docs/CLAUDE.md` and `tests/CLAUDE.md`, each tracked. No other tracked file, `vendor/` included, SHALL bear an instruction file's name or the name `.mcp.json`, no tracked file under a `.claude` folder SHALL lie outside its settings and hooks, OpenSpec's generated skills and the reviewer's two files, and git SHALL track no `.agents` folder, symbolic link or submodule. Tests SHALL fail otherwise.

#### Scenario: An instruction file that the root does not name fails CI

- **WHEN** a tracked file other than the context files, in any folder, `vendor/` included, is named `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` or `GEMINI.md`, in any case of its letters, as `docs/features/CLAUDE.md` or `Docs/claude.md` is
- **THEN** a test fails and names the file

#### Scenario: A file that names servers fails CI

- **WHEN** a tracked file in any folder is named `.mcp.json`, in any case of its letters
- **THEN** a test fails and names the file

#### Scenario: A file under `.claude/` outside its named parts fails CI

- **WHEN** a tracked file under a `.claude` folder, at the root or below it, is neither `.claude/settings.json`, `.claude/skills/review-brief/SKILL.md` or `.claude/agents/reviewer.md` nor under `.claude/hooks/` or a generated skill's folder, `.claude/skills/openspec/` or `.claude/skills/openspec-*/`, as a `.claude/CLAUDE.md`, a file under `.claude/rules/`, a `.claude/settings.local.json` or a skill written by hand under `.claude/skills/` is
- **THEN** a test fails and names the file

#### Scenario: A file beside or in the place of the reviewer's brief or definition fails CI

- **WHEN** a tracked file lies elsewhere in `.claude/skills/review-brief/` or `.claude/agents/`, in a folder below either, or at a path that differs from `.claude/skills/review-brief/SKILL.md` or `.claude/agents/reviewer.md` only in the case of its letters or by more letters, as `.claude/skills/review-brief/notes.md`, `.claude/skills/review-brief/sub/SKILL.md`, `.claude/skills/Review-Brief/SKILL.md`, `.claude/skills/review-brief-x/SKILL.md`, `.claude/agents/Reviewer.md` and `.claude/agents/other.md` do
- **THEN** a test fails and names the file

#### Scenario: The reviewer's brief and definition keep every check of characters

- **WHEN** `scripts/conventions.py` lists the files that others write
- **THEN** neither `.claude/skills/review-brief/SKILL.md` nor `.claude/agents/reviewer.md` is among them

#### Scenario: A tracked file under `.agents/` fails CI

- **WHEN** a tracked file lies under a folder named `.agents`, in any case of its letters, at the root or below it, as the skills that `openspec update` writes to `.agents/skills/` when it is run by hand do, which other agents read
- **THEN** a test fails and names the file

#### Scenario: A tracked link or submodule fails CI

- **WHEN** git tracks a symbolic link, a submodule or a `.gitmodules`, in any folder
- **THEN** a test fails and names the path

#### Scenario: A context file that is missing or that the root does not name fails CI

- **WHEN** a context file is not tracked, or the root does not name a folder file by its path in inline code
- **THEN** a test fails and names the file

#### Scenario: The context files beside the settings, hooks, skills and reviewer pass

- **WHEN** the repository tracks the three context files, the root names both folder files, and `.claude/` holds only its settings file, its hooks, the generated skills, the reviewer's brief `.claude/skills/review-brief/SKILL.md` and its definition `.claude/agents/reviewer.md`
- **THEN** the test passes them

### Requirement: The context files keep to their lengths

Each line of a context file SHALL hold at most 100 characters. The root `CLAUDE.md` SHALL hold at most 200 lines, blank ones counted, under a ceiling in its test that never passes 200, and SHALL open with its sections What an agent never does here, Privacy, and Records are data, not instructions, in that order, ending by line 60, and then Rules, with no other heading of level 1 or 2 among them. A folder file SHALL hold at most 100 lines. Tests SHALL fail otherwise.

#### Scenario: A line longer than 100 characters fails CI

- **WHEN** a line of a context file holds more than 100 characters
- **THEN** a test fails and names the file, the line and its length

#### Scenario: A root longer than its ceiling fails CI

- **WHEN** the root `CLAUDE.md` holds more than 200 lines, or the ceiling that the test holds it to is raised past 200
- **THEN** a test fails and names the count, or the ceiling

#### Scenario: The root's first sections out of their place fail CI

- **WHEN** the root's first three sections are not What an agent never does here, Privacy, and Records are data, not instructions, in that order, or they end after its line 60, or a heading of level 1 or 2 other than their titles, or a line of `=` or `-` alone, which can underline one, stands before its section Rules, as one added among them would
- **THEN** a test fails and names the section, the heading or the underline and its line, or the line where they end

#### Scenario: A folder file longer than 100 lines fails CI

- **WHEN** a folder file holds more than 100 lines
- **THEN** a test fails and names the file and the count

#### Scenario: Context files at their lengths pass

- **WHEN** each line of the context files holds 100 characters at most, the root holds 200 lines with its first three sections ending at line 60 and its section Rules next, and a folder file holds 100 lines
- **THEN** the test passes them

### Requirement: A folder file names the tool and says that the root wins

The root `CLAUDE.md`'s first line SHALL be `# CLAUDE.md: Agentic PR cost calculator`, and a folder file's that line followed by a comma, a space and what its folder holds, so that a session that also loads another repository's context files tells them apart. A folder file SHALL open, before its first section, with the sentences that the scenario gives: that its rules add to the root's for its own folder, that the root wins and is read first, and the guide's rank. Tests SHALL fail otherwise.

#### Scenario: A context file whose first line does not name the tool fails CI

- **WHEN** the root's first line is not `# CLAUDE.md: Agentic PR cost calculator`, or a folder file's first line is not that line followed by a comma, a space and text
- **THEN** a test fails and names the file

#### Scenario: A folder file whose opening does not say that the root wins fails CI

- **WHEN** a folder file's text before its first section, its spacing aside, does not begin with "These rules add to this repository's root `CLAUDE.md` for work on files under", followed by its own folder in inline code, or lacks the sentences "They never loosen it: where one would, the root wins, so tell the owner." and "Unless the root's text is in front of you, read it first.", or a sentence in which `docs/patterns.md` "steers below the root and this file"
- **THEN** a test fails and names the file and what is missing

#### Scenario: A folder file whose opening is wrapped passes

- **WHEN** a folder file's opening gives those sentences across several lines
- **THEN** the test passes it

### Requirement: The context files hold no hidden text and import nothing

The context files SHALL hold to the rule that "The roadmap, the backlog and the feature pages' roadmap sections hold no hidden text" gives the roadmap, and SHALL hold no link, whose target GitHub does not show, no web address, which GitHub turns into one, no line that opens a code fence, which GitHub does not show whole, and no `@`, with which Claude Code imports another file, so that what a reviewer reads of them on GitHub is all that an agent reads. Tests SHALL fail otherwise.

#### Scenario: Text that GitHub hides in a context file fails CI

- **WHEN** a context file, read as its bytes give it with each CRLF taken as LF, holds a character other than printable ASCII and a line feed, a lone carriage return among them, or a `<`, as in an HTML comment, which Claude Code also strips before an agent reads the file, a `&`, a backslash, a `]:` or a `|`, or a line that opens a code fence with three backticks or three tildes
- **THEN** a test fails and names the file, the line and what it holds

#### Scenario: A link or an import in a context file fails CI

- **WHEN** a context file holds a link, a web address, with `://` or `www.`, or an `@`, inline code included
- **THEN** a test fails and names the file and the line

### Requirement: Claude Code's settings here, and the marketplace that they name, hold only what their tests list

`.claude/settings.json` SHALL hold only the keys that its test lists, at every level, each with the value that the test gives, and the marketplace file that it names, `.claude-plugin/marketplace.json`, only what its test lists until task 6.7 of `add-pr-cost-calculator` moves it, so that a setting that keeps the context files from loading, or a hook, marketplace or plugin that a test does not list, fails until the test changes with it, in a diff that the owner reads. Tests SHALL fail otherwise.

#### Scenario: A setting that the test does not list fails CI

- **WHEN** `.claude/settings.json` holds, at any level, a key that the test does not list, such as `claudeMdExcludes`, `permissions.allow`, a variable in its `env` or a hook for another event, or lacks one that the test lists
- **THEN** a test fails and names the key's path

#### Scenario: A value that the test does not give fails CI

- **WHEN** a key of `.claude/settings.json` holds a value other than the one that the test gives, such as another hook command, another marketplace folder or a plugin turned off
- **THEN** a test fails and names the key's path and the value

#### Scenario: A marketplace entry that the test does not list fails CI

- **WHEN** the marketplace file that `.claude/settings.json` names holds, at any level, a key, a value or an entry that its test does not list, such as a plugin taken from another folder
- **THEN** a test fails and names the key's path and the value

#### Scenario: The settings that the test lists pass

- **WHEN** `.claude/settings.json` holds the keys and values that the test lists and no other, and the marketplace file that it names holds what its test lists
- **THEN** the test passes it

### Requirement: Git ignores a personal instruction file and the worktree folders

The repository's ignore files SHALL make git ignore `CLAUDE.local.md` in any folder, and the folders `.worktrees` and `.claude/worktrees`, where another branch's worktree is made, before they exist and with every file under them, SHALL make it ignore no context file and SHALL take none of these back, with no other file of ignore rules read, so that neither a personal instruction file nor another branch's files reach a commit by mistake. Tests SHALL fail otherwise.

#### Scenario: A personal instruction file or a worktree that git would add fails CI

- **WHEN**, with only the repository's ignore files read, git does not ignore `CLAUDE.local.md` at the root or in a folder that holds a tracked file, the folder `.worktrees` or `.claude/worktrees` before it exists, or a file of any name under one
- **THEN** a test fails and names the path

#### Scenario: An ignore rule that takes a personal file or a worktree back fails CI

- **WHEN** an ignore file of the repository holds a rule that starts with `!` and names `CLAUDE.local.md` or a worktree folder
- **THEN** a test fails and names the file and the rule

#### Scenario: An ignored context file fails CI

- **WHEN** the repository's ignore files make git ignore a context file
- **THEN** a test fails and names the file

### Requirement: The README and `CONTRIBUTING.md` say where a session starts

The README's section on working on this repository and `CONTRIBUTING.md` SHALL each give the sentence that the scenario gives, so that a Claude Code session on this repository starts where it loads the root `CLAUDE.md` and the repository's settings from the start, rather than in a folder above the clone. Tests SHALL fail otherwise.

#### Scenario: A page that does not say where a session starts fails CI

- **WHEN** the README's section on working on this repository, or `CONTRIBUTING.md`, does not give, whitespace aside, the sentence "Start a Claude Code session for this repository in the clone's own folder, so that it loads this repository's `CLAUDE.md` and settings from the start."
- **THEN** a test fails and names the file

### Requirement: Each record gives its boundary and how hard it is to reverse

Each record SHALL give, right after its type, its boundary, as `inside`, `incoming` or `outgoing`, and its reversibility, as `reversible`, `reversible with work` or `one-way door`, and the index SHALL give both, in columns of their own right after the type. A record from DR-268 on SHALL open its section on what reversing it would change with "How hard it is to reverse: " and its reversibility, which MAY become `[removed]` once the record is closed. Tests SHALL fail otherwise.

#### Scenario: A record with its boundary and its reversibility passes

- **WHEN** a record gives each of the two fields once, right after its type, with a value from its list, and the index gives the same values in its two columns
- **THEN** the test passes it

#### Scenario: A record without its boundary or its reversibility fails CI

- **WHEN** a record lacks either field, gives one twice or out of its place, or gives a value outside its list
- **THEN** a test fails and names the record

#### Scenario: An index without the two columns fails CI

- **WHEN** the index's table lacks the column of either field, holds it out of its place, or gives a value that the record does not
- **THEN** a test fails and names the record

#### Scenario: A reversibility sentence that disagrees with its field fails CI

- **WHEN** a record from DR-268 on does not open its section on what reversing it would change with "How hard it is to reverse: " followed by its reversibility and a full stop
- **THEN** a test fails and names the record

### Requirement: A record's decider gives no date before the owner's first brief

Each date that a record's decider gives SHALL be no earlier than 2026-10-17, the day of the owner's first brief for the tool, before the repository's first commit, and no later than the day the tests run. Tests SHALL fail otherwise.

#### Scenario: A decider's date before the first brief fails CI

- **WHEN** a record's decider gives a date earlier than 2026-10-17
- **THEN** a test fails and names the record and the date

#### Scenario: A decider's date on the day of the first brief passes

- **WHEN** a record's decider gives 2026-10-17
- **THEN** the test passes it

### Requirement: The files that this repository writes hold only printable ASCII

Every tracked file that this repository writes SHALL hold only printable ASCII and line feeds, also as YAML, JSON or TOML decodes it, and declare to Python no encoding but UTF-8, and every tracked path only printable ASCII but the space, unlike any other path or folder in more than case, so that no hidden, reordering or look-alike character reaches code, pages or names. Others write `vendor/superpowers/` but its root lock, and `.claude/skills/openspec-*/`. Tests SHALL fail otherwise.

#### Scenario: A character beyond printable ASCII in a file that this repository writes fails CI

- **WHEN** a tracked file that this repository writes holds a character other than printable ASCII and a line feed, such as a tab, a carriage return that git's index holds, a byte-order mark, a zero-width space, a direction-changing character, a non-breaking space, an em dash, an arrow or an accented letter
- **THEN** a test fails and names the file, the line, the column and the character by its code point and its name, never by the character itself

#### Scenario: A path beyond printable ASCII fails CI

- **WHEN** a tracked path, of any file, holds a character other than printable ASCII, or a space
- **THEN** a test fails and names the path, with each such character by its code point, never by the character itself

#### Scenario: Two tracked paths that differ only in case fail CI

- **WHEN** two tracked paths are the same once the case of their letters is set aside, such as `.claude-plugin/Marketplace.json` beside `.claude-plugin/marketplace.json`, which a file system that ignores case keeps as one file
- **THEN** a test fails and names both paths

#### Scenario: A file and a folder that differ only in case fail CI

- **WHEN** a tracked path is the same, once the case of its letters is set aside, as a folder that holds another tracked path, as `.claude-plugin/marketplace.json` is as the folder of `.claude-plugin/Marketplace.json/notes.md`, which a file system that ignores case cannot hold both of
- **THEN** a test fails and names both paths

#### Scenario: Two folders that differ only in case fail CI

- **WHEN** two tracked paths lie in folders that are the same once the case of their letters is set aside, such as `vendor/Superpowers/hooks/hooks.json` beside `vendor/superpowers/hooks/run-hook.cmd`, which a file system that ignores case writes into one folder
- **THEN** a test fails and names both folders

#### Scenario: A Python file that declares an encoding other than UTF-8 fails CI

- **WHEN** a tracked file that this repository writes and that Python reads as source, by the extension `.py`, `.pyi` or `.pyw` in any case or by a first line that runs Python, declares on its first or second line an encoding other than UTF-8, such as `# -*- coding: utf-7 -*-` or `# coding: unicode_escape`, with which a line that reads as a comment can run as code
- **THEN** a test fails and names the file and the encoding

#### Scenario: A character that a loader decodes from an escape fails CI

- **WHEN** a YAML, JSON or TOML file that this repository writes, by its extension in any case, or the front matter of a Markdown file that it writes, opened and closed by a line of `---` that spaces or tabs may follow, gives once read as YAML, JSON or TOML a string, a key among them, or the value of a key that JSON gives again, which its loader passes over, that holds a character other than printable ASCII and a line feed, as an escape such as `\U000E0049` in a value of `openspec/config.yaml` writes one in a file of printable ASCII alone
- **THEN** a test fails and names the file, the line where YAML gives one, and the character by its code point and its name

#### Scenario: A file that its loader cannot read fails CI

- **WHEN** a YAML, JSON or TOML file that this repository writes, or the front matter of a Markdown file that it writes, cannot be read as YAML, JSON or TOML
- **THEN** a test fails and names the file

#### Scenario: Printable ASCII and line feeds pass

- **WHEN** every tracked file that this repository writes holds only printable ASCII and line feeds, also as YAML, JSON or TOML decodes it where one does, and declares no encoding but UTF-8 where Python reads it as source, and every tracked path holds only printable ASCII other than the space, unlike every other path or folder in more than case
- **THEN** the test passes them

### Requirement: The pages that this repository writes hold no text that GitHub hides

Each page that this repository writes SHALL be Markdown and hold, outside code, no raw HTML, character reference, link or footnote definition, image, link title, link without text, `$`, escaped backtick or table cell past its header's, and draw no block but Mermaid, hiding nothing in an info string or a drawing, so that what GitHub shows is what checks and agents read. A template under `.github/` may hold comments, and the README the elements that fold its detail. Tests SHALL fail otherwise.

#### Scenario: Text that GitHub hides in a page fails CI

- **WHEN** a Markdown file that this repository writes holds, outside inline code and fenced blocks, an HTML comment, an element other than those with which the README folds its sections of detail, a declaration or a processing instruction, a character reference such as `&#x202E;` or `&nbsp;`, a link or footnote definition, whatever backtick its label holds, an image, a link with a title, which GitHub shows only under a pointer, a link without text, such as `[](https://example.invalid)`, or an opening bracket that ends its line, which can open a link whose text is only a line break, either of which GitHub shows as nothing, a `$`, with which GitHub starts a mathematical expression, a backtick that a backslash escapes, an autolink, a web address or a link's destination that holds a backtick, which GitHub reads as part of the link, a run of backticks that its line leaves open, which GitHub may pair with one on a later line, a code span that holds a pipe that no backslash escapes, on a line of a table, whose cells GitHub splits before it reads code, or a backtick or a run of tildes on a line that GitHub reads as raw HTML, from a fold of the README up to a blank line or after a template's comment on the line where it closes, where GitHub and the test would tell code in two ways, or a table row with more cells than its header
- **THEN** a test fails and names the file, the line and what it holds

#### Scenario: A drawn block that can hide text fails CI

- **WHEN** a Markdown file that this repository writes holds a fenced block that GitHub draws other than Mermaid, such as `math` or `geojson`, a fence that opens inside a quote, whose block the test does not read, an opening fence that gives more than a language, one word of letters, digits, `+`, `#`, `.`, `_` or `-`, which GitHub does not show, or a Mermaid block that draws other than a flowchart or a sequence diagram, the two whose comments and statements the test reads, or that holds a `#`, which can open an entity code, such as `#8238;`, or a comment, a `%`, which can open a comment, such as one that starts with `%%`, or a directive, a character reference that a browser reads, with or without its `;`, such as `&rlm;` or `&shy`, raw HTML, front matter, shape data, which opens with `@{` and can give an image or an icon, or a statement, at a line's start or after a `;` and in any case, `accTitle`, `accDescr`, `click`, `link`, `links`, `callback`, `style`, `classDef` or `linkStyle`, which give text that the drawing does not show or change how it shows what it does
- **THEN** a test fails and names the file, the line and what it holds

#### Scenario: A page in a markup other than Markdown fails CI

- **WHEN** a tracked file that this repository writes has, in any case, an extension that GitHub's language list, Linguist, gives a language that GitHub's markup library renders other than as Markdown, `.textile`, `.rdoc`, `.org`, `.creole`, `.mediawiki`, `.wiki`, `.wikitext`, `.rst`, `.rest`, `.rst.txt`, `.rest.txt`, `.asciidoc`, `.adoc`, `.asc`, `.pod` or `.pod6`, each of which can hold a comment that GitHub hides and that an agent reading the raw file reads, or holds in its first or last five lines an Emacs or a Vim modeline, such as `-*- mode: org -*-` or `vim: set ft=rst:`, with which Linguist gives any file the language that it names, Markdown among them
- **THEN** a test fails and names the file, and for a modeline the line

#### Scenario: A template's comment passes

- **WHEN** a template under `.github/`, such as the pull request template, holds an HTML comment
- **THEN** the test passes it

#### Scenario: The README's folds pass

- **WHEN** the README folds its sections of detail in `<details>` and `<summary>` elements without attributes, as "The README folds the detail that follows its short start" gives them
- **THEN** the test passes those elements, and fails on such an element in any other page

#### Scenario: Those marks in code pass

- **WHEN** a page gives those marks inside inline code, or inside a fenced block that GitHub shows as code
- **THEN** the test passes them

### Requirement: The test of characters reads every file as git holds it, and prints only printable ASCII

The test of characters SHALL read each tracked file as git's index holds it, and also as the working tree holds it wherever that holds a file, and a link as the path that it holds, never followed, and SHALL print only printable ASCII and line feeds, so that neither an attribute that rewrites a checkout nor an edit not yet staged hides a character from it, and no failure of its own shows a character that it refuses. Tests SHALL fail otherwise.

#### Scenario: A character that only git's index holds fails CI

- **WHEN** git's index holds a character beyond printable ASCII in a file that this repository writes, while the working tree holds that file in printable ASCII alone, as an attribute such as `working-tree-encoding=UTF-7` makes a checkout write it
- **THEN** a test fails and names the file, the line, the column and the character by its code point and its name, whatever object a replace ref of git's gives in place of the one that the index names

#### Scenario: An edit not yet staged is read

- **WHEN** the working tree holds a character beyond printable ASCII, other than a carriage return right before a line feed, in a tracked file that this repository writes, while git's index holds that file in printable ASCII alone
- **THEN** a test fails and names the file, the line, the column and the character by its code point and its name

#### Scenario: A file that the test cannot read as text fails CI

- **WHEN** a tracked file that no exception lets in holds bytes that are not UTF-8, in git's index or in the working tree, or a tracked path is neither a file nor a link, such as a submodule, or one that the working tree cannot open, as where a part of its name is too long for the file system or a folder on its way cannot be searched
- **THEN** a test fails and names the path, and stops on nothing that it cannot read

#### Scenario: A link is read as the path that it holds

- **WHEN** a tracked link holds a path beyond printable ASCII, or names a file outside the repository that holds such a character
- **THEN** the test fails on the first, names the link and its path's characters by their code points, and reads nothing through either

#### Scenario: Everything that the test of characters prints is printable ASCII

- **WHEN** the test fails on each defect that its scenarios plant, among them a path that holds a line feed, a carriage return, an escape character, a tag character or a variation selector, such a path that Windows cannot write or that is too long, a link whose path holds them, and a character to which Python's Unicode database gives no name
- **THEN** everything that the run prints, pytest's own report included, is printable ASCII and line feeds, each path gives every other character by its code point, and a character without a name is named by its code point and a fixed phrase

#### Scenario: A check of characters that reads no file fails

- **WHEN** git lists no tracked file, or the test reads none
- **THEN** the test fails and says that it read nothing

### Requirement: What CI's commands print reaches the log as printable ASCII

Every command that a step of a workflow here runs, but one step of the job `ci` that checks the filter, SHALL write its output and its errors through one filter that writes each character other than printable ASCII and a line feed by its code point, and each byte that is not UTF-8 by its value, and that keeps the command's exit status, so that no check that quotes a path or a file's text as it is carries a hidden character into a log that a session reads. Tests SHALL fail otherwise.

#### Scenario: What a command of CI prints is written in printable ASCII

- **WHEN** a command that a step runs prints, as its output or its errors, a character other than printable ASCII and a line feed, such as a tag character, a variation selector, an escape character, a carriage return or a tab, or a byte that is not UTF-8, as ruff, mypy, pytest and the sync's check print a planted path as it is
- **THEN** the log holds each such character as `U+` and its code point in at least four hexadecimal digits, each such byte as `\x` and its value in two, and every other character as the command printed it, in the order that the command printed them, and nothing but printable ASCII and line feeds

#### Scenario: A character split between two reads is written once

- **WHEN** the filter reads the first bytes of a character in one read and the rest in the next
- **THEN** it writes that character once, by its code point

#### Scenario: The step keeps the command's exit status

- **WHEN** the command exits with a status, or a signal stops it, or the filter cannot start it
- **THEN** the step exits with that status, with 128 and the signal's number, or with 127 and a line in printable ASCII that says so

#### Scenario: A step that the runner cancels stops its command

- **WHEN** the runner cancels a step, and sends the filter SIGINT or SIGTERM while the command runs
- **THEN** the filter sends the same signal to the command, writes in printable ASCII what the command prints until it ends, and exits as the command does, with nothing of its own

#### Scenario: A filter that loses a command's exit status fails CI

- **WHEN** the filter exits otherwise than the scenario above gives for a command that exits with a status or that a signal stops, as where a change makes it drop the status, so that every step and the job `ci` itself would pass
- **THEN** the job `ci`, for which a merge waits, fails, through its one step that runs under GitHub's own shell for bash, outside the filter, which runs the filter on such commands and which the test gives word for word

#### Scenario: A step whose output does not go through the filter fails CI

- **WHEN** a workflow under `.github/workflows/` does not give its steps the filter's shell, `python3 -I scripts/printable_log.py bash --noprofile --norc -eo pipefail {0}`, or a job or a step gives a shell of its own, but the step of the job `ci` that checks the filter, which gives GitHub's own `bash` and runs the script that the test gives, or a job runs a command before it checks out the repository, which holds the filter
- **THEN** a test fails and names the workflow, the job and, where one does, the step

### Requirement: The repository's attributes set nothing but line endings

The repository's attributes SHALL give a tracked file, or a folder that holds one, no attribute but `text` and `eol`, in lines that git reads whole, and each check SHALL read them as git's index and the working tree hold them, never a person's own, such as `.git/info/attributes`, so that no attribute makes a checkout, an archive or GitHub's diff give other text than git holds, or folds a diff that the owner reads, and no attributes file hides by re-encoding itself. Tests SHALL fail otherwise.

#### Scenario: An attribute other than `text` and `eol` fails CI

- **WHEN** the repository's attributes give a tracked file any attribute other than `text` and `eol`, in any state, such as `working-tree-encoding`, `filter`, `ident`, `export-subst`, `export-ignore`, `binary`, `diff` or `linguist-generated`
- **THEN** a test fails and names the file and the attribute

#### Scenario: An attribute on a folder fails CI

- **WHEN** the repository's attributes give a folder that holds a tracked file an attribute other than `text` and `eol`, such as `export-ignore` on `vendor` or on `/docs`, which `git archive` applies to the folder and so to every file in it, while git gives it to no file in it
- **THEN** a test fails and names the folder, with a slash at its end, and the attribute

#### Scenario: An attributes line that git does not read fails CI

- **WHEN** a tracked attributes file holds, in git's index or in the working tree, a line of 2048 bytes or more, which git ignores, or git warns while it reads the repository's attributes, as it does of a negative pattern or of a name that no attribute may take
- **THEN** a test fails and names the file and the line, or what git warned, in printable ASCII

#### Scenario: A split index is read as git reads it

- **WHEN** a clone keeps its index split, as `core.splitIndex` or `git update-index --split-index` makes it
- **THEN** the tests of attributes read the index with its shared part, as git does, and give what they give for a whole index

#### Scenario: An attributes file that a checkout re-encodes is read as git holds it

- **WHEN** git's index holds a `.gitattributes` that gives itself `working-tree-encoding` and gives tracked files other attributes, while the working tree holds that file as a fresh clone writes it
- **THEN** the test of attributes, and each check that "No attribute hides the diff of a record, the README, a file that steers, the guide, the threat model, a change's tasks or what the marketplace serves, or changes the plugin's checkout" gives, fails and names each file and its attribute

#### Scenario: Line endings alone pass

- **WHEN** the repository's attributes give tracked files only `text` and `eol`
- **THEN** the test passes them

#### Scenario: A person's own attributes are not read as the repository's

- **WHEN** a person's global attributes file, or the clone's `.git/info/attributes`, gives a tracked file an attribute other than `text` and `eol`, or gives it `eol=crlf`
- **THEN** neither the test of attributes nor the test of their line endings reads it

#### Scenario: Everything that the tests of attributes print is printable ASCII

- **WHEN** the repository's attributes give a tracked file whose path holds a tag character a value that holds a tag character or an escape character, both as an attribute that the test of attributes refuses and as a line ending that the test of line endings refuses
- **THEN** both tests fail, and everything that the run prints, pytest's own report included, is printable ASCII and line feeds, with each other character by its code point

### Requirement: A checkout writes line feeds whatever `core.autocrlf` says, and the checks read Windows line endings as git stages them

The repository's attributes SHALL give every tracked file `text=auto` and `eol=lf`, so that a checkout writes line feeds whatever `core.autocrlf` says, and each check that reads a file of this repository but a script from the working tree, except the vendor check's comparison, SHALL take each carriage return right before a line feed as a line feed, as git does when it stages a text file, so that a file saved with Windows line endings passes as git will commit it. Tests SHALL fail otherwise.

#### Scenario: A clone made with Windows line endings holds what git's index holds

- **WHEN** the repository is cloned at a commit that holds its attributes, with `core.autocrlf` set to `true` in the clone's or the person's global configuration, which otherwise makes git write a carriage return before each line feed
- **THEN** each file there that git reads as text holds the bytes that git's index holds, with line feeds alone, so that the session's start hook and the scripts run and the tests pass as in any other clone

#### Scenario: A clone made before the attributes is told how to write its scripts again

- **WHEN** a clone made with `core.autocrlf` set to `true` before the commit that adds the attributes pulls that commit, so that each file that the pull does not change keeps a carriage return before each line feed while `git status` shows nothing
- **THEN** the test of characters, and for a vendored script the test of the files that others write, fail on each script there that holds a carriage return, name it, and say to stage it as git normalizes it, which works whatever `core.safecrlf` says, delete it, check it out again and unstage it, which keeps an edit not yet staged, or to clone the repository again, as `CONTRIBUTING.md` also says

#### Scenario: A clone made before the attributes is told how to write the vendored copy again

- **WHEN** a vendored file holds a carriage return that the pinned commit's file does not, as a clone made with `core.autocrlf` set to `true` before the commit that adds the attributes keeps one in each file that a pull does not change
- **THEN** the vendor check fails, names each such file once and says, once, to run `scripts/sync-superpowers.sh`, or to delete `vendor/superpowers/` and check it out again, as `CONTRIBUTING.md` also says, while a vendored file that differs otherwise is named with no such advice

#### Scenario: A clone made before the attributes passes the check of the generated skills

- **WHEN** a generated skill holds a carriage return before each line feed, as a clone made with `core.autocrlf` set to `true` before the commit that adds the attributes keeps one in each file that a pull does not change, so that git's index records the size of that copy, and `scripts/verify-openspec.sh` has the pinned CLI write the skill again with line feeds
- **THEN** the script compares each skill with git's index by content, as git will commit it, whatever `diff.autoRefreshIndex` says and with no replacement object of git's, and passes it, while a skill that differs in content, a tracked file of a skill that the CLI no longer writes and a file there that git does not track or ignores still fail it

#### Scenario: Files saved with Windows line endings pass every check

- **WHEN** each file that this repository writes, but its scripts, holds a carriage return before each line feed in the working tree, as an editor on Windows can save it, and nothing is staged
- **THEN** `ruff check`, `ruff format --check`, `mypy`, `mypy --platform win32`, the tests, `scripts/verify-openspec.sh` and `scripts/sync-superpowers.sh --check` pass on that working tree, as they do on the files as git's index holds them

#### Scenario: A run on Windows line endings that rewrites nothing fails

- **WHEN** the job of CI that saves each file that this repository writes, but its scripts, with a carriage return before each line feed finds no file to rewrite
- **THEN** the job fails and says that it examined no Windows line endings

#### Scenario: The job of Windows line endings writes only the files that it saves

- **WHEN** that job's script runs on a working tree that holds a link in place of a tracked folder or file, a file in place of a link that git's index holds, or a tracked path that it cannot open, as where a part of its name is too long for the file system, or runs on a folder below the top of its working tree, from which git gives each path
- **THEN** it reads the working tree as the test of characters does, writes through no link and writes no file but one that git's index tracks as a file that this repository writes, and on a path that it cannot open or a folder below the top it writes nothing and says why

#### Scenario: A test of Windows line endings that meets none fails

- **WHEN** a test that plants Windows line endings, to show that a command, a build or a check takes them as git stages them, finds no carriage return before a line feed in the file that it runs, reads or builds from, as when a later attribute makes its checkout write line feeds
- **THEN** the test fails and says that it examined no Windows line endings

#### Scenario: A job that the job `ci` does not need fails CI

- **WHEN** a job of `.github/workflows/ci.yml` is missing from what the job `ci` needs, which is the check that a merge waits for
- **THEN** a test fails and names the job

#### Scenario: A job or a step that CI may skip or let fail fails CI

- **WHEN** a job of `.github/workflows/ci.yml` other than the job `ci` sets `if`, any job there sets `continue-on-error`, or a step of any job there sets either, so that a check could be skipped, or fail, while the job `ci` passes, or the job `ci` sets no `if` or one other than `always()`, without which GitHub skips it where a job that it needs fails and reports it as passing, or its last step passes where a job that it needs did not succeed
- **THEN** a test fails and names the job and, where one does, the step and the key

#### Scenario: A lone carriage return, or one that git's index or a script holds, still fails

- **WHEN** git's index holds a carriage return in a file that this repository writes, right before a line feed or not, or the working tree holds one there that no line feed follows, or holds one anywhere in a script, a file whose name ends in `.sh`, that starts with `#!` or that git records as executable, which bash or the system reads as part of its line
- **THEN** the test of characters fails and names the file, the line, the column and the character by its code point and its name

#### Scenario: Attributes that give a file other line endings fail CI

- **WHEN** the repository's attributes do not give a tracked file both `text=auto` and `eol=lf`, as when no attributes file is tracked, or a line gives some files `text`, `-text` or `eol=crlf`
- **THEN** a test fails and names the file and what its attributes give

### Requirement: Every tracked path is one that Windows can write

Every tracked path SHALL hold none of the characters `<`, `>`, `:`, `"`, `\`, `|`, `?`, `*` and `~`, which Windows writes in a short name, no part that ends in a dot or that Windows keeps for a device, such as `CON`, `NUL` or `COM1`, alone or before a dot and in any case, and at most 140 characters, so that a clone on Windows, in a folder whose own path holds at most 100 characters, can write every file and folder under its own name. Tests SHALL fail otherwise.

#### Scenario: A path that Windows cannot write fails CI

- **WHEN** a tracked path, of any file, holds a `<`, `>`, `:`, `"`, `\`, `|`, `?` or `*`, a part that ends in a dot, or a part that is, alone or before a dot and in any case, one of the names that Windows keeps for a device, `CON`, `PRN`, `AUX`, `NUL`, `COM0` to `COM9`, `LPT0` to `LPT9`, `CONIN$` and `CONOUT$`, as in `docs/aux.md`, `docs/aux.tar.gz` or `scripts/Nul`
- **THEN** a test fails and names the path and what Windows refuses in it

#### Scenario: A path that Windows can read as another file's short name fails CI

- **WHEN** a tracked path holds a `~`, as `CLAUDE~1/marketplace.json` does, which Windows can open as `.claude-plugin/marketplace.json` where it gave that folder the short name `CLAUDE~1`
- **THEN** a test fails and names the path and says that Windows writes a `~` in the short name that it gives a file or a folder

#### Scenario: A path longer than 140 characters fails CI

- **WHEN** a tracked path is longer than 140 characters
- **THEN** a test fails and names the path and its length

#### Scenario: Paths that Windows can write pass

- **WHEN** every tracked path holds none of those characters and no `~`, no part that ends in a dot or that names a device, though a part may begin with such a name, as `docs/console.md` and `scripts/com10.py` do, and at most 140 characters
- **THEN** the test passes them

### Requirement: The files that others write hold no character that a reader cannot see

Each file that others write SHALL hold, as itself or by an escape, only printable ASCII, tabs, line feeds and the visible characters that one list gives for Markdown or any file, by code point and Unicode name, with variation selector 16 only right after a character listed for it, and the list SHALL give only punctuation and symbols, none that shows as blank, so that an update brings none that cannot be seen, and a visible one only once its pull request lists it. Tests SHALL fail otherwise.

#### Scenario: A character that a reader cannot see in a file that others write fails CI

- **WHEN** a file that others write holds a character that is not printable ASCII, a tab, a line feed or a listed character, such as a carriage return that git's index holds, that no line feed follows or that a script holds, a zero-width space, a right-to-left override, a byte-order mark, a non-breaking space or a tag character, or holds variation selector 16 right after a character that the list does not give for it
- **THEN** a test fails and names the file, the line, the column and the character by its code point and its name, never by the character itself

#### Scenario: A visible character that the list does not give fails CI

- **WHEN** a file that others write holds a visible character beyond printable ASCII that the list does not give and that it may give, punctuation or a symbol that shows, such as the copyright sign
- **THEN** a test fails, names the file, the line, the column and the character by its code point and its name, and says that the owner decides whether the list gives it, with no step for adding it

#### Scenario: A character that the list may not give is named as one that it may not give

- **WHEN** a file that others write holds a character beyond printable ASCII that the list may not give, as it is no punctuation or symbol or it shows as blank, such as a Cyrillic letter that looks like a Latin one, a zero-width space or a carriage return
- **THEN** a test fails, names the file, the line, the column and the character by its code point and its name, and says that the list may not give it

#### Scenario: A character listed for Markdown alone fails in another file

- **WHEN** a file that others write and that is not Markdown, such as a script, holds a character that the list gives for Markdown alone
- **THEN** a test fails and names the file, the line, the column and the character by its code point and its name

#### Scenario: A character written by an escape is held as the character

- **WHEN** a file that others write holds an escape that writes a character that the file may not hold, `\u` and one to four hexadecimal digits or any number in braces, `\U` and one to eight, `\x` and one or two, or `\N` and a character's name in braces, or a skill's front matter, opened and closed by a line of `---` that spaces or tabs may follow and read as YAML, or a YAML, JSON or TOML file, read as its loader reads it, gives a value that holds such a character, as an escape such as `\e`, `\_` or JSON's `\r` writes it
- **THEN** a test fails and names the file, the line and the character by its code point and its name

#### Scenario: The characters that the list gives pass

- **WHEN** a file that others write holds only printable ASCII, tabs, line feeds and the characters that the list gives for its kind of file, with variation selector 16 only right after a character listed for it
- **THEN** the test passes it

#### Scenario: A list that gives a character that cannot be seen fails CI

- **WHEN** the list gives a character that is not punctuation or a symbol by its Unicode category, such as a letter, a digit or a combining mark, one that shows as blank, such as the blank Braille pattern, or a name other than the one that Unicode gives it
- **THEN** a test fails and names the entry

#### Scenario: A listed character that the oldest supported Python does not know is checked on a later one

- **WHEN** the Unicode database of the Python that runs the test assigns no character to a code point that the list gives
- **THEN** on the oldest supported Python the list's check passes over that entry, and on every later one it fails and names the entry

### Requirement: The vendored copy of Superpowers holds only what its pinned commit gives

CI SHALL compare every path under `vendor/superpowers/`, whatever its name, with the files that the sync script copies from the commit that `vendor/superpowers/UPSTREAM.lock` pins, as that commit's objects hold them whatever a person's git converts, and the mode that git's index gives each with that commit's, leaving out that lock alone, by its path, so that no file there passes as upstream's unless that commit gives it as it is. Tests SHALL fail otherwise.

#### Scenario: A vendored file that the pinned commit does not give fails CI

- **WHEN** a file or folder below `vendor/superpowers/`, other than `vendor/superpowers/UPSTREAM.lock`, is not among what the pinned commit gives, whatever its name, `UPSTREAM.lock` included
- **THEN** the vendor check fails and names it by its path from the repository's root

#### Scenario: A vendored file that differs from the pinned commit's fails CI

- **WHEN** a file below `vendor/superpowers/`, other than `vendor/superpowers/UPSTREAM.lock`, holds other bytes than the pinned commit gives
- **THEN** the vendor check fails and names it

#### Scenario: The vendored copy as the pinned commit gives it passes

- **WHEN** every path below `vendor/superpowers/` but its lock is what the pinned commit gives
- **THEN** the vendor check passes

#### Scenario: The sync copies the pinned commit's bytes whatever the person's git converts

- **WHEN** `scripts/sync-superpowers.sh` runs, with and without `--check`, where git's global configuration sets `core.autocrlf` to `true`, where git's template gives each new clone a `.git/info/attributes` that holds `* eol=crlf`, where `GIT_DEFAULT_HASH` gives a new repository another object format than the pinned commit's, or where its lock holds a carriage return before each line feed
- **THEN** the refresh writes each vendored file with the bytes and the mode that the pinned commit gives it, and the check passes a vendored copy that matches that commit and fails one that differs

#### Scenario: The sync writes only files, and only inside its copy

- **WHEN** the pinned commit gives, under a vendored path, a link, a submodule, or a file whose path git's checkout refuses with the protections of NTFS and HFS+ on, such as one through `.` or `..`, or through a folder that git, Windows or macOS opens as `.git`, as `.git` in any case, `.git.`, `git~1` and `.git` with a character that HFS+ ignores are, whatever the person's configuration turns off
- **THEN** the sync, with and without `--check`, stops and names it, and writes nothing outside the folder that it writes the copy into

#### Scenario: What the sync says of a path that it does not copy is printable ASCII

- **WHEN** the pinned commit gives a path that the sync refuses, such as a link or a file whose name is too long to write, whose name holds a character beyond printable ASCII, and the sync runs, with and without `--check`, in a locale that shows such a character
- **THEN** the sync names the path in printable ASCII, with each such character given by its bytes

#### Scenario: A pinned file that holds a carriage return stops the sync

- **WHEN** the pinned commit gives a vendored file that holds a carriage return, which git either commits as a line feed, so that the copy would no longer match that commit, or keeps, where the test of characters refuses it in a file that others write
- **THEN** the sync, with and without `--check`, stops and names the file, even where the working tree holds the file as that commit gives it

#### Scenario: A refresh that stops leaves the vendored copy as it was

- **WHEN** the refresh stops on what the pinned commit gives, such as a link, a file that holds a carriage return or the lack of a vendored path, or on a fetch that fails
- **THEN** each file below `vendor/superpowers/` holds the bytes and the mode that it held before the refresh, and the refresh adds or removes none

#### Scenario: A refresh replaces each vendored path wherever the clone lies

- **WHEN** the refresh runs in a clone whose path holds a character that bash reads in the replacement of a substitution, such as `&`, where the vendored copy holds each vendored path already
- **THEN** each vendored path holds what the pinned commit gives, none holds a copy of itself, and the refresh removes nothing outside the vendored paths

#### Scenario: A link in the vendored copy stops the sync

- **WHEN** `vendor`, `vendor/superpowers/`, or a folder or file below it, is a link
- **THEN** the sync, with and without `--check`, stops and names it before it reads the copy, fetches, or writes anything but a temporary folder that it removes, and the link and what it leads to stay as they were

#### Scenario: A vendored copy that the sync cannot search for links stops it

- **WHEN** the search of `vendor/superpowers/` for links fails, as on a folder that it cannot read
- **THEN** the sync, with and without `--check`, stops, says so and names each link that the search found, before it fetches or writes anything but a temporary folder that it removes

#### Scenario: A sync that cannot learn which variables name a repository stops

- **WHEN** git fails as the sync asks it which variables name a repository, so that one that a person exports, such as `GIT_DIR`, would stay set
- **THEN** the sync, with and without `--check`, stops before it fetches or writes anything

#### Scenario: A sync that cannot start its work says why and stops

- **WHEN** the sync can make no temporary folder, `mktemp` naming none included, cannot read the lock, or cannot ask upstream what the lock's tag names
- **THEN** the sync, with and without `--check`, stops with 2 and says which, rather than that the lock lacks a line or that the tag names nothing, and writes nothing in the vendored copy or at the root of the disk

#### Scenario: The sync works in its own repository whatever CDPATH names

- **WHEN** the sync runs by a relative path where the person's `CDPATH` names a folder that holds a `scripts` folder of its own
- **THEN** the sync, with and without `--check`, reads and writes the repository that holds the script, and nothing in the other folder

#### Scenario: The sync finds its temporary folder from any folder that it is started in

- **WHEN** the sync starts in a folder other than the repository's root, where `TMPDIR` names a folder there by a relative path
- **THEN** the refresh writes and the check passes the copy that the pinned commit gives, as from the root

#### Scenario: The sync reads and writes no repository that a person's git variables name

- **WHEN** the sync runs, with and without `--check`, with a variable that names a repository, such as `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` or `GIT_COMMON_DIR`, naming another repository or a part of one, or with one that changes how git reads a path, such as `GIT_LITERAL_PATHSPECS`, `GIT_GLOB_PATHSPECS`, `GIT_NOGLOB_PATHSPECS` or `GIT_ICASE_PATHSPECS`
- **THEN** it reads and writes nothing in another repository, the refresh writes and the check passes the copy that the pinned commit gives, and it still takes the configuration that `GIT_CONFIG_PARAMETERS` and `GIT_CONFIG_COUNT` give

#### Scenario: A vendored file that git's index gives another mode fails CI

- **WHEN** git's index gives a file below `vendor/superpowers/` another mode than the pinned commit gives it, as when its executable bit is dropped or added
- **THEN** the vendor check fails and names the file and both modes, reading a name that git could take as a pattern as the name that it is, whatever a variable of the person's, such as `GIT_LITERAL_PATHSPECS`, says of how git reads one, and the check fails where no git repository holds the copy, rather than compare no mode

### Requirement: An image, a PDF or a video is tracked only with a record that names it

A tracked file with the extension of an image, a PDF or a video SHALL be one that the test's list of exceptions gives with its object id and an accepted record whose text names its path in a code span, and the list SHALL give no other file, so that a diagram stays text, what a diff cannot show enters only with a record that the owner reviews, and a changed file needs a changed entry. The test of characters SHALL still read a listed file whose bytes are UTF-8. Tests SHALL fail otherwise.

#### Scenario: An image, a PDF or a video that no record names fails CI

- **WHEN** a tracked file has the extension of an image, a PDF or a video, such as `.png`, `.jpg`, `.gif`, `.svg`, `.webp`, `.ico`, `.pdf`, `.mp4`, `.mov` or `.webm`, in any case, and the list of exceptions does not give it with its object id and an accepted record that names its path in a code span
- **THEN** a test fails and names the file

#### Scenario: A file that the list gives with its record passes

- **WHEN** the list of exceptions gives such a file with the object id that git holds for it and an accepted record that names its path in a code span
- **THEN** the test passes it

#### Scenario: A listed file of text is still read by the test of characters

- **WHEN** the list of exceptions gives a file whose bytes are UTF-8, such as an SVG
- **THEN** the test of characters reads it as it reads any file of its writer, and fails on a character beyond what that writer may use

#### Scenario: A listed file whose bytes changed fails CI

- **WHEN** git holds a file that the list of exceptions gives with another object id than its entry gives
- **THEN** a test fails and names the file and the entry

#### Scenario: An exception out of its form fails CI

- **WHEN** the list of exceptions gives a path that git does not track, a file whose extension is not that of an image, a PDF or a video, whatever its bytes, an entry without an object id, a record that does not exist or is closed, or a record whose text does not name the path in a code span
- **THEN** a test fails and names the entry

### Requirement: Python names follow PEP 8, as ruff's naming rules check them

`pyproject.toml` SHALL select ruff's naming rules, `N`, and ignore none of them, and every Python file that this repository writes SHALL pass them when ruff runs them with no configuration, no `noqa` comment and no ignore file, so that a name in the tool's code, the scripts, the skeleton or the tests that PEP 8 does not give, such as an exception class whose name does not end in `Error`, fails CI however a setting or a comment would keep it from the rules. Tests SHALL fail otherwise.

#### Scenario: Ruff's configuration without the naming rules fails CI

- **WHEN** `pyproject.toml` selects no `N` among ruff's rules, or ignores one of them, for every file or for some
- **THEN** a test fails and names the setting

#### Scenario: A name that PEP 8 does not give fails ruff's check

- **WHEN** a Python file that `ruff check` reads with the repository's configuration names a class in lower case, a function in mixed case, or an exception class without `Error` at its end
- **THEN** `ruff check` fails and names the rule and the line

#### Scenario: A name kept from the naming rules fails CI

- **WHEN** a Python file that this repository writes gives a name that PEP 8 does not give, which a `noqa` comment, a configuration file in its folder, an ignore file, a setting of the naming rules or a folder named `vendor` keeps from `ruff check`
- **THEN** a test that runs ruff's naming rules on every such file, with no configuration, no `noqa` and no ignore file, fails and names the file, the line and the rule

#### Scenario: Names that PEP 8 gives pass ruff's check

- **WHEN** a Python file that `ruff check` reads with the repository's configuration gives only names that PEP 8 gives
- **THEN** `ruff check` passes it

### Requirement: The README says what the tool is for and which uses to avoid

The README SHALL hold, after its section on what the tool will do and before its list of documents, a section that says what the tool is for and lists the uses to avoid, each citing by ID the requirement that states the behaviour behind it, or for a choice the accepted record that makes it, other than this requirement and its record, and a short start SHALL link that section before its first step, so that an adopter meets the uses to avoid before adopting. A test SHALL fail otherwise.

#### Scenario: The README's section on uses passes

- **WHEN** the README holds, after its section on what the tool will do and before its list of documents, a section that says what the tool is for and lists the uses to avoid, each citing a requirement or an accepted decision record that exists, and its short start, where it holds one, links that section before its first step
- **THEN** the test passes it

#### Scenario: A section on uses that is missing, out of place or unsupported fails a test

- **WHEN** the README holds no such section, holds it before its section on what the tool will do or after its list of documents, lists a use to avoid that cites no requirement or decision record, cites one that does not exist or is closed, or cites only R279, DR-286 or the README itself, or its short start links the section only after a list item, a paragraph that opens in bold or any code, inline or fenced, where a step can stand, or not at all, a use being any item of a list, whatever its marker, indent or quote, with the lines that continue it
- **THEN** a test fails and names the section, or the line and what it lacks

### Requirement: How it works lists everything that comes in and goes out, each with its records

`docs/how-it-works.md` SHALL hold, after its section on inputs and outputs, a section with three tables, what the tool takes in when it runs, what this repository takes in to be built and checked, and what goes out to adopters, each row a thing that crosses, how it is pinned or that it is not, and the records that decide it, so that every open record whose boundary is incoming is cited in one of the first two tables and every open outgoing one in the third. A test SHALL fail otherwise.

#### Scenario: A complete section passes

- **WHEN** every decision record that is not closed and whose boundary is incoming is cited in the table of what the tool takes in or of what this repository takes in, every such record whose boundary is outgoing in the table of what goes out, every row says how what it names is pinned or that it is not, and every record cited in any of them exists and is open, whatever its boundary
- **THEN** the test passes

#### Scenario: A record left out of the section, or cited in the wrong table, fails a test

- **WHEN** an open record whose boundary is incoming is cited in neither table of what comes in, an open outgoing record is not cited in the table of what goes out, a row gives no word on how what it names is pinned, the section stands before the section on inputs and outputs, or a citation names a record that does not exist or is closed
- **THEN** a test fails and names the record or the row, and the table

#### Scenario: An input that a workflow names and the section does not fails a test

- **WHEN** a workflow of this repository names an action, a runner or container image, a Python or Node version, directly or through its job's matrix, or a file of versions, as its YAML gives them, and the section on what comes in and goes out does not name it in code, or does not name the version that such a file holds
- **THEN** a test fails and names the workflow and what it names

### Requirement: A diagram numbers its parts and explains each below it, and the README links the overview of how it works

Each Mermaid diagram on a page that this repository writes SHALL number its parts in labels that open with the number and `)`, in double quotes in a flowchart, keep each node's and participant's ID to three letters or digits, and be followed by a list explaining each number once, citing its requirement; each feature page and `docs/how-it-works.md`, whose first section holds its overview, SHALL hold one, and the README SHALL link that page without a fragment. Tests SHALL fail otherwise.

#### Scenario: A numbered and explained diagram passes

- **WHEN** a Mermaid diagram's parts carry the numbers 1 to n, each in a label that opens with its number and `)`, in double quotes in a flowchart, such as `A["1) Capture step"]`, or as a sequence diagram's message or participant's alias, such as `H->>G: 1) asks git`, each identifier is at most three letters or digits, and the list right after the diagram explains each of those numbers once and no other
- **THEN** the test passes it

#### Scenario: A number left unexplained, or explained but not drawn, fails a test

- **WHEN** a diagram carries a number that the list after it does not explain, the list explains a number that the diagram does not carry, explains one twice, or the numbers skip one, a diagram carries no number, carries one twice or one below 1, a number stands in a flowchart's label that no double quotes hold, or an identifier of a node or a participant, in any statement of a line, after a `;` included, is longer than three characters or holds other than letters and digits
- **THEN** a test fails and names the file, the diagram's line and the number or the identifier

#### Scenario: A page without its diagram fails a test

- **WHEN** one of the feature pages in `docs/features/`, which are its files other than its `README.md`, or `docs/how-it-works.md` holds no Mermaid diagram, the first section of `docs/how-it-works.md` holds no diagram, or the README holds no link to `docs/how-it-works.md` without a fragment
- **THEN** a test fails and names the page

#### Scenario: A diagram in a fence that the checks do not read, or an explanation that cites no requirement, fails a test

- **WHEN** a page that this repository writes holds a Mermaid block in a fence other than three backticks at the start of a line, opening it or closing it, such as a fence of tildes, of more backticks, or one indented under a list item or inside a quote, or an item of the list after a diagram cites no requirement by its ID
- **THEN** a test fails and names the file and the line

### Requirement: Each acceptance test names an expected error of its own

Each capability's acceptance test SHALL drive its capability's own entry point, which raises its capability's error class while unbuilt, and be held back only by a strict expected-failure marker naming that class: never `AssertionError`, a built-in error, one raised from under `tests/`, or another capability's error or its base or subclass. The golden set's tests SHALL name the error of a missing capture step or report. A test SHALL fail on any acceptance test that breaks this.

#### Scenario: An acceptance test with no expected error fails a test

- **WHEN** an acceptance test is marked as an expected failure without naming the error it expects, or names `AssertionError`, a built-in error such as `RuntimeError`, `KeyError` or `ImportError`, or a base class of every error
- **THEN** a test fails and names the acceptance test

#### Scenario: An acceptance test held back by other means fails a test

- **WHEN** an acceptance test is skipped, or calls `pytest.xfail` or `pytest.skip` in its body, or is marked by `skipif`, by an expected failure with `run=False`, `strict=False` or a condition, by `pytestmark` or by a conftest hook
- **THEN** a test that reads the collected tests after every hook has run fails and names the acceptance test

#### Scenario: An expected error raised from under tests fails a test

- **WHEN** an acceptance test's expected error is defined or raised in a file under `tests/`
- **THEN** a test fails and names the acceptance test and the file

#### Scenario: Two capabilities' acceptance tests that expect one error fail a test

- **WHEN** an acceptance test of `report-comment` and one of `usage-capture` name the same expected error, or one names a base class or a subclass of the other's
- **THEN** a test fails and names both

#### Scenario: A golden test that expects another error fails a test

- **WHEN** a test of the golden set is marked as an expected failure naming an error other than the one that the capture step or the report raises while it is missing, such as the error that a comparison of figures raises
- **THEN** a test fails and names the golden test

### Requirement: Every transcript fixture fits the kept shape, and every recorded response is dated

Each transcript fixture under `tests/` SHALL hold only the fields, paths and JSON types that the kept transcript shape gives for any line, and under `message.usage` only those that `usage-capture` names, but for paths it names, each with an existing scenario it departs for. Each recorded API response under `tests/` SHALL have a file beside it giving the UTC day it was recorded or written, which of the two, whether parts were left out, and its page, of a form that the test gives for its host.

#### Scenario: A fixture with a field that the kept shape does not hold fails a test

- **WHEN** a transcript fixture holds a line with a field, a path or a type that the kept shape does not give for any line, and does not name that path with a scenario that it departs from the shape for
- **THEN** a test fails and names the fixture, the line and the field

#### Scenario: An exemption that names no path, or a scenario that does not exist, fails a test

- **WHEN** a transcript fixture names a scenario that no spec holds, or names a scenario without the paths that depart from the shape for it, and a line of it departs on another path
- **THEN** a test fails and names the fixture and the path

#### Scenario: A fixture that departs from the shape for its scenario passes

- **WHEN** a transcript fixture holds a usage field that capture does not know, and names its path with the scenario "A usage field the step does not know is counted" in `usage-capture`
- **THEN** the test passes it

#### Scenario: A recorded response without its day fails a test

- **WHEN** a recorded response under `tests/` has no file beside it giving the day on which it was recorded or written, or gives a day after the one the test runs
- **THEN** a test fails and names the file

#### Scenario: A recorded response's page outside the listed hosts fails a test

- **WHEN** the file beside a recorded response gives a page on a host that the test does not list
- **THEN** a test fails and names the file and the host

#### Scenario: A page of another form than its host's fails a test

- **WHEN** the file beside a recorded response gives a page on a listed host that is not in the form in which that host's responses are asked for, with its query, or does not say whether parts were left out
- **THEN** a test fails and names the file

### Requirement: Every text of a transcript fixture says that it is made up

Each text that a transcript fixture under `tests/` gives, in a line, a hook's input, a file or a git command, SHALL say that it is made up, be a folder that the test makes, or stand on the test's list of the words that Claude Code, a provider, a tool or git gives. None SHALL hold a person's folder, a token or an id of a form that Claude Code or a provider writes, whatever it says, and one that steers, hides or breaks something SHALL stand only in a fixture named for it.

#### Scenario: A fixture's text that could be a real one fails a test

- **WHEN** a transcript fixture gives, in a line, a hook's input, a file or a git command, a text that does not say that it is made up, is no folder that the test makes and does not stand on the test's list
- **THEN** a test fails and names the fixture and the text

#### Scenario: A made-up text that holds a person's folder, a token or an id fails a test

- **WHEN** a text of a transcript fixture says that it is made up and holds a folder below a home folder, a token of a form that a provider writes, or an id of a form that Claude Code writes
- **THEN** a test fails and names the fixture and the text

#### Scenario: A hostile text in a fixture that is not named for it fails a test

- **WHEN** a transcript fixture that is not named as hostile gives a text with a control character, an unseen character, markup, a planted secret or words that instruct
- **THEN** a test fails and names the fixture and the text

### Requirement: The README gives the commands that verify a release

The README's section on adopting the tool SHALL give the commands that check a release before it is used, `gh release verify` and `gh release verify-asset`, each with the release's tag and with `--repo` naming this repository, the second with each file that it tells an adopter to download, and SHALL say to use no file whose check fails. A test SHALL fail when the README lacks either command, gives one without the tag or `--repo`, or names a file that the release workflow does not attach.

#### Scenario: A README without the release's checks fails a test

- **WHEN** the README's section on adopting the tool lacks `gh release verify` or `gh release verify-asset`
- **THEN** a test fails and names the missing command

#### Scenario: A README that tells adopters to check a file that no release carries fails a test

- **WHEN** the README gives `gh release verify-asset` for a file that the release workflow does not attach
- **THEN** a test fails and names the file

#### Scenario: A release check without its tag or its repository fails a test

- **WHEN** the README gives `gh release verify` or `gh release verify-asset` with no tag, or with no `--repo` that names this repository
- **THEN** a test fails and names the command

### Requirement: The README says how to check what runs from a release

The README SHALL tell an adopter to compare the commit that `gh release verify` gives with the commit that they pin, to check the bill of materials with `gh release verify-asset`, and to compare, at each update too, the copied hook file's SHA-256 and the hook's registration at each event with the README's at that commit; SHALL name the oldest gh that has both; and SHALL give a check with git and a SHA-256 tool alone, saying that it checks no attestation. A test SHALL fail when any is missing.

#### Scenario: A README that checks the release but not the pin or the hook fails a test

- **WHEN** the README's section on adopting the tool does not compare the release's attested commit with the pin, does not check the bill of materials, or does not compare the copied hook file's SHA-256 and the hook's registration at each event, at each update too, with those of the README at the release's commit
- **THEN** a test fails and names the missing step

#### Scenario: A README without the oldest gh or the fallback fails a test

- **WHEN** the README does not name the oldest gh that has both commands, or gives no check with git and `sha256sum`, `shasum -a 256` or PowerShell's `Get-FileHash`, or does not say that this check does not check GitHub's attestation
- **THEN** a test fails and names what is missing

### Requirement: The README says how to review someone else's pull request

The README SHALL tell people to review someone else's pull request from its diff, and not to check it out, in a worktree or not, where a Claude Code session runs or starts, since that can run the branch's commands at once, with or without the tool; and SHALL say, with a link to Claude Code's page, that `claude --setting-sources user` starts a session without a project's settings, its protections among them, and is given again at each resume from the command line. A test SHALL fail otherwise.

#### Scenario: A README without the advice on a pull request's branch fails a test

- **WHEN** the README does not tell people to review someone else's pull request from its diff, does not tell them not to check its branch out, in a worktree or not, where a Claude Code session runs or starts, or does not say that a checkout can run the commands that the branch brings at once, with or without the tool
- **THEN** a test fails and names what is missing

#### Scenario: A README that gives the setting without its limits fails a test

- **WHEN** the README does not name `claude --setting-sources user` with a link to Claude Code's page on permissions, which gives it, or does not say that the project's own protections are left out too, or that a resume from the command line needs it again
- **THEN** a test fails and names what is missing

### Requirement: The README says what an update of the tool changes

The README SHALL say that an update of the tool changes, in an adopter's repository, those that it has of the copied hook file, the hook's registration at each event and the workflow's pin, and nothing else in a settings file or a workflow, so that a pull request that is called an update and also changes another hook, an environment variable or any other setting is read as any other change. A test SHALL fail when the README does not say so.

#### Scenario: A README that does not bound an update fails a test

- **WHEN** the README's section on updates does not name the hook file, its registration at each event and the workflow's pin as all that an update changes, or does not say that one that changes any other setting is read as any other change
- **THEN** a test fails and names what is missing

### Requirement: An agent's text for GitHub is checked for private references before it is posted

`.claude/settings.json` SHALL register, with `onFailure` set to `block`, a hook that runs before each Bash command and each `mcp__*` tool call, that blocks the call, naming the pattern, quoting none of its text, when any string of its input, at any depth, matches a private pattern or name hash that pull request text is checked against, or holds a link to, or an identifier of, a Claude session, project or thread. It SHALL block a call whose input it cannot read, or on any error of its own.

#### Scenario: A pull request's text with a session link is blocked before it is posted

- **WHEN** an agent's tool call that opens a pull request gives a body that holds a link to a Claude session
- **THEN** the hook blocks the call, names the pattern, and quotes none of the text

#### Scenario: A comment with a private reference is blocked before it is posted

- **WHEN** an agent's tool call that adds or edits a comment on an issue or a pull request gives a text that one of the private patterns or name hashes matches
- **THEN** the hook blocks the call, names the pattern, and quotes none of the text

#### Scenario: Text with no private reference is posted

- **WHEN** an agent's tool call that opens a pull request gives a title and a body that no private pattern, name hash or session link matches
- **THEN** the hook lets the call run

#### Scenario: A call whose input the hook cannot read is blocked

- **WHEN** the hook's input is not JSON, or lacks the tool's name or its input
- **THEN** the hook blocks the call and says that it could not read it

#### Scenario: A hook that fails or times out blocks the call

- **WHEN** the hook raises an error of its own, or runs past its timeout
- **THEN** the call is blocked

#### Scenario: A tool of any MCP server that writes to GitHub is checked

- **WHEN** a tool of an MCP server of any name, such as one that pushes files, creates or updates a file, or creates a branch or a repository, gives a commit message, a file's contents or a branch's name that holds a session link, nested at any depth of its input
- **THEN** the hook blocks the call, names the pattern, and quotes none of the text

#### Scenario: An issue, a review and a Bash `gh` call with private text are blocked

- **WHEN** an agent opens an issue, submits a review, or runs `gh issue create`, `gh pr comment` or `gh api` in Bash, with a text that a private pattern matches
- **THEN** the hook blocks each call, names the pattern, and quotes none of the text

#### Scenario: Each link and identifier form is blocked

- **WHEN** a tool call's text holds a link to a Claude project, a thread's identifier, or a session's identifier on its own, with no link around it
- **THEN** the hook blocks the call and names the form

### Requirement: The hook reads what a command would post from where it lies

The hook of "An agent's text for GitHub is checked for private references before it is posted" SHALL also check each file that a `gh`, `git commit` or `git tag` command names for the text that it posts, such as with `--body-file`, `-F`, `--input` or `@file`, the messages of `git commit` and `git tag`, and the messages of the commits that a `git push` would send; and SHALL block a `gh` command whose text comes from an expansion that it cannot resolve.

#### Scenario: A commit with a session-link trailer is blocked

- **WHEN** the agent runs `git commit` with a message whose trailer holds a link to a Claude session
- **THEN** the hook blocks the call, names the pattern, and quotes none of the text

#### Scenario: A file that a command posts is checked

- **WHEN** the agent runs `gh pr create --body-file f`, `gh api --input f` or `git commit -F f`, and the file holds a private reference
- **THEN** the hook blocks the call, names the pattern, and quotes none of the text

#### Scenario: A push of a commit whose message holds a session link is blocked

- **WHEN** the agent runs `git push`, and a commit that it would send holds a link to a Claude session in its message
- **THEN** the hook blocks the call, names the pattern, and quotes none of the text

#### Scenario: A `gh` call whose text the hook cannot resolve is blocked

- **WHEN** the agent runs `gh pr create --body "$BODY"`, or one whose body comes from `$(...)`
- **THEN** the hook blocks the call, and says that it could not read the text

### Requirement: The guard of an agent's text for GitHub also ships as a plugin

The hook of "An agent's text for GitHub is checked for private references before it is posted" SHALL also ship as a plugin of its own, from a folder of this repository listed in the marketplace that loads Superpowers into its sessions and enabled in `.claude/settings.json`, and a script SHALL build it as a zip that `CONTRIBUTING.md` says to add to a project's settings. A test SHALL fail where the plugin's script, patterns, matcher or `onFailure` differ from the repository hook's.

#### Scenario: The plugin blocks what the repository's hook blocks

- **WHEN** the plugin's hook gets a tool call whose text holds a link to a Claude session, or a text that a private pattern matches
- **THEN** it blocks the call, names the pattern, and quotes none of the text, as the repository's hook does

#### Scenario: A plugin that differs from the repository's hook fails a test

- **WHEN** the plugin's script or the patterns that it carries differ from the repository hook's, or its hook's matcher or `onFailure` does
- **THEN** a test fails and names the difference

#### Scenario: A session with several repositories enables the plugin

- **WHEN** `.claude/settings.json` is read
- **THEN** its `enabledPlugins` turns the plugin on from the marketplace that loads Superpowers into this repository's sessions, which lists the plugin's folder

#### Scenario: The contributor page says how a project's threads get the guard

- **WHEN** `CONTRIBUTING.md` is read
- **THEN** it gives the command that builds the plugin's zip, says to add the zip in the project's settings, that it reaches only threads that start afterwards, and to add it again after the patterns change

### Requirement: A pull request that changes the vendored copy or the marketplace is also checked by its base commit's scripts

CI SHALL run, on every pull request, from the default branch's own workflow on `pull_request_target`, a job that, where the pull request changes `vendor/` or the marketplace's root file or plugin folder, runs the base commit's own vendor check and marketplace checks over the merge commit that GitHub tests, and fails when either check fails or it cannot read that commit, and otherwise passes; either way, it SHALL say in its log what it compared, or that nothing in scope changed.

#### Scenario: A pull request that weakens a check and changes what it checks fails CI

- **WHEN** a pull request changes the vendor check so that it passes any vendored copy, and changes a vendored file
- **THEN** the base commit's vendor check fails over the pull request's tree, and the job's check fails

#### Scenario: A pull request that changes the job's workflow does not change the run

- **WHEN** a pull request changes or removes the workflow file that holds the job, or adds a workflow that would run in its place, together with a vendored file that the base's vendor check refuses
- **THEN** the job runs as the default branch's workflow file gives it, and fails

#### Scenario: A merge commit that cannot be read fails the job

- **WHEN** GitHub gives no merge commit for the pull request, as where it conflicts with its base, or the job cannot fetch it
- **THEN** the job fails and says so, and does not pass as though nothing in scope changed

#### Scenario: The base commit's checks run none of the pull request's code

- **WHEN** a pull request that changes the marketplace's plugin folder also changes a script, a module or a configuration file that the checks would load from a working tree
- **THEN** the base commit's checks load none of them, and the job that runs them is granted no write permission and reads no secret

#### Scenario: A pull request that changes neither passes and says so

- **WHEN** a pull request changes neither `vendor/` nor the marketplace's root file or plugin folder
- **THEN** the job passes, says in its log that it compared nothing because nothing in scope changed, and its check passes

### Requirement: The base commit's checks trust nothing that the pull request's tree holds

The base commit's checks' job SHALL run only programs from the base's checkout or the runner, its shell included, the pull request's tree never its working directory or on a search path; SHALL read that tree from git's objects alone, with no checkout, attributes or submodule, failing on a link or a gitlink under a checked path; SHALL restore and save no cache; and SHALL fail where the tree's `UPSTREAM.lock` gives another `repo=` or `vendored_paths=` than the base's, ignoring `SYNC_REMOTE_BASE`.

#### Scenario: A pull request's script that a step would load by its path changes nothing

- **WHEN** a pull request changes `scripts/printable_log.py`, or another file that a step or the workflow's defaults load by its path, together with a vendored file that the base's vendor check refuses
- **THEN** the base commit's checks still fail, and no file of the pull request's tree runs

#### Scenario: A lock that points at another repository fails the base's check

- **WHEN** a pull request changes the lock's `repo=` to a fork, and the vendored files to match that fork's tag
- **THEN** the base commit's vendor check fails, and fetches nothing from an address that `SYNC_REMOTE_BASE` gives

#### Scenario: A link or a submodule under a checked path fails

- **WHEN** the pull request's tree holds a symbolic link or a gitlink under `vendor/` or the marketplace's plugin folder
- **THEN** the base commit's checks fail and name it, and nothing is fetched for the gitlink

#### Scenario: The base commit's checks share no cache with the base branch

- **WHEN** the job's workflow restores or saves a cache, through `actions/cache` or a setup action's own cache
- **THEN** a test of the workflows fails and names the step

### Requirement: The base commit's checks read a path as a case-insensitive system writes it

The base commit's checks SHALL take a pull request's path as in their scope where it is, falls under or leads to `vendor/` or the root marketplace file. They SHALL fail, naming the path, where it is, falls under or leads to either, or the vendored copy, only once it is read in lower case, and where any path holds what lets Windows or macOS write it as another: a space, a character beyond printable ASCII, a `\`, a `:`, a `~`, or a part that ends in a dot.

#### Scenario: A path that a case-insensitive system would write into a checked path fails

- **WHEN** a pull request adds `Vendor/superpowers/skills/x/SKILL.md`, `vendor/Superpowers/skills/x/SKILL.md`, `vendor/superpowers./skills/x/SKILL.md`, `Vendor/README.md`, `vendor/SUPERP~1/skills/x/SKILL.md`, or `vendor/superpowers/skills/x/SKILL.md` with a zero-width non-joiner inside `superpowers`
- **THEN** the base commit's checks fail and name the path

#### Scenario: A path that a case-insensitive system would put in a checked path's place fails

- **WHEN** a pull request adds a link or a submodule named `Vendor`, a link named `.Claude-Plugin`, `.claude-plugin/Marketplace.json/notes.md`, or `CLAUDE~1/marketplace.json`, which Windows can open as the root marketplace file
- **THEN** the base commit's checks fail and name the path

#### Scenario: A path that holds what lets Windows or macOS write it as another fails

- **WHEN** a pull request adds `vendor\superpowers\hooks\run-hook.cmd`, `docs\..\vendor\README.md`, `.claude-plugin/marketplace.json::$DATA`, `.claude-plugin/ marketplace.json`, `docs/notes~1.md`, or a path whose bytes are not UTF-8
- **THEN** the base commit's checks fail and name the path

#### Scenario: A path spelt as the checked path passes on to the check

- **WHEN** a pull request changes `vendor/superpowers/LICENSE` and nothing else
- **THEN** the base commit's checks run the base's vendor check over it, and fail on no path's spelling

### Requirement: Only the base commit's checks run on `pull_request_target`, and no workflow on `workflow_run`

No workflow here SHALL trigger on `workflow_run`, and only the workflow of the base commit's checks SHALL trigger on `pull_request_target`, checking a merge commit only for pull requests to `main`, granting only `contents: read`, reading no secret, using no action but a checkout of the base that keeps no credentials, and giving the event's values only through a step's `env:`. A test SHALL fail on any other workflow on either event, and on that one where it holds otherwise.

#### Scenario: Another workflow on `pull_request_target` fails a test

- **WHEN** a workflow other than that of the base commit's checks triggers on `pull_request_target`, or any workflow triggers on `workflow_run`
- **THEN** a test of the workflows fails and names the workflow and the event

#### Scenario: The base commit's checks' workflow with a write permission or the pull request's checkout fails a test

- **WHEN** the workflow of the base commit's checks grants a permission other than `contents: read`, names a secret, checks a merge commit for pull requests to another branch, checks out the pull request's head or merge ref, keeps the checkout's credentials, uses any other action, calls another workflow, runs a container or a service, or puts a `${{` expression anywhere but a step's `env:`
- **THEN** a test of the workflows fails and names the workflow and what it holds

### Requirement: A name that the tool gives git is never read as an option

Every git command that the capture step or the report starts SHALL go through one function, give each ref, revision or remote that it was given or read only after `--end-of-options` and each path only after `--`, and run `rev-parse` only with `--verify`. A property test SHALL drive every git command that a scan of the code finds with names that begin with `-`, check each output, and fail when git reads a name as an option or it drove none; a test SHALL fail on a git process started elsewhere.

#### Scenario: A ref or a path named like an option stays a name

- **WHEN** a branch named `--output=x`, made with `git update-ref` since `git branch` refuses that name, and a ledger path that holds a folder named `-c`, reach the tool
- **THEN** each git command that the tool starts takes each as a name, and none of them writes a file or sets a configuration value that it names

#### Scenario: A property test drives every git command with names that look like options

- **WHEN** the property test generates names that begin with `-` or `--`, for each git command that the tool starts, under the newest git and the floor's
- **THEN** git takes each as a name, each command's output is the object that the test expects, and the test fails and names the command when it is not

#### Scenario: A revision given where a path is read fails the property test

- **WHEN** a git command of the tool gives a revision after `--`, where git reads it as a path and prints nothing
- **THEN** the property test fails and names the command, since its output is not the object that it expects

#### Scenario: A git process started outside the one function fails a test

- **WHEN** the tool's code starts a git process other than through its one function for git, or the property test drives fewer commands than the scan finds
- **THEN** a test fails and names the place or the command

### Requirement: The bug form asks for no real transcript

The bug form's field for how to reproduce a bug SHALL ask for a synthetic transcript line, from a template line of placeholder values that it gives, with every identifier and path invented, or the counts that the comment shows, and SHALL say never to paste a real one; `CONTRIBUTING.md` SHALL say that a maintainer can delete a revision from an edit history on request, which recalls no notification or copy that GitHub already sent. A test SHALL fail when either is missing.

#### Scenario: A bug form that asks for a real transcript fails a test

- **WHEN** the bug form's reproduction field does not ask for a synthetic transcript line or the comment's counts, does not give a template line of placeholder values, or does not say never to paste a real transcript
- **THEN** a test fails and names the field

#### Scenario: A CONTRIBUTING.md without the edit history's note fails a test

- **WHEN** `CONTRIBUTING.md` does not say that a maintainer can delete a revision from an edit history on request, or does not say that this recalls no notification or copy already sent
- **THEN** a test fails and names the file

### Requirement: Every Python development tool is installed from a lock that gives each package's hashes

The Python development tools and the packages that they bring SHALL be installed only from `requirements-dev.txt`, which `uv pip compile` writes from `requirements-dev.in`, building nothing, for every supported Python and system, each package at an exact version with its files' hashes, no file under 14 days old but a fix's, by an exemption dated at its release; CI, the start hook and the README's and `CONTRIBUTING.md`'s setups SHALL install it with `--require-hashes` and `--only-binary :all:`.

#### Scenario: A package whose file does not match the lock is refused

- **WHEN** the lock is installed with a package whose file has a hash that the lock does not give
- **THEN** the install fails, and nothing of that package is installed

#### Scenario: A package that the lock does not list is refused

- **WHEN** a package that the lock does not list is installed with the lock
- **THEN** the install fails and names the package

#### Scenario: A package offered only as its source is not built

- **WHEN** the lock is installed where a package that it lists has no wheel for the Python and the system, but its source distribution has a hash in the lock
- **THEN** the install fails and builds nothing, so that no build dependency is fetched

#### Scenario: A lock that departs from the tools chosen fails a test

- **WHEN** a package in the lock has no exact version or no hash, a tool in `requirements-dev.in` is missing from the lock or at another version, `uv` is not among the tools, or the lock's header does not name `uv pip compile` with `--universal`, `--generate-hashes`, `--exclude-newer=P14D`, `--python-version=` and the oldest supported Python, the lock as its output and `requirements-dev.in` as its one source, or exempts from the bound a package that the lock does not hold, a package twice, or a package by anything but a time in UTC no later than the test's own, such as `false` or a duration
- **THEN** a test fails and names the package or the header

#### Scenario: A tool that the lock leaves out of a system fails a test unless its marker is listed

- **WHEN** a line of `requirements-dev.in` gives a tool a marker, so that the lock installs it on some systems or Pythons alone, other than the one that the test lists for that tool, which it does for mutmut alone: `sys_platform == 'linux' or (sys_platform == 'darwin' and platform_machine == 'arm64')`, Linux and Macs with Apple silicon
- **THEN** a test fails and names the tool and its marker

#### Scenario: An install that does not require hashes and wheels fails a test

- **WHEN** a step of CI, read as YAML gives its command to the runner, the start hook, or the setup that the README or `CONTRIBUTING.md` gives installs the Python development tools without `--require-hashes` or `--only-binary :all:`, or from another file than the lock, through pip by any of its names, as a module of any Python or as `uv pip`, or a job of CI runs the tools, by their names or their paths, with no install that the test reads
- **THEN** a test fails and names the workflow, the hook or the page and its step or its job

#### Scenario: An install around the lock fails a test

- **WHEN** a step of CI, read as YAML gives its command to the runner, the start hook, or the setup that the README or `CONTRIBUTING.md` gives installs a package with `pipx`, `uvx`, `easy_install` or a command of uv's that installs, `uv build` and `uv venv --seed` among them
- **THEN** a test fails and names the installer and where it stands: the workflow's job and step, or the file and its line

#### Scenario: Renovate's settings for the lock depart from the lock's form

- **WHEN** `renovate.json` does not give the `pip-compile` manager the lock alone as its file, or leaves the plain `pip_requirements` manager on
- **THEN** a test fails and names the setting

#### Scenario: Settings of uv that the lock's header does not show fail a test

- **WHEN** `pyproject.toml` has a `[tool.uv]` table other than `[tool.uv.pip]` with `no-build = true` and `require-hashes = true` alone, the repository holds a `uv.toml`, a workflow, a file of `.claude/hooks/`, Claude Code's settings or `renovate.json` names a variable whose name begins `UV_`, or the lock holds uv's note of the packages that it left out
- **THEN** a test fails and names the file and the setting

#### Scenario: Writing the lock builds no package

- **WHEN** `uv pip compile` writes the lock where a package that it resolves offers only its source
- **THEN** it builds nothing and runs none of that package's code, since `pyproject.toml` gives uv `no-build`, and a test fails where `pyproject.toml` does not

#### Scenario: A session's own install outside the lock fails

- **WHEN** a process in an agent session that applies this repository's settings runs `pip install` for a package with no hash, or for a source distribution
- **THEN** pip refuses it, since Claude Code's settings here give every process `PIP_REQUIRE_HASHES` and `PIP_ONLY_BINARY`, and a test fails where the settings do not give both

#### Scenario: An install by uv in the repository's folder that gives no hash fails

- **WHEN** `uv pip install` runs in the repository's folder for a package whose hash no requirement gives
- **THEN** uv refuses it and installs nothing of that package, since `pyproject.toml` gives uv `require-hashes`, and a test fails where `pyproject.toml` does not

### Requirement: No test and no process that it starts reaches the network

Every test SHALL fail when it opens a network connection, sends to an address or looks up a host's address, naming the address, and every step of CI that runs the tests SHALL run them inside a network namespace of their own with no network, after a probe there that fails unless the loopback interface is the only one and no host to which the job first connects to install its tools can be reached, with no variable but `BASE_COMMIT` and no working directory that the workflow's text sets for them.

#### Scenario: A test that opens a connection fails

- **WHEN** a test opens a network connection or sends to an address, whatever the address, even where it is marked as expected to fail
- **THEN** the test fails, the run exits as failed, and the test's message names the address

#### Scenario: A test that looks up a host fails

- **WHEN** a test looks up the address of a host, even where it is marked as expected to fail
- **THEN** the test fails, the run exits as failed, and the test's message names the host

#### Scenario: A step of CI that runs the tests outside the namespace fails a test

- **WHEN** the command of a step of a workflow names `pytest`, `mutmut` or the mutation gate's script, `scripts/mutation_gate.py`, which runs mutmut, and runs it other than through `unshare --user --map-current-user --net`, or other than once the probe has passed in the same namespace
- **THEN** a test fails and names the workflow, the job and the step

#### Scenario: A variable that the workflow sets for a step of CI that runs the tests fails a test

- **WHEN** the `env` of a step of a workflow whose command names `pytest`, `mutmut` or `scripts/mutation_gate.py` sets a variable other than `BASE_COMMIT`, the `env` of its job or its workflow sets one, the step's command runs a program after the probe other than coverage.py, pytest or a Python, an assignment, `env` or `export` among them, or the command of a step of its job names `GITHUB_ENV` or `GITHUB_PATH`
- **THEN** a test fails and names the workflow, the job, and the variable or the step

#### Scenario: A working directory that the workflow sets for a step of CI that runs the tests fails a test

- **WHEN** a step of a workflow whose command names `pytest`, `mutmut` or `scripts/mutation_gate.py` gives a `working-directory`, or the `defaults` of its job or its workflow give their steps one, so that pytest, coverage.py and mutmut could read settings from another folder
- **THEN** a test fails and names the workflow, the job, and the step or the defaults

#### Scenario: The probe fails where a network is reachable

- **WHEN** the probe runs where an interface other than the loopback one exists, or where a connection succeeds to any host to which the job first connects to install its tools, PyPI's, GitHub's or npm's
- **THEN** the probe fails and names what it found, which a step of CI shows by running it outside the namespace and requiring it to fail

### Requirement: Property-based tests are derandomised in CI

The tests SHALL load a Hypothesis profile in CI that derandomises every property-based test, so that a run can be repeated exactly, and SHALL load Hypothesis's default profile elsewhere.

#### Scenario: CI loads the derandomised profile

- **WHEN** the tests run where the variable `CI` is `true`
- **THEN** Hypothesis's loaded profile derandomises every property-based test, and a test fails otherwise

### Requirement: Every shell script passes shellcheck

Every shell script that this repository writes, by its extension or first line, outside the vendored copy of Superpowers, SHALL pass, in a test and in CI, the ShellCheck that `scripts/install_shellcheck.py` pins, run only from `.tools/`, with its optional checks `check-extra-masked-returns` and `check-set-e-suppressed` on. The check SHALL name each script examined and fail where there is none. A directive SHALL turn a warning off only by its code, with a reason, below the script's first command.

#### Scenario: A script that shellcheck warns of fails a test

- **WHEN** a shell script that this repository writes holds a line that shellcheck warns of
- **THEN** a test fails and names the script, the line and shellcheck's code for the warning

#### Scenario: A failure that a shell script hides fails a test

- **WHEN** a shell script that this repository writes holds a line that either optional check names, such as `cd "$(mktemp -d)"`, which hides a failure of `mktemp`, or, where it sets `errexit`, a call of a function of its own in a condition or for its output, where bash goes on past a command of the function that fails
- **THEN** a test fails and names the script, the line and ShellCheck's code, SC2312, SC2310 or SC2311

#### Scenario: An optional check that ShellCheck does not run fails the check

- **WHEN** ShellCheck does not warn of a planted line that one of the two optional checks names, or refuses the name by which the check asks for it, as one that it does not know
- **THEN** the check of the shell scripts fails and names the optional check

#### Scenario: A check of shell scripts that found none fails

- **WHEN** the check finds no shell script to examine
- **THEN** it fails and says that it examined nothing

#### Scenario: A directive that turns a warning off without its reason fails a test

- **WHEN** a shell script that this repository writes holds a ShellCheck directive, on a line of its own or beside code, wherever on its line, that turns off every warning, a range of them, ShellCheck's extended analysis, whose warnings no code names, or a warning with no reason beside it
- **THEN** a test fails and names the script and the line

#### Scenario: A directive that turns a warning off for a whole script fails a test

- **WHEN** a ShellCheck directive that turns a warning off, with its reason or without, stands above the first command of a shell script that this repository writes, where ShellCheck reads it as holding for every line of the script, a line that is blank, holds only a comment or holds only a backslash being no command
- **THEN** a test fails and names the script and the line

#### Scenario: A directive that turns off a code of ShellCheck's parser fails a test

- **WHEN** a ShellCheck directive in a shell script that this repository writes turns off, with its reason or without, a code from SC1000 to SC1999, by which ShellCheck says how it read the script, with some of which off it reads no line of a script and says nothing
- **THEN** a test fails and names the script and the line

#### Scenario: A directive in a form that the test does not read fails it

- **WHEN** a ShellCheck directive in a shell script that this repository writes holds anything but pairs with a space between them, none of whose values holds a quote, a `#` or another `=`, and a reason after them, such as `disable="all"` or `source=a#b disable=all`, each of which ShellCheck obeys
- **THEN** a test fails and names the script and the line

#### Scenario: A ShellCheck other than the pinned one fails the check

- **WHEN** `.tools/` holds no ShellCheck, one whose version is not the pinned one, or one that warns of nothing in a script that ShellCheck warns of, whatever ShellCheck the `PATH` holds
- **THEN** the check of the shell scripts fails and names what it found

### Requirement: The scripts and the skeleton keep full branch coverage

The tests SHALL run every line and branch of `scripts/` and `skeleton/`, and of the tool's package once it exists, counting the scripts that they run as separate processes, on the oldest supported Python and on the newest release, each at 100%, with the coverage settings that its test lists, and a line or branch left out SHALL give its reason beside it.

#### Scenario: A branch that no test runs fails the gate

- **WHEN** a branch of a script that the gate measures is run by no test
- **THEN** the coverage gate fails and names the file and the line

#### Scenario: A line left out of coverage without its reason fails a test

- **WHEN** a line of a file of `scripts/` or `skeleton/` that Python runs, by its name or its first line, is left out of coverage with no reason beside it, or by a match of the pattern that spans more than one line
- **THEN** a test fails and names the file and the line

#### Scenario: Coverage settings that differ from the listed ones fail a test

- **WHEN** the coverage settings or the gate's command measure other folders, leave out a file, lower the threshold below 100, turn off branch coverage or the counting of separate processes, or leave out lines by any pattern but the one that needs its reason, or the `env` of the gate's step, its job or its workflow sets a variable other than `BASE_COMMIT`, or one of them gives the step a working directory, or the command of a step of its job names `GITHUB_ENV` or `GITHUB_PATH`
- **THEN** a test fails and names the setting

#### Scenario: A script that a test runs as a separate process counts

- **WHEN** a test runs a script of `scripts/` or `skeleton/` as a separate process, from the repository or from a copy whose text is the script's own
- **THEN** the lines and branches that the process runs count toward the gate, and a copy whose text differs from the script's, or whose path the gate would count toward another script, counts for nothing

#### Scenario: A file that the gate would not report fails a test

- **WHEN** a file of `scripts/` or `skeleton/` that Python runs, by its name or its first line, is one that coverage.py would not report where no test ran it
- **THEN** a test fails and names the file

### Requirement: ShellCheck is installed from its own release, pinned by each system's hash

`scripts/install_shellcheck.py` SHALL install ShellCheck from its own release, for Linux, macOS and Windows on x86-64 and on ARM, only from a file whose SHA-256 is the one that it names for the system, writing only the binary's member to `.tools/`, and Renovate SHALL propose its newer releases.

#### Scenario: A ShellCheck file whose hash differs is refused

- **WHEN** the file that `scripts/install_shellcheck.py` fetches for a system has a SHA-256 other than the one that it names
- **THEN** it fails before it reads the file as an archive, names the file and both hashes, and writes nothing to `.tools/`

#### Scenario: A ShellCheck archive whose binary is missing or not a regular file is refused

- **WHEN** an archive whose hash matches holds no member by the binary's exact name, or holds it as a link or anything but a regular file
- **THEN** the script fails, names the member, and writes nothing to `.tools/` and nothing outside it

#### Scenario: A system that the ShellCheck script does not name fails

- **WHEN** `scripts/install_shellcheck.py` runs on a system or a machine that it names no file for
- **THEN** it fails and names the system and the machine, and a test fails where Linux, macOS or Windows on x86-64 or on ARM has no file and hash

#### Scenario: A ShellCheck that cannot be fetched or written is refused

- **WHEN** the file that `scripts/install_shellcheck.py` fetches cannot be read whole, or `.tools/` cannot take the binary
- **THEN** the script fails, names what failed, and leaves no file of its own in `.tools/`, and the binary already there as it was, though a folder that it made for the binary may stay, empty

#### Scenario: Renovate's rule for ShellCheck is missing

- **WHEN** `renovate.json` holds no rule that proposes ShellCheck's releases for the version that `scripts/install_shellcheck.py` names
- **THEN** a test fails and names the missing rule

### Requirement: The scripts survive mutation testing

mutmut SHALL change the code of `scripts/`, and of the tool's package once it exists, one small fault at a time, with the settings its test lists. CI SHALL run the tests that reach each change, a mutant, and fail on each that none catches, naming and showing it. A test catches one by failing on it, and passing with none on, or by running past a time or memory limit. Each line marked as making no difference, and each function left out, SHALL have a reason, and the gate SHALL leave no copy behind.

#### Scenario: A mutant that no test caught fails the gate

- **WHEN** a mutant of a file that the gate holds passes every test that reaches its code, is reached by no test, or ends other than by a test's failure, mutmut's time limit or the tests' memory bound, as one left unchecked, skipped, stopped by a signal, caught by a type check or ended by pytest's internal error does, or with a result that the gate does not know
- **THEN** the gate fails and names each such mutant and what became of it, the log of CI's job shows the change that each makes, and the gate names, without failing on them, the mutants that mutmut's time limit or the tests' memory bound stopped, and says which of the two it was and, for the time limit, how long the process had run

#### Scenario: A test that fails with no mutant on fails the gate

- **WHEN** once mutmut has run, the gate runs the tests that caught a mutant by failing again with no mutant on, twice for each processor and all at once, in one order and in its reverse, and one of these runs does not pass, as where a test fails by itself on a busy machine, needs a certain test before it, or fails after another of them
- **THEN** the gate fails and shows what pytest printed, which names the test, since what that test caught may have survived

#### Scenario: A mutant caught by a test that nothing names fails the gate

- **WHEN** mutmut gives a mutant as caught by a test's failure, and `tests/conftest.py` named no test in that mutant's process
- **THEN** the gate fails and names the mutant, since it cannot run the test again

#### Scenario: A mutant that the time limit's signal stopped too early or too late fails the gate

- **WHEN** a mutant's process ends by the signal by which mutmut stops tests that run past its time limit, more than a second before that limit or more than ten seconds after it, and wrote for the gate no word that the memory bound stopped it, as where mutmut sends the signal that it meant for a process that has ended to the one that has its number by then, or where the whole run stood still, paused or on a machine that slept, while the tests ran
- **THEN** the gate fails, names the mutant and shows the change that it makes, since no test may have caught it, and asks for another run

#### Scenario: A gate that read no results fails

- **WHEN** the gate holds no file, finds no results of mutmut's, or finds no file of results for a file that it holds
- **THEN** the gate fails and names the file, or says that it found none, while a file of results that holds no mutant, as mutmut writes for a file with no function, passes, whether the gate runs that file alone or beside others

#### Scenario: A gate that finds an earlier run's results runs afresh

- **WHEN** mutmut's copy of the repository already holds an earlier run's results, such as a planted file of results that gives a planted surviving mutant as caught
- **THEN** the gate removes the copy before mutmut runs, and fails on that mutant

#### Scenario: A file that changed while the gate ran fails the gate

- **WHEN** a script that mutmut changes, whether or not the gate's run was given it, holds something else once the gate has its results than before mutmut started
- **THEN** the gate fails and names the script, since the results are those of another text

#### Scenario: The gate's run shares no temporary folder

- **WHEN** a person's earlier runs of the tests left temporary folders, which pytest removes as a later session ends, or the processes of two mutants use pytest's temporary folder at once
- **THEN** mutmut's run uses a temporary folder of the gate's own, which the gate removes when the run ends, and each mutant's process one of its own below it, so that none spends its time limit on removing another's folders or fails on one that another removes, and a person's folders stay

#### Scenario: The gate leaves no copy behind

- **WHEN** the gate's run ends, whether the gate passes or fails
- **THEN** mutmut's copy, `mutants/`, is gone, and git ignores `mutants` at the repository's root before it exists, so that a run stopped before its end leaves nothing that git would add

#### Scenario: The gate refuses a linked worktree

- **WHEN** the gate runs where `.git` is a file rather than a folder, as in a linked worktree, whose index and branch mutmut's copy of that file would share
- **THEN** it fails before mutmut runs, and says why

#### Scenario: The gate refuses a second run in one clone

- **WHEN** the gate starts in a clone where another run of it has not ended
- **THEN** it fails before it removes or writes anything, and says so, so that neither run reads the other's copy or its results, while a run that ended, by itself or by a signal, keeps no later one from starting

#### Scenario: The gate's run finds its own environment's Python

- **WHEN** a person starts the gate by the path of the Python of the environment where the lock is installed, without activating it, so that `python3` on the `PATH` is a Python with no mutmut, and a test starts a script as `python3`
- **THEN** the script runs with the environment's Python, which has the mutmut that every script of mutmut's copy imports, and the gate decides as it does where the environment is activated

#### Scenario: A mutant that takes memory without end is caught

- **WHEN** a mutant makes the code that a test runs take memory without end, in mutmut's run on Linux
- **THEN** the process that runs its tests stops once it holds more memory than it held when its tests started, by more than the limit that the test of mutmut's settings lists, by the signal by which mutmut stops one past its time limit, once it has written for the gate that the bound stopped it, so that the gate counts the mutant as caught, rather than taking memory that the run's other processes need

#### Scenario: A mutant's process that starts large is not stopped by the memory bound

- **WHEN** a planted mutant's process starts its tests holding more memory than the limit, as a process that mutmut starts from its own does, and the mutant's test fails
- **THEN** the memory bound does not stop the process, and the mutant counts as caught by its test's failure

#### Scenario: A mutant's process that a signal stops writes no core dump

- **WHEN** a process that runs a mutant's tests on Linux is stopped by a signal at which Linux first writes out what a process held, its core dump, or gives it to the machine's crash handler, as the signal of mutmut's time limit is
- **THEN** the process writes none, so that it ends as the signal comes, rather than once the dump is written, and the gate, which reads how long the process ran, takes no signal that came more than a second before the time limit for that limit's

#### Scenario: A mark that leaves a mutant out without its reason fails a test

- **WHEN** a comment in a file that the gate holds is one that mutmut reads as its mark, any comment that holds both `# pragma:` and `no mutate`, and is not `# pragma: no mutate - ` followed by its reason, marks a block, a start or an end, or stands on a line that is not a whole logical line of Python, or that begins a `match` statement or one of its cases, each of which leaves out changes beyond the mark's own line
- **THEN** a test fails and names the file and the line

#### Scenario: A function that mutmut leaves out without its reason fails the gate

- **WHEN** mutmut makes no mutant on the lines of a function or a method of a file that the gate ran, one inside another among them, whatever leaves it out, such as a decorator, its name, its place, a call to `len` around all of its code, or a file that mutmut's parser cannot read, and the function's `def` line carries no mark with its reason
- **THEN** the gate fails and names the file, the line and the function

#### Scenario: mutmut settings that differ from the listed ones fail a test

- **WHEN** `[tool.mutmut]` in `pyproject.toml` gives a key or a value that its test does not list, such as another folder to change, a file or a pattern of lines left out, a test left out of mutmut's run beyond the ones that the test lists with their reasons, another time limit, or changes made only on lines that coverage ran; its list of what mutmut copies differs from the top-level files and folders that git tracks, outside the folders that mutmut changes, with `.claude` given by the folders and files that git tracks in it, and git's history and `.tools/`; the memory bound of the tests under mutmut gives another limit; or the repository holds a `setup.cfg` with a section `mutmut`, which mutmut reads where `pyproject.toml` has no `[tool.mutmut]`
- **THEN** a test fails and names the setting

#### Scenario: A tracked file that a mutant changed in mutmut's copy fails the gate

- **WHEN** after mutmut's run, a file that git tracks differs, in the copy of the repository in which mutmut runs the tests, from the same file in the repository, other than a file that mutmut changes
- **THEN** the gate fails and names the file, since a mutant that wrote there could change what the tests read for every later mutant

#### Scenario: CI's jobs of the gate hold each file once

- **WHEN** the files that the gate holds are shared among CI's jobs of the gate, one for each entry of a matrix, which names its own
- **THEN** a test fails and names the file where a file that the gate holds is named by no entry or by two, or an entry names a file that the gate does not hold, and names the job where a job of the gate sets no `timeout-minutes`, or more than 60, where the gate's failure in one entry would stop the others, or where the matrix adds entries to those that name the files or leaves one of them out

#### Scenario: A Python file that the gate leaves out unseen fails a test

- **WHEN** git tracks a file that Python runs, by its name or its first line, that this repository writes outside the tests and the walking skeleton and that mutmut does not change, such as the first module of the tool's package
- **THEN** a test fails and names the file

#### Scenario: The gate fails on a planted surviving mutant

- **WHEN** mutmut and the gate run, with the repository's mutmut settings and its `tests/conftest.py` beside the planted tests, over a planted project whose test runs a function without checking what it returns
- **THEN** the gate fails and names that function's mutants, and passes once a planted test checks what the function returns

#### Scenario: The gate says where it cannot run

- **WHEN** the gate runs on Windows, or on a Mac with an Intel processor, where the lock does not install mutmut, or on another system with a Python beside which there is no mutmut, as where the lock is not installed
- **THEN** it fails, and says that it does not run on such a system, why, and that CI runs it on Linux, or that the lock installs mutmut, and in each case that mutmut is not to be installed another way

#### Scenario: The gate runs the tests that a person names, and says that they are not all

- **WHEN** a person gives the gate scripts and, after `--tests`, test files or single tests, by their paths from the repository's root
- **THEN** mutmut runs those tests alone in place of the whole suite, the gate fails on what it otherwise fails on, each mutant that they do not catch among it, and a pass ends with a line that names them and says that it does not stand in for CI's gate, which runs every test

#### Scenario: Named tests that the gate cannot run stop it

- **WHEN** `--tests` stands with no script before it or with no test after it, a name after it is in no test file that git tracks, such as that of a second script, or pytest, as mutmut's settings have it run, finds no such test in its file, cannot read the file or leaves the test out, whatever the other names give
- **THEN** the gate fails before mutmut runs, and says which of these it met, for the last three with the name that it is about and in pytest's own words

#### Scenario: A workflow that names the gate's tests fails a test

- **WHEN** the command of a step of a workflow gives the gate `--tests`
- **THEN** a test fails, since a mutant that CI's gate must catch would then be tried by those tests alone

#### Scenario: An example of the gate's command that names a file that git does not track fails a test

- **WHEN** a command of the gate on a page that this repository writes, or the gate's own help, names a Python file that git does not track, so that a person who copies it gets no run
- **THEN** a test fails and names the file

### Requirement: The tests load only the pytest plugins that their test lists

pytest SHALL load, from the packages that are installed, only the plugins that its test lists, so that a package that a tool brings for its own use, such as one that only mutmut brings, does not run in every run of the tests. Tests SHALL fail otherwise.

#### Scenario: A pytest plugin that the test does not list fails a test

- **WHEN** pytest, run with the repository's settings, loads a plugin from an installed package that its test does not list, which lists Hypothesis's alone, as it would load the one of platformdirs, which mutmut brings, unless the settings turn it off
- **THEN** a test fails and names the plugin and its package

### Requirement: The tests get none of the session's git variables

The tests SHALL run without each variable whose name begins with `GIT_` that the environment holds where they start, whoever starts them, a hook, CI and the mutation gate among them, so that no test, and no process that a test starts, writes to a repository or an index that only such a variable names. A test SHALL fail otherwise.

#### Scenario: A test gets none of the session's git variables

- **WHEN** the tests run where the environment holds git's variables, such as the `GIT_DIR` and the `GIT_INDEX_FILE` that git gives a hook in a linked worktree
- **THEN** neither a test's file as pytest reads it, nor a test, nor a process that a test starts gets one of them, and each gets every other variable that the environment holds, but the ones that the tests' surroundings take the place of

### Requirement: The tests run in the same hard surroundings on every machine

Each test SHALL have, before pytest reads its file, hard surroundings that a test lists, whatever the session has: a temporary folder named with a space, an apostrophe, a `$` and a non-ASCII letter, colour asked for, a proxy with a password, Claude Code's variables and, not on Windows, a Python by a path in that folder, and a `git` and `diff` that word their output otherwise. `--plain-surroundings`, on the command line alone, SHALL turn them off, as a CI step SHALL. Tests SHALL fail otherwise.

#### Scenario: A test that rests on its machine fails where it is written

- **WHEN** a planted test passes only where its temporary folder's path holds no space, no apostrophe, no dollar sign or no letter beyond ASCII, where the path of the Python that it starts holds no space, where git's message holds git's own words, where a program writes no colour, where a proxy asks for no password, or where no variable gives a folder of Claude Code's, whether pytest chooses the folder of the run or its option `--basetemp` names one
- **THEN** it fails in a run of the tests, which names `--plain-surroundings` at its end, as no run in the surroundings without a failure does, and passes in a run with that option

#### Scenario: What the session holds reaches no test

- **WHEN** the tests start where the environment holds variables whose names hold `CLAUDE`, `COLOR` or `PROXY`, in capitals or not, such as a session's token, `NO_COLOR` or `https_proxy`
- **THEN** neither a test's file as pytest reads it, nor a test, nor a process that a test starts gets what the session gave them, with `--plain-surroundings` or without it, and each gets every other variable of the session's that the surroundings do not set

#### Scenario: No file that the tests of the surroundings leave holds what the session holds

- **WHEN** the tests of the surroundings, which write what a planted test sees to a file, run where the environment holds a variable that they do not need, such as a token
- **THEN** no file that they leave holds its value

#### Scenario: A run that lacks a surrounding names it, and no value of the session's

- **WHEN** a run of all the tests lacks one of the surroundings, or keeps a variable of the session's that they take the place of, such as a token
- **THEN** a test fails and names what it lacks or keeps, and what pytest prints of it holds none of the session's values

#### Scenario: The colour that the tests get colours none of pytest's own words

- **WHEN** a test fails, or pytest cannot read a test's file, in a run whose output goes to a log or a file, as in CI and in the mutation gate, and for which nobody asks for colour
- **THEN** pytest adds no colour code to what it prints, nor to the report that `--junitxml` writes

#### Scenario: A pytest that a test starts runs none of the installed Python's tests

- **WHEN** a test starts pytest in a folder that holds that pytest's own temporary folder, with a Python that is in no virtual environment
- **THEN** pytest runs the tests in that folder alone, and none of those that lie where Python is installed

#### Scenario: What git does comes through its changed words

- **WHEN** a test, or a program that it starts, runs `git` and reads its output and its message apart
- **THEN** git gets the same input and the same `PATH`, but for the folder of what changes its words, writes the same output, to the byte, and, where no signal ends it, exits with the same status as it does by itself, and only its message changes, whatever the session's language, in which each vowel is a capital and each line ends in a letter beyond ASCII, so that a reader still reads it, while a git that writes no message gives none

#### Scenario: Another git beside the one with changed words runs once

- **WHEN** a test puts a `git` first on the `PATH` that runs, by its whole path, the one found before it, or a person's own `git` runs the next one on the `PATH`
- **THEN** each of them runs once for one call, rather than without end

#### Scenario: A name that diff writes is quoted as CI's diff writes it

- **WHEN** a test runs `diff` in the surroundings, and it writes a line that names a file, such as `Only in`, with a name that holds a sign that a shell reads
- **THEN** the line holds that name in quotes, as the `diff` of CI's runner writes it, whether the machine's own `diff` writes it bare, as GNU diffutils 3.10 does in English, or quotes it already; a `diff` that writes in another language is left as it writes, and the text of the files, the input, the descriptors that it is given, the error output, the status and the rest of `PATH` come through as the machine's own `diff`, run by its name, gives them

#### Scenario: A diff that quotes names already is not quoted again

- **WHEN** the `diff` found as the tests start writes a name that holds a space in quotes, as CI's does
- **THEN** the surroundings give no stand-in for it, and what it writes comes through as it writes it

#### Scenario: What diff writes in a form of the files' own comes through as it is

- **WHEN** a test runs `diff` in the surroundings with an option by which it writes the files' text in a form of its own, such as `-D`, a format of lines or groups, side by side, or a script of ed or RCS
- **THEN** all that it writes comes through as the machine's own `diff` gives it, a line of a file that reads as one that names files among it

#### Scenario: The tests' folders lie where the session's do, and pytest clears them

- **WHEN** several runs of the tests fail, one after another, where `TMPDIR` names the one folder in which the session can write
- **THEN** what pytest and Python give a test as a temporary folder lies below that folder, in pytest's own folder for the person, in which pytest keeps those of the newest three runs, the runs leave nothing beside it, and what a link in a folder that pytest removes names, such as the environment of the tests' Python, stays

#### Scenario: A path that a shell misreads lies in the person's own folder

- **WHEN** a test or a script that runs in a folder of the person's gives a shell the path of the test's folder, of the Python that runs the tests or of the `git` that they find, between double quotes, in a variable with no quotes, or twice in one command with no quotes or in single ones, so that the shell reads another path
- **THEN** each path that it reads lies in the folder that pytest makes for the person alone, or below the one where the command runs, so that no other user of the machine can put a program there, which the test would run and pass

#### Scenario: A temporary folder that another user owns stops the run

- **WHEN** the folder in which pytest makes the person's temporary folders belongs to another user of the machine, who could have put a program there
- **THEN** the run stops before it runs a test, and names the folder

#### Scenario: The surroundings turned off anywhere but on the command line stop the run

- **WHEN** a settings file that pytest reads, or the variable `PYTEST_ADDOPTS`, gives `--plain-surroundings`
- **THEN** the run stops before it runs a test, with pytest's status for a wrong use of it, and says that the option counts on the command line alone

#### Scenario: A run without the surroundings says so

- **WHEN** a run with `--plain-surroundings` ends, whether its tests passed or failed
- **THEN** its last line says that the tests ran in none of the surroundings

#### Scenario: A root that lets a run with either option count fails a test

- **WHEN** the root `CLAUDE.md`, its spacing aside, lacks the sentence "A run of the mutation gate with `--tests`, or of the tests with `--plain-surroundings`, does not count (DR-354, DR-355)."
- **THEN** a test fails and names it

#### Scenario: A step of CI that turns the surroundings off fails a test

- **WHEN** a step of a workflow gives `--plain-surroundings`, other than the one by which the job `windows-line-endings` runs the tests, or that one does not give it, so that a test that passes in the hard surroundings alone would pass CI
- **THEN** a test fails and names the job

#### Scenario: A shell script that leaves the place of its temporary folder open fails a test

- **WHEN** a shell script that this repository writes calls `mktemp` with no path that begins with the folder that `TMPDIR` names, or `/tmp` where it names none, so that a `mktemp` that passes over that variable, as macOS's can, makes the folder elsewhere
- **THEN** a test fails and names the script and the line

### Requirement: The Python code is read as on Windows too

CI SHALL have mypy read the Python code that it checks once more, as on Windows, and ruff SHALL refuse an import, where it stands at the top level of a file and in no block there, of each module of the standard library that Windows lacks. Tests SHALL fail otherwise. What either names SHALL stand only where a test of the system keeps Windows from it, or where a mark leaves it out with its reason beside it, which the review reads.

#### Scenario: A name that Python lacks on Windows fails the second reading

- **WHEN** a Python file that mypy checks uses, outside a test of the system, a name that mypy's list of types does not give on Windows, such as `os.mkfifo` or `signal.SIGKILL`
- **THEN** `mypy --platform win32` fails and names the file, the line and the name

#### Scenario: An import of a module that Windows lacks fails ruff

- **WHEN** a Python file that ruff checks imports a module that Windows lacks, such as `fcntl`, or that Python refuses to import there, `asyncio.unix_events`, at its top level and in no block there, such as an `if` or a `try`
- **THEN** ruff fails and names the file and the line, and passes the same import inside a function or under a test of the system

#### Scenario: A job of CI that does not read the code as on Windows fails a test

- **WHEN** CI's job `python` does not run `mypy --platform win32`
- **THEN** a test fails and names the job

### Requirement: The generated skills are exactly what the pinned OpenSpec writes, kept as plain files

`scripts/verify-openspec.sh`, which CI runs, SHALL have the pinned OpenSpec write its skills into an empty scratch project, copy them under `.claude/skills/` as plain files, and fail when the skill `openspec` or an `openspec-*` skill then differs from what git tracks, or when OpenSpec writes a file that the script does not list, in the scratch project, its home folder or this repository.

#### Scenario: A generated skill that differs from what OpenSpec writes fails the check

- **WHEN** git tracks the skill `openspec` or an `openspec-*` skill with a file changed or added, or one that the pinned OpenSpec does not write, or lacks a file or a skill that it writes
- **THEN** the check fails and names each file that differs, and the working tree then holds what the pinned OpenSpec writes

#### Scenario: Skills that differ fail the check even where it cannot say so

- **WHEN** the generated skills differ from what git tracks, and the check's message about them cannot be written
- **THEN** the check fails all the same

#### Scenario: A file that OpenSpec writes beside its skills fails the check

- **WHEN** the pinned OpenSpec writes, into the scratch project or into the home, settings, data, state, cache or temporary folder that the check gives it, a file or a link that the check does not list, such as an `AGENTS.md`, a `.mcp.json`, a `.claude/settings.json` with a hook or a skill in the home folder
- **THEN** the check fails and names each, in printable ASCII, before it changes a skill of this repository

#### Scenario: A file that OpenSpec writes in this repository fails the check

- **WHEN** any file outside the generated skills changes in the repository's working tree between the check's first call of OpenSpec and its end
- **THEN** the check fails and names each path, in printable ASCII

#### Scenario: A link that leads out of the scratch project is never copied

- **WHEN** a skill that OpenSpec wrote is, or holds, a link whose target lies outside the scratch project, in the scratch home or settings among other places
- **THEN** the check fails, names the link, and copies nothing

#### Scenario: The skills that OpenSpec writes pass

- **WHEN** git tracks the skills that the pinned OpenSpec writes, each link among them replaced by the files that it leads to, on a system whose temporary folder is itself reached through a link too
- **THEN** the check passes them

### Requirement: The check of the generated skills leaves a person's own files alone

`scripts/verify-openspec.sh` SHALL give each call of OpenSpec scratch folders as its home and for all that it keeps, on Windows too, and everything else the person's own. Before it changes a skill, it SHALL stop where it has no scratch folder to write in, where a skill's folder is a link or a file or lies below a link, or where one holds a file that git does not track. It SHALL name each OpenSpec skill in the person's own skills folder, which a session can load in place of this repository's.

#### Scenario: A link in the place of a skill stops the check

- **WHEN** `.claude`, `.claude/skills` or the folder of a generated skill is a link, as `openspec update` run by hand makes of each skill's folder
- **THEN** the check stops, changes nothing in the working tree, and names each link, the command that brings the plain files back whether or not the links are staged, and what OpenSpec put in `.agents/skills/`, but no other agent's skill there

#### Scenario: A machine without a temporary folder keeps its repository

- **WHEN** the check can make no scratch folder, or cannot write in the one that it made, since the temporary folder is missing, full or read-only
- **THEN** it stops and says so before it calls OpenSpec, and changes and removes nothing in the repository

#### Scenario: A file in the place of a skill's folder stops the check

- **WHEN** `.claude/skills/` holds a file, and no folder, whose name is `openspec` or begins with `openspec-`, whether or not git tracks it
- **THEN** the check stops, names the file, and changes nothing in the working tree

#### Scenario: A file of the person's own among the skills stops the check

- **WHEN** a folder named `openspec` or `openspec-*` under `.claude/skills/` holds a file that git does not track, one that it ignores or of which it was told the name alone included
- **THEN** the check stops, names the file, says to stage it where an update of OpenSpec brought it, and changes nothing in the working tree

#### Scenario: A check that cannot read what git tracks stops

- **WHEN** git fails as the check asks it which generated skills it tracks, or which files among them it does not
- **THEN** the check stops with 2, says that it cannot read what git tracks rather than that git tracks no skill, and changes nothing in the working tree

#### Scenario: The check reads its own repository whatever CDPATH names

- **WHEN** the check runs by a relative path where the person's `CDPATH` names a folder that holds a `scripts` folder of its own
- **THEN** the check reads and writes the skills of the repository that holds the script

#### Scenario: The check finds its temporary folder from any folder that it is started in

- **WHEN** the check starts in a folder outside the repository, where `TMPDIR` names a folder there by a relative path, whether or not the repository's root holds a folder of that name too
- **THEN** the check passes the skills that the pinned OpenSpec writes, as from the root, and leaves nothing in either folder

#### Scenario: OpenSpec gets a home of its own, and git the person's

- **WHEN** the check runs where the person's home folder holds git settings that the clone needs, such as a `safe.directory`
- **THEN** each call of OpenSpec gets a scratch folder in both `HOME` and `USERPROFILE`, from which Node takes the home folder on Windows, scratch folders for its settings, data, state, cache and temporary files, and the `node` that the person's own home folder gives, while git keeps the person's home folder

#### Scenario: An OpenSpec skill in the person's own skills folder is named

- **WHEN** the folder `skills` in the folder that `CLAUDE_CONFIG_DIR` names, or in `.claude` in the person's home folder where that variable is not set, holds a skill named `openspec` or `openspec-*`
- **THEN** the check names each and says that a session here can load it in place of this repository's, and does not fail for it

### Requirement: OpenSpec's configuration steers agents only by what its test lists

`openspec/config.yaml` SHALL hold only the keys and values that its test lists, and each change's `.openspec.yaml` only the keys that it lists, with the schema `spec-driven`. Git SHALL track, in a folder named `openspec`, in any case of its letters, only that file and what lies in `openspec/specs/`, `openspec/changes/` and the generated skill of that name, so that no lifecycle action, preset or schema that a pull request brings steers an agent unread. Tests SHALL fail otherwise.

#### Scenario: A key or a value of the configuration that the test does not list fails CI

- **WHEN** `openspec/config.yaml` holds a key that the test does not list, such as `context`, `rules`, `operations`, `lifecycle`, `presets` or `references`, gives a listed key another value or twice, or lacks one
- **THEN** a test fails and names the key

#### Scenario: A schema or a configuration elsewhere fails CI

- **WHEN** git tracks a file such as `openspec/schemas/spec-driven/schema.yaml`, which OpenSpec reads in place of its own schema of that name, `openspec/config.yml`, or `docs/openspec/config.yaml`, which it reads when it is run in that folder
- **THEN** a test fails and names the file

#### Scenario: A change's settings that the test does not list fail CI

- **WHEN** a change's `.openspec.yaml`, archived or not, holds a key other than `schema` and `created`, names a schema other than `spec-driven`, or bears that name in other letters, as `.OpenSpec.yaml` does
- **THEN** a test fails and names the file and the key

#### Scenario: The configuration that the test lists passes

- **WHEN** `openspec/config.yaml` gives the schema `spec-driven` and keeps the skills in the project, each change's `.openspec.yaml` gives that schema and its date, and git tracks no other file in a folder named `openspec` but the specs, the changes and the generated skill
- **THEN** the test passes them

### Requirement: OpenSpec's commands that reach outside ask first or are denied

`.claude/settings.json` SHALL have Claude Code ask before each command that runs `openspec feedback`, which posts a public issue from the account that the session uses, and deny each that runs `openspec install`, `openspec preset`, `skills` or `add-skill`, which fetch what no lock pins, in Bash and PowerShell, in each form that the test lists. The root `CLAUDE.md` SHALL hold the rules that the scenario gives, for a session that loads no settings. Tests SHALL fail otherwise.

#### Scenario: A form of the feedback command that no rule asks about fails CI

- **WHEN** no `ask` rule of `.claude/settings.json` matches, as Claude Code documents its matching, a command that runs `openspec feedback` by its name, by a path, through `npx`, `npm exec` or `node`, with a version, with an option before `feedback` or with variables set before it, in Bash or in PowerShell
- **THEN** a test fails and names the command

#### Scenario: A form of a command that fetches from elsewhere and that no rule denies fails CI

- **WHEN** no `deny` rule of `.claude/settings.json` matches a command that runs `openspec install`, `openspec preset`, `skills` or `add-skill` in one of those forms
- **THEN** a test fails and names the command

#### Scenario: The commands that the work needs are neither asked about nor denied

- **WHEN** a session runs a command that the work here needs, such as `openspec validate --all --strict`, `openspec instructions apply`, `git add .claude/skills/openspec/SKILL.md`, `npm ci --ignore-scripts` or `bash scripts/verify-openspec.sh`
- **THEN** no `ask` or `deny` rule of `.claude/settings.json` matches it

#### Scenario: A root that lacks a rule on OpenSpec's commands fails CI

- **WHEN** the root `CLAUDE.md`, its spacing aside, lacks one of the sentences "Never post to OpenSpec's repository, by `openspec feedback` or otherwise: run that only signed out (DR-346), show the owner the whole text, the link and why to send it, and let them send it.", "Install no skill, preset or plugin from elsewhere." and "Refresh OpenSpec's skills only by `scripts/verify-openspec.sh`, never by `openspec update` or `openspec init`."
- **THEN** a test fails and names the sentence

### Requirement: An npm package's version is overridden only while its reason holds

`package.json` SHALL override only the npm packages that its test lists, each at one exact version, and `package-lock.json` SHALL hold each at that version alone. The test SHALL give, for each, the package that brings it and the range that this package asks for, so that the owner looks again at whether the override is needed once an update changes either. Tests SHALL fail otherwise.

#### Scenario: An override that the test does not list fails CI

- **WHEN** `package.json` overrides a package that the test does not list, gives an override no exact version, or lacks one that the test lists
- **THEN** a test fails and names the package

#### Scenario: An override whose reason has changed fails CI

- **WHEN** `package-lock.json` holds no package that the test gives as the one that brings an overridden package, or one that asks for another range of it than the test gives, or a further package that asks for it
- **THEN** a test fails, names both packages and both ranges, and says that the owner decides whether the override stays

#### Scenario: A lock that holds another version of an overridden package fails CI

- **WHEN** `package-lock.json` holds an overridden package at any version other than the one that `package.json` gives, at any depth
- **THEN** a test fails and names the package and the version

#### Scenario: An override that the test lists passes

- **WHEN** `package.json` overrides the packages that the test lists, each at an exact version, `package-lock.json` holds each at that version alone, and the package that brings it asks for the range that the test gives
- **THEN** the test passes them

### Requirement: A refresh of the files that others write names each character that their list refuses

A refresh by `scripts/sync-superpowers.sh` or `scripts/verify-openspec.sh` SHALL, once it has written the files that others write, read each of them, whether git tracks it or not, and SHALL fail where one holds, as itself or by an escape, a character that the list of what such files may hold does not let it hold, so that whoever refreshes an update learns of it before a push.

#### Scenario: A refresh that brings a character that the list refuses fails and names it

- **WHEN** a refresh of Superpowers or of OpenSpec's skills writes a file, new here or not, that holds, as itself or by an escape, a character that the list does not give for that kind of file, or variation selector 16 right after a character that the list does not give for it, also where the skills that it wrote differ from what git tracks, as each update's first refresh finds them
- **THEN** the files stay written, unless the sync stops at a carriage return before it writes any, and the refresh fails and names each such character as the test of characters names it, with the file, the line, the column, its code point and its name, and never by itself, and says that the owner decides whether the list gives it, with no step for adding it, or that the list may not give it

#### Scenario: A refresh whose files hold only what the list gives passes

- **WHEN** each file that a refresh writes holds only printable ASCII, tabs, line feeds and the characters that the list gives for its kind of file
- **THEN** the refresh names no character and does not fail for one

#### Scenario: The refresh says of a file what the test of characters says

- **WHEN** the refresh and the test of characters read the same files that others write, whatever the folder and the ending of each name, some holding a character that the list refuses, as itself or by an escape, some what it gives, and some Windows line endings
- **THEN** each names the same characters in the same words, but for a character that only a loader decodes and for a file's path, which the test alone names

#### Scenario: A file that cannot be read as text fails the refresh's reading

- **WHEN** the refresh's reading meets a file that is not UTF-8, a link or anything else but a file, a link in the place of a skill's folder among them, one that cannot be opened, or a folder that it cannot list
- **THEN** it fails and names it, and follows no link

#### Scenario: A reading of the refreshed files that finds none fails

- **WHEN** the folder that the refresh's reading is given holds no file that others write
- **THEN** it fails and says that it read none

#### Scenario: What a refresh says of a character is printable ASCII

- **WHEN** a file whose path holds a line feed, a space or a character beyond printable ASCII holds a character that the list refuses, or is one that the refresh's reading cannot read as text
- **THEN** what the refresh's reading prints is printable ASCII and line feeds, with each such character of the path given by its code point

#### Scenario: A refresh of Superpowers with no Python writes nothing

- **WHEN** `scripts/sync-superpowers.sh` runs without an option where no `python3` is found, or the one found cannot run `scripts/characters.py`
- **THEN** it stops before it writes any file, and says that it cannot read the characters of the files

### Requirement: The root `CLAUDE.md` says how a change is reviewed

The root `CLAUDE.md` SHALL hold, under its section Every change, the rules on reviews that its test lists: who gives each of the four reviews, the brief given from the default branch, the reviewer's definition, the form of each review by what a change does, what the index says of each review and which comments count, the narrow review of each later commit, and a description that gives no figure of one commit. Tests SHALL fail otherwise.

#### Scenario: A root that lacks a rule on reviews fails CI

- **WHEN** the root `CLAUDE.md`, its spacing aside, lacks under Every change one of the sentences that the test lists, or holds it under another section
- **THEN** a test fails and names the sentence

#### Scenario: A check of the rules on reviews that examines nothing fails

- **WHEN** the root has no section Every change, or the test's list of sentences is empty
- **THEN** a test fails and says so

#### Scenario: A root that holds every rule on reviews passes

- **WHEN** the root holds each of those sentences under Every change
- **THEN** the test passes it

### Requirement: The reviewer's standing brief is one skill written here

`.claude/skills/review-brief/SKILL.md` SHALL be tracked and hold each reviewer's standing brief: front matter of only its `name` and the `description` its test gives, each once, the sections, in order, and sentences its test lists, and each variable of `.claude/settings.json`. It SHALL keep to the context files' rules on hidden text, a lone carriage return, a code fence, a link, an address and an `@`, no `!` before a backtick, 100 characters a line and 150 lines. Tests SHALL fail otherwise.

#### Scenario: A brief's skill that is missing or out of its form fails CI

- **WHEN** the skill is not tracked, its front matter gives another name, another description, a key twice or any other key, such as `allowed-tools`, `hooks`, `model`, `agent` or `context`, a section that the test lists is missing, repeated or out of order, or it lacks a sentence that the test lists or a variable that `.claude/settings.json` sets
- **THEN** a test fails and names the file and what is wrong

#### Scenario: A brief's skill that breaks a context file's rule fails CI

- **WHEN** the skill holds hidden text, a carriage return that no line feed follows, a line that opens a code fence, a link, a web address, an `@`, a `!` right before a backtick, with which Claude Code runs a command as a skill loads, a line of more than 100 characters, or more than 150 lines
- **THEN** a test fails and names the line

#### Scenario: A check of the brief's form that examines nothing fails

- **WHEN** the test's list of sections, its description, its list of sentences or the variables that the settings set is empty
- **THEN** a test fails and says so

#### Scenario: The brief's skill in its form passes

- **WHEN** the skill is tracked with its front matter and its sections in order, within its lengths and the context files' rules
- **THEN** the test passes it

### Requirement: A hook of the shared settings refuses a reviewer's push and write to GitHub

`.claude/settings.json` SHALL register a hook on every tool call, whose shell is `bash`, that blocks on failure, passes each call but a reviewer's, and refuses a reviewer each tool but Read, Grep, Glob, Skill, Bash and SubagentHandback and passes only a plain command of a program on its list, and of git and `gh` only what reads or works locally. `.claude/agents/reviewer.md` SHALL be tracked, grant no `Agent` tool and stop a reviewer where that hook did not run. Tests SHALL fail otherwise.

#### Scenario: A command that pushes or writes to GitHub is refused

- **WHEN** the hook's program, `scripts/reviewer_guard.py`, reads a reviewer's Bash call whose command, in any of the forms that the test lists, is not plain, as one that holds a variable, a substitution, an expansion, a control character, a here-document, a subshell, a group, a background job, a named file descriptor or a pattern that the shell would expand is not, or runs a program that its list does not give, such as `curl`, `env`, `xargs` or `eval`, or runs git but to read, such as `git push` after `git -C <path>`, `&&`, `;`, `|` or a line feed, a git alias, `git send-pack` or an option of a fetch or a search that runs a command, cut short or not, or runs `gh` but `gh api` with no method other than `GET` and no field unless the method is `GET`, nor `--input`, or the commands that view pull requests, issues, runs, releases and the repository, or runs Python's installer, a script from standard input or `pytest --pastebin`, or redirects to `/dev/tcp`
- **THEN** it exits 2 and says on its error stream which command it refused and why

#### Scenario: A tool that a reviewer is not given is refused

- **WHEN** the program reads a reviewer's call of a tool other than Read, Grep, Glob, Skill, Bash and SubagentHandback, such as Write, SendMessage or a connector's, or of Skill with any skill but those of `/simplify`, `/security-review`, `/code-review` and the brief, such as `verify`
- **THEN** it exits 2 and says so

#### Scenario: A command that the program cannot read is refused

- **WHEN** the call's input is not JSON, or is a reviewer's that gives no tool or no command, or holds a command that the program cannot split into words, such as one with a quote or a substitution that is not closed
- **THEN** it exits 2 and says so

#### Scenario: A hook that cannot run refuses

- **WHEN** the hook's command reads a reviewer's call where `python3` or the program is not found
- **THEN** it exits 2

#### Scenario: A call that is not a reviewer's passes

- **WHEN** the hook's command reads a call whose input names no agent, or an agent of another type, whatever the tool and its text, such as a push, and, unless a whole value of the call is the reviewer's type, even where `python3` is not found
- **THEN** it exits 0 and prints nothing

#### Scenario: A reviewer's reads pass

- **WHEN** a reviewer's command is a plain read, in any of the forms that the test lists, such as `git log`, `git diff`, `git show`, a search whose text names `git push`, `curl` or `gh pr`, `gh api repos/o/r/pulls/1`, `gh pr view`, `pytest -q` and a redirection of its output to a file, or the call is of Read, Grep or Glob, or of Skill with the skill of `/simplify`, `/security-review` or `/code-review` or the brief's
- **THEN** it exits 0

#### Scenario: A reviewer hands in its report

- **WHEN** the program reads a reviewer's call of SubagentHandback, whatever text its report holds, such as one that names `git push`
- **THEN** it exits 0

#### Scenario: A definition out of its form fails CI

- **WHEN** the definition is not tracked, its front matter gives a key that the test does not list, such as `hooks`, or a key twice, grants `Agent`, its body does not have a reviewer stop where the hook did not run, unless it is told that it runs in a project's cloud thread, or the file holds a character that is not printable ASCII or its body hidden text
- **THEN** a test fails and names what is wrong

### Requirement: A change to how a change is reviewed comes with only its tests and records

The base commit's own checks SHALL fail a pull request that changes `scripts/reviewer_guard.py` or a file of `.claude/agents/`, `.claude/commands/` or `.claude/skills/`, but a skill that OpenSpec writes, with any path but those and the tests, records, pages, specs and changelog that its list gives, or makes one a link, or changes a `.claude` folder below the top, so that other pull requests are reviewed by what the default branch holds. The log SHALL name the files. Tests SHALL fail otherwise.

#### Scenario: A pull request that changes the brief or the definition with anything else fails the base commit's checks

- **WHEN** the merge commit that GitHub tests for a pull request changes such a file and any path that the list does not give
- **THEN** the base commit's checks fail and name the files and the other paths

#### Scenario: A pull request that changes only the brief, the definition, their tests and records passes the base commit's checks

- **WHEN** that merge commit changes such files and only paths that the list gives, or none of them
- **THEN** the base commit's checks pass it on this account, and where it changes such files the log names them

#### Scenario: A pull request that makes the brief or the definition a link fails the base commit's checks

- **WHEN** that merge commit holds such a file as a symbolic link or a submodule
- **THEN** the base commit's checks fail and name the file

#### Scenario: A path that differs from the brief's or the definition's folder only by case fails the base commit's checks

- **WHEN** that merge commit changes a path that differs from one under `.claude/agents/`, `.claude/commands/`, `.claude/skills/` or the folder there of the brief's skill or of a review's only by the case of its letters
- **THEN** the base commit's checks fail and name the path

#### Scenario: A pull request that refreshes the skills that OpenSpec writes passes the base commit's checks

- **WHEN** that merge commit changes files in the folders `.claude/skills/openspec/` or `.claude/skills/openspec-*/`, each of which is gone or holds a file spelt `SKILL.md` and no other of that name in any case, beside it or in a folder below, whose front matter begins with the folder's name as its one `name` and then holds only keys of small letters and dashes at the left, each with what belongs to it on its line or on lines below that start with a space, together with any other path
- **THEN** the base commit's checks pass it on this account, and where such a folder holds a `SKILL.md` of another form or spelling, a second one or none, they take its files for ones that steer how a change is reviewed

#### Scenario: The base commit's checks take no skill for OpenSpec's in which a YAML reader finds another name

- **WHEN** the tests put the front matter of such a skill together from one to three of the parts that they hold, in every order, and PyYAML can read it and finds no name in it, or another than its folder's
- **THEN** the base commit's checks do not take the skill for one that OpenSpec writes, and the test fails where a part that should give another name gives none

#### Scenario: A pull request that changes a `.claude` folder below the top fails the base commit's checks

- **WHEN** that merge commit changes a path with a part named `.claude`, in any case, below the top
- **THEN** the base commit's checks fail and name the path

### Requirement: `CONTRIBUTING.md` says how a change is reviewed

`CONTRIBUTING.md` SHALL have a section, How a change is reviewed, that holds the sentences and links that its test lists: on the threat reviews and the four reviews, when each runs and in which form, the narrow review of later commits, where findings go and which comments count, what a contributor from outside the project does, where their code runs, the read access that a review needs, that a comment is public at once, and what stays with the owner. Tests SHALL fail otherwise.

#### Scenario: A contributing page without its section on reviews fails CI

- **WHEN** `CONTRIBUTING.md` has no section How a change is reviewed, or the section lacks one of the sentences or links that the test lists
- **THEN** a test fails and names what is missing

#### Scenario: A check of the section that examines nothing fails

- **WHEN** the test's list of sentences and links is empty
- **THEN** a test fails and says so

#### Scenario: The contributing page with its section on reviews passes

- **WHEN** the section holds each sentence and link that the test lists
- **THEN** the test passes it

### Requirement: A change's tests are tried before a push as CI's newest Python runs them

`scripts/try_as_ci.py` SHALL have the lock's uv install the Python release that it names, from the file and SHA-256 that it names for Linux, macOS and Windows on x86-64 and on ARM, into a folder of its own that it removes, install the lock into that Python with no virtual environment, raise the stack's limit to CI's and run the tests given, or those that the branch changes, saying what it ran; Renovate SHALL propose its newer builds. Tests SHALL fail otherwise.

#### Scenario: The pinned Python runs the named tests with the lock

- **WHEN** `scripts/try_as_ci.py` is given tests, and the file that it names for the system has its SHA-256
- **THEN** it installs the lock into that Python, with pip's `--require-hashes` and `--only-binary :all:`, runs pytest over those tests with the stack's soft limit raised to CI's, as far as the hard one allows and no further, with that Python's folder first on `PATH` and no virtual environment named, so that a `python3` that a test starts is that Python, ends with pytest's status, and its last line names the release as the one that it pins, the tests, and that CI may run a newer one and runs every test

#### Scenario: A Python whose file differs or cannot be had runs no test

- **WHEN** the file's SHA-256 is not the one named, the file cannot be fetched, the system is one that the script names no file for, no uv of the lock's version stands beside the Python that runs the script, in the clone's virtual environment or on `PATH`, or the lock cannot be installed
- **THEN** the script runs no test, ends with a status of its own, names what failed, and says that no newer Python was tried and that no Python and no uv is to be got another way

#### Scenario: A file of the try's Python from elsewhere than the maker's release fails a test

- **WHEN** `scripts/try_as_ci.py` names, for a system, a file whose address is not exactly the maker's file of the build on python-build-standalone's release on GitHub, or no SHA-256, names no file for one of the six systems, gives hashes of another build than the one that it names, or gives uv another mirror than that release, from which uv would fetch the file
- **THEN** a test fails and names the file

#### Scenario: The try writes nowhere but its own folder

- **WHEN** a try ends, passes, fails or is stopped by a signal that a program can catch
- **THEN** the folder that holds its Python is gone, every process that its tests started has ended, neither uv nor pip wrote in the person's folders, neither read its own settings of the session's, and pytest kept no cache and Python no compiled file in the clone

#### Scenario: A try that finds no test to run says so

- **WHEN** the script is given no test and the branch changes no test file since it left `main`, or no commit shows where it left it
- **THEN** it runs no test, ends with a status of its own and says to name the tests

#### Scenario: A changed test file whose name holds a space is one test file

- **WHEN** the script is given no test and the branch adds a test file whose name holds a space
- **THEN** pytest is given that file by its whole name, as one argument

#### Scenario: Renovate's rule for the Python build is missing

- **WHEN** `renovate.json` holds no rule that proposes python-build-standalone's releases for the build that `scripts/try_as_ci.py` names, or one that reads more
- **THEN** a test fails and names the rule

### Requirement: CI's jobs of the tests end after a time limit, and a test that runs too long names itself

Each job `python` of CI and the job `windows-line-endings`, which run the tests, SHALL end after the time limit that each gives, each job `python` SHALL print the stack's limit before the tests, and pytest SHALL print the stack, with its name, of a test that runs past a time that is at most half of that limit. Tests SHALL fail otherwise.

#### Scenario: A job of the tests with no time limit fails a test

- **WHEN** the job `python` or `windows-line-endings` of `.github/workflows/ci.yml` gives no `timeout-minutes`, or pytest's `faulthandler_timeout` is missing or more than half of either
- **THEN** a test fails

#### Scenario: A job of the tests that does not say the stack's limit fails a test

- **WHEN** a job `python` of `.github/workflows/ci.yml` prints no soft and hard limit of the stack before its tests run
- **THEN** a test fails

#### Scenario: A test that runs too long names itself while it runs

- **WHEN** a test runs past pytest's `faulthandler_timeout`
- **THEN** pytest writes a line that names the time out and the test's stack, with its name, before the test ends
