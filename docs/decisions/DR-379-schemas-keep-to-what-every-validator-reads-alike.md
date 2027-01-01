# DR-379: Each published schema keeps to keywords and patterns that every validator reads alike

- **Type:** technical
- **Boundary:** outgoing
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R156, R285
- **Threats:** T118, T409
- **Replaces:** none
- **Closed by:** none

## Context

The schemas of the ledger, the store and the comment's block are published so that anyone can check a file without the tool (DR-181, DR-296), with a validator of their own choice. Validators differ. Trials on 2026-12-31 showed that Go's regular expressions refuse a look-ahead, with which a pattern can hold a value to its last character, that Python lets a pattern's end stand before a last line feed and Java before a carriage return too, and that `patternProperties` lets fields in beside a rule that allows no others, while a test that reads only the usual keywords passes. By default the validator that the tests use would also fetch a schema that another one refers to.

## Decision

A schema uses only the keywords that `scripts/schema_form.py` lists, holds every object to the fields that it names, refers to no other address, and holds each text by a value, a list of values or a pattern, but for those that a person's machine gives in any form, a transcript's path and a worktree's name in the store, which the format's page and its test both list. No keyword of the language holds a key, so the script names each object that gives one form for whatever it holds, and the test lists the three that there are, the store's sessions, a session's transcripts and the taken calls, whose keys are hashes. The name of a field or of a definition begins with a lowercase letter and holds only those, digits and `_`, so that a reference gives it in one way alone, and it is none that JavaScript gives every object, such as `constructor`, which a validator there can take for a field that is given. A pattern uses ASCII characters, classes in brackets, none of which looks like one of POSIX's, groups and repeats of at most 100 between its first and last anchor, and beside each pattern stands a rule that the text holds nothing but printable ASCII, so that no kind of line's end passes. A whole number stays within what a program that reads numbers as binary floating point keeps, and no definition leads back to itself. An object either names its fields or gives one form for whatever it holds, never both. The script does not judge how long a pattern takes to read a text. A test fails on anything else and names its place, over every file in `docs/schemas/`, and another gives each rule on a value in words of its own, the same for each schema that has the rule. Each version of the ledger has a schema for each kind of its lines, and the store and the block one for each version, all in `docs/schemas/`.

## Alternatives

- A look-ahead at a pattern's end, which Python and JavaScript read and Go does not.
- The keyword `format`, which a validator only notes by default.
- A review of each schema by eye, with no list: a keyword that loosens a schema looks as harmless as one that does not.

## Consequences

- Trials on 2026-12-31 with the regular expressions of Python, Go, JavaScript, Ruby, PHP and Java gave the same answer for every pattern of the four schemas (A74). They tried no other pattern of the form that the script allows. Reviews that day found patterns of the form as it first stood that PHP or Go refuses, such as a class that begins and ends with a colon, and the form no longer allows those.
- A schema says less than it could, and what it leaves out is on each format's page, in the list of what no schema can hold.
- The list of keywords grows only by a change to a script that the coverage and mutation gates hold.

## Scope

This covers how a schema is written. That the ledger's versions have schemas is DR-181 (Each ledger file states its format's version, and each version has a published schema), that the block has one is DR-296 (The comment holds its figures in a block that a program can read), and what the tests check them with is DR-380.

## What reversing it would change

How hard it is to reverse: reversible. The script, its tests and the schemas that no release has written would change. A schema of a released version stays as it is.
