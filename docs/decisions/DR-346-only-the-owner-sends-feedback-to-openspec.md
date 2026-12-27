# DR-346: Only the owner sends feedback to OpenSpec, after an agent has shown the whole text

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-25
- **Requirements:** R336
- **Threats:** T362
- **Replaces:** none
- **Closed by:** none

## Context

`openspec feedback` opens a public issue in OpenSpec's repository from the account to which GitHub's program `gh` is signed in, which in a session here is the owner's, and asks nothing first, as its code in version 2.4.1 shows, read on 2026-12-25. The text can hold a private name, a link to a session or a finding of a vulnerability, and the owner cannot delete an issue in someone else's repository. Each skill of OpenSpec's lets an agent run any `openspec` command without a prompt, by its key `allowed-tools`, and the skill `openspec` names the command, for use after the person approves the message (T362). The first plan denied the command. The owner asked on 2026-12-25 for it to stay possible, with a clear explanation first and the owner's clear approval, and chose that day to send each text personally.

## Decision

An agent never posts to OpenSpec's repository. It may run `openspec feedback` signed out of GitHub, which posts nothing and prints the title, the text and a link to a filled-in form; it shows the owner all of these and says why the text is worth sending, and the owner opens the link and submits the form, or does not.

## Alternatives

- The command denied: nothing useful would reach OpenSpec's makers without the owner writing it, and the owner asked for it to stay possible.
- The agent posting after the owner's approval of the text: one slip, in a session that asks nothing, would publish a text that the owner had not seen. An independent review of the threat gave that a likelihood of 2, a high risk, and gave the owner's own submission 1.
- A permission prompt alone: it shows the command, not always the text, as where a file or a variable holds it, and a project's cloud thread applies none of this repository's settings (A61).

## Consequences

- Signed out means that `gh` finds no account, as with `GH_TOKEN= GITHUB_TOKEN= GH_CONFIG_DIR=/nonexistent` before the command. Tried on 2026-12-25 with version 2.4.1 and a stand-in for `gh`, the command then asked only whether anyone was signed in, printed the text and the link, and posted nothing. On a computer where `gh` keeps its sign-in in the system's own store of passwords, this form was not tried, so an agent there first checks that `gh auth status` fails in it.
- The agent never types the text into the command, where the shell can run a part of it: what follows an apostrophe, within single quotes, or a `$(`, within double ones. It writes the title and the text to files outside the clone with its tool for writing files, and the command reads them: `GH_TOKEN= GITHUB_TOKEN= GH_CONFIG_DIR=/nonexistent openspec feedback --body="$(cat /tmp/feedback/body.txt)" -- "$(cat /tmp/feedback/title.txt)"`. Tried on 2026-12-25 with version 2.4.1, a stand-in for `gh`, and a title and a text that held quotes, commands and an option: it printed them as they were and ran none of them.
- `.claude/settings.json` has Claude Code ask before each command that names `openspec` and then `feedback`, in Bash and PowerShell, so that a run asks even when it is meant to be signed out. It also asks about a harmless command that names both, such as a commit message.
- The root `CLAUDE.md` gives the rule by its effect, so that it also covers an issue opened with `gh` or by GitHub's API, and holds in a session that loads no settings.
- The owner's approval of one text covers that text alone. None covers a link to a session or a finding of a vulnerability, OpenSpec's own included, which goes to the owner, to report privately.

## Scope

This covers what goes to OpenSpec's makers from work on this repository. OpenSpec's reporting of how it is used is DR-071 (Development tools report nothing about how they are used), what agents may put in public text here is DR-070 (Public text carries no link to a Claude session), and the commands that fetch something from elsewhere are DR-347 (Agents install no skill, preset or plugin from elsewhere, and four commands that would are denied).

## What reversing it would change

How hard it is to reverse: reversible. The two `ask` rules of `.claude/settings.json`, the first of the sentences that R336 gives the root `CLAUDE.md`, R336's scenarios and T362's answer would change. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters. An issue that someone opened would stay.
