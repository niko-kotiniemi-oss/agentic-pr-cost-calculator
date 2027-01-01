# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub: open this repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue for a security problem.

We aim to acknowledge a report within a week and will tell you what we decide to do about it.

## Supported versions

There is no release yet. Once there is, fixes go to the latest release only. The tool supports Python 3.11 and every later release, and each release carries a CycloneDX software bill of materials, and the capture step as a Claude Code plugin in a zip whose SHA-256 the README at the release's commit gives (R25, R28, R183).

## What this tool handles

The tool will read token-usage records and GitHub Actions job data, and it will write one comment on the pull request it measures. The ledger files it reads are committed with the pull requests that add them. It is designed so that:

- it needs no secret beyond the `GITHUB_TOKEN` a workflow already has, with the narrowest permissions that work (R24);
- the ledger entries it writes hold counts, the model, the price attributes, the UTC day, the activity type, whether the main agent or a subagent made the call, and a hash of the call's message id, and never prompts, code, tool names, transcript text or any session identifier, and each ledger file's first line holds only its format's version, the release of the capture step that wrote it, its count of refused calls and flags, with no count, for calls left out (R2, R4, R155, R156);
- the notes that capture keeps for its own use never leave the git common directory of the person's clone, where its store is readable and writable by that person alone, except where the file system keeps no modes, as on Windows, keeps no call, flag or note of a file past 30 days, the window that DR-175 sets, and nothing of a session past 30 days after its last run, holds a session's id, a subagent's id, a transcript's file name, a worktree, a branch and a `tool_use_id` only as hashes, and of a transcript's text one hash of the bytes before the place where runs read on, and holds plain names only for a staged or taken-back ledger file, until a run resolves it, a staged one's transcript path among them, which carries the session's id, and capture keeps no copy of a transcript (R47, R149, R150, R152, R154, R170, R365);
- it records a person's usage only when that person's opt-in is on, as they set it themselves, or as the cloud environment that they use or their organization's managed settings set it for them, and never because the plugin is there, only for calls made while both switches were on, and only for calls made while Claude's current directory is in the repository that publishes it, which includes work on other repositories from there, apart from a line too long to read, which a run of the plugin counts, as refused, in each repository that it works on (R1, R3, R40, R44, R147, R182);
- its tests use synthetic fixtures only, never real usage data.

A change that would break any of these is a security issue.

The threats the design answers, and how each is held, are in [`docs/threat-model.md`](docs/threat-model.md).
