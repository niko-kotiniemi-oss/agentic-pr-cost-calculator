# DR-398: The hard surroundings give a `diff` that quotes the names that it writes as CI's does

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R339
- **Threats:** T365, T367
- **Replaces:** none
- **Closed by:** none

## Context

On pull request 128, two tests passed in the session and failed in CI, since the `diff` of CI's runner puts a name that holds a sign that a shell reads in quotes, in lines such as `Only in`, where the session's older `diff` writes it as it is. The hard folder of every run holds such signs (DR-355), so the same test reads two forms on two machines. Issue 133 asks for a stand-in that gives CI's form everywhere, and the owner asked on 2027-01-01 that it be built with the try before a push.

## Decision

Beside the stand-in for git, `tests/conftest.py` writes a stand-in for `diff` first on the `PATH`, but on Windows, and only where the `diff` found as the session starts writes a name that holds a space bare, as GNU diffutils 3.10 does: a `diff` that quotes it already, as CI's does, is left as it is, since a stand-in over it would quote each name twice, as it did on pull request 174 until this was found. It runs the `diff` that was found as the session started, by its whole path and with its own folder taken off the `PATH`, under its own name, so that its messages name it as `diff`, and passes its input, the descriptors that it is given, its error output and its status on as they are. In each line that names files, `Only in`, `Common subdirectories`, `Files` and `Binary files`, it puts each name that holds a character beyond a short safe list in quotes, with `~` and `#` safe past a name's first character, in double quotes where the name holds an apostrophe and no sign that a shell reads in double quotes, and otherwise in single quotes, with each apostrophe written as the shell writes it, as CI's `diff` does, which wrote `Only in "'given'": f` on pull request 174. Where an option has `diff` write the files' text in a form of its own, such as `-D`, a format of lines or groups, side by side or a script of ed or RCS, in which a line of a file could read as one that names files, it passes on all that `diff` writes as it is. A test compares the stand-in's words with those of the machine's own `diff`.

This adds to DR-355 (Every run of the tests gives them the same hard surroundings, in the folder that pytest makes for the run), which gives the other surroundings and the option that turns them off, which turns this one off too. What of DR-355 no longer describes them is its list of the surroundings, which does not name this one.

## Alternatives

- A test that reads either form: each new test would have to remember it, and the form of the next `diff` would be found in CI again.
- The stand-in in the try before a push alone: a test that rests on the older form would then still pass every run but that one.
- `scripts/sync-superpowers.sh`, whose comparison the two tests of pull request 128 read, run from its folder with names that hold no sign: that one script would agree on both forms, while a later test or script that rests on the older form would again be found in CI.

## Consequences

- A test that rests on the older form fails on every machine where the stand-in runs, with its input and status as `diff` gave them (R339).
- The headers of a unified diff, `---` and `+++`, are left as `diff` writes them, since no test here reads a name there, and a form that a later `diff` changes again is found in CI first (T365).

## Scope

This covers the stand-in for `diff`. The other surroundings, and the stand-in for git, are DR-355, and the try before a push is DR-396 (A change's tests are tried before a push as CI's newest Python runs them).

## What reversing it would change

How hard it is to reverse: reversible. The stand-in, its tests and the words of R339 on `diff` would go.
