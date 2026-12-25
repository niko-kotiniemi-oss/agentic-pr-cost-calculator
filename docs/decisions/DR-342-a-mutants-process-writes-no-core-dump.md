# DR-342: A mutant's process writes no core dump

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R330
- **Threats:** T343
- **Replaces:** none
- **Closed by:** none

## Context

mutmut can send its time limit's signal, SIGXCPU, to a process that it is not meant for, so the gate counts a mutant as caught by that limit only where its process ended as the limit passed, from a second before it to ten seconds after it (DR-335). The time that mutmut gives for that is the one at which the process ended, not the one at which the signal came. At some signals, SIGXCPU among them, Linux first writes out the memory that the process held, its core dump, to a file or to a program that the machine names, such as a crash handler, and the process ends only once the file is written or the program has read the dump. So where a dump takes a while, a signal that came early can look like the limit's own, and where it takes more than ten seconds, the gate fails on a mutant that the limit did stop.

On 2026-12-25, the test in which a planted mutant's process sends itself the signal as its test starts failed in a job of CI: the process ended 5.3 seconds after it started, against a limit of 5.0, so the gate counted its mutant as caught. In each of six runs of CI that day, the time limit stopped one mutant's process, which ended from 2.4 to 4.2 seconds after that limit. On another machine, the same day, a process that held 1,500 MB ended 1.79 seconds after the signal where it wrote its dump to a file and 0.02 seconds after it where it wrote none, and the gate counted a planted mutant as caught whose process sent itself the signal while it held 3,500 MB, and wrote its dump. What becomes of a dump on GitHub's runners was not read.

Each process has a limit on the size of its dump, RLIMIT_CORE. By Linux's manual page core(5), read on 2026-12-25, that limit does not hold for a dump that goes to a program. By the kernel's source, read the same day, a limit of 1 does: the kernel starts the program that reads the dumps with that limit, and writes no dump of a process that has it, so that a crash of that program does not start it again.

## Decision

In a process that runs a mutant's tests on Linux, `tests/conftest.py` sets the limit on its core dump to 1 as the session starts, so that Linux writes no dump of it, to a file or to a program, and the process ends as the signal comes. Where the machine holds that limit at 0, above which the process may not set it, `tests/conftest.py` leaves it.

## Alternatives

- A limit of 0: it holds for a dump that goes to a file alone.
- No dump of the planted process of that one test alone: the test would pass, and the gate would go on taking an early signal for the limit's own, and failing a sound change, where a dump takes long.
- The machine's crash handler turned off in CI's jobs: that needs the administrator's rights there, and leaves contributors' machines as they are.
- A handler of the signal in Python, which would end the process at once: Python runs it only between two steps of its own code, so a mutant that waits inside other code would never end.
- A narrower or a wider window around the time limit: a narrower one fails a sound change on a busy machine, and a wider one counts more early signals as the limit's own.

## Consequences

- A mutant's process that a signal stops leaves no dump to study. The gate names the signal, and the same tests run alone leave a dump as before.
- A process that a mutant's tests start has the same limit, which it inherits, and leaves no dump either.
- Where a machine holds the limit at 0 and gives dumps to a program, a process that a signal stops still ends only once that program has read its dump, as before.
- On a Mac the limit stays as it is, since what macOS does there was not observed.

## Scope

This covers how a process that runs a mutant's tests ends by a signal. How the gate tells its time limit's signal from another is DR-335 (The mutation gate is a script that fails on each mutant that no test caught), and what else the tests do in such a process is DR-336 (The tests run under mutmut as they run alone).

## What reversing it would change

How hard it is to reverse: reversible. The function of `tests/conftest.py`, its tests and its scenario would go, and the gate would again count the time that a dump takes as time for which the tests ran.
