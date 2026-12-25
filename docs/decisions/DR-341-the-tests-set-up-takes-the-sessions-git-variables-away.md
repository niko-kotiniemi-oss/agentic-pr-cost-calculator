# DR-341: The tests' set-up takes the session's git variables away

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R332
- **Threats:** T342, T350
- **Replaces:** none
- **Closed by:** none

## Context

git works in the repository, and on the index, that its variables name rather than in those of the folder that it runs in, and the environment in which a person starts the tests can hold such variables. On 2026-12-24, git 2.43.0 gave the `pre-commit` hook of a `git commit -a` the full path of the index that the commit makes, `index.lock`, in `GIT_INDEX_FILE`, and that of a commit of what is staged, in a linked worktree, the full path of that worktree's index in the same variable and of its git folder in `GIT_DIR`. An agent that stages into an index of its own sets `GIT_INDEX_FILE` by hand.

Many tests have git commit in repositories that they plant. Most give git an environment without the session's variables, each by itself, as the guide asks, but `tests/test_glossary.py` and `tests/test_rewording.py` gave it the whole one, and nothing showed it, since a test that so writes elsewhere can pass all the same (T350). Those that leave the variables out mostly do so through a function of `scripts/conventions.py`, of which the mutation gate makes mutants, some of which give a test's git the session's variables again (T342). Both were found by the reviews of the last part of the mutation gate, while issue 27 had asked for one place for every test since 2026-11-11, when three of the test files failed with `GIT_INDEX_FILE` set.

## Decision

`tests/conftest.py` takes each variable whose name begins with `GIT_` out of the process as pytest loads it, which is before pytest reads a test's file, so that no test, and no process that it starts, gets one from the session, whoever starts the tests, a hook, CI and the mutation gate among them. A test that needs such a variable sets it itself.

## Alternatives

- Each test leaves the variables out itself, as before: one that does not is seen only once it has written to a person's repository, and a mutant can take the leaving out away.
- The mutation gate alone starts its runs without them: a run by hand or from a hook, where the two files wrote, keeps them.
- Only the variables that git lists as naming a repository, as the sync of the vendored skills leaves out (DR-284): the others give git configuration, an author and dates, so a test could still pass or fail by who runs it.
- The tests refuse to run where such a variable is set: a hook could not run them, nor could a session whose shells hold git's variables, as a cloud session's do.

## Consequences

- A setting that only the session's git variables give, such as a `safe.directory` for a clone that another user owns, reaches no test.
- What git reads from a person's home folder stays for each test to leave out, as those that have git write do.
- The tests that leave the session's variables out themselves stay as they are: the function that most of them use is the scripts' own too, and some set such a variable in their own process.

## Scope

This covers the variables that git reads from the session in which the tests run. What the tests do for the mutation gate is DR-336 (The tests run under mutmut as they run alone), the network is DR-329 (CI runs the tests in a namespace with no network), and the variables that the capture step gives git are DR-188 (The hook starts only git, by absolute path, from a safe folder, without the session's git variables).

## What reversing it would change

How hard it is to reverse: reversible. The lines of `tests/conftest.py`, their test and R332 would go, and each test that runs git would leave the variables out itself.
