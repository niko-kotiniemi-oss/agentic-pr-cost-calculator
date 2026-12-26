# DR-345: Vulnerabilities are found through Renovate's two feeds, GitHub's alerts, private reporting, the threat model and a security review of each pull request

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-10-27 and 2026-12-25
- **Requirements:** none
- **Threats:** T28, T357
- **Replaces:** DR-287
- **Closed by:** none

## Context

The owner asked on 2026-10-27 for a record of how vulnerabilities are found, which DR-287 gave. The tool itself uses Python's standard library alone (DR-023), so what it depends on from outside is the repository's development tools, OpenSpec, the vendored Superpowers and the GitHub actions that its workflows run. `renovate.json` sets `osvVulnerabilityAlerts`, with which Renovate reads OSV's database, and `vulnerabilityAlerts`, with which it acts on the alerts that GitHub gives the repository once Dependabot alerts are on, a setting that the owner keeps and confirmed on 2026-11-23 as on.

DR-287 said that Renovate proposes the fixes of what it finds at once. In December 2026 GitHub listed three alerts for cross-spawn, one of them critical, and Renovate proposed nothing: OpenSpec 1.16.1 asks for cross-spawn at one exact version, so no version of the lock could hold a fixed one, and only a release of OpenSpec of the next major version, which waits for the owner's approval (DR-111), asked for another. The owner saw the alerts, and asked on 2026-12-25 how to resolve them.

## Decision

Vulnerabilities in what the repository depends on are found by Renovate, from OSV's database and from GitHub's Dependabot alerts, and Renovate proposes their fixes at once, without the wait that other updates take (DR-028), wherever a fixed version fits what the package that brings it asks for. Where none fits, the alert on GitHub's security page is what tells the owner, who decides between an update of that package, an override (DR-344) and waiting. Vulnerabilities in the repository's own code are found by private vulnerability reporting (DR-077), by the threat model at design and at implementation (DR-095), and by the security review that each pull request gets before the owner merges it.

## Alternatives

- An override for each alert that Renovate cannot fix, made at once: it would close the alert, but each override runs a package with a version that nobody tried it with, and stays until someone takes it back (T357).
- A job in CI that runs `npm audit` and fails on any finding: a new advisory would then stop every open pull request, whatever it changes, and GitHub's alerts already say the same to the one person who can act on it.
- DR-287 left as it was, with this case named in the record of the override alone: its decision promised a proposal that Renovate cannot make.

## Consequences

- DR-287 is closed, and this record holds what it decided, corrected for a version that no lock can hold. T28's answer cites this record in its place, as do the design's decision 24, `docs/how-it-works.md`, the assumption that relied on DR-287 and the threat model's list of the settings that the owner keeps; records that name DR-287 keep their text. What DR-287 left to the change that corrects the requirements, GitHub's code scanning, is not part of this record.
- A vulnerability that neither feed lists for a pinned version is not proposed as a fix: the vendored Superpowers is pinned by a git tag through a custom manager in `renovate.json`, and its updates reach the owner's review of their diff (DR-145).
- The owner keeps Dependabot alerts turned on, and reads them: without them Renovate reads OSV's database alone, and a vulnerability that it cannot fix reaches nobody.

## Scope

This covers how vulnerabilities are found, and who acts where Renovate cannot. When Renovate proposes an update is DR-028 (Renovate waits 14 days, and proposes vulnerability fixes at once), how a vulnerability is reported is DR-077 (Private vulnerability reporting is on), and when a version is overridden is DR-344 (An npm package's version is overridden only while the reason that a test gives holds).

## What reversing it would change

How hard it is to reverse: reversible. `renovate.json`'s two settings would change, and so would the way that a vulnerability in a dependency reaches the owner. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters.
