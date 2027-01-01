# DR-376: The ledger format's first version fixes its fields, its names and its limits

- **Type:** technical
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R2, R5, R10, R23, R35, R45, R66, R67, R156, R191, R193, R290, R347
- **Threats:** T18, T406, T407, T411, T412
- **Replaces:** none
- **Closed by:** none

## Context

The specs say what a ledger file holds and leave its exact form to the page of the ledger format, which task 1.2 writes: the fields' names, how a value is written, the ceiling of a count, the size bound and how deep a line nests. Capture writes the files and the report reads them, in tasks that come later, and anyone can check a file by its published schema (DR-181), so all three need one form that is written down first.

## Decision

Format 1 is as `docs/ledger-format.md` gives it. A ledger file has a path of one form, a month's folder and a name of 32 lowercase hexadecimal digits, and the report counts anything else that a pull request adds in the ledger folder as a refused file. A file is UTF-8 with no byte order mark, and every character of it is ASCII. Its first line gives `ledger_format`, `release`, `refused_calls` and the three flags, and each later line is one call's entry, a flat object whose values are text, whole numbers and `true` or `false`. A field that the source gives only sometimes is left out where it does not, and never written as `null`. A name has 1 to 64 ASCII letters, digits, `.`, `_`, `:`, `-` or at signs, and begins with a letter or a digit. A whole number is written as digits alone. A count goes up to 1000000000, and the size bound is 33554432 bytes. A release is three whole numbers joined by dots, each `0` or one to nine digits that do not start with `0`, and the later of two is told by the first of them that differs, as a number. What every later version keeps, so that a report of any release reads the version and the release from it, is the folder and the form of a file's name, the encoding, the line feeds, a first line that is one JSON object, and those two fields. A version is fixed from the first release that writes it, or from the first file of it that reaches a default branch where the report runs, whichever comes first: a published schema of a released version does not change (R156), and a repository that runs the report from its own commits, as this one will, holds files before any release.

## Alternatives

- No bound on a count or a ceiling at the largest whole number that JavaScript keeps exactly: the sum of a file's counts could then pass it, and a program that adds them would be wrong with no sign of it. With this ceiling, no file within the size bound can hold counts that add up to more.
- A name of any text, escaped where it is shown: a schema could then say nothing of it, and a name could carry a sentence.
- `5.0` read as `5`, as a JSON Schema validator reads it: Python reads `4.0000000000000001` as 4, so a line could say one thing to a person and another to a program.
- Any file in the ledger folder read as a ledger file: GitHub folds some files in a diff for their name alone, such as `package-lock.json`, so a file of made-up entries could be counted that its reviewer never opened (T411).
- A bound on the number of files that a pull request may add: a file that is read with all the others through one git process costs next to nothing, and the bound would refuse a pull request's real usage.

## Consequences

- A model whose identifier is longer than 64 characters or holds a slash, as some gateways name one, is recorded as `unknown`, and a price row for it is refused (R347). A provider that needs such a name needs a new version of the format.
- The form of a name does not make it safe to show: it can hold an at sign with an account's name after it. The report shows only names that it knows, as code (R21, R98).
- A file of a UTF-16 editor or one that begins with a byte order mark is refused whole, since its first line breaks the format (R158, T407).
- The bound holds about 60000 calls of a typical length, by a count made on 2026-12-31 from the format's own fields.

## Scope

This covers the first version's form. That a file states its version and has a published schema is DR-181 (Each ledger file states its format's version, and each version has a published schema), what an entry may say of a person is DR-045 (Ledger entries hold counts, never content), and how the schemas are written is DR-379.

## What reversing it would change

How hard it is to reverse: reversible with work. The page, the two schemas, their tests, capture and the report would change. Before the first file of the format reaches a default branch it costs nothing to adopters, and after that a change is a new version of the format, which a report reads beside this one (DR-040).
