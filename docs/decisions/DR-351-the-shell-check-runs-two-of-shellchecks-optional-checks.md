# DR-351: The check of the shell scripts runs two of ShellCheck's optional checks, for failures that a script hides

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-27
- **Requirements:** R275, R327, R333, R334
- **Threats:** T335, T337, T364
- **Replaces:** none
- **Closed by:** none

## Context

The first build of `scripts/verify-openspec.sh` for OpenSpec 2 could remove the whole clone. It made its scratch folder in a line that hid a failure of `mktemp` and then gave the folder that the script ran in, which the script removes as it ends. The tests, ShellCheck and every job of CI passed it, and reviewers found it by hand. A later build wrote a file in a function that ran inside a condition, where bash goes on past a failed command whatever `set -e` says, so that a write that failed passed unseen.

ShellCheck has optional checks, which run only where they are asked for. Two of them name these lines, as shown with ShellCheck 0.11.0 on 2026-12-27: `check-extra-masked-returns` (SC2312) names a command whose failure another command hides, and `check-set-e-suppressed` (SC2310 and SC2311) a function that a script calls where `set -e` does not hold. Over the three shell scripts that this repository writes, as they stood that day, the two named 11 lines.

Asked by a name that it does not know, ShellCheck 0.11.0 says nothing and runs its other checks, so an optional check that a release renames, or that is misspelt here, is off with nothing to show it.

## Decision

The check of R327 gives ShellCheck both optional checks by name on its command line. The script that the check plants for ShellCheck to warn of holds one line for each of them, and the check fails, naming the optional check, where ShellCheck does not warn of its line.

Each line that the two name is written so that its failure stops the script, or keeps a directive that turns the warning off for that line, with its reason beside it. A directive turns a warning off only below its script's first command, since ShellCheck reads one above it as holding for the whole script, later lines included, and a test fails on one there. The test refuses a directive that turns off a code from SC1000 to SC1999 too, by which ShellCheck says how it read the script: with SC1064, SC1072 and SC1073 off, ShellCheck 0.11.0 reads no line of a script that holds a form it cannot parse, and says nothing of any. Some codes of that range come with a script that ShellCheck reads in full, and the test refuses those too, since no line of this repository needs one off and a list of the others would have to follow each release.

The test takes a directive in one form alone, pairs with a space between them and then the reason, and refuses every other. ShellCheck 0.11.0 obeys `disable="all x"`, `source=a#b disable=all` and `disable=SC2034disable=all` too, and a test that followed how it reads each form would pass the one that it read otherwise.

## Alternatives

- The review alone, as before: reviewers found both faults, after every check had passed them.
- The two named in a `.shellcheckrc`, or in a directive in each script: the check reads no configuration file, so that none turns a warning off (DR-331), and a new script could leave the directive out.
- Every optional check of ShellCheck's: most of the others name style, such as braces around each variable, and `check-unassigned-uppercase` names a misspelt variable, on which each of the three scripts stops, since each sets `nounset`.
- A directive at the top of `scripts/verify-openspec.sh`, which would take one line in place of one for each call: it would hide the next such call too.
- Each function that a condition calls made a program of its own, which ShellCheck does not name: more files, for calls whose failure the script already reads.

## Consequences

- Five of the 11 lines are written anew. The sync of Superpowers stops where it cannot look for links in the copy, where it went on as if there were none. `scripts/verify-openspec.sh` says that it cannot read what git tracks, where it said that git tracks no skill. The start hook finds the project from its own path with no command that could fail. Two more lines hid nothing that mattered, and now hide nothing.
- The design's review found two lines more that neither check names, and they are written anew too. Where git could not say which variables name a repository, the sync dropped none and could fetch into the repository that `GIT_DIR` named. And where git could not list what it does not track among the skills, `scripts/verify-openspec.sh` stopped with no message.
- The other six are calls in `scripts/verify-openspec.sh` that keep a directive with its reason. One of the functions that they call gave as its result whether its last message could be written, so that skills that differed passed as the same where it could not; it now gives its result whatever becomes of its messages.
- The two do not name every failure that a script hides, and what they miss rests on the review (T364). Shown with ShellCheck 0.11.0:
  - `check-set-e-suppressed` names nothing in a script that does not set `errexit`, as the start hook does not, on purpose, and gives SC2311, for a function whose output a variable takes, in no script that sets `pipefail`, as the other two do.
  - `check-set-e-suppressed` takes a script to set `errexit` by `set` or its first line, not by `shopt -so errexit`.
  - Neither names a command in the list of a `for`, in the word of a `case`, in the name of a file that a redirection opens, as an array's only entry, in arithmetic or in the value that a variable has by default; one that runs in the background; one that is not the last of a substitution; or a group or a subshell in a condition, where bash goes on past a failure as it does in a function.
  - `check-extra-masked-returns` takes a few commands, such as `dirname` and `printf`, as ones that do not fail.
  - `|| true` or `|| :` quiets it for all that stands before it, a whole group included, with no reason beside it, as ShellCheck's own message suggests.
- The reviews of the build found failures that neither check names in lines from before it, and they are mended with it: where `mktemp` named no folder, the sync wrote at the root of the disk; where it could not read the lock or ask upstream, it said that the lock lacked a line or that the tag named nothing. And `cd` could enter another folder where a person's `CDPATH` names one, so each of the three scripts drops that variable.
- The sync makes its temporary folder before it looks for links, so that it can keep what the search gives. DR-284 says that it stops on a link before it reads or writes anything: it still does so before it reads the copy, fetches, or writes anything else.
- An update of ShellCheck can name more lines or fewer, and its pull request shows which.

## Scope

This covers which of ShellCheck's checks the check of the shell scripts runs, and where a directive may stand. How ShellCheck is installed, and that a directive names its warning by its code and gives its reason, is DR-331 (ShellCheck comes from its own release, pinned by each system's hash).

## What reversing it would change

How hard it is to reverse: reversible. The two names and the planted script's lines in `tests/test_shellcheck.py`, the scenarios of R327 on them, on a directive above a script's first command, on one that turns off a code from SC1000 to SC1999 and on one in another form, and the answers of T335, T337 and T364 would change. The scripts could stay as they are.
