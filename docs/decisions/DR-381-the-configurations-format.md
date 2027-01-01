# DR-381: The configuration's format has three keys, and one rule reads its bytes

- **Type:** technical
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R171, R296, R320
- **Threats:** T123, T407
- **Replaces:** none
- **Closed by:** none

## Context

`.pr-cost.json` turns the tool on in a repository (DR-021). Its keys came with three decisions of the owner's and the change's: `enabled` (DR-021), `repository` (DR-307) and `commit_before_push` (DR-316). No page gave them together, and task 1.2 still named one key. Capture reads the file on a person's machine and the report in CI, so a file that one of them takes as valid and the other does not would record usage that no report counts, or the reverse. Programs on Windows write a byte order mark or UTF-16 into a file that looks the same.

## Decision

The file is a JSON object with the keys `enabled`, `repository` and `commit_before_push` and no other, of at most 4096 bytes. It is UTF-8, one byte order mark at its start is passed over, and UTF-16 is not valid. `repository` is held to its form wherever the file gives it, also where `enabled` is `false`, and its owner may hold an underscore, since GitHub adds one, with a company's short code, to the name of each account that the company manages. A name of `.` or `..` is refused. Capture and the report read the file by one rule.

## Alternatives

- A schema for the configuration: the tool reads the file on both sides and says why it is not valid, so a second description would only be one more that can differ.
- A byte order mark refused, as in a ledger file: a person writes this file by hand, and one saved by a common editor on Windows would leave the tool off with no sign that a person can see.
- `repository` checked only where `enabled` is `true`: a wrong name would then show only on the day that someone turns the tool on.

## Consequences

- A company's managed account can turn the tool on in a repository of its own, which R296's form refused before.
- A file nested so deep that Python's reader raises an error fits 4096 bytes on Python 3.11 alone, by a trial on 2026-12-31, so task 4.1's test shows the error there and the refusal on every version.
- Each key and value is part of the public surface (R122), so a later key is a breaking change for adopters (T123).

## Scope

This covers the file's form. That a key the tool does not know makes it not valid is DR-190 (A configuration file with a key that the tool does not know is not valid), and what each key does is DR-021, DR-307 and DR-316.

## What reversing it would change

How hard it is to reverse: reversible with work. R171 or R296, the page, capture's and the report's reader and the surface manifest would change, as a breaking change for adopters once a release has read the file.
