# DR-384: An npm package is overridden with one exact version, which package.json alone names, while the reason that a test gives holds

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25 and 2026-12-31
- **Requirements:** R263, R337
- **Threats:** T28, T66, T357
- **Replaces:** DR-344
- **Closed by:** none

## Context

OpenSpec 2.4.1 brings the package `skills` 1.9.1, which asks for tar at `^7.5.22`, a range in which every version had known vulnerabilities on 2026-12-25, and each release that fixes them is of a later major version, which the range leaves out. An override in `package.json` makes npm install another version all the same. DR-344 made that override and named the version that it held on that day. Updates moved it once on 2026-12-28 and twice on 2026-12-31, and the record and design decision 29 went on naming the first version. The owner asked the same day that the two pages be brought up to date, or point to a source that is kept up to date, whichever makes the most sense.

## Decision

`package.json` overrides tar with one exact version, and no page repeats which: a page that needs it points to `package.json`, which Renovate updates. A test lists each override, with the package that brings the overridden one and the range that it asks for, and fails once an update changes either, when `package.json` overrides anything else, or when the lock holds another version of an overridden package. The daily check of Renovate's proposals reads overrides as it reads pins. The overriding version waits 14 days after its release as every other does (DR-028), unless an advisory calls for a fix sooner. Where the version that Renovate proposes still has an advisory open, the move goes by hand to the release that closes it, in a pull request that names the advisory and that release's day.

The owner asked on 2026-12-25 for the move to OpenSpec 2, which needs the override, and on 2026-12-31 that the two pages be brought up to date, or point to a source that is kept so. That `package.json` is that source, the test, the wait of 14 days for the override and the move by hand are the change's.

## Alternatives

- The new version written into the two pages: the next update would leave them behind again, as the first three did.
- A software bill of materials as the source: the release's own is not built yet (task 6.2), and it would say what a release shipped, not what the default branch uses.
- Waiting for an OpenSpec release that brings a fixed tar: none did by 2026-12-25, and the move to version 2 closes advisories of its own.
- The package `skills` taken out of the lock: OpenSpec's `init`, which writes the skills that the check compares, does not run without tar.
- An override of a range rather than an exact version: the version that a session installs would still be the lock's, but the daily check could not compare it, and `package.json` would not say what runs.
- A test that asks npm whether the overridden version has an advisory: tests use no network (DR-090), and Renovate and GitHub's alerts already ask it (DR-345).

## Consequences

- `skills` runs with a tar of a major version that it did not ask for. Only its own installer and OpenSpec's `init` use it here, the installer is denied (DR-347), and the check shows on every push that `init` writes what is committed.
- An update of OpenSpec that brings no `skills`, one that asks for another range of tar, or a further package that asks for tar fails the test, so that the owner decides in that pull request whether the override stays.
- On 2026-12-31 Renovate proposed a version that a low advisory of that week still covered, and the fixed release was four days old, so a pull request made the move by hand.
- This record closes DR-344 and restates it. R263 and R337 stand as they were, T28, T66 and T357 rest on this record, and DR-343, DR-345 and DR-347, which speak of the same move to OpenSpec 2, stand.

## Scope

This covers when `package.json` overrides a package's version, and where its version is written. How vulnerabilities in dependencies are found is DR-345 (Vulnerabilities are found through Renovate's two feeds, GitHub's alerts, private reporting, the threat model and a security review of each pull request), and how the daily check works is DR-267 (A daily check fails when an update is overdue or Renovate has been quiet for five days).

## What reversing it would change

How hard it is to reverse: reversible. The override in `package.json` and the lock's entry for tar would go, with R337, its test and T357's answer, and `scripts/renovate_watch.py` would read one section fewer. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters.
