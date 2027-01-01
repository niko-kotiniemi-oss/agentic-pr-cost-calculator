# DR-395: The Python of the try before a push comes through the lock's uv, from a list of files and hashes that the script gives

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R356
- **Threats:** T66, T420, T421, T423, T424
- **Replaces:** none
- **Closed by:** none

## Context

Three kinds of failure passed every test in the session that built them and failed only in CI, where the job `python (3.x)` runs the newest Python in no virtual environment (issue 133 and its last comment). A try of a change on that Python before a push needs a second Python, and the session's start hook installs none. The design put three ways to the owner on 2027-01-01: a script of this repository's own that fetches python-build-standalone's file and checks its SHA-256, as `scripts/install_shellcheck.py` does for ShellCheck (DR-331); the lock's uv, which installs Pythons of that maker; or no second Python at all, with only what a stand-in can show. The owner chose the lock's uv. The rest of what follows is the change's: the run's own folder, the list of files and its hashes, the flags, settings and mirror that uv is given, where the script looks for uv, and the Renovate rule.

## Decision

`scripts/try_as_ci.py` has the uv that the lock pins install the Python release that the script names, into a temporary folder of the run's own, which it removes when the run ends, and never into uv's shared folder. It gives uv a list of the files, written by the script for the run, with each file's address on the maker's release and its SHA-256 as the maker's `SHA256SUMS` gives it, for Linux, macOS and Windows on x86-64 and on ARM, so that uv refuses a file whose hash differs: uv 0.14.0 unpacks the file into a temporary folder inside the run's own as it computes the hash, and removes what it unpacked where the hash differs. It gives uv the maker's release as its mirror, since uv otherwise fetches a file that its list names there from a mirror of uv's own maker's, at another host. It gives uv `--no-bin` and `--no-registry`, so that uv writes no link in the person's folders and no entry in Windows' registry, and it runs uv with none of uv's settings files or variables, and with a cache and a folder of data, where uv keeps what it knows of credentials, in the run's own folder. It takes the first uv of the lock's version beside the Python that runs it, in the clone's virtual environment or on `PATH`, since the lock installs uv beside its Python. On a system that the script names no file for, it fetches nothing.

A Renovate rule proposes the maker's newer builds after the wait of 14 days that every update has. Its pull request moves the build alone, and a test fails until the name of the build that the hashes are of is moved with it, which is written by hand beside the new files' hashes from the maker's list, in a diff that the owner reads.

## Alternatives

- A script of this repository's own that fetches the file, as ShellCheck's does: the same hash pinned here, but this repository would read the archive, whose members include links, and write it out, which uv already does.
- uv's own list of Pythons, with no list here: the pin would be uv's release, and uv checks a file's hash only where its list gives one, which for this file could not be seen.
- No second Python, with stand-ins for what it would show: a stand-in knows only the differences already found, and the newest Python's were found only in CI.

## Consequences

- A test plants a build and shows, with no network, that uv refuses it where its hash differs, that the folder is gone after each run, that nothing is written in the person's folders, and that uv's settings stay out of the run; another holds each address to the maker's file of the build, and a third fails until `HASHED`, the name of the build that the hashes were written for, is the build that the script names. It is written by hand beside the hashes, so it reminds whoever moves the build, and no test ties the hashes themselves to a build without the network (R356).
- The try needs the lock's uv, which the README's setup and CI's job install beside their Python. Where it is missing, or of another version, the script fetches nothing and says so (DR-399).
- The pinned release can fall behind CI's `3.x` until Renovate proposes the next build and its hashes are written (T424). The maker names each build by its date, so Renovate most likely reads each new one as a major update, which waits for the owner's approval on the dependency dashboard (DR-111).

## Scope

This covers where the try's Python comes from. What the try runs is DR-396 (A change's tests are tried before a push as CI's newest Python runs them), what an agent does where the script fails is DR-399 (An agent gets the try's Python only by its script, and stops where the script fails), and where ShellCheck comes from is DR-331 (ShellCheck comes from its own release, pinned by each system's hash).

## What reversing it would change

How hard it is to reverse: reversible. The script's list and its call of uv would give way to another way of getting the file, with its tests, and the Renovate rule would follow it.
