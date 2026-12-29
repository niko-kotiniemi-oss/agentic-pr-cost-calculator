# DR-358: The tests read every commit beyond the base, with its author and committer

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R341
- **Threats:** T32, T375, T379, T380, T384
- **Replaces:** none
- **Closed by:** none

## Context

DR-069 extends the private-reference check of tracked files to the messages and files of each commit that a pull request adds (task 1.9). A commit is public for good once it is pushed, with its author and committer, which no check read: the design-stage review found that 59 of the default branch's 306 commits, 57 of them merges, carried as their author an email that the private name hashes match, which GitHub writes when the owner merges with its button (T375). A file or a path can be added and removed again within one pull request, and a merge can bring a path that no commit's own list of changes names (T380). A check that fails where it read nothing would fail a fresh clone of the default branch and every push to it, where HEAD is one of the bases (T379). The platform that a cloud session runs on asks it to end each commit message with a link to the session (T384).

## Decision

A test in `tests/test_repository.py` reads, for each base that the records' check uses, the message, author, committer, paths and files of every commit that the head holds beyond it, from git's objects alone: the files that the commits hold and the base does not, and the paths that each commit changes against each parent. The commits read are the union of those beyond each base; the test fails where it read fewer messages than git lists, and where HEAD is every base it reads HEAD's message alone and says so. In a pull request's run, CI names the pull request's own head in `HEAD_COMMIT`, so that the merge commit that GitHub makes to test it, which never lands, is not read. A failure names the commit, where and the pattern, and never the text or a path that holds it. `CLAUDE.md` asks for the check before each push.

## Alternatives

- Commits checked only in CI, which reads a commit once it is public, and which a builder learns of one push later.
- Reading each base on its own, which fails every push to the default branch, where one base is HEAD.

## Consequences

- The 59 commits stay: the default branch cannot be rewritten. The owner keeps the account's email private on GitHub, so that later merges carry GitHub's own address (see the threat model's Settings the owner keeps).
- A commit message is first checked by CI after the push has published it, unless the check ran after the last commit; the hook of R298, which task 1.63 builds, would refuse such a commit before the push (T384).
- A file that is not UTF-8 is skipped, as T32's residual says.

## Scope

This covers what the tests read of the commits. The patterns are DR-069 (The public repository holds no private data), and the text of a pull request is DR-357 (The base commit's own copy checks a pull request's title, body and branch name, for a pull request to any branch).

## What reversing it would change

How hard it is to reverse: reversible. R341 in `project-standards` would change with its scenarios, and so would T32's, T375's, T379's, T380's and T384's answers, the test in `tests/test_repository.py`, the variable `HEAD_COMMIT` in CI's workflow, the line of `CLAUDE.md` and task 1.9.
