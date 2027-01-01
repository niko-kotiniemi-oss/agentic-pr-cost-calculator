# DR-399: An agent gets the try's Python only by its script, and stops where the script fails

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R356
- **Threats:** T334, T422, T425
- **Replaces:** none
- **Closed by:** none

## Context

`CLAUDE.md` asks for the try before a push (DR-396), and the try needs a second Python, which the lock does not install. Where the script cannot get it, as where the lock's uv is missing, a download is cut off, a hash differs or the system is one that the script names no file for, an agent that means to meet the rule can get a Python another way: by `uv python install` with no hash of ours, by a system's package manager, or by a download by hand, each with the owner's credentials. None of these is refused by pip's variables or uv's setting of DR-330, and a project's cloud thread applies neither (A61). The design's review at boundary 9 found that the root's stop-and-tell covered only a failed install of the start hook.

## Decision

`CLAUDE.md`'s line on installing development tools also names the try's Python, got only by `scripts/try_as_ci.py`, and asks, where that script or the start hook's install fails, to stop and tell the owner rather than install another way. Where the script cannot get its Python, it runs no test, says that no newer Python was tried and that no Python and no uv is to be got another way, such as by `uv python install` or `pip install uv`, and ends with a status of its own. It finds the lock's uv beside the Python that runs it, in the clone's virtual environment or on `PATH`, so that a session set up as the README says meets the refusal only where something is amiss. The review's index says where no newer Python was tried.

This adds to DR-330 (An agent installs a development tool only from the lock), which still gives the lock, pip's variables, uv's setting and the rule for every other tool. The design that the owner approved on 2027-01-01 had this record close DR-330 and restate what still holds; the build adds to it instead, since all that DR-330 decided still holds. What of DR-330 no longer describes `CLAUDE.md` is its account of the root's line, which now also names the try's Python and a script that fails.

## Alternatives

- The rule in `CLAUDE.md` alone: an agent that reads the script's refusal alone, as it runs it, would not find it there.
- The script's refusal alone: a session that never runs the script, or reads the rule first, would not see it.
- A check that refuses any other Python: a project's cloud thread runs no hook of this repository (A61), so nothing there could refuse it.

## Consequences

- A test holds the end of the script's refusal, word for word, in each way that it cannot get its Python, and the whole of it where no uv of the lock's is found (R356).
- An agent that gets a Python another way is held by the rule and the refusal alone, which T425 rates high and DR-400 accepts.
- T334's answer names the try's Python beside ShellCheck's script.

## Scope

This covers what an agent does where the try's Python cannot be had. Where that Python comes from is DR-395 (The Python of the try before a push comes through the lock's uv, from a list of files and hashes that the script gives), and the owner's acceptance of what remains is DR-400 (The owner accepts the high risk that an agent gets the try's Python another way).

## What reversing it would change

How hard it is to reverse: reversible. The words of `CLAUDE.md`'s line on the try's Python and the script's refusal would go, with what T334 and T425 say of them.
