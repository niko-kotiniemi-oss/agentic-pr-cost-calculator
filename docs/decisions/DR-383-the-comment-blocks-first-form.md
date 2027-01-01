# DR-383: The comment block's first form holds the comment's warnings, and rates with their unit

- **Type:** technical
- **Boundary:** outgoing
- **Reversibility:** reversible with work
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`
- **Requirements:** R14, R122, R283, R285, R347
- **Threats:** T291, T299, T304, T305, T408, T412
- **Replaces:** none
- **Closed by:** none

## Context

The comment ends with a block that a program can read, published with a schema (DR-296). The specs name what it holds and leave its fields to its page. The threat review of 2026-12-31 found that a program which reads the figures alone takes a lower bound for a cost, since the block held no warning; that a rate with no unit, or taken before a region's multiplier, is not the rate that priced the tokens; and that one line for each rate would let the comment grow past the length that GitHub takes, since a price change, a fast speed and a region each add one.

## Decision

Form 1 is as `docs/comment-block.md` gives it, with its schema in `docs/schemas/comment-block-1.json`. The block holds each figure, count and warning that the comment shows. A cost is a decimal text with four decimals and a flag for one under the smallest amount, or a range of two. A rate is the exact price of one unit after every modifier, beside the unit, with up to nine digits before the point and 12 after it, and the checks fail on a price table with a rate that needs more, so that no table gives a block that its schema refuses. A cost has room for the largest ledger files at the highest such rate. A token type whose tokens were priced at several rates shows its lowest and its highest rate, in the comment and in the block, and calls from before their model's first price are named with their earliest and latest day. The calls that the cost leaves out have one row for each reason, with each unpriced value of an attribute once, an activity type whose calls have no price has `null` for its cost as a model has, and the calls whose provider the price table gave have a row of their own beside those that name it. The report writes the block on one line. The comment's first line is the report's marker, and a program that finds two comments with that line from the report's account reads neither, whatever their blocks hold.

## Alternatives

- One line for each rate: exact, but with no bound on the comment's length that the price table alone gives (R293).
- An average rate: a figure that no price table holds.
- A rate rounded where it has too many digits: the block would then give another rate than the one that priced the tokens, with no sign of it.
- The warnings as the comment's own sentences: a program would have to read English, and each change of wording would change the block.
- The one comment of two whose block fits its form and the pull request: once a later release writes the block in another form, or someone edits the report's own, a copy is the only one that fits.
- A row for each set of attributes that has no price: the author of a pull request chooses how many sets its calls have, so the comment would grow with them (R293).
- The newest of two such comments: a copy that another workflow posts would be the newest (T305).

## Consequences

- A reader sees that a token type had more than one rate, and finds each in the ledger's days and attributes and in the price table.
- A program that reads the block can refuse a figure that the comment calls a lower bound.
- Where writing the comment shows that the form needs another field, task 4.6 changes form 1 with a record, as long as no release has written it.

## Scope

This covers the block's fields. That the comment holds a block, and what the block is for, is DR-296 (The comment holds its figures in a block that a program can read), and how costs are rounded is DR-295 (Costs show to the cent in the summary and to four decimals in the detail).

## What reversing it would change

How hard it is to reverse: reversible with work. R14, R283, R285 or R347, the page, the schema, the report and the golden set's comments would change. Once a release has written the form, a change is a new form, published beside this one (R122).
