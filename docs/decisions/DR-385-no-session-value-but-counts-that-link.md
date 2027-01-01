# DR-385: An entry records no session value, and its counts still tell one session's calls from another's

- **Type:** security and privacy
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R2, R4, R159
- **Threats:** T4, T413
- **Replaces:** DR-053
- **Closed by:** none

## Context

A transcript carries session ids and request ids, as well as the working directory, user names inside paths and the branch, and any of them in a public ledger would link it to a person or to a private session (T4). A call is told apart from every other by a SHA-256 hash of its message id (DR-033, DR-136), which keeps it from being recorded twice without any session value. DR-053 decided that an entry holds no session value, and said that nothing in the ledger lets a reader split the cost by session. The security review of the ledger's first format showed that this does not hold. With prompt caching, a call mostly reads from the cache what the call before it read and wrote, so the counts of one session's calls add up from one to the next. In a trial of 2026-12-31 on 36 made-up entries, of three sessions of 12 calls with one pause in each that outlasted the cache, sorted by their hashes, following those sums linked 30 entries to the one before and none wrongly. The program of that trial is not kept: how many entries link depends on how they were made up, and the decision rests on that they do.

## Decision

An entry holds no session value, such as the session's identifier. Each entry keeps its own exact counts, and the ledger format's page and the feature pages of the ledger and of the opt-in say that those counts tell one session's calls from another's and show their order, as the README will once task 4.4 writes its section on the opt-in.

## Alternatives

- Counts rounded, or a call's cached tokens left out: the cost would no longer follow from the ledger, the price table and the jobs API (R20).
- One line for each commit, with the sums of its calls: a call that two branches hold could not be told from another, so that it would be counted twice (R59), and calls of different days or attributes could not be priced apart.
- The entries of a file sorted by their hashes: that hides the order of the lines, not the sums, which give the order back.
- DR-053 left as it is: a person who reads it would opt in on a promise that the format does not keep.

## Consequences

- Whoever holds the original message ids, such as the session's owner, can still match them to entries through the hash that DR-136 keeps, which T4's residual accepts, since that is the person the data came from.
- The comment gives the cost by model, by token type and by activity type (R20), and none by session. Someone who reads the ledger files can work one out for each group of calls that the counts link, with no name for the session.
- R2 and R4 stand as they were, T4 names this record in place of DR-053, and R159 gains what the pages say of the counts. DR-045, DR-052, DR-136, DR-138 and DR-173 name DR-053 for its decision, which this record restates, so nothing in them changes.

## Scope

This covers whether an entry keeps a session value, and what is said of the counts that link a session's calls. The store keeps each staged file's session id and transcript path, but it stays in the git directory and is never committed (DR-011). Whether the main agent or a subagent made an entry's call is DR-138 (An entry records whether the main agent or a subagent made its call), the rest of an entry's contents is DR-045 (Ledger entries hold counts, never content), its time is DR-052 (An entry records the UTC day of a call, not its time), and how calls are told apart, by a hash of their message ids, is DR-033 (A call is identified by its message id) and DR-136 (Only a hash of a call's message id is kept).

## What reversing it would change

How hard it is to reverse: reversible with work. R2 in `usage-capture`, whose list of what an entry holds has no session value, and R4 in `ledger`, which names the session identifier among what an entry never holds, would change, and so would the ledger format, T4's and T413's answers, the design's decision 1, `docs/how-it-works.md`, the `ledger` and `usage-capture` feature pages, and `SECURITY.md`, which says that the tool never records any session identifier. The ledger format is part of the public surface, so the change would be a breaking one for adopters (DR-096).
