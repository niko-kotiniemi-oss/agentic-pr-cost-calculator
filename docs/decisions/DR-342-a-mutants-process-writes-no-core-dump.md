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

mutmut can send its time limit's signal, SIGXCPU, to a process that it is not meant for, so the gate counts a mutant as caught by that limit only where its process ended as the limit passed, from a second before it to ten seconds after it (DR-335). The time that mutmut gives for that is the one at which the process ended, not the one at which the signal came. At some signals, SIGXCPU among them, Linux first writes out the memory that the process held, its core dump, to a file or to a crash handler that the machine names, and the process ends only once the file is written or the handler has read the dump, or is done with it where the kernel waits for that. So where a dump takes a while, a signal that came early can look like the limit's own, and where it takes more than ten seconds, the gate fails on a mutant that the limit did stop.

On 2026-12-24 and 2026-12-25, the test in which a planted mutant's process sends itself the signal as its test starts failed in three runs of CI, each time on the newest Python: against a limit of 5.0 seconds, the process ended 4.3, 4.8 and 5.3 seconds after it started, so the gate counted its mutant as caught. In each of six runs of CI on 2026-12-25, the time limit stopped one mutant's process, which ended from 2.4 to 4.2 seconds after that limit; in the first run in which that process wrote no dump, it ended 0.2 seconds after it. On another machine, the same day, a process that held 1,500 MB ended 1.79 seconds after the signal where it wrote its dump to a file and 0.02 seconds after it where it wrote none, and the gate counted a planted mutant as caught whose process sent itself the signal while it held 3,500 MB, and wrote its dump.

## Decision

In a process that runs a mutant's tests on Linux, `tests/conftest.py` has Linux write no core dump of the process, by `prctl` with the option `PR_SET_DUMPABLE`, as the session starts, so that the process ends as the signal comes.

## Alternatives

- The process's limit on the size of its dump, RLIMIT_CORE, set to 0: it holds for a dump that goes to a file alone.
- That limit set to 1, as the first run without a dump had it: by the kernel's source, read on 2026-12-25, it keeps a dump from a file and from a program that the kernel starts, but not from a socket at which a program listens, which the kernel can give dumps to since Linux 6.16; and where a machine holds the limit at 0, only its administrator can set it.
- No dump of the planted process of that one test alone: the test would pass, and the gate would go on taking an early signal for the limit's own, and failing on a mutant that the limit did stop, where a dump takes long.
- The machine's crash handler turned off in CI's jobs: that needs the administrator's rights there, and leaves contributors' machines as they are.
- A handler of the signal in Python, which would end the process at once: Python runs it only between two steps of its own code, so a mutant that waits inside other code would never end.
- A narrower or a wider window around the time limit: a narrower one fails a sound change on a busy machine, and a wider one counts more early signals as the limit's own.

## Consequences

- A mutant's process that a signal stops leaves no dump to study. The gate names the signal, and the same tests run alone leave a dump as before.
- Linux gives a program that a mutant's tests start its own setting again, so such a program leaves a dump as before. The gate reads no time of it.
- Linux lets no other process of the same person follow a mutant's process with a debugger while it runs, unless that person is the administrator or follows it from outside a user namespace of their own.
- Unless the person is the administrator, Linux also gives the process's own files in `/proc` to the administrator, so a test that reads its own `environ` or `io` there passes alone, but fails in a mutant's process, and so fails the gate.
- The call goes through Python's `ctypes`, which Python can be built without. With such a Python, the gate and the tests that start a mutant's process fail.
- On a Mac nothing changes, since what macOS does as the signal stops a process was not observed.

## Scope

This covers how a process that runs a mutant's tests ends by a signal. How the gate tells its time limit's signal from another is DR-335 (The mutation gate is a script that fails on each mutant that no test caught), and what else the tests do in such a process is DR-336 (The tests run under mutmut as they run alone).

## What reversing it would change

How hard it is to reverse: reversible. The function of `tests/conftest.py`, its tests and its scenario would go, and the gate would again count the time that a dump takes as time for which the tests ran.
