# DR-328: The development lock is written for every supported Python and every system

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R324
- **Threats:** T66, T329, T332, T333, T336, T338, T339
- **Replaces:** none
- **Closed by:** none

## Context

DR-126 locks every development dependency with hashes and installs only what the lock holds, with pip's `--require-hashes`. pip refuses, under that option, any package that the lock does not list. pip-tools writes a lock for the Python and the system that it runs on: measured on 2026-11-29, its lock written on Python 3.11 on Linux leaves out `colorama`, which pytest needs on Windows alone, so a contributor on Windows could not install it, while the project supports Linux, macOS and Windows (the owner, 2026-11-21). `uv pip compile --universal` writes one lock whose lines carry their Python and system markers, and Renovate's `pip-compile` manager updates a lock that either tool wrote.

## Decision

`requirements-dev.in` names the Python development tools, each at an exact version, `uv` among them, and `requirements-dev.txt` is the lock that `uv pip compile --universal --generate-hashes --exclude-newer=P14D --python-version=3.11` writes from it, for every Python from the oldest supported and every system, with only releases at least 14 days old but the tools'. The command exempts each tool from that bound with `--exclude-newer-package=<tool>=false`, so that Renovate's update of a tool for a vulnerability's fix, which it proposes at once, can be written into the lock, while each tool's other updates wait Renovate's 14 days, but for one that the owner chooses to take before then, as `pyyaml` 6.0.4 on 2026-11-30 (T332), and every package that the tools bring waits the bound, unless an exemption is written in the header for its fix; the owner chose on 2026-11-29 to exempt the tools (T339). `pyproject.toml` gives uv `no-build = true` in `[tool.uv.pip]`, which uv reads wherever it runs in this folder, so that writing the lock runs no package's build code (T338). CI, the cloud sessions' start hook and the setups that the README and `CONTRIBUTING.md` give install the lock with pip, `--require-hashes` and `--only-binary :all:`, so that no source distribution is built and no build dependency is fetched without its hash, and uv is needed only to write the lock again. Renovate writes the lock again through its `pip-compile` manager, whose file patterns name the lock alone, with the plain `pip_requirements` manager off, as Renovate's documentation advises, since the `pip-compile` manager reads the source file itself.

## Alternatives

- pip-tools, written in Python: its lock holds only the packages of the Python and the system that wrote it.
- One lock per Python and system: several files that each update must change together, for no gain over markers in one.
- pip's own lock file format: pip cannot yet install from it with hashes required.
- `--only-binary :all:` in the lock's header: Renovate's source, read on 2026-11-29, refuses a `uv` option that it does not list, and does not list that one, so the lock could not be updated.
- No bound on the age of the packages that the tools bring: Renovate's wait would hold the tools named in `requirements-dev.in` and not the packages that an update brings with them.
- A check in CI that reads each new package's publication time from the Python Package Index: a step with network and code of its own, where uv's own option bounds the resolution.
- The bound for the tools too: Renovate's update of a tool for a vulnerability's fix, which it proposes at once, could not be written into the lock for 14 days (T339).
- An exemption for every package of the lock: the bound would hold nothing back.
- uv building a package to read what it needs: its build code would run with the account of whoever writes the lock (T338).
- `--no-build` in the lock's header, where it would show: Renovate's source, read on 2026-11-29, does not list that option either, so the lock could not be updated.

## Consequences

- Tests hold the lock's form, its header's command and Renovate's settings for it, and an install from a local folder, with no network, is shown to fail on a wrong hash, on an unlisted package and on a package offered only as its source (R324, task 1.8).
- ShellCheck is not in the lock: `shellcheck-py` has no wheel for Linux or Windows on ARM, so ShellCheck comes from its own release (DR-331), and every package that the lock holds has a wheel for Linux and macOS on x86-64 and on ARM and for Windows on x86-64, or one for every system, read on PyPI on 2026-11-29; on Windows on ARM, `pyyaml` has wheels from Python 3.12 alone, so the tools install there on 3.12 and later.
- `pyyaml` 6.0.3 has no wheel for Python 3.15, read on PyPI on 2026-11-29, so the install on CI's newest Python fails with it rather than building. 6.0.4, which has, was published on 2026-11-20, and Renovate would propose it from 2026-12-04; the owner chose on 2026-11-30 to raise `pyyaml` to it by hand in this change, before those 14 days, so that the lock installs on that Python (T332).
- Whoever writes the lock again by hand runs the `uv` that the lock holds; contributors and CI need nothing but pip.
- uv also reads settings that the header does not show, from a `[tool.uv]` table of `pyproject.toml`, a `uv.toml` and its variables, so a test fails on each of them where the repository holds it, but `[tool.uv.pip]` with `no-build = true` and `require-hashes = true` alone, and on uv's note in the lock of a package that a setting left out (T336).
- A package that the tools bring waits for its fix until an exemption is written for it in the header, which the test of the lock's form lets through only for a package that the lock holds; an exemption left there after its fix has aged lets that package's later releases in with no wait, which only the review of the header's diff sees (T339). Tests show the locked uv, with no network, holding back a planted new release but those that the command exempts, running a planted package's build code where no setting stops it, and building nothing under the repository's settings. A flag that uv leaves out of the header, such as `--find-links`, and a writer's own settings show only in the lock's diff.
- Renovate's `uv` must read `P14D` as fourteen days; an update of the lock fails, rather than passing a newer package, where it does not.
- The daily check of Renovate's proposals reads the tools from `requirements-dev.in` (R263).
- The JSON Schema validator that task 1.2 checks the schemas with joins the lock in that task's pull request, under this record.
- T66's answer is held by this record and R324 beside DR-126.

## Scope

This covers how the lock of DR-126 is written and kept. Which tools it holds is the design's decision 2, and when Renovate proposes their updates is DR-028 (Renovate waits 14 days, and proposes vulnerability fixes at once).

## What reversing it would change

How hard it is to reverse: reversible. R324 in `project-standards` and its scenarios would change, and so would task 1.8, `requirements-dev.in`, `requirements-dev.txt`, `renovate.json`'s rules for them and the install steps in CI and in `.claude/hooks/session-start.sh`. The development tools are not part of the public surface, so the change would not be a breaking one for adopters.
