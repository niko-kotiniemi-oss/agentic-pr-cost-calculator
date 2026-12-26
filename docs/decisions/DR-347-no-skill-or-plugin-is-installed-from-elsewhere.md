# DR-347: Agents install no skill, preset or plugin from elsewhere, and four commands that would are denied

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25
- **Requirements:** R336
- **Threats:** T361
- **Replaces:** none
- **Closed by:** none

## Context

A skill steers every session that loads it, with the credentials of the person whose session it is. The start hook puts the programs of the locked npm packages on each session's `PATH`, and since version 2 OpenSpec brings `skills`, whose programs `skills` and `add-skill` install a skill from any repository, into the project or the person's home folder, with no question where `--yes` is given. `openspec install` runs an installer that it downloads, and `openspec preset` fetches settings from another repository. None of what they bring is pinned, waited for or compared, while the skill `openspec` names further skills that are not generated here, which can send an agent looking for them (T361). The root `CLAUDE.md` forbade installing a development tool outside the lock (T334), and said nothing of a skill.

## Decision

Agents install no skill, preset or plugin from elsewhere, as the root `CLAUDE.md` says, and `.claude/settings.json` has Claude Code refuse `openspec install`, `openspec preset`, `skills` and `add-skill` in the forms that a test lists, in Bash and PowerShell.

## Alternatives

- `node_modules/.bin` left off the `PATH`: the check and the skills themselves run `openspec` from there, and an agent could still start the program by its path.
- A rule that asks rather than refuses: nothing in the work here needs any of these commands, so a question could only be answered wrongly.
- Narrower rules that name each program as it is usually typed: they miss `npx`, a version, a path or an option before the subcommand, which the list of forms shows.
- The settings alone, or the root alone: a project's cloud thread applies no settings (A61), and a rule in words is only as good as the agent that follows it (A16).

## Consequences

- Claude Code also refuses a harmless command that names `openspec` and then `install` or `preset` as words of their own, such as a commit message given on the command line, which an agent then writes to a file, and one that names the installer's own program before another word, as a search of its code for a review can.
- The rules match a command's text, so a program started by a script, through another package runner such as `pnpm dlx`, or in any other form that the test does not list passes them, as `claude plugin install` does. Claude Code's page on permissions, read on 2026-12-25, says that such rules are no security boundary. The root's sentence covers all of these.
- A plugin or a skill that this repository needs comes in as DR-285 gives it: named by a record, pinned, and compared with its source.

## Scope

This covers what an agent installs that steers a session. A development tool installed around the lock is DR-330 (An agent installs a development tool only from the lock), and what may come into the repository at all is DR-285 (Nothing comes in from a repository or tool outside this one but what a record of its own names, pins and checks, and tests are built here).

## What reversing it would change

How hard it is to reverse: reversible. The `deny` rules of `.claude/settings.json`, the second of the sentences that R336 gives the root `CLAUDE.md`, R336's scenarios and T361's answer would change. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters.
