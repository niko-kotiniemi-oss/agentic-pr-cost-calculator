# DR-368: The reviewer's definition refuses a push and a write to GitHub

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-29 and 2026-12-30
- **Requirements:** R344, R345
- **Threats:** T393, T397, T398, T399, T400, T401
- **Replaces:** none
- **Closed by:** none

## Context

Every session here acts on GitHub as the owner's own account, and the design-stage review rated at 6, high, the threat that a reviewer pushes, posts, approves or merges against its brief (T393). The owner asked on 2026-12-29 for a further answer beyond rules. A project's cloud thread loads no hook from `.claude/settings.json` (A61), but Claude Code lets a subagent's definition carry a `PreToolUse` hook in its own front matter (A73). The owner chose on 2026-12-29 to add such a definition, measured in a session of the owner's own on the repository before the merge; a project's cloud thread has loaded no definition of this change's branch, so the first review there after the merge measures that kind of session (A73). After the narrow review of a hook that read commands as the shell would found more forms of bash that it misread, the owner chose on 2026-12-29 a hook that passes only plain commands.

## Decision

`.claude/agents/reviewer.md` defines the reviewer that a session here starts for a review. Its tools are Read, Grep, Glob, Skill and Bash, so it starts no reviewer, and it loads the brief's skill. Its hook matches every tool, gives `bash` as its shell, which runs it in Git Bash on Windows and in `sh` elsewhere, blocks the call where it fails or takes over 30 seconds, and refuses each tool but those five, a connector's among them, and each Bash command that pushes, writes through `gh`, or reaches the network by a program but git and `gh`, in the forms that its test lists. It passes only a plain command: each simple command names a program of its short list, with words, quotes, pipes, the shell's and, or and semicolon, and redirections to files, and of git and `gh` only what reads or works locally. It refuses a variable, a substitution, an expansion, a here-document, a subshell, a group and a background job, and what it cannot read. Its program is written in the hook's command, since a project's cloud thread starts in a folder above the clone, and the command refuses where `python3` cannot run it. Its body has the reviewer's first command be one that the hook refuses, and has it stop where it is not refused, since Claude Code skips the hook where the folder is not trusted. A change to it comes with only its tests and records (R345). That the hook is written in its command, and what it refuses, are the change's; the implementation-stage reviews widened it after they passed the first program with plain pushes; that only plain commands pass is the owner's.

The full form of `/code-review` runs from a session of its own that starts its reviewers, checkers and last look, which this definition cannot. So that session starts each of them as `reviewer`, and it alone runs with no such hook. The owner asked on 2026-12-30 for a further answer that reaches the full form; this answer is the change's. The owner chose on 2026-12-30 to give the reviewer the Skill tool, so that it runs a review's own skill as one pass, and the hook loads only the skills of the four reviews and the brief, which is the change's, from the fourth full review. Where the definition does not load, the review counts as unguarded and the index says so, as the owner chose on 2026-12-30 (DR-371); where it loads and a reviewer's first command is not refused, the review does not count, the owner is told and it runs again, as the owner chose the same day; a review by a person, or outside Claude Code, counts as the index describes it.

The full review of the change, at the head that held this hook, found eleven single commands that it still passed, in the forms that design decision 32 lists. The owner chose on 2026-12-30 to mend each and review the change again, rather than give reviewers no shell or narrow the hook further. Each is a case of the hook's test, and the hook names the command that it refused and why. The second full review found nine more, and the owner chose on 2026-12-30 to patch the nine and review again; the third found five, among them a brace inside braces and Python's own runners of modules, and the owner chose on 2026-12-30 to patch the five and review in full again. So Python runs here only `pytest`, `mypy`, `mutmut` and `ruff` by `-m`, a `.py` file of a `scripts` or `tests` folder, or `-c`, which DR-372 accepts, and a shell or Python runs a script only by its full path, since the hook cannot know the folder that a `cd` of an earlier call chose; git writes and moves no branch of the clone, `git remote` only lists and shows, and `gh api` sends no file and reaches only GitHub. That list is the change's.

The fourth full review found three more, each through a program that runs code by design, as `pytest` loads a plugin or a warning filter, or a shell runs a script of the branch. The owner chose on 2026-12-30 to accept that a guarded reviewer can run code so (DR-372) and to close the rest: so `pytest` loads a plugin only to turn one off and takes no warning filter, a shell runs only `scripts/verify-openspec.sh`, git stages no file and moves no branch by a worktree, a restore, a checkout of a path or with a merge, a switch with a merge, a stash brought back or a fetch, and git clones and fetches only from GitHub, which the owner chose the same day over an acceptance under T394. That it is GitHub's `https` address alone, the remote `origin` or that address as the repository that a clone, a fetch, a list of refs or `git remote show` names, and the rest of that list, are the change's.

## Alternatives

- Rules alone, with the owner's acceptance of T393's high risk.
- A hook in `.claude/settings.json`, which a project's cloud thread does not load (A61).
- Reviewers with no shell, given the diff, the logs and the tests' output in files by the builder, which the full review's last look proposed, or a hook narrowed to a few characters and a list of options for each subcommand.

## Consequences

- R344's tests run the hook's command as the definition gives it.
- A command that a program runs for the reviewer, such as a script that it starts, git's configuration that it wrote or `python3 -c`, gets past it, and it holds only reviewers started by that type, which the full form's session starts as its helpers, while that session runs with no hook (T393's residual).
- A reviewer writes each read plainly, one step at a time, where the hook refuses a loop, a variable or a here-document (T400).

## Scope

This covers the reviewer's definition. The brief that it loads is DR-366 (The reviewer's standing brief is one skill, given from the default branch).

## What reversing it would change

How hard it is to reverse: reversible. The definition, R344, R345 and T393's further answer would change.
