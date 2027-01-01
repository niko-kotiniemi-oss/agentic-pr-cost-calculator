# DR-400: An empty value of a call's usage is none, but for the tokens that every call has

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R5, R41, R361
- **Threats:** T6, T39
- **Replaces:** none
- **Closed by:** none

## Context

The provider's reference lets several fields of a call's usage be `null`: the cache-read tokens, the cache-write tokens, the block that splits these, the block of server-side requests, the service tier, the speed and the inference region (A2, A36). The specs said only that a count is a whole number, so that a `null` refused the call, and nothing said what an empty block or attribute means (issue 162). The owner picked on 2027-01-01 that an empty count is read as 0, and an empty detail, such as the speed, as not given, while the input and the output tokens stay strict, because the reference never gives those as empty in a finished answer.

## Decision

A `null` for the cache-read tokens, the cache-write tokens, either of the two parts of the cache-write tokens, or the requests of a server-side tool, counts as zero. One for a block of these, the service tier, the speed or the inference region counts as a value that the source does not give. One for a field that the step knows and does not read counts nothing. One for the input or the output tokens is refused, since a finished answer always has both.

Each `null` is taken so before any other rule looks at the value. So two lines of one call that differ only in `null`, `0` and a field left out give the same usage, and a total of `null` beside a part of 300 disagrees with it, which refuses the call as any such disagreement does.

What the three kinds of value count as is the owner's pick. That the parts of a count and the requests of a tool are taken as the totals are, and that each `null` is taken before any other rule, are the change's.

## Alternatives

- Refusing each call with a `null`: an ordinary call that wrote nothing to the cache would be left out of the cost.
- Taking every `null` for zero: an empty count of output tokens would hide that the line is not what capture takes it for.
- Counting such a call as one with an unknown field: its usage is known, and the comment would warn of nothing.

## Consequences

- The reference gives `null` for the totals, the blocks and the attributes. It does not for the two parts and for the requests of a server-side tool, which are taken in the same way so that one rule holds for every count that a call can lack.
- The ledger never holds `null`: a count that the call has none of is `0`, and a field that the source does not give is left out.
- DR-044 (Everything that crosses into the tool is untrusted) holds as it stands: a value of any other form is refused.

## Scope

This covers `null` in a call's usage. A usage that is no object is refused by R5, and a field that the step does not know is DR-135 (A call with an unknown usage field is counted from the fields capture knows), whatever it holds.

## What reversing it would change

How hard it is to reverse: reversible. R361 in `usage-capture` would go with its scenarios, with what T6 says of it and the samples of empty values.
