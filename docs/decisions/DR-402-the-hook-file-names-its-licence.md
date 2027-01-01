# DR-402: The hook file names its licence in the lines after its first

- **Type:** process
- **Boundary:** outgoing
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** R28, R366
- **Threats:** T427
- **Replaces:** none
- **Closed by:** none

## Context

The tool is under the Fair Core License, with MIT as its future licence (DR-242). Its clause on redistribution asks whoever passes a copy on to include the terms or a link to them, and to remove no copyright notice. Adopters copy the hook file alone into their repositories (DR-022), many of them public, and the file said nothing of its licence (issue 34). The owner picked on 2027-01-01 to put the licence's ID and a link at the top of the file, held by a test, with the same ID in the plugin and the bill of materials.

## Decision

The lines right after the hook file's first line, which names its release, give `SPDX-License-Identifier:` with the licence expression that `pyproject.toml` declares, and the address of `LICENSE` in this repository at that release's tag. The plugin runs the same file, so it carries them too. The plugin's manifest and the bill of materials give the same expression. A test holds the hook file's lines to `pyproject.toml` on every pull request.

That is the owner's pick. That the link leads to the release's tag, and the form of the two lines, are the change's.

## Alternatives

- The whole text of the licence in the file: it is longer than a reader of a hook wants, and a hook file's every byte is read at each run.
- A second file to copy beside the hook: one more thing for an adopter to forget, and the hook is one file by design (DR-022).
- A link to the licence on the default branch: a copy would then point at whatever the licence has become since.
- A sentence in the README alone: the copy in an adopter's repository does not carry it.

## Consequences

- `LicenseRef-FCL-1.0-MIT` is an expression in SPDX's form and names no licence of SPDX's list, so a tool that reads it finds the terms by the link.
- The link names the repository, so after a rename it leads elsewhere once someone else takes the old name, as the README warns of `origin`.
- The line with the copyright notice stays in `LICENSE`, to which the file links. Whether two lines satisfy the clause in law is a question for the lawyer's review that the owner put off until before charging money.
- R28's scenario asks for the licence, and leaves its form to R366, where DR-242 had the scenario give it by its short name. The rest of DR-242 holds as it stands, and so do DR-097 and DR-022.

## Scope

This covers what the hook file, the plugin's manifest and the bill of materials say of the tool's licence. Which licence it is, is DR-242 (The licence is the Fair Core License, with MIT as its future licence).

## What reversing it would change

How hard it is to reverse: reversible. R366 in `releases-and-compatibility` would go with its scenarios, with T427 and the words of tasks 2.3, 2.6 and 6.2.
