# DR-356: ruff refuses an import of the one module that Windows has and Python refuses to import there

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-28
- **Requirements:** R340
- **Threats:** T368
- **Replaces:** none
- **Closed by:** none

## Context

DR-353 has ruff refuse an import, at the top level of a file, of each module of the standard library that Windows lacks, since mypy passes the import, on which Python stops. A full review of pull request 128, once it was merged, found a module that Windows has and that stops Python there all the same: `asyncio.unix_events` raises an `ImportError` as it is loaded. mypy's list of types gives it there with one name, `AbstractChildWatcher`, so mypy passed the import and that name, and ruff passed both too.

## Decision

The list of ruff's rule `TID253` in `pyproject.toml` names `asyncio.unix_events` beside the modules that DR-353 gives, and the test of that list plants an import of it as it plants one of each other module.

## Alternatives

- DR-353 closed, and its list restated with this name in it: nothing that DR-353 says has changed, and its list is of the modules that Windows lacks.
- The import left for a run on Windows to find: none does until B-027 is built.

## Consequences

- DR-353 stays open, and this record adds one name to what ruff refuses. Where DR-353 has an `ignore` give its reason, no tool reads whether it does, so the review of a change does (R340).
- On 2026-12-28 a reading of the source of the standard library of Python 3.11, 3.12 and 3.13 found no other public module that stops as Windows loads it, whether by an error of its own or by an import at its top level of a module that Windows lacks. The reading saw neither a module written in C nor what a function does that a module calls as it is loaded.
- mypy names what a file uses of the module where ruff passes the import, as in a function or in a `try`, but for `AbstractChildWatcher` (T368).

## Scope

This covers one name in ruff's list. How the code is read as on Windows, and the other names in that list, are DR-353 (The code is read a second time as on Windows).

## What reversing it would change

How hard it is to reverse: reversible. The name would go from `pyproject.toml`, from the list in `tests/test_read_as_on_windows.py`, from the scenario of R340 that names it and from T368's residual.
