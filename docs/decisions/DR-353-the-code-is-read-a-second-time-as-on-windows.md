# DR-353: The code is read a second time as on Windows

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-27
- **Requirements:** R340
- **Threats:** T368
- **Replaces:** none
- **Closed by:** none

## Context

Python lacks some names on Windows, such as `os.mkfifo` and `signal.SIGKILL`, and some whole modules, such as `fcntl`. Every job of CI runs on Linux until B-027 is built, so a script, a hook or a test that uses one passes every check here and stops on a Windows machine. A reviewer of pull request 88 found such uses by hand, and issue 90 asks that a check find them.

mypy reads the code for one system, by default the one that it runs on, and knows from the list of types that comes with it which names each system has.

## Decision

CI's job `python` runs `mypy --platform win32` after `mypy`, so that each use of a name that its list of types does not give on Windows fails, unless a test of the system that mypy understands, such as `sys.platform`, keeps Windows from it, or an `ignore` for that use stands beside it with its reason.

ruff's rule `TID253` refuses an import, where it stands at the top level of a file and in no block there, of each module of the standard library that Windows lacks: `curses`, `dbm.gnu`, `dbm.ndbm`, `fcntl`, `grp`, `posix`, `pty`, `pwd`, `readline`, `resource`, `syslog`, `termios` and `tty`, and `crypt`, `nis`, `ossaudiodev` and `spwd`, which Python 3.11 and 3.12 still have.

## Alternatives

- A job of CI on Windows: B-027 is about that, and it would show how the code behaves there too.
- mypy alone: it takes each of these modules, all but `curses`, for one that is empty on Windows, so it names each use of what the module gives and passes the import, on which Python stops.
- A list of names that a test refuses: a second copy of what mypy's list of types holds, to keep by hand.
- A third reading as on macOS, `mypy --platform darwin`: it named nothing on 2026-12-27, and a Mac has most of what Linux has.

## Consequences

- At `a20ee13`, the second reading gave 18 errors in 8 files, for 16 uses, and ruff one import, at the top of `tests/test_mutation_gate.py`. Each is kept from Windows by a test of the system, carries its reason, or gives way to a number that every system has.
- The list of modules is kept by hand. On 2026-12-28 the list of types of mypy 2.4.1 gave nothing on Windows for 16 of the 17, all but `curses`. It gave nothing there for six more, which this list leaves out, since only Python's own library imports them: `_dbm`, `_gdbm`, `_posixsubprocess`, `multiprocessing.popen_fork`, `multiprocessing.popen_forkserver` and `multiprocessing.popen_spawn_posix`.
- ruff passes such an import in a block at the top of a file, a `try` or a `with` as well as a test of the system. mypy then names each use of what the module gives, but not of what `curses` gives. No file here imports one so.
- A test that needs such a name says on Windows that it is skipped, and why.
- An update of mypy brings a newer list of types, which can name more uses, and its pull request shows them.
- Neither tool shows how Windows behaves, such as with a file that another process holds open.

## Scope

This covers the names and modules that Python lacks on Windows. The paths that Windows can write are R277, line endings are DR-281 (A checkout writes line feeds whatever `core.autocrlf` says, and the checks read Windows line endings as git stages them), and the oldest Python that the code is read for is DR-025 (The oldest supported Python is 3.11).

## What reversing it would change

How hard it is to reverse: reversible. The step of the job `python` and its test, the list of modules in `pyproject.toml`, R340 and the answer of T368 would go. The tests of the system in the code could stay as they are.
