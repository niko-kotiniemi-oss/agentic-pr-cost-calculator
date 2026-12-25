# DR-344: An npm package's version is overridden only while the reason that a test gives holds

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25
- **Requirements:** R263, R337
- **Threats:** T28, T66, T357
- **Replaces:** none
- **Closed by:** none

## Context

OpenSpec 2.4.1 brings the package `skills` 1.9.1, which asks for tar at `^7.5.22`. The newest tar that this range allows is 7.5.24, for which `npm audit` listed 22 advisories on 2026-12-25, 21 of them high, and each release that fixes them is of tar's next major version, which the range leaves out. `package-lock.json` alone cannot change that, since it holds only what each package asks for. An override in `package.json` makes npm install another version all the same. Nothing takes an override back once the package that made it necessary asks for a fixed version by itself, and nothing here noticed one that fell behind (T357).

## Decision

`package.json` overrides tar with the exact version 8.1.7. A test lists each override, with the package that brings the overridden one and the range that it asks for, and fails once an update changes either, when `package.json` overrides anything else, or when the lock holds another version of an overridden package. The daily check of Renovate's proposals reads overrides as it reads pins.

## Alternatives

- Waiting for an OpenSpec release that brings a fixed tar: `skills` 1.11.0 asks for `^8.1.5`, but no OpenSpec release brought it by 2026-12-25, and the move to version 2 closes advisories of its own.
- An older OpenSpec 2 release that does not bring `skills`: each such release brings the cross-spawn that the move is there to replace.
- The package `skills` taken out of the lock: OpenSpec's `init`, which writes the skills that the check compares, does not run without tar.
- An override of a range rather than an exact version: the version that a session installs would still be the lock's, but the daily check could not compare it, and `package.json` would not say what runs.
- A test that asks npm whether the overridden version has an advisory: tests use no network (DR-090), and Renovate and GitHub's alerts already ask it (DR-345).

## Consequences

- `skills` runs with a tar of a major version that it did not ask for. Only its own installer and OpenSpec's `init` use it here, the installer is denied (DR-347), and the check shows on every push that `init` writes what is committed.
- `npm audit` listed no vulnerability in the lock on 2026-12-25.
- The overriding version waits 14 days after its release as every other does (DR-028): 8.1.7 was published on 2026-12-10.
- An update of OpenSpec that brings no `skills`, one that asks for another range of tar, or a further package that asks for tar fails the test, so that the owner decides in that pull request whether the override stays.

## Scope

This covers when `package.json` overrides a package's version. How vulnerabilities in dependencies are found is DR-345 (Vulnerabilities are found through Renovate's two feeds, GitHub's alerts, private reporting, the threat model and a security review of each pull request), and how the daily check works is DR-267 (A daily check fails when an update is overdue or Renovate has been quiet for five days).

## What reversing it would change

How hard it is to reverse: reversible. The override in `package.json` and the lock's entry for tar would go, with R337, its test and T357's answer, and `scripts/renovate_watch.py` would read one section fewer. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters.
