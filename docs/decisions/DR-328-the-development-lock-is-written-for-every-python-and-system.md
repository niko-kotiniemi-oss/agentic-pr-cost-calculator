# DR-328: The development lock is written for every supported Python and every system

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R324
- **Threats:** T329
- **Replaces:** none
- **Closed by:** none

## Context

DR-126 locks every development dependency with hashes and installs only what the lock holds, with pip's `--require-hashes`. pip refuses, under that option, any package that the lock does not list. pip-tools writes a lock for the Python and the system that it runs on: measured on 2026-11-29, its lock written on Python 3.11 on Linux leaves out `colorama`, which pytest needs on Windows alone, so a contributor on Windows could not install it, while the project supports Linux, macOS and Windows (the owner, 2026-11-21). `uv pip compile --universal` writes one lock whose lines carry their Python and system markers, and Renovate's `pip-compile` manager updates a lock that either tool wrote.

## Decision

`requirements-dev.in` names the development tools, each at an exact version, and `requirements-dev.txt` is the lock that `uv pip compile --universal --generate-hashes --python-version 3.11` writes from it, for every Python from the oldest supported and every system. CI and the cloud sessions' start hook install the lock with pip and `--require-hashes`, so uv is needed only to write the lock again. Renovate updates the lock through its `pip-compile` manager, and reads `requirements-dev.in` alone with its plain requirements manager.

## Alternatives

- pip-tools, written in Python: its lock holds only the packages of the Python and the system that wrote it.
- One lock per Python and system: several files that each update must change together, for no gain over markers in one.
- pip's own lock file format: pip cannot yet install from it with hashes required.

## Consequences

- Tests hold the lock's form (R324), and an install from a local folder, with no network, is shown to fail on a wrong hash and on an unlisted package (task 1.8).
- Whoever writes the lock again by hand needs uv; contributors and CI do not.
- The JSON Schema validator that task 1.2 checks the schemas with joins the lock in that task's pull request, under this record.

## Scope

This covers how the lock of DR-126 is written and kept. Which tools it holds is the design's decision 2, and when Renovate proposes their updates is DR-028 (Renovate waits 14 days, and proposes vulnerability fixes at once).

## What reversing it would change

How hard it is to reverse: reversible. R324 in `project-standards` and its scenarios would change, and so would task 1.8, `requirements-dev.in`, `requirements-dev.txt`, `renovate.json`'s rules for them and the install steps in CI and in `.claude/hooks/session-start.sh`. The development tools are not part of the public surface, so the change would not be a breaking one for adopters.
