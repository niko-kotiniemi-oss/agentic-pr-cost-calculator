# DR-403: A line is read however deep its values nest, where the Python that runs the step reads it

- **Type:** technical
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R355, R358
- **Threats:** T42
- **Replaces:** none
- **Closed by:** none

## Context

A line that Python's JSON reader refuses counts as a refused call (DR-392). How deep a value may nest before the reader refuses it differs between releases of Python: 3.11 to 3.13 refuse a value of 100000 nested lists, and the 3.15 that CI runs reads it. From 3.14 on, it also rests on the size of the stack that the system gives (A52). Nothing said what the step does with an object that it has read and that nests deeply, and a step that walked one by recursion would stop there at every run (issue 164). The owner picked on 2027-01-01 that such a line is read where Python can, and counted as refused where it can't.

## Decision

The step reads each line that the JSON reader of the Python that runs it reads, as it reads any other, and no value's depth stops a run. So it never walks a value of a line by recursion, and it looks only at the fields that it uses. A line that the reader refuses counts as DR-392 says.

Which lines are read is the owner's pick. That the step walks no value by recursion is the change's.

## Alternatives

- A depth of the tool's own, above which every release of Python refuses a line: the same figure on every machine, for a second reader of the line to find the depth before the first one reads it.
- Refusing every line that nests deeply: a call whose tool input is deep, which costs as much as any other, would be left out.

## Consequences

- The same transcript can give one call more on one machine than on another, where the two run different releases of Python or, from 3.14 on, give it stacks of different sizes. The refused call is counted, so the comment says that one may be missing.
- A test that plants a deep value has to say what each release of Python does with it. In a trial on 2027-01-01, 3.12 and 3.13 read one of 5000 lists, and 3.11 refused it. On 3.11 the depth that the reader takes also falls as the stack of the code that calls it grows, so the same line can be read in one place of the step and refused in another: the step reads each line in one place.

## Scope

This covers how deep a value of a transcript's line may nest. A ledger line's depth is fixed at one object (R35), and the configuration's is its reader's (R92).

## What reversing it would change

How hard it is to reverse: reversible. R358 in `usage-capture` would go with its scenarios, and the samples of a line that nests deeply.
