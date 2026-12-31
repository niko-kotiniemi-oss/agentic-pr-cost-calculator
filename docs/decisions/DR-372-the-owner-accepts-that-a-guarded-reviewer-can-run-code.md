# DR-372: The owner accepts the high risk that a guarded reviewer can run code through a program that runs code

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-30
- **Requirements:** R249, R344
- **Threats:** T393
- **Replaces:** none
- **Closed by:** none

## Context

The reviewer's hook reads only the command that it is given (DR-368). The fourth full review of the change found three single commands that it still passed, each through a program that its list gives and that runs code by design: `pytest`, which loads a plugin, a warning filter or a test file, a shell, which runs a script, and Python, which runs `-c` or a file. A reviewer needs `pytest` and the repository's scripts to check a change, so a hook that reads words cannot close this kind. The owner chose on 2026-12-30, on a card that asked how to go on, to accept it in a record and to close the rest of what that review found. The narrow review that followed found that `mypy` can run code through a settings file in its folder too, and the owner chose on 2026-12-30, on a card that asked, to accept that as well, so that reviewers keep running `mypy` themselves.

## Decision

The owner accepts T393's high risk that a reviewer run under the hook can run code through a program that runs code: a test, a plugin or a settings file that `pytest` reads, a script that a shell or Python runs, or `python3 -c`, where the branch or the reviewer wrote it, and a settings file of the branch that `mypy` reads, with which it can install packages or load a plugin. A `mypy` settings file that the reviewer wrote stays in T393's residual. The hook still narrows what such a program takes, in the forms that its test lists, and after each review the builder checks the branch's head, its push address, `git status` and its upstream before posting or pushing.

T393 cites this record in its Acceptance and its Held by.

## Alternatives

- Reviewers that run no code, given the diff, the logs and the tests' output in files by the builder, which would leave the reviews to read what the builder ran.
- Patch each form that a review finds and review in full again, which the four full reviews showed does not end.

## Consequences

- T393 carries an acceptance that cites this record, so the check of R249 passes it.
- A command that a listed program runs for the reviewer stays in T393's residual.

## Scope

This covers what a reviewer run under the hook can run. A review with no hook is DR-371, and a reviewer that runs a branch's code is DR-369.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and reviewers would run no code, or the hook would refuse each program that runs code.
