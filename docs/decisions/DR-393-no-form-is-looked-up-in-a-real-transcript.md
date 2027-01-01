# DR-393: Nobody looks the form of a sample session up in a real transcript

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R292, R353
- **Threats:** T414, T417
- **Replaces:** none
- **Closed by:** none

## Context

The tests read made-up sessions, `tests/sessions.py`, whose lines have to look like those that Claude Code writes. The kept shape gives the names and types of a line's fields, and not which of them come together or in which order lines come (DR-247). Whoever writes a sample, an agent above all, has real transcripts at hand, its own session's among them, and the quickest way to get a form right is to open one.

A line copied from there brings its text, folders, ids and counts into a public repository, in a file that reads as made up (T417). The test of R353 finds much of that, and not a count, a time or real words beside made-up ones.

## Decision

The form of a sample session comes from the kept shape, from Claude Code's documentation or from a guess that names the assumption it rests on. Nobody, a person or an agent, looks it up in a real transcript, their own included. `tests/CLAUDE.md` says so.

## Alternatives

- Look only at the form and copy no value: nothing would show afterwards whether a value came along, and a review of the samples could not tell.
- A program that reads a real transcript and prints its forms without values, as the walking skeleton's run had (DR-236, DR-247): what it may keep was the owner's choice, and more of it would be too. It stays open as a later step.

## Consequences

- A sample can have a form that Claude Code does not write, and every test would still pass (T414). Each guess is marked as one, and task 7.1 explains what the first real ledger files count as refused or unknown from those files and Claude Code's documentation alone, and tells the owner of what they do not explain.
- Only `tests/CLAUDE.md` holds the rule, and no check sees someone break it.

## Scope

This covers where the form of a sample session comes from. What the samples may hold is R353, and what this repository keeps from the skeleton's run is DR-247 (This repository keeps from the skeleton's run only a transcript's shape with no values, and what was observed).

## What reversing it would change

How hard it is to reverse: reversible. The sentence in `tests/CLAUDE.md` would change, with the answers of T414 and T417 and task 7.1.
