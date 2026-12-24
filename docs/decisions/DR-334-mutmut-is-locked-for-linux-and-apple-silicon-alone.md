# DR-334: mutmut is locked for Linux and for Macs with Apple silicon alone

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R324, R330, R331
- **Threats:** T334, T344
- **Replaces:** none
- **Closed by:** none

## Context

The mutation gate of R330 runs mutmut, and the development lock of DR-328 is written for every supported Python and every system and installed with pip's `--only-binary :all:`, which builds nothing. Read on 2026-12-23: mutmut 3.10.0, uploaded on 2026-12-02 and so past the 14 days that DR-328 waits, tests each mutant on Linux and on macOS in a copy of its own process, made by `os.fork()`, and on Windows, where Python cannot copy a process, in a Python that it starts afresh, whose elapsed time alone it limits; libcst 1.9.0, which it needs, has wheels for Linux on x86-64 and on aarch64, for macOS on ARM and for Windows, and none for macOS on x86-64, so pip cannot install it on a Mac with an Intel processor without building it; and setproctitle 1.3.8, which mutmut also needs, has no wheel for Windows on ARM. The trial of 2026-12-01 ran mutmut on Linux alone, and nothing has run this repository's tests, which the gate runs, on Windows (B-027). mutmut brings 11 packages that the lock did not hold: click, libcst, linkify-it-py, markdown-it-py, mdit-py-plugins, mdurl, platformdirs, pyyaml-ft, on Python 3.13 alone, rich, setproctitle and textual. One of them, platformdirs, registers a plugin that pytest loads in every run of the tests where it is installed, beside Hypothesis's, as runs with its releases 4.14.5 on 2026-12-01 and 4.14.10 on 2026-12-23 showed. On 2026-12-01, in a cloud session, the start hook's install of the lock into a fresh environment, with no cache of pip's, took 8.0 to 20.3 seconds with the lock of 043938e and 9.3 to 9.5 seconds with mutmut 3.8.1 and the 11 packages in it, three runs each, against the 170 seconds that the hook gives itself.

## Decision

`requirements-dev.in` names `mutmut==3.10.0 ; sys_platform == 'linux' or (sys_platform == 'darwin' and platform_machine == 'arm64')`, and `uv pip compile --universal` gives that marker to mutmut and to each package that only mutmut brings, so that pip installs them on Linux and on Macs with Apple silicon and leaves them out elsewhere, while every other package of the lock installs everywhere as before. A test lists this marker as the one that a tool may carry, for mutmut alone, and fails on any other. pytest's options in `pyproject.toml` turn off the plugin of platformdirs, by `-p no:platformdirs`, and a test lists the plugins that pytest loads from the packages that are installed, Hypothesis's alone, and fails on any other, so that no package that only mutmut brings runs in every run of the tests with this repository's settings (R331). The runs that some tests start of their own, over a planted project or to list this repository's tests, take other options and load that plugin, which, read in platformdirs 4.14.10 on 2026-12-23, gives one fixture and nothing else. Where the gate's script runs on another system, it fails and says that the gate does not run there, why, that CI runs it on Linux, and that mutmut is not to be installed there another way, and the setups that the README and `CONTRIBUTING.md` give say the same, as backlog item B-027 asks of a check that cannot run on a system. Where no mutmut stands beside the Python that runs the gate's script, as where the lock is not installed, the gate fails too, and says how the lock installs mutmut, and not to install it another way. `CLAUDE.md` asks that the mutation gate pass before work is called complete where the lock installs mutmut, and CI's run of it elsewhere.

## Alternatives

- mutmut on every system: the lock would not install on a Mac with an Intel processor or on Windows on ARM, where pip would have to build libcst or setproctitle.
- mutmut on Windows on x86-64 too, where each package that it brings has a wheel: every contributor's machine there would take in mutmut and its packages for a gate that nothing has tried there, whose mutants mutmut tests in another way and whose memory the tests cannot bound (DR-336). Backlog item B-027 brings the repository's tests to Windows, and the marker can change with it.
- mutmut outside the lock, installed by CI alone: no session or contributor could run the gate before CI, and its install would bypass the lock's hashes and age bound (DR-330).
- Building libcst from its source on an Intel Mac: pip would fetch its build dependencies with no hash (T333), and its build needs a Rust compiler.
- Another mutation tool: DR-338 names mutmut, and changing the tool is a decision of its own.

## Consequences

- On a Mac with an Intel processor and on Windows, the lock leaves out no tool but mutmut, and CI runs the mutation gate for a contributor there on each pull request, so that no session there has a reason to install mutmut around the lock (T334). Nothing has run this repository's tests on either yet (B-027).
- Renovate's parser of a requirements file, read on 2026-12-01, drops a line's markers before it reads the package and its version, so Renovate proposes mutmut's releases as it does every other tool's.
- `tests/test_lock.py` and the daily check of Renovate's proposals (R263), which read the tools from `requirements-dev.in`, read a tool's line with its marker.
- The 11 packages are installed wherever the lock is installed on Linux or on a Mac with Apple silicon: in each session on Linux, whether its start hook or the README's setup installs the lock, on contributors' machines, and in each of CI's jobs on Linux, those that run the tests and the check of Windows line endings among them, outside the tests' network namespace. They run where mutmut runs, and a file that a release of one of them added for Python to run as it starts would run in every Python there; pytest loads none of their plugins in a run with this repository's settings, though Hypothesis itself loads libcst where a property test fails (T344).

## Scope

This covers which systems install mutmut. What the gate does with mutmut's results is DR-335 (The mutation gate is a script that fails on each mutant that no test caught).

## What reversing it would change

How hard it is to reverse: reversible. The line of `requirements-dev.in`, the lock, the test of the lock's form, pytest's options and the test of its plugins, the gate's message on another system, the README's and `CONTRIBUTING.md`'s setups and `CLAUDE.md`'s rule on calling work complete would change.
