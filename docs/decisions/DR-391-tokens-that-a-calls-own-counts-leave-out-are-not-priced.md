# DR-391: Tokens that a call's own counts leave out count as an unknown field, and are not priced

- **Type:** scope
- **Boundary:** incoming
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R43, R95, R354
- **Threats:** T39
- **Replaces:** none
- **Closed by:** none

## Context

A call's usage can hold `iterations`, a list of the steps that made it up, each with a type, a model and counts of its own. The counts at the top of the usage add up the steps of the call's own model that are a `message` or a `fallback_message`. They leave out three others, which are billed all the same: those of an advisor, which is another model that the call's model asks, those of a compaction, and those of a model that declined the call before another answered it (A2).

Capture reads the counts at the top. DR-135 settles what it does with a field that it does not know. These steps it can tell apart, so that record does not settle them: leaving them out is a choice.

## Decision

Capture takes no counts from `iterations`. A usage that holds a step which the call's own counts leave out counts as one with a field that capture does not know (R354). The call is recorded from its own counts, the ledger counts it (R43), and the comment says how many such calls there are and that the token cost may be low (R95).

## Alternatives

- Record each such step as an entry of its own, with its model and its counts, and price it. The figure would be truer where someone uses these features. It needs an entry that says which call it belongs to, a rule for a step that a later line repeats, and a model for a compaction's step, which by the documentation names none. All of it would be built on forms that only the provider's pages on features in beta give, and that no run here has shown in a transcript. The first real ledger files show at most how many calls held any field that capture does not know, which bounds how often such calls come.
- Read `iterations` as a known field and say nothing. A charge would be left out without a word, which is what T39 is about.
- A count of its own in the ledger, so that the comment can name the cause. The ledger's format and the comment would grow for a case that may never come up.

## Consequences

- The figure of a pull request whose session used an advisor or such a compaction, or a model that declined a call before another answered it, is lower than what was billed. The comment says that it may be low, not by how much or why.
- DR-135 (A call with an unknown usage field is counted from the fields capture knows) holds as it stands. Its first consequence, a charge left out while capture does not know a field, covers these steps too, which capture knows and leaves out.
- DR-389 is about calls that the transcript does not hold at all. These steps are in the transcript, so its acceptance does not cover them.

## Scope

This covers the steps in `iterations` that a call's own counts leave out. The other fields that capture knows and does not read repeat what the counts at the top hold, and add nothing to a cost (R354, A2).

## What reversing it would change

How hard it is to reverse: reversible with work. R354 and its scenario would change, and R2 and the ledger's format where such a step became an entry, with the price table's rules, T39's answer, the samples of task 1.1 and tasks 2.1 and 4.1. An entry's form is part of the public surface, so the change would be released as a new major version where an earlier report could not read it (DR-096).
