# DR-348: OpenSpec's configuration holds only what a test lists

- **Type:** security and privacy
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-25
- **Requirements:** R335
- **Threats:** T265, T352
- **Replaces:** none
- **Closed by:** none

## Context

OpenSpec's skills have the agent follow what the program answers, and the program takes much of that from the repository: the `context`, `rules` and `operations` of `openspec/config.yaml`, since version 2 also its `lifecycle`, whose actions an agent can be told to carry out without asking first, and its `presets`, and the instructions of the schema that the configuration or a change's `.openspec.yaml` names. A schema in `openspec/schemas/` replaces OpenSpec's own of the same name, and a folder named `openspec` lower down, or an `openspec/config.yml` where there is no `openspec/config.yaml`, serves as the configuration of a command run from there. Each can steer an agent from a file that the root `CLAUDE.md` counts among those that only describe, and only the owner's review of a diff read them (T265, T352). B-026 proposes a test of the keys, for the configuration, the skills' front matter and the vendored plugin's manifest. The owner approved its part on the configuration on 2026-12-25, and left the rest where it is.

## Decision

`openspec/config.yaml` holds only the keys and values that a test lists, each change's `.openspec.yaml` only the keys that it lists and the schema `spec-driven`, and git tracks nothing in a folder named `openspec` but that file, the specs, the changes and the generated skill.

## Alternatives

- The keys of `openspec/config.yaml` alone: a schema of the same name, a lower folder and a change's own settings each steer an agent while that file stays as it is, as the threat review at design showed by trying each.
- The configuration named among the files that steer in the root `CLAUDE.md`: a rule would then have a second home that few read, beside the context files and the skills.
- The owner's review alone, as before: a schema is one file among a change's many.

## Consequences

- The configuration gives the schema and `skillsScope: project`, which keeps `openspec update`, run by hand, from asking whether to write the skills to the person's home folder for every project of theirs.
- A key, a value or a folder that this repository comes to need is added to the test in the same diff, which the owner reads.
- A schema of the same name in a person's own data folder still replaces OpenSpec's, on that person's machine alone, which no test here can see.
- B-026 stays open for the skills' front matter and the vendored plugin's manifest.

## Scope

This covers what the repository tells OpenSpec, and through it an agent. OpenSpec's program and its generated skills are DR-042 (OpenSpec is pinned and its skills are regenerated in CI) and DR-343 (OpenSpec writes its skills into a scratch project, and CI compares plain copies of them), which files steer an agent is DR-258 (Only the context files and the files that the root lists steer work here, and everything else describes), and what OpenSpec is for is DR-079 (OpenSpec owns what the tool must do).

## What reversing it would change

How hard it is to reverse: reversible. R335 and its test would go, and the answers of T265 and T352 would rest on the owner's review again. Nothing that adopters configure or depend on changes, so the change would not be a breaking one for adopters.
