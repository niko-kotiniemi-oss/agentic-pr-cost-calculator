# Test Tooling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, with superpowers:test-driven-development for each task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build tasks 1.8, 1.6, 1.7 and 1.5 of `add-pr-cost-calculator`: the Python development tools installed only from a lock that gives every package's hashes, tests that never reach the network, derandomised property-based tests in CI, ShellCheck from its own release pinned by each system's hash, and full branch coverage of `scripts/` and `skeleton/`.

**Architecture:** `requirements-dev.in` names the tools and `uv pip compile` writes `requirements-dev.txt` from it; every install of the lock passes the same flags, which one constant of the tests holds, and the tests install planted wheels from a local folder to show pip refusing what the lock does not allow. `tests/conftest.py` wraps the socket module's functions that connect or look up a host for the whole session and fails each test that called one, even where the code under test caught the error; CI runs the tests in a network namespace of their own after `scripts/no_network.py`, a probe on the standard library. `scripts/install_shellcheck.py` is on the standard library too and takes a function that fetches a file, so that tests give it planted archives; the check of the shell scripts runs only the binary that it wrote to `.tools/`. coverage.py's settings live in `pyproject.toml`, which a test lists, with one pattern for a line left out, which needs its reason.

**Tech Stack:** Python 3.11 standard library for `scripts/`; pytest, Hypothesis, coverage.py and PyYAML for the tests; pip to install the lock and `uv` to write it; util-linux's `unshare` in CI; ShellCheck 0.11.0.

**Spec:** R324 to R329 in `openspec/changes/add-pr-cost-calculator/specs/project-standards/spec.md`, and R259 and R263 in `openspec/changes/add-pr-cost-calculator/specs/releases-and-compatibility/spec.md`; design decision 27; DR-326 and DR-328 to DR-331, and DR-332, which task 1.8 adds; T329 to T335.

## Global Constraints

- Every file that this repository writes holds printable ASCII and line feeds, this plan and every new test among them (R269).
- `scripts/` stays on the standard library of Python 3.11 and later, which the tool supports (DR-025).
- No test uses the network: the lock's tests install with `--no-index` from a local folder, and the ShellCheck tests fetch from planted archives; the suite never runs with `GIT_INDEX_FILE` set.
- The lock is written only by `uv pip compile --universal --generate-hashes --exclude-newer=P14D --python-version=3.11 --output-file=requirements-dev.txt requirements-dev.in`, and installed only with `--require-hashes --only-binary :all: -r requirements-dev.txt`.
- Each check is seen to fail for the expected reason before the code or the setting that passes it, and every acceptance test traces to a scenario of R324 to R329, R259 or R263.
- Each task ends with `pytest`, `ruff check`, `ruff format --check`, `python3 -m mypy` and `scripts/verify-openspec.sh` passing, a commit that stages each file by its path, and its box ticked in the change's `tasks.md`.

## Review Focus

- A tool's new release that brings a dependency the lock leaves out: pip refuses it under `--require-hashes` and names it, rather than fetching it (task 1.8).
- Code under test that catches the guard's error, as a client that retries on `OSError` does: the test still fails and names the address (task 1.6).
- A ShellCheck on the `PATH` of another version, such as the one GitHub's runner carries: the check never runs it, and fails where `.tools/` holds none (task 1.7).
- A Python built without `lzma`: the ShellCheck install fails, names the compression, and writes nothing (task 1.7).
- A script that a test runs from a copy in a temporary folder: it counts toward the script only where its text is the script's own (task 1.5).

## Tasks

### Task 1.8: The lock

**Files:** Create `requirements-dev.in` and `tests/test_lock.py`. Modify `requirements-dev.txt`, `.github/workflows/ci.yml` (both installs), `.claude/hooks/session-start.sh`, `README.md`, `CONTRIBUTING.md`, `renovate.json`, `.claude/settings.json`, `CLAUDE.md`, `scripts/renovate_watch.py`, `tests/test_renovate_watch.py`, `tests/test_repository.py` (R259's switches and the settings' `env`) and `docs/how-it-works.md`.

**Interfaces, in `tests/test_lock.py`:** `INSTALL = ("--require-hashes", "--only-binary", ":all:")`; `HEADER`, the command above; `lock_problems(lock: str, tools: str) -> list[str]`; `install_problems(text: str, where: str) -> list[str]`, naming each `pip install` that lacks a flag of `INSTALL` or installs another file than the lock; `renovate_lock_problems(config: dict[str, Any]) -> list[str]`; `make_wheel(folder: Path, name: str, version: str, requires: Sequence[str] = ()) -> Path`.

- [x] Write the failing tests. The lock holds every tool of `requirements-dev.in` at its version with hashes, `uv` among them, under `HEADER`, and planted locks fail for a package with no `==`, one with no hash, a tool missing, a tool at another version, no `uv`, and each departure of the header. Every install in the workflows, the hook, the README and `CONTRIBUTING.md` passes `INSTALL` and the lock, and a planted step without one fails, naming the file and the step. `renovate.json` gives `pip-compile` the lock alone and turns `pip_requirements` off, and R259's check passes that switch alone. The settings' `env` gives `PIP_REQUIRE_HASHES=1` and `PIP_ONLY_BINARY=:all:`. Installing with `INSTALL` from a local folder into a target folder: a wheel whose hash differs is refused and nothing of it installed; a dependency that the lock leaves out is refused and named; a package offered only as its source builds nothing, since its `setup.py`, which would write a marker, never runs; and the settings' variables refuse the last two in place of the flags.
- [x] Run them: each fails for its reason.
- [x] Write `requirements-dev.in`, with coverage 7.17.3, hypothesis 6.170.15, mypy 2.4.1, pytest 9.2.0, pyyaml 6.0.3, ruff 0.17.4, types-PyYAML 6.0.12.20261103 and uv 0.13.8, and the lock by the command; the flags at each install; `renovate.json`'s two managers, checked with Renovate's validator and a dry run of its extraction; the variables; `CLAUDE.md`'s line; the watch reading `requirements-dev.in`; and the rows of `docs/how-it-works.md`.
- [x] Run the suite and the checks, commit, and tick 1.8.

### Task 1.6: No network, and Hypothesis

**Files:** Create `tests/conftest.py`, `scripts/no_network.py` and `tests/test_no_network.py`. Modify `.github/workflows/ci.yml`, `tests/test_skeleton_shape.py` and `.gitignore`.

**Interfaces:** in `tests/conftest.py`, `class NetworkRefusedError(OSError)`; the guard wraps `socket.socket.connect`, `connect_ex` and `sendto`, and `socket.getaddrinfo`, `gethostbyname`, `gethostbyname_ex`, `gethostbyaddr` and `getnameinfo`, from `pytest_configure`, and `pytest_runtest_makereport` turns a phase that called one into a failure that names each address or host; `hypothesis_profile(environ: Mapping[str, str]) -> str`, `"ci"` where `CI` is `true`. In `scripts/no_network.py`, `HOSTS = ("pypi.org", "files.pythonhosted.org", "github.com")`, `problems(interfaces: Sequence[str], reachable: Callable[[str], bool]) -> list[str]` and `main() -> int`. Each step that runs the tests: `unshare --user --map-current-user --net -- bash -c 'python scripts/no_network.py && <tests>'`.

- [x] Write the failing tests. With `pytester` in a process of its own and this conftest: a planted test that connects to `192.0.2.1`, one that looks up `example.invalid`, one that catches the error and one whose fixture connects each fail, naming the address or the host, and a test that does neither passes. The probe: interfaces beyond loopback fail, named; a host that connects fails, named; loopback alone and no host reachable passes. The workflows: every step that runs `pytest` runs it in the namespace after the probe, and a step outside it runs the probe and requires it to fail; planted workflows fail, naming the workflow, the job and the step. Hypothesis: `hypothesis_profile` gives `ci` for `CI=true` and `default` otherwise, the `ci` profile derandomises and keeps no database, and the loaded profile is the one that the environment gives.
- [x] Run them: each fails for its reason.
- [x] Write the guard, the profile, the probe and the steps; add `.hypothesis/` to `.gitignore`; turn the seeded search of `tests/test_skeleton_shape.py` into a `@given` test over the same kinds of values, with 40 examples and no deadline.
- [x] Run the suite inside `unshare` here, the probe outside it, and the checks; commit, and tick 1.6.

### Task 1.7: ShellCheck

**Files:** Create `scripts/install_shellcheck.py`, `tests/test_install_shellcheck.py` and `tests/test_shellcheck.py`. Modify `.gitignore`, `.github/workflows/ci.yml`, `.claude/hooks/session-start.sh`, `tests/test_session_hook.py`, `README.md`, `CONTRIBUTING.md`, `renovate.json`, `scripts/sync-superpowers.sh` (SC2115 at its `rm -rf`) and `docs/how-it-works.md`.

**Interfaces, in `scripts/install_shellcheck.py`:** `VERSION = "0.11.0"`; `RELEASE`, the release's download address; `Release(name: str, sha256: str, member: str)`; `FILES: dict[tuple[str, str], Release]`, keyed by `platform.system()` and `platform.machine()`: Linux `x86_64` and `aarch64`, Darwin `x86_64` and `arm64`, and Windows `AMD64` and `ARM64`, the last with the x86-64 zip; `class InstallError(Exception)`; `install(system: str, machine: str, fetch: Callable[[str], bytes], tools: Path, files: Mapping[tuple[str, str], Release] = FILES) -> Path`; `main(argv: Sequence[str] | None = None) -> int`, with `--from FOLDER`, a folder that holds the release's files, and `--into FOLDER`, `.tools` at the root by default. In `tests/test_shellcheck.py`: `shell_scripts(root: Path) -> list[str]` and `shellcheck_problems(tools: Path) -> list[str]`.

- [ ] Write the failing tests. With planted archives and a planted table: a file whose hash differs fails, naming the file and both hashes, and writes nothing; a tar or zip with no member by the exact name, or with it as a link or a folder, fails, naming the member, and writes nothing inside or outside `.tools/`; a system or a machine not named fails, naming both; a good archive writes the binary alone, executable; and a `tarfile` that cannot read `xz` fails, naming it. The real table names a file and a 64-digit hash for each of the six systems. The check: no binary, or one that prints another version, fails, naming what it found, whatever the `PATH` holds; a planted script with a warning fails, naming the script, the line and the code; a tree with no script fails and says that it examined nothing. `renovate.json` holds a custom manager that reads `VERSION` from the script for `koalaman/shellcheck`'s GitHub releases. The hook runs the install after the lock's, and its message on a failure names the script and says to stop and tell the owner.
- [ ] Run them: each fails for its reason.
- [ ] Write the script, the check, the Renovate rule, checked by a dry run, `.tools/` in `.gitignore`, the step in CI's two jobs before the namespace, the hook's step, the setups' line, the fix of SC2115 and of any other warning that ShellCheck gives, and the connection's row.
- [ ] Run the suite and the checks, commit, and tick 1.7.

### Task 1.5: Coverage

**Files:** Create `tests/test_coverage.py`. Modify `pyproject.toml` and `.github/workflows/ci.yml`, and the tests of each script whose lines no test runs.

**Interfaces, in `tests/test_coverage.py`:** `COVERAGE`, the settings that `pyproject.toml` holds, exactly; `GATE`, the command of CI's step; `reason_problems(root: Path) -> list[str]`, naming each `pragma: no cover` or `pragma: no branch` without its reason; `copy_problems(copies: Mapping[Path, Path]) -> list[str]`, naming each copy that a test runs whose text is not its script's.

- [ ] Write the failing tests. The settings and the gate's command are `COVERAGE` and `GATE`, and a planted change of each fails, naming it; an exclusion with no reason fails, naming the file and the line; a copy whose text differs fails. In a temporary project: an uncovered branch fails the gate, naming the file and the line, and a script run as a separate process counts.
- [ ] Run them: each fails for its reason.
- [ ] Write the settings and the gate, on 3.11 and on the newest release; measure; add the tests that the scripts and the skeleton still need, or an exclusion with its reason where no test can reach a line.
- [ ] Run the gate, the suite and the checks; commit, and tick 1.5.

## What the build found in the spec

- **Task 1.8, Renovate's two managers.** R259 let nothing in Renovate's configuration set `enabled` but the rule for `pyenv`, and the approved design turns the plain `pip_requirements` manager off. A dry run of Renovate 44.256.0's extraction on 2026-11-29 showed that manager reading the lock itself, every package in it, beside the `pip-compile` manager, which reads `requirements-dev.in` with the lock as its lock file; with `"pip_requirements": {"enabled": false}`, Renovate's own example, the plain manager read nothing and `pip-compile` read the same packages. So R259 allows that one switch beside the rule for `pyenv`, with a scenario that passes it, and DR-332 replaces the record that held R259 to R262, restating it with that switch.
- **Task 1.8, the lock's weekly refresh.** Renovate's source, read on 2026-11-29, turns lock file maintenance on for the `pip-compile` manager by default, and the preset `config:best-practices` schedules it for early Monday mornings, so Renovate also proposes a weekly pull request that writes the lock again by its header's command; DR-332 says so. uv 0.13.8 leaves `--upgrade-package`, which Renovate adds for an update of a package that the tools bring, out of the header that it writes, so the header's test holds on such a pull request too.
- **Task 1.8, the workflow's install.** In YAML, `:all: -r` ends a key in a plain value, so CI's two installs are block values (`run: |`), which `tests/test_repository.py` already reads as YAML.
- **Task 1.8, `CLAUDE.md`'s line.** The first three sections may end at line 60 and ended at 59, so the rule on the lock takes two lines once the rule on capture names its two keys in the other order, which fits it in three; the line names ShellCheck's script with task 1.7, which writes it.
- **Task 1.6, Hypothesis's own profile.** Hypothesis 6.170.15 registers a profile named `ci` itself, derandomised, with no database of examples and no deadline, and loads it on its own wherever it guesses that it runs in CI, from `CI` set to any value or `GITHUB_ACTIONS` set to `true` among others. So `tests/conftest.py` registers no profile and loads `ci` where `CI` is `true`, as R326 says, and Hypothesis's default profile elsewhere, whatever else Hypothesis reads; the design says so.
- **Task 1.6, a caught refusal.** A client that retries on `OSError` would catch the guard's error and carry on, so the guard records each call that it refuses, and the report of each phase of a test fails where one was refused, even where the code caught the error; a planted test that catches it shows this, and the design says so.
- **Task 1.6, IPv6.** The container that the build ran in cannot open an IPv6 socket, so how the guard names an IPv6 address, in brackets, is held by a test of `named` rather than by a planted connection.
- **Task 1.6, the job on Windows line endings.** `tests/test_conventions.py` required that job to run `pytest` as a step of its own, so it now takes a step that runs `pytest` in the namespace, matched as `tests/test_no_network.py` matches it.
- **Task 1.6, B-024's date.** B-024 rested on the record that DR-332 closes, so task 1.8 named DR-332 in its place, and an item that changes takes a new `Last changed`, now 2026-11-29. `tests/test_backlog.py` compares an item with its base commit, so it saw the change only once task 1.8 was committed: the suite runs again after each commit.
- **Task 1.6, GitHub's runner.** CI's first run refused the tests' namespace: GitHub's Ubuntu runner sets AppArmor's `kernel.apparmor_restrict_unprivileged_userns`, so `unshare` could not write the user's map. A step before the namespace lifts it with `sudo`, which the runner's user runs with no password, so the job gains nothing that it lacked; DR-329, the design and A20 say so, and A20's fact names what the run showed.
- **Task 1.6, the full suite after a tick.** Ticking 1.6 made three tests ask more: A20's and A22's facts that named task 1.6 as their check, and the guide's entry on hermetic tests, which cited it as Designed. A22's fact is now two, the derandomised run, which a planted test run twice shows, and the search for any path, which no test can show; the entry is Followed. The full suite runs again after each tick.
- **Task 1.6, the error's name.** Ruff's rule N818 names an exception's class with `Error`, so the guard's is `NetworkRefusedError`, as the interfaces above now say.
