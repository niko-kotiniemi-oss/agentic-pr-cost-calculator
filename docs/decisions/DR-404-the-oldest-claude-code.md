# DR-404: The README names Claude Code 2.1.101 as the oldest to use the tool with

- **Type:** technical
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R362, R367
- **Threats:** T428
- **Replaces:** none
- **Closed by:** none

## Context

The hook's registration stands in a repository's `.claude/settings.json`, which the Claude Code of everyone who works there reads, whatever its release. Claude Code's changelog says that from 2.1.101 on an event that it does not know no longer makes it ignore the whole settings file. So an older release that does not know one of the tool's events drops every setting of that file, the repository's permission rules among them, which the design-stage review of 2027-01-01 found. `StopFailure`, one of the tool's events, came with 2.1.78. No page of the tool named an oldest release.

## Decision

The README's sections on adopting the tool and on installing the plugin say that everyone who works there needs Claude Code 2.1.101 or later, and why. The tool does not check it.

## Alternatives

- 2.1.78, which brought `StopFailure`: an event that a later release of the tool adds would bring the harm back to those who stayed there.
- A check in the capture step: it runs only where the registration was read, so never on a release that dropped it.
- `requiredMinimumVersion`, with which Claude Code refuses to start below a release: it is a managed setting of an organization, not a repository's.
- Leaving `StopFailure` out: a turn that ends in an API error would lose its calls until the next run, for the sake of releases long past.

## Consequences

- An adopter whose members stay on an older release is told before they register the hook, and nothing stops them.
- A release of the tool that needs a later Claude Code changes R367 and the README with it.

## Scope

This covers the oldest Claude Code. The oldest Python is DR-025 (The oldest supported Python is 3.11), and which events the hook is registered for is DR-401.

## What reversing it would change

How hard it is to reverse: reversible with work. R367 in `project-standards` would change with its scenario, with the README's two sections (task 4.4) and T428's answer.
