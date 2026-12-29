# DR-361: The check of a pull request's text is for a link that a tool adds in one piece, not for one split on purpose

- **Type:** security and privacy
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-29
- **Requirements:** R33
- **Threats:** T65
- **Replaces:** none
- **Closed by:** none

## Context

T65 is about tooling that puts a link to a session, project or thread into a pull request's public text. The check that answers it (DR-357) reads the text as written and near to how a page shows it. On pull request 140, five rounds of review in a row found one more way to split such a link so that a page still shows it whole and the check passes it, and each was answered with one more spelling. A trial of links split at random by HTML on 2026-12-29 still found some that pass, and one of links split by Markdown's signs too. Each needs a person or an agent that splits the link on purpose, who could as well write its identifier in words.

## Decision

The check fails on a private reference in one piece, as written or in the spellings that R33's scenarios give, which stay. It gains no more spellings of a reference that someone splits on purpose, and a review that finds one has found no gap. The owner chose this on 2026-12-29, from the look back at pull request 140.

## Alternatives

- One more spelling for each that a review finds, which had no end over five rounds.
- A reader of Markdown and HTML in the check, which the standard library lacks, and which the base commit's job would have to install.

## Consequences

- R33 says that a reference fails as written or spelt as its scenarios give, in place of as a page shows it, and T65's residual says what can pass.
- A tool that began to add its link in pieces would pass the check until its form is added, which is a change of its own.

## Scope

This covers how far the check of a pull request's title, body and branch name goes. Where it runs, and from whose copy, is DR-357 (The base commit's own copy checks a pull request's title, body and branch name, for a pull request to any branch), and the patterns are DR-069 (The public repository holds no private data).

## What reversing it would change

How hard it is to reverse: reversible. R33's requirement and its scenario on spellings, T65's residual and `as_shown` in `scripts/private_references.py` would change.
