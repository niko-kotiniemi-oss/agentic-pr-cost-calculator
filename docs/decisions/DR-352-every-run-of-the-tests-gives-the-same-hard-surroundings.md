# DR-352: Every run of the tests gives them the same hard surroundings

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** closed
- **Decided by:** the owner, 2026-12-27
- **Requirements:** R339
- **Threats:** T365, T366, T367, T369, T370, T371, T372, T373, T374
- **Replaces:** none
- **Closed by:** DR-355

## Context

A test passes on the machine where it is written and fails elsewhere where it rests on something of that machine that nobody gave it. Issue 90 lists fourteen such tests: CI found two, after a push, and the reviewers the other twelve by hand. Among what they rested on are git's words, which change with its version and its language, a temporary folder or a Python whose path is plain, a program that writes no colour, a proxy that asks for no password, and a person who has not set Claude Code's own variables. Issue 85 lists older tests that rest on git's language. A script that rests on such a thing passes with its tests, and fails for the person who runs it.

The issue asks for a script that runs the test files that a branch changes in such surroundings, one after another, and names each test that passes without one and fails with it.

## Decision

`tests/conftest.py` gives every run of the tests the same surroundings as the session starts, before pytest reads a test's file (R339). It first takes away what the session holds of them, so that a run is the same in a person's shell, an agent's session and CI, and then gives:

- a folder whose name holds a space, an apostrophe, a dollar sign and a letter beyond ASCII, which holds the temporary folder of each test and, by `TMPDIR`, what Python and `mktemp` make. It lies in the folder that pytest makes for the run, whether pytest chooses that one or `--basetemp` names it, so that pytest clears it, and so that a path that a shell misreads, at one of those signs, names a place that no other user of the machine can fill (T370, T371);
- the Python that runs the tests, for each process that they start with it, by a link in that folder to the folder that it is installed in, so that its path holds the same signs. The link's name starts with a dot, so that a pytest that a test starts does not look for tests through it (T374);
- a stand-in for `git`, first on the `PATH`, which runs the git that was found as the session started and passes on its message with each vowel a capital and a letter beyond ASCII at each line's end;
- variables that ask for colour, that name a proxy with a password at an address where nothing listens, and that are Claude Code's own and name planted folders.

The option `--plain-surroundings`, on pytest's command line alone, turns them off, to tell whether a failure comes from them. CI's job `windows-line-endings`, which runs all the tests a second time already, gives it, so that a test that passes in the hard surroundings alone fails too.

Each shell script that this repository writes gives `mktemp` the folder in which to make its own, since macOS's can pass over `TMPDIR`.

## Alternatives

- The script that the issue asks for: someone has to remember it, or CI gains a job that runs the tests again for each surrounding, and it is one more script with its tests and its mutants.
- The set-up takes the surroundings away and gives none, as it does with git's variables (DR-341): the least code, and no test could rest on them, but a script that does would pass every test.
- A folder of each run's own, outside pytest's: pytest clears only its own, so each failing run would leave its folder for good, and where a session may write only to its own `TMPDIR` the folder would land in the clone. The first form of the design did this, and its threat review found both.
- The hard name in the name of the folder that pytest keeps for the person, by the variable `LOGNAME`: a path that a shell misreads then names a place in `/tmp`, where another user can put a program, and a run with `--basetemp` has no hard name at all. The first build did this, and its reviews found both.
- A space before the dollar sign too: of two such paths in one command with no quotes, a shell reads the last as one at the root of the disk, and tests that run as root, as in a container, leave a folder there. The build had it until the check of what answered its reviews found that.
- A stand-in for `mktemp` that passes over `TMPDIR`: it took each script's folder out of the one with the hard name, and left two tests with nothing tested.
- git in another language: a machine holds git's texts in that language only where someone installed them.
- Accents in place of capitals in git's message: CI's log writes each letter beyond ASCII as its code point (R278), so nobody could read it there.
- Only the words of git's message changed, and the names in it left: another version of git can leave a name out, as CI found on pull request 88.

## Consequences

- On 2026-12-28, at `a20ee13` and on one machine, 93 cases of 58 older tests in 13 files failed in these surroundings and none of them without, most on the folder's name. CI's machine added two cases of one more test, since its version of `diff` puts a folder's hard name in quotes. All are mended with this change, none dropped or skipped: they quote a path that they put into a command or a program, ask git for its own words by the same command or read its status, and turn colour off where they read what a program writes. `scripts/base_checks.py` left it to git's message to name the ref and the address that it could not fetch, and `scripts/rewording.py` the page that it could not read, and each names them itself now. `scripts/sync-superpowers.sh` compares the vendored copy by its path from the root, which needs no quotes. `.claude/hooks/session-start.sh` gave the session a `PATH` in which the session's shell would have read a dollar sign of the project's own path again, which its test did not show, and quotes each folder now.
- Once the surroundings were built, two tests of `tests/test_under_mutmut.py` passed in them alone, which the first run of every test without them found.
- The walking skeleton recognises no command that holds a dollar sign, so its tests give the repository's path from the folder where the command runs. The tool's own tests will run in these surroundings too, and so show whether it reads such a path where a command writes it out.
- A test that something is absent can pass in them for the wrong reason, since a program can write a path with such signs otherwise, as JSON writes a letter beyond ASCII as an escape. One test of the walking skeleton's ledger file did so once the surroundings were built, and looks for a part of the path in printable ASCII now, as `tests/CLAUDE.md` asks of each (T372).
- What reaches the tests from the session, but for what the surroundings and DR-341 take away, still does, a token among it. The tests of the surroundings, which write down what a planted test sees, start it with nothing of the session that it does not need, and the test by which a run finds its own surroundings names a variable and prints no value (T373). A run of chosen test files has the surroundings too, but not that test unless it is among them (T366).
- A failure can come from the surroundings rather than from the change, and git's message then stands in it with its vowels as capitals. So a failing run ends with a line that names the option, and a plain run's last line says that it had none of the surroundings.
- git takes longer, by a shell for each call and a `sed` for each message. `tests/test_vendor_sync.py`, which called git 7,289 times, took 189 seconds of processor time in the trial's surroundings on 2026-12-27, and 173 seconds without them.
- pytest asks again, for each text that it makes of a failure, whether to colour it, and would go by the variables that the tests get, so the set-up answers that question itself. pytest's own words then hold colour only where the person asks for it. What a program wrote, which a failure can quote, keeps the colour codes that the tests' variables had it write, and CI's log gives the first character of each as its code point (R278).
- On Windows no stand-in for git is written, since a shell script is no program there, nor a link to Python, for which Windows asks for a right of its own, and the other surroundings are the same.
- They do not find a test that rests on the path of the clone itself, on how a machine ends a process or numbers its files, on what git writes to its standard output, on the words of another program, such as bash's, or on an environment that it gives a program itself, without these variables.

## Scope

This covers what a test gets from the session in which it runs, other than git's variables, which are DR-341 (The tests' set-up takes the session's git variables away), and the network, which is DR-329 (CI runs the tests in a namespace with no network). What the tests do for the mutation gate is DR-336 (The tests run under mutmut as they run alone), and what Python lacks on Windows is DR-353 (The code is read a second time as on Windows).

## What reversing it would change

How hard it is to reverse: reversible. The lines of `tests/conftest.py` that give the surroundings, `tests/test_surroundings.py`, the option in the job `windows-line-endings`, its test, R339 and the answers of T365 to T367 and T369 to T374 would go. The mended tests and scripts could stay as they are.
