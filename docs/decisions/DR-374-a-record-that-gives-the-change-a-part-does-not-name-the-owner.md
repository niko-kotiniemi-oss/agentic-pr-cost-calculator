# DR-374: A record that gives the change a part does not name the owner as its decider

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-30 and 2026-12-31
- **Requirements:** R124
- **Threats:** T72
- **Replaces:** none
- **Closed by:** none

## Context

A record's decider is the owner, the change, or the change as the owner asked, and the owner is named only for what the owner stated or picked (DR-151). DR-151 does not say who decides a record that holds a part of each: what the owner picked, and what the change added to it. The four full reviews of pull request 142 raised it (issue 148), and the owner answered it on 2026-12-30, as the Decision gives it. No record held that answer, and DR-361, which the default branch holds, names the owner while its text says that one part is the change's own reading. No machine can tell who decided, but one can tell a record whose text differs from its field.

## Decision

A record that holds a part of each names the change, as the owner asked, with the dates, and its text says what the owner asked for or picked and which part is the change's. From this record on, a test fails a record whose decider is the owner alone and whose text says that something is, are, was or were "the change's". Where the owner has to be the decider, as of a record that accepts a high risk (R249), the change's part goes into a record of its own.

The owner chose on 2026-12-30 that such a record names the change and says what the owner asked for or picked, and on 2026-12-31, from the look back at pull request 142, to have such a test built. That the text also says which part is the change's, the record of its own where the owner has to be the decider, the words that the test goes by and the number that it starts from are the change's.

## Alternatives

- A list of exceptions with DR-361 on it, to which a pull request could add its own record.
- A record that closes DR-361 for its decider alone, which would restate all of it and change nothing that it decides.
- The reviewer's question on each record's decider alone, as before.

## Consequences

- DR-151 still holds, and this record adds to it. A record from before this one is not read: the default branch holds it, so it changes only by being closed, and DR-361 stays as it is.
- The test compares a record's field with the record's own text, which is the ground that DR-251 asks for, with a defect that reached the default branch, in DR-361, and a threat whose risk is 4 (T72).
- A record that says nothing of the change's part, or says it in other words, passes, so the brief's question on each new record's decider stays (R343).
- The test reads the words and not their sense, so a record that the owner alone decided fails too where it says that no part is the change's, or says "the change's" of something else, as in "the option was the change's proposal". Its writer says that in other words, as the failure tells, and leaves the field as it is.
- The failure asks the writer of any other to keep the sentence and mend the field, since the sentence tells the owner which part to look at, or, where the owner has to be the decider, to give that part a record of its own.
- `docs/CLAUDE.md` says who decides where the owner asked for an outcome and the change chose how, and does not yet speak of a record that holds a part of each. A change to that file, which steers, is reviewed in full (DR-364), so that line waits for one (issue 149). The root `CLAUDE.md` has the owner named only for what the owner stated or picked.

## Scope

This covers a record that holds a part of the owner's and a part of the change's. The three forms of a decider are DR-151 (A record's decider takes one of three forms).

## What reversing it would change

How hard it is to reverse: reversible. R124's scenario "A record that names the owner and gives a part to the change fails CI", its test, T72's answer and design decision 13 would change.
