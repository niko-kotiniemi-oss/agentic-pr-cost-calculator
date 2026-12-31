# DR-368: A hook of the shared settings refuses a reviewer's push and write to GitHub

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29 and 2026-12-30
- **Requirements:** R256, R344, R345
- **Threats:** T393, T397, T398, T399, T400, T401, T402
- **Replaces:** none
- **Closed by:** none

## Context

Every session here acts on GitHub as the owner's own account, and the design-stage review rated at 6, high, the threat that a reviewer pushes, posts, approves or merges against its brief (T393). The owner asked on 2026-12-29 for a further answer beyond rules, and chose that day a reviewer's definition whose own `PreToolUse` hook refuses such a call, measured in a session of the owner's before the merge. After the narrow review of a hook that read commands as the shell would found more forms of bash that it misread, the owner chose on 2026-12-29 a hook that passes only plain commands.

The owner's measurement of 2026-12-30, in a cloud session on this change's branch, showed that the definition loads and that its tools hold, and that the hook in its front matter did not run, whether the reviewer ran in the foreground or in the background: Claude Code runs a project definition's own hooks only once a person has trusted the folder, and a cloud session does not count as that (A73). The hooks of `.claude/settings.json` did run there. A project's cloud thread runs no hook of a repository at all, by Claude Code's documentation (A61). Shown this, the owner chose on 2026-12-30 to move the hook to the shared settings, so that it holds each session opened on the repository, a contributor's among them, and that a review in a project's thread counts, marked unguarded (DR-371).

## Decision

`.claude/agents/reviewer.md` defines the reviewer that a session here starts for a review. Its tools are Read, Grep, Glob, Skill and Bash, so it starts no reviewer, and it loads the brief's skill. It gives no hook.

`.claude/settings.json` registers one `PreToolUse` hook on every tool. Its command reads the call and hands it to `scripts/reviewer_guard.py` only where the call names the type `reviewer`, so that every other call of every session passes without starting Python, but another subagent's whose input holds the value `reviewer` whole, and where the call is a reviewer's the program judges it. It refuses each tool but those five and SubagentHandback, a connector's among them, and each Bash command that pushes, writes through `gh`, or reaches the network by a program but git and `gh`, in the forms that its test lists. It passes only a plain command: each simple command names a program of its short list, with words, quotes, pipes, the shell's and, or and semicolon, and redirections to files, and of git and `gh` only what reads or works locally. It refuses a variable, a substitution, an expansion, a here-document, a subshell, a group and a background job, and what it cannot read. The hook gives `bash` as its shell, which runs it in Git Bash on Windows and in `sh` elsewhere, blocks the call where it fails or takes over 30 seconds, and refuses a reviewer's call where `python3` or the program cannot run. The program is a script, so ruff, mypy, the coverage and the mutation gate hold it as they hold the others.

The definition's body has the reviewer's first command be one that the hook refuses, and has it stop where it is not refused, unless its brief says that it runs in a project's cloud thread, where it goes on and reports that its review ran unguarded. A change to the definition or to the program comes with only its tests and records (R345). `.claude/settings.json` is not among those files, since other changes need it; the settings' test holds the hook's entry word for word (R256), and a branch that takes it out is found by the reviewer's first command. That only plain commands pass, and that the hook stands in the shared settings, are the owner's; what it refuses and how it is built are the change's, and the implementation-stage reviews widened it after they passed the first program with plain pushes.

The full form of `/code-review` runs from a session of its own that starts its reviewers, checkers and last look, which this definition cannot. So that session starts each of them as `reviewer`, and is itself not held. The owner asked on 2026-12-30 for a further answer that reaches the full form; this answer is the change's. The owner chose on 2026-12-30 to give the reviewer the Skill tool, so that it runs a review's own skill as one pass, and the hook loads only the skills of `/simplify`, `/security-review`, `/code-review` and the brief, which is the change's, from the fourth full review, and without `/verify` since DR-373. Where the definition does not load, or the reviewer runs in a project's cloud thread, the review counts as unguarded and the index says so, as the owner chose on 2026-12-30 (DR-371); in any other session whose reviewer's first command is not refused, the review does not count, the owner is told and it runs again, as the owner chose the same day; a review by a person, or outside Claude Code, counts as the index describes it.

The full review of the change, at the head that held this hook, found eleven single commands that it still passed, in the forms that design decision 32 lists. The owner chose on 2026-12-30 to mend each and review the change again, rather than give reviewers no shell or narrow the hook further. Each is a case of the hook's test, and the hook names the command that it refused and why. The second full review found nine more, and the owner chose on 2026-12-30 to patch the nine and review again; the third found five, among them a brace inside braces and Python's own runners of modules, and the owner chose on 2026-12-30 to patch the five and review in full again. So Python runs here only `pytest`, `mypy`, `mutmut` and `ruff` by `-m`, a `.py` file of a `scripts` or `tests` folder, or `-c`, which DR-372 accepts, and a shell or Python runs a script only by its full path, since the hook cannot know the folder that a `cd` of an earlier call chose; git writes and moves no branch of the clone, `git remote` only lists and shows, and `gh api` sends no file and reaches only GitHub. That list is the change's.

The fourth full review found three more, each through a program that runs code by design, as `pytest` loads a plugin or a warning filter, or a shell runs a script of the branch. The owner chose on 2026-12-30 to accept that a guarded reviewer can run code so (DR-372) and to close the rest: so `pytest` loads a plugin only to turn one off and takes no warning filter, a shell runs only `scripts/verify-openspec.sh`, git stages no file and moves no branch by a worktree, a restore, a checkout of a path or with a merge, a switch with a merge, a stash brought back or a fetch, and git clones and fetches only from GitHub, which the owner chose the same day over an acceptance under T394. That it is GitHub's `https` address alone, the remote `origin` or that address as the repository that a clone, a fetch, a list of refs or `git remote show` names, and the rest of that list, are the change's.

A measurement of the hook on 2026-12-30, in a cloud session on this change's branch, found that it also refused SubagentHandback, the tool by which Claude Code had each reviewer give its report to the session that started it: two reviewers ran to their end and neither report arrived (A73). The owner, told that this means passing that one tool, asked that day for the report's delivery to be fixed. So the hook passes that one tool, whatever text the report holds, since the report goes only to that session (A73). It passes no other tool that sends a message, such as SendMessage. That it does so by the tool's name is the change's.

## Alternatives

- Rules alone, with the owner's acceptance of T393's high risk.
- The hook in the definition's own front matter, with its program in the hook's command, which this change held until the owner's measurement showed that a cloud session skips it. A person could trust the folder in a terminal on a computer of their own, but not for a cloud session.
- No hook and no answer beyond rules, with the owner's acceptance of the risk, which the owner did not choose on 2026-12-30.
- Reviewers with no shell, given the diff, the logs and the tests' output in files by the builder, which the full review's last look proposed, or a hook narrowed to a few characters and a list of options for each subcommand.

## Consequences

- R344's tests give the program each call in its own process, and run the hook's command as the settings give it.
- The hook runs before each tool call of each session opened on this repository. Where it cannot run, as on Windows without Git Bash, it blocks each of those calls (T402).
- A command that a program runs for the reviewer, such as a script that it starts, git's configuration that it wrote or `python3 -c`, gets past it, and it holds only reviewers started by that type, which the full form's session starts as its helpers, while that session is not held, nor is a helper that a skill starts under another type (T393's and T401's residuals).
- A reviewer writes each read plainly, one step at a time, where the hook refuses a loop, a variable or a here-document (T400).

## Scope

This covers the reviewer's definition and the hook that holds a reviewer. The brief that it loads is DR-366 (The reviewer's standing brief is one skill, given from the default branch).

## What reversing it would change

How hard it is to reverse: reversible. The definition, the settings' hook and its program, R344, R345 and T393's further answer would change.
