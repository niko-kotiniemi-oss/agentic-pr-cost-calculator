# DR-389: The owner accepts that model calls which Claude Code leaves out of the transcript are not in the figure

- **Type:** scope
- **Boundary:** outgoing
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2027-01-01
- **Requirements:** R94, R249
- **Threats:** T40
- **Replaces:** none
- **Closed by:** none

## Context

Capture reads a session's calls from the transcripts that Claude Code writes. T40 was rated 4 while it was taken that only the calls of Claude Code's own tools, such as WebFetch, can be missing there. Claude Code's documentation, read on 2027-01-01, names more calls outside the conversation: the requests of auto mode's safety checks, which it says are not in the transcript, and those for the summary of a long conversation and for a mod, of which it does not say whether the transcript holds them (A38). The implementation-stage review found more kinds in that documentation, of which it says no more: calls for Claude Code's own features, such as a session's title, a recap, a suggested prompt, a side question, a subagent's progress summary and the check of a goal. Auto mode is in ordinary use, so the threat is likely and its risk is 6, which needs a further answer or the owner's acceptance (R249).

The owner was asked on a card of 2027-01-01: "Accept that some of Claude Code's own model calls stay out of the cost figure?" The choice was "Accept it, and name the kinds", whose line said: "The high risk T40 is recorded as accepted by you. Each comment says which kinds of calls are not counted, such as auto mode's own safety checks, but not how many." The card gave as its reason that Claude Code does not write these calls to the session's record, so that the tool can only say that they are missing, and that measuring them would be a feature of its own.

## Decision

The owner accepts T40's high risk. Each comment names kinds of calls that it does not count, as examples, since Claude Code can add one, and gives no number of them (R94).

T40 cites this record in its Acceptance and its Held by.

## Alternatives

- Look for a way to measure them, as a backlog item, which the card offered: Claude Code can send its usage by source to a monitoring system, which each person would have to set up. It was not tried.

## Consequences

- T40 carries an acceptance that cites this record, so the check of R249 passes it.
- The figure of a pull request whose session used such calls is lower than what the session used, and the comment says so without saying by how much.
- DR-172's line on the calls for Claude Code's own tools holds for every kind of call that the transcript does not hold: they are left out, and the comment and the README say so.

## Scope

This covers the calls that the transcripts do not hold. A call that a transcript holds with a usage field that capture does not know is DR-135 (A call with an unknown usage field is counted from the fields capture knows).

## What reversing it would change

How hard it is to reverse: reversible. A record that closes this one would take back the acceptance, and T40 would need a further answer, such as another source of usage than the transcript.
