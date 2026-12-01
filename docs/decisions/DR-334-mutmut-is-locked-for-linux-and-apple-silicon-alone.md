# DR-334: mutmut is locked for Linux and for Macs with Apple silicon alone

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R324, R330
- **Threats:** T344
- **Replaces:** none
- **Closed by:** none

## Context

The mutation gate of R330 runs mutmut, and the development lock of DR-328 is written for every supported Python and every system and installed with pip's `--only-binary :all:`, which builds nothing. Read on 2026-12-01: mutmut 3.8.1, uploaded on 2026-10-28, stops as it starts on Windows and asks for the Windows Subsystem for Linux; libcst 1.9.0, which it needs, has wheels for Linux on x86-64 and on aarch64, for macOS on ARM and for Windows, and none for macOS on x86-64, so pip cannot install it on a Mac with an Intel processor without building it; and setproctitle 1.3.8, which mutmut also needs, has no wheel for Windows on ARM. mutmut brings 11 packages that the lock did not hold: click, libcst, linkify-it-py, markdown-it-py, mdit-py-plugins, mdurl, platformdirs, pyyaml-ft, on Python 3.13 alone, rich, setproctitle and textual. mutmut 3.9.0 was uploaded on 2026-11-28, within the 14 days that DR-328 waits.

## Decision

`requirements-dev.in` names `mutmut==3.8.1 ; sys_platform == 'linux' or (sys_platform == 'darwin' and platform_machine == 'arm64')`, and `uv pip compile --universal` gives that marker to mutmut and to each package that only mutmut brings, so that pip installs them on Linux and on Macs with Apple silicon and leaves them out elsewhere, while every other package of the lock installs everywhere as before. A test lists this marker as the one that a tool may carry, for mutmut alone, and fails on any other. Where the gate's script runs on another system, it fails and says that mutmut does not run there, why, and that CI runs it on Linux, and the setups that the README and `CONTRIBUTING.md` give say the same, as backlog item B-027 asks of a check that cannot run on a system.

## Alternatives

- mutmut on every system: the lock would not install on a Mac with an Intel processor or on Windows on ARM, where pip would have to build libcst or setproctitle, and on Windows mutmut would install only to stop as it starts.
- mutmut outside the lock, installed by CI alone: no session or contributor could run the gate before CI, and its install would bypass the lock's hashes and age bound (DR-330).
- Building libcst from its source on an Intel Mac: pip would fetch its build dependencies with no hash (T333), and its build needs a Rust compiler.
- Another mutation tool: DR-327 names mutmut, and changing the tool is a decision of its own.

## Consequences

- Contributors on Windows and on Macs with an Intel processor run every check but the mutation gate, which CI runs for them on each pull request.
- Renovate's parser of a requirements file, read on 2026-12-01, drops a line's markers before it reads the package and its version, so Renovate proposes mutmut's releases as it does every other tool's.
- `tests/test_lock.py` and the daily check of Renovate's proposals (R263), which read the tools from `requirements-dev.in`, read a tool's line with its marker.
- The 11 packages run wherever mutmut runs, in CI's jobs of the gate and in sessions that run it, and are installed in every session on Linux whose start hook installs the lock (T344).

## Scope

This covers which systems install mutmut. What the gate does with mutmut's results is DR-335 (The mutation gate is a script that fails on each mutant that no test caught).

## What reversing it would change

How hard it is to reverse: reversible. The line of `requirements-dev.in`, the lock, the test of the lock's form, the gate's message on another system, and the README's and `CONTRIBUTING.md`'s setups would change.
