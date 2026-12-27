# DR-350: An update from PyPI or npm whose release date Renovate does not know waits until it does

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25 and 2026-12-26
- **Requirements:** R26, R263
- **Threats:** T28, T66
- **Replaces:** none
- **Closed by:** none

## Context

Renovate waits 14 days from a release before it proposes it, and proposes at once an update that it cannot date (DR-028). From 2026-10-30 to 2026-12-26 it proposed 12 releases of Python tools before their 14 days had passed, 8 by moving an open pull request to one and 4 by opening one with it, out of the 68 proposals of Python tools and OpenSpec that its pull requests' titles give. Each of the 12 was the newest release of its tool at that moment, by the times that the Python Package Index gives. None was merged while it was too young.

Renovate reads a Python package's releases and their dates from the index's JSON. Where that request fails for any reason, it asks the same address without its ending instead, which the index answers with the package's page for people. That page gives the files of the newest release alone, and Renovate reads no date from it. At times the index answers with a check for browsers instead, which names no release, and Renovate then proposes nothing. In dry runs of Renovate 44.256.0 against this repository's configuration on 2026-12-26, with the index's JSON made to fail for four tools, it found one undated release for each of the three that had a newer one, the newest, and marked it to be proposed at once. With the rule below it marked each as waiting. Renovate's log of the 12 cases was not read, so that the index's JSON failed in them is inferred from what they have in common and from those runs, and not observed.

## Decision

A package rule of `renovate.json` matches the data sources `pypi` and `npm`, and nothing else, and sets `minimumReleaseAgeBehaviour` to `timestamp-required`, Renovate's own default, so that an update from either that Renovate cannot date is held until it can. No other place below the configuration's top level sets that key, and no place at all sets `internalChecksFilter`, whose default keeps back what waits, and a test holds all three (R26).

## Alternatives

- `timestamp-optional` kept for every source, and early proposals closed by hand or left to fail CI: the lock's own bound of 14 days fails CI on such a release of a Python tool (DR-328), but the owner is asked to look at a release that no one has had time to find a problem in, and an update of OpenSpec has no such second bound.
- The rule for `pypi` alone, where every case was: the npm registry gives every version's date in the document that lists the versions, so no such case is known there, but a missing date would let through OpenSpec, whose releases change what agents load, at no cost to holding both.
- `timestamp-required` for every source, by taking the top-level setting out: an update of an action, of ShellCheck or of the vendored Superpowers whose date never comes would then be held and named only on the dependency dashboard, where nothing calls the owner to look, since the daily check reads the Python Package Index and npm alone (R263). The 12 cases are all of Python tools.
- The index's other interface, which gives a date for each file, set as the registry's address: Renovate rewrites that address to the one whose JSON failed.
- The daily check made to name a proposal that comes too early: it would report the cause that this rule takes away.

## Consequences

- DR-028 still holds, and this record adds to it. Its consequence that an update which Renovate cannot date is proposed without the wait now describes only sources other than these two.
- While the index's JSON fails, an open pull request in the same major line as the newest release stays at the release that it proposes, and the next run that reads the dates carries on from there. By Renovate's source, one in an older major line can be closed, since the page does not name its release, and is opened again once the dates are read.
- An update whose date never comes is held until the owner asks for it on the dependency dashboard, which lists it. The daily check, which reads the dates itself, names a minor or patch one once it is more than 17 days old, or names the tool as not read where the index's JSON fails for it too (R263). A major one waits for the owner on the dashboard in any case (DR-111).
- A vulnerability's fix is still proposed at once, dated or not, since `vulnerabilityAlerts` sets no wait, and Renovate asks for a date only where there is one (R26). While the index's JSON fails, the fix can be proposed as the tool's newest release, since the page names no other. The lock's bound keeps that release out until an exemption is written for it (DR-328).

## Scope

This covers what Renovate does with an update from the Python Package Index or npm that it cannot date. How long it waits, and what it does with other undated updates, is DR-028 (Renovate waits 14 days, and proposes vulnerability fixes at once), the bound on what the lock takes in is DR-328 (The development lock is written for every supported Python and every system), and the check that names an overdue update is DR-267 (A daily check fails when an update is overdue or Renovate has been quiet for five days).

## What reversing it would change

How hard it is to reverse: reversible. The package rule in `renovate.json` and its tests in `tests/test_repository.py` would go, with the scenarios of R26 in `releases-and-compatibility` on an undated update, and the answers of T28 and T66 would change. Renovate's settings are not part of the public surface, so the change would not be a breaking one for adopters.
