# DR-333: The owner accepts the high risk that an agent installs a development tool around the lock

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-11-30
- **Requirements:** R249
- **Threats:** T334
- **Replaces:** none
- **Closed by:** none

## Context

The threat review that rated the first build pull request's later commits again before the merge, in a context apart from the builder's, rated T334's likelihood at 2. A cloud thread of a project, and a cloud session with several repositories, apply none of the variables of this repository's settings (A61), and the session that built those commits held two repositories, with none of the settings' variables and no `.venv/bin` on its `PATH`. Such a session is ordinary use, and there only the rule of the root answers an install by name. At likelihood 2, T334's risk with its answer in place is 6, which is high, so DR-255 asks for a further answer or the owner's acceptance. Three options were put to the owner on 2026-11-30: accept it as a high risk, add pip's variables to the cloud environment first and have T334 rated again, or keep it at medium. The owner chose on 2026-11-30 to accept it.

## Decision

The owner accepts T334's high risk. It rests on how the owner works, in a project's cloud threads, which apply neither the variables of this repository's settings nor its start hook (A61): there, an install by name rests on agents following the root, which says to install a development tool only from the lock, or ShellCheck by its script (DR-330).

T334 cites this record in its Acceptance and its Held by.

## Alternatives

- Pip's variables in the owner's cloud environment first, and T334 rated again: the owner chose on 2026-11-29 that the environment gives them, which a session cannot set. They would reach pip, and `pipx` where it installs by pip, but not uv, `uvx` or `pipx` where it installs by uv, npm or a system's package manager, so a new rating could stay high.
- Keep T334 at medium: the review rated it from the session that built the commits, which is the case that T334 describes, so a rating at likelihood 1 would understate it.

## Consequences

- T334 is rated at impact 3, likelihood 2 and risk 6, raw 3, 3 and 9, and carries an acceptance that cites this record, so the check of R249 passes it.
- The changelog entry of each release names T334 while this acceptance stands (R251).
- Pip's variables in the owner's cloud environment, with a new rating apart from the builder's, could give T334 the further answer that a record closing this one cites.

## Scope

This covers T334 alone. The high risks of DR-257 and DR-266 stay as those records give them, and what a high or critical risk needs is DR-255.

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and the check of R249 would fail on T334 until it had a further answer.
