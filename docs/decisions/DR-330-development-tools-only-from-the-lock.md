# DR-330: An agent installs a development tool only from the lock

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R324
- **Threats:** T333, T334
- **Replaces:** none
- **Closed by:** none

## Context

The cloud sessions' start hook installs the development tools from the lock (DR-126, DR-328). When that install fails, from a timeout, a missing wheel or a hash that no longer matches, the session starts anyway, with a tool missing, while `CLAUDE.md` asks that `pytest`, `ruff` and `mypy` pass before work is called complete. An agent that meets a missing tool tends to install it, and an install by name fetches the newest release and its dependencies, with no hash and outside Renovate's wait, and runs them with the owner's credentials (T66).

## Decision

Claude Code's settings here give every process `PIP_REQUIRE_HASHES=1` and `PIP_ONLY_BINARY=:all:`, so that pip refuses any install in a session that gives no hash or would build a source distribution, and `CLAUDE.md` says to install a development tool only from the lock, or ShellCheck by the script of DR-331, and, where the start hook's install fails, to stop and tell the owner.

## Alternatives

- The rule in `CLAUDE.md` alone: it rests on the agent following it, while pip's variables refuse the install whatever the agent does.
- The variables written by the start hook into the session's environment file: they reach only cloud sessions, and only once the hook has run that far.

## Consequences

- A test fails where the settings do not give both variables (R324).
- Claude Code gives the agent a start hook's output only where the hook exits 0, so the start hook exits 0 and gives, as JSON for the agent and the person alike, a message that names each install that failed and says to stop and tell the owner rather than install another way; its steps write to the error output (T334).
- In a cloud thread of a project, neither the settings' variables nor the start hook apply (A61), so there an agent installs the lock by the setups that the README and `CONTRIBUTING.md` give, and only the rule in `CLAUDE.md` holds it to them (T66, T334).
- An installer that does not read pip's variables, such as `uv pip` or `pipx`, is not stopped by them, and only the rule in `CLAUDE.md` holds it (T334).

## Scope

This covers what an agent session installs. How the lock is written and installed is DR-328 (The development lock is written for every supported Python and every system).

## What reversing it would change

How hard it is to reverse: reversible. The scenario of R324 on a session's own install, the `env` of `.claude/settings.json`, its test and the line in `CLAUDE.md` would change, and T334's answer with them.
