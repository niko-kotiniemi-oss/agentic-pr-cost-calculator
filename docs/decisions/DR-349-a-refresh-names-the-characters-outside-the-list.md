# DR-349: The files that others write hold only the visible characters that one list gives, and a refresh of them reads it

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-10-27, 2026-11-21 and 2026-12-26
- **Requirements:** R269, R275, R338
- **Threats:** T252, T253, T255, T261, T263, T264, T363
- **Replaces:** DR-275
- **Closed by:** none

## Context

DR-275 decided which characters the files that others write may hold, and kept the list of them in the test that reads those files. Superpowers' files are vendored under `vendor/superpowers/`, and OpenSpec writes its skills under `.claude/skills/openspec/` and `.claude/skills/openspec-*/`. Sessions here load both, and run the vendored hook scripts at their start (T35). Their own checks compare each file with its source, and no file of theirs may be edited here (DR-041, DR-042), so the rule for this repository's own files cannot hold them. On 2026-11-21 they held 20 visible characters beyond printable ASCII, such as dashes, arrows and check marks, 7 of them in files other than Markdown, and three of them held variation selector 16, which a reader cannot see, each time right after a warning sign, which it shows as a picture. The plan of 2026-10-27 gave every file, theirs included, a check for characters that are invisible or change the order of text, and said that none held one, which missed those selectors. The first check of the records refused characters by their Unicode category, and let a variation selector, a filler and a blank Braille pattern through (DR-152). The design-stage review of this change found that the comparison of `vendor/superpowers/` with upstream left out every file or folder named `UPSTREAM.lock`, at any depth, so that one could hold anything and pass as upstream's (T261); that an escape which a script or a skill's front matter decodes writes a character that a test of bytes never reads, as three YAML readers showed (T263); that letters hold both look-alikes of Latin letters and fillers that show as blank; and that a curly quotation mark, harmless in prose, makes bash run what a reader takes for quoted text. On 2026-11-21 the owner chose a list of the characters that pass over a list of those that fail. The threat review against what was built found forms of escape that bash, JavaScript and Python decode and that the test passed, a code in more digits between JavaScript's braces, one in fewer digits than bash's escapes of a code may take, and Python's escape of a character by its name, and a skill's front matter opened by `---` and a space, which Claude Code reads as front matter (T263); and it found that the test said of a letter of another script that the owner decides whether the list gives it, though the list's own check refuses a letter.

That test runs with the whole suite, after a push. An update is refreshed by `scripts/sync-superpowers.sh` or `scripts/verify-openspec.sh` (DR-332), and neither said anything of such a character. The refresh to Superpowers 7.1.0 was pushed once the script's own check had passed, CI then failed on an en dash in a vendored script, and a second full run was needed; the update to OpenSpec 2.4.1 brought a right single quotation mark the same way. On 2026-12-26 the owner asked that a refresh name such a character itself. CI's `openspec` job, which runs the second of them, installs no Python package, and the test needs pytest and a reader of YAML.

## Decision

Each file that others write holds only printable ASCII characters, tabs, line feeds and the visible characters that the list in `scripts/characters.py` gives, each by its code point and its Unicode name, for Markdown alone or for any file, and holds variation selector 16 only right after a character that the list gives for it. A character that an escape writes, by its code in any number of digits that a language reads or by its name, in a script, in a skill's front matter, opened by a line of `---` that spaces or tabs may follow and read as YAML, or in a YAML, JSON or TOML file, read as its loader reads it, is held as that character. The list gives only marks of punctuation and symbols, by their Unicode categories, and none that shows as blank. An update that brings a character outside the list fails CI until its pull request adds that character, in a diff that the owner reads, and the list's own check refuses one that cannot be seen. The comparison of `vendor/superpowers/` with its pinned commit, which these files rest on, leaves out only the lock at its root, by its path.

A refresh, once it has written the files, reads them against the same list, through the same code as the test, and fails and names each character that the list refuses, as the file holds it or by an escape.

## Alternatives

- Refusing a named set of invisible and direction-changing characters and letting every other through: an update could bring a kind that the set misses, as the first check of the records showed (DR-152), and a letter of another script that looks like a Latin one would pass.
- Refusing every character beyond printable ASCII, as in this repository's own files: those files cannot be edited here, so every update that brought a dash would fail until a rule changed.
- Relying on the comparison with the source alone: it shows that a file is upstream's, not that upstream's file hides nothing (T252).
- Admitting letters and digits to the list: a letter of another script that looks like a Latin one, or a filler that shows as blank, could be listed under its own true name.
- One list for every kind of file: a character listed for prose, such as a curly quotation mark, would pass in a shell script, where it reads as quoting what bash runs.
- Reading bytes alone, or escapes by the forms that one language reads: an escape that a loader decodes would write a character that no test of bytes reads, and a form that another language reads, such as bash's escape of a code in fewer than eight digits, would pass (T263).
- The list and its reading left in the test, and the test run by each refresh: it reads only the files that git tracks, so it would miss each file that an update adds, and CI's `openspec` job would need pytest and a reader of YAML.
- A refresh that stops before it writes a file, as the sync does at a carriage return: the owner decides whether the list gives a visible character by reading the file that holds it in the update's diff, so the update needs that file written.
- A sentence that tells whoever refreshes an update to run the test first: nothing would show that it was left out, as nothing did twice.

## Consequences

- `tests/test_conventions.py` fails on a character outside the list, on one listed for Markdown alone in another file, on one that an escape writes, or on variation selector 16 after a character not listed for it, naming the file, the line, the column and the character by its code point and its name, and saying that the owner decides whether the list gives it, or, of a character that is not punctuation or a symbol or that shows as blank, that the list may not give it; and it fails on a list that gives a character that is not punctuation or a symbol, that shows as blank, or whose name is not the one that Unicode gives it (R269; T252, T253, T263; task 1.48).
- A refresh that brings such a character fails in the same words, names those in files that git does not track yet too, and leaves the files written, so that the update can go to the owner with them (R338; T255; task 1.70). A carriage return in a pinned file still stops the sync before it writes any (R275).
- A refresh reads no YAML, JSON or TOML file and no front matter as its loader does, since reading YAML takes a package that the `openspec` job does not install, and it reads no file's path. A character that only a loader decodes, such as JSON's escape of a carriage return, and a path that holds a character beyond printable ASCII or that Windows cannot write are named by the test alone, so a refresh that passes does not stand in for the test (T363).
- The sync's `--check` and the base commit's check read no character: the test reads the same files in the same run of CI.
- `scripts/verify-openspec.sh` is the refresh and CI's check in one, so its job fails beside the test's on such a character.
- The list is one table in a script that both the refresh and the test read, so an edit of it lets a character past both, in a diff that the owner reads (T253).
- The refresh of Superpowers needs a Python that this repository supports, as the check of OpenSpec's skills already did, and stops before it writes a file where there is none that can load the reading (R338).
- On the oldest supported Python the list's check passes over a character that its Unicode database does not yet know, which every later Python in CI checks (T255).
- An update of Superpowers or OpenSpec that brings a new visible character takes one more step, which its failure names, and one whose character only a joiner or a combining mark shows waits for the owner's decision on the rule (T255).
- A tab is allowed in these files, since it shows as space and hides nothing.
- `scripts/sync-superpowers.sh` compares every path below `vendor/superpowers/`, whatever its name, and leaves out only `vendor/superpowers/UPSTREAM.lock` (R275; T261; task 1.52).
- Each requirement and threat that rested on DR-275 rests on this record instead. DR-274, DR-276, DR-281, DR-284 and DR-343, which name DR-275, keep their text, since a record is not rewritten; where one gives DR-275 for a rule that holds, this record holds it.

## Scope

This covers the characters of the files that others write, what reads them, and the comparison of the vendored files that they rest on. Which files those are, and what the repository's own files hold, is DR-274 (Everything that this repository writes holds printable ASCII). How the vendored files and the generated skills come in and are compared with their source is DR-041 (Superpowers is vendored and compared with upstream in CI) and DR-042 (OpenSpec is pinned and its skills are regenerated in CI). Which attributes the repository may set is DR-280 (The repository's attributes set nothing but line endings, and are read as git holds them).

## What reversing it would change

How hard it is to reverse: reversible. The list is one table in one script, its check is part of one test, and each refresh reads it in one line. R269, R275 and R338 in `project-standards` would change, with their scenarios, and so would the answers of T252, T253, T255, T261, T263, T264 and T363, design decisions 23 and 30, tasks 1.48, 1.52 and 1.70 and the design's risk on such updates. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters.
