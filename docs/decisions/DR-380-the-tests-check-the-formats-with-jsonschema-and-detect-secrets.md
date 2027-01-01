# DR-380: The tests check the formats with jsonschema and detect-secrets, in their own process

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R156, R163, R324, R325
- **Threats:** T66
- **Replaces:** none
- **Closed by:** none

## Context

The owner chose on 2026-11-02 to check the ledger's schema in CI with a standard validator, over one of the project's own (DR-181). Task 1.2 also asks that a ledger file raise no finding from the secret scanner detect-secrets, since a hash of 64 digits can look like a key and an adopter's scanner would then stop each commit (DR-136).

## Decision

`jsonschema` 4.26.0, `types-jsonschema`, which mypy needs beside it, and `detect-secrets` 1.5.0 join the development lock by its rules: an exact version, with hashes, as wheels, each file at least 14 days old, and with no exemption. Only the tests import them, which a test holds by the import statements of every other Python file here but those of others that the repository keeps, in `vendor/` and in `.claude/`, where no Python file stands today. It reads the statements alone, so an import by name at run time, as through `importlib`, is held by review. The scanner runs through its library with its default plugins and filters, in the tests' own process, not by its command line, which would also ask each provider over the network whether a key that it found still works, and leave out those that do not.

## Alternatives

- `check-jsonschema` or another command line validator: it brings more packages than the library alone.
- `fastjsonschema`, which writes a program from a schema and runs it.
- `gitleaks` or another scanner that is no Python package: it would be a second tool installed by a script of its own, as ShellCheck is.
- The scanner's command line with its check of keys turned off: the library with its default settings has no such check to turn off.

## Consequences

- The lock gains the packages that the two bring, compiled code among them, and all of them run in every run of the tests that uses them, in CI and in a session (T66).
- detect-secrets passes over what looks random wherever `_id` stands before it on the line, not only in the field of that name. So the hash's field comes first in the schema and in what capture writes, and covers the names after it. A file whose fields stand in another order has no such cover, and a name in the form of a known key is found in any order, so that what keeps a scanner quiet there is that capture writes only names that its price table lists (R77).
- The library finds at least what the command line would report, since it drops no finding for what a provider answers, and it reaches no network (R325). Importing it loads urllib3, which binds a socket to the machine's own address, to learn whether the system has IPv6, and sends nothing.
- detect-secrets had no release after 1.5.0, of 2024-05-06, on 2026-12-31. If it stops working on a later Python, the check moves to another scanner by a record that closes this one.

## Scope

This covers which tools check the formats. How the lock is written is DR-328 (The development lock is written for every supported Python and every system), and how the schemas are written is DR-379.

## What reversing it would change

How hard it is to reverse: reversible. The two tools and their packages would leave the lock, and the tests that use them would change. Nothing that adopters use changes.
