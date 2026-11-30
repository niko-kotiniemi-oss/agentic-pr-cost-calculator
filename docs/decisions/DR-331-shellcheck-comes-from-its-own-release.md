# DR-331: ShellCheck comes from its own release, pinned by each system's hash

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-11-29
- **Requirements:** R327, R329
- **Threats:** T333, T334, T335, T337
- **Replaces:** none
- **Closed by:** none

## Context

R327 runs ShellCheck over every shell script that this repository writes. The Python package `shellcheck-py` carries ShellCheck's binary in its wheels, but, read on PyPI on 2026-11-29, its release 0.11.0.1 has wheels for Linux and Windows on x86-64 and for macOS alone, so with pip's `--only-binary :all:` (DR-328) contributors on Linux or Windows on ARM could not install the development tools at all. ShellCheck's own release 0.11.0, listed on 2026-11-29, gives binaries for Linux on x86-64, aarch64, armv6hf and riscv64, for macOS on x86-64 and aarch64, and for Windows on x86-64. The owner wants the checks to run on ARM machines as well, and is moving other work away from Python, so a tool fetched apart from pip suits both (2026-11-29). GitHub's Ubuntu runner already carries a ShellCheck of its own, of another version.

## Decision

`scripts/install_shellcheck.py` names one ShellCheck release and, for each supported system and machine, the file of that release and its SHA-256. It fetches the file for the system it runs on, reads it whole, and refuses it unless its SHA-256 is the one named. Only then does it read the one member that holds the binary, by its exact name and only as a regular file, write it to a temporary file in `.tools/`, a folder of the repository that git ignores, and rename it into place as `.tools/shellcheck`, or `.tools/shellcheck.exe` on Windows, so that a failed run leaves no new or partial binary there, and the one already there as it was. Windows on ARM takes the Windows x86-64 binary, which Windows 11 runs by emulation. A system that the script does not name fails, naming the system, and so does a Python that cannot read the archive's compression. CI, the cloud sessions' start hook and the setups that the README and `CONTRIBUTING.md` give run it after the lock's install, and the check of R327 runs only the binary in `.tools/`, never one found on the `PATH`, and fails where it is missing, gives another version, or warns of nothing in a planted script that ShellCheck warns of, which the check gives it with the scripts. The check reads a script by its first line or by any extension by which ShellCheck reads one, `.sh`, `.bash`, `.bats`, `.dash` and `.ksh`. A download cut off and a folder that cannot take the binary are named, and leave no file of the script's in `.tools/` and the binary already there as it was, though a folder that the script made for the binary may stay, empty. The release is one that has been out for at least 14 days, as Renovate waits for each development tool (DR-028): Renovate proposes a newer one through a rule in `renovate.json`, and its pull request fails CI until the new release's hashes are written in the script, by hand, since the release gives none, and compared with any other source that gives them.

## Alternatives

- `shellcheck-py` in the lock, skipped on ARM: contributors on ARM would not run one of the checks.
- `shellcheck-py` built from its source distribution on ARM: pip installs its build dependencies with no hash (T333), and the build downloads the binary outside the lock.
- Rewriting the shell scripts in Python: a larger change of its own, and the start hook stays a shell script.
- The ShellCheck that a system or a runner already has: versions differ by system, and nothing here pins them.
- Extracting the archive with `tarfile`'s or `zipfile`'s own extraction: it writes every member, and `tarfile`'s filter that refuses links and paths outside the folder exists only from Python 3.11.4.

## Consequences

- Tests, with no network, give the script a folder of planted archives in place of the release, and show it refusing a file whose hash differs and writing nothing, refusing an archive whose binary is missing or not a regular file, failing on a system that it does not name, naming a file and a hash for each supported system, and the check of R327 failing where `.tools/` holds no binary or one of another version (R327, R329, task 1.7). A test reads Renovate's rule for it.
- When the 2026-11-29 hashes were written, each matched the SHA-256 that `shellcheck-py` 0.11.0.1's `setup.cfg` gives for the same file, read that day. That source hashed the same files on GitHub, so it would show a file replaced after it read it, not one that was bad when published (T335).
- The daily check of Renovate's proposals (R263) reads PyPI's and npm's pins and not this one, so a stop of Renovate's proposals for ShellCheck alone is not seen by it.
- A directive in a script turns a warning off only by its code, with its reason beside it, and never every warning or a range of them, whether on a line of its own or beside code, where ShellCheck 0.11.0 also reads one, after the word that opens a block or straight after a semicolon, an ampersand, `(`, `$(` or a case pattern's `)`, which a test holds by reading a directive wherever `#` and `shellcheck` begin one on a line, each of them, beside the check that neither a configuration file nor the environment turns one off (T337).
- `CLAUDE.md`'s rule of DR-330 names this script as the one way to install ShellCheck, and where it fails, an agent stops and tells the owner (T334).
- That Windows 11 on ARM runs the x86-64 binary rests on Windows' emulation, which no test here can reach (A31).

## Scope

This covers how ShellCheck is installed. That every shell script passes it is R327, and how the Python tools are installed is DR-328 (The development lock is written for every supported Python and every system).

## What reversing it would change

How hard it is to reverse: reversible. R327's scenarios, task 1.7, `scripts/install_shellcheck.py` and its tests, `renovate.json`'s rule for it, `.gitignore`, the install steps in CI, in `.claude/hooks/session-start.sh` and in the README's and `CONTRIBUTING.md`'s setups, and `CLAUDE.md`'s rule would change, and T335's answer with them.
