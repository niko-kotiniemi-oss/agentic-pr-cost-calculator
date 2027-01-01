# Contributing

Thank you for helping. This page says how a change gets made here. The rules for anyone working on the repository, person or agent, are in [`CLAUDE.md`](CLAUDE.md) and the folder files that it names, [`docs/CLAUDE.md`](docs/CLAUDE.md) and [`tests/CLAUDE.md`](tests/CLAUDE.md), and they apply to every contribution. You need neither Claude Code nor Superpowers to contribute: the checks below run without them.

## Before you start

- For a bug, open an issue with the bug report template. For a security problem, don't open an issue: follow [`SECURITY.md`](SECURITY.md).
- For a new feature or a change of behaviour, open an issue first, where it is discussed. A proposal is agreed by a pull request, which the owner merges, that makes its backlog item planned, and an item is built only once it is planned. The README's [briefing on how work flows](README.md#working-on-this-repository) gives the stages. What the tool must do is written as an OpenSpec change under `openspec/changes/`, and code follows an approved change.

## Setting up

```sh
python3 -m venv .venv && .venv/bin/pip install --require-hashes --only-binary :all: -r requirements-dev.txt
python3 -I scripts/install_shellcheck.py
npm ci --ignore-scripts
```

The tool supports Python 3.11 and later, so use Python 3.11 locally if you can: CI tests on 3.11 and on the newest release (R25). On Windows on ARM, `pyyaml`, one of the development tools, has no wheel for Python 3.11, so set up there with a later release (DR-328). Node is needed only for the OpenSpec CLI, which is a development tool.

Every checkout writes line feeds, whatever `core.autocrlf` says, and the checks read a file that your editor saves with Windows line endings as git will commit it (R276). A clone made with `core.autocrlf` set to `true` before the repository's attributes gave line feeds keeps a carriage return before each line feed in each file that no later checkout writes, and bash cannot run a script that holds one. Where the tests name such a script, stage it, delete it, check it out again and unstage it, as `git add --renormalize <path> && rm <path> && git checkout -- <path> && git reset -q -- <path>` does, which keeps an edit that you have not staged, or clone the repository again. Where `scripts/sync-superpowers.sh --check` names a vendored file that holds such a carriage return, run `scripts/sync-superpowers.sh`, or delete `vendor/superpowers/` and check it out again.

If you work with Claude Code: Start a Claude Code session for this repository in the clone's own folder, so that it loads this repository's `CLAUDE.md` and settings from the start.

In a fork, the base commit's checks, `.github/workflows/base-checks.yml`, run on `pull_request_target`, which GitHub blocks in public repositories from 2 December 2026 unless an Actions policy allows it. To run them on your fork's own pull requests, allow that event for that one workflow under Settings, Actions, Policies, as the threat model's section "Settings the owner keeps" says, and why.

## Making a change

1. **The change first.** Update or add the OpenSpec change that says what must hold, with its requirements and scenarios. A change that makes or reverses a decision adds its record to [`docs/decisions/`](docs/decisions/README.md), and closes the record of any decision it reverses; a record that the default branch holds is never edited otherwise, except that a closed record's lines may become `[removed]` (R124, R129).
2. **Threats at design.** Read [`docs/threat-model.md`](docs/threat-model.md) against the change. Add the threats it brings, each rated for impact and likelihood, with its answer (R31).
3. **Tests first.** Write the failing test, see it fail for the expected reason, then make it pass. Every change has positive and negative tests.
4. **Documentation with the code.** Update [`docs/requirements.md`](docs/requirements.md), the feature's page in [`docs/features/`](docs/features/README.md) and [`docs/how-it-works.md`](docs/how-it-works.md) in the same pull request, and the backlog item and [`docs/roadmap.md`](docs/roadmap.md) when the change finishes, adds or moves one of its items, and add a line to `CHANGELOG.md` under `## [Unreleased]` for anything an adopter would notice.
5. **Threats at implementation.** Before asking for review, read the threat model again against what you built, and update the ratings and answers.
6. **Run the checks.** All of these must pass. The tests run under the coverage gate, which fails below 100% of the lines and branches of `scripts/` and `skeleton/`, with the virtual environment's Python first on the `PATH`, as CI runs them with its job's, so that a script that a test runs as `python3` counts too (R328):

   ```sh
   . .venv/bin/activate
   coverage erase && coverage run -m pytest && coverage combine -q && coverage report
   .venv/bin/ruff check . && .venv/bin/ruff format --check .
   .venv/bin/mypy && .venv/bin/mypy --platform win32
   scripts/verify-openspec.sh
   ```

   Every run of the tests gives them hard surroundings, such as a temporary folder whose name holds a space and a git that words its messages otherwise, so that a test that rests on the machine where it was written fails there (R339). Where a test fails, `pytest --plain-surroundings` with that test alone tells whether the surroundings are the cause: mend the test, or the script that it runs, rather than turn them off. The second run of mypy reads the code as on Windows, which has no `fcntl` and no signal such as `SIGXCPU` (R340).

   On Linux or a Mac with Apple silicon, run the mutation gate as well, over each script that you changed, as `python scripts/mutation_gate.py scripts/wording.py` does for one. Name them all in one command, since the gate does not start in a clone where another run of it goes on. It puts one small fault at a time into the script, with mutmut, and fails on each that no test catches (R330). To try the tests of a script that you are still changing, name the test files that reach it after `--tests`, as in `python scripts/mutation_gate.py scripts/characters.py --tests tests/test_characters.py`: only they run, so it takes less time, and a test elsewhere that fails on your machine does not stop it (DR-354). Neither a run with `--tests` nor one with `--plain-surroundings` counts as this step's check. The lock installs mutmut on those systems alone, so on any other read the log of CI's jobs of the gate, which run it on Linux for each pull request, and do not install mutmut another way (DR-334).

   Before each push that holds a commit that changes a Python file, or a merge of `main`, try the tests that you changed as CI's newest Python runs them: `python3 -I scripts/try_as_ci.py`, with no argument for the test files that the branch adds or changes, or with the test files or ids to run, which a change that touches no test file needs: name the tests that reach what it changes. It has the lock's uv, which it finds beside the Python of your virtual environment, install the Python release that it pins, from the file and SHA-256 that it names for your system, installs the lock into that Python with no virtual environment, as CI's job `python (3.x)` does, and runs the tests with the stack's limit raised to CI's, in a temporary folder that it removes (R356). A test that passes in your virtual environment and fails here would fail in CI. Its pass is not CI's: its last line names the release that it pins, and CI may run a newer one, over every test, under coverage, with no network and with CI's own variables, where the try runs only the tests that it names, with yours. Where it cannot get its Python, it says so and runs nothing: get no Python and no uv another way, and say in your pull request that no newer Python was tried (DR-399).

   Right before each push, run `pytest tests/test_repository.py -k commit` again, after your last commit: it reads the message, the author and the paths of every commit beyond the base, and CI reads them only once the push has published them (R341, T32).

   An action that a workflow uses is pinned to a full commit, from a repository that `scripts/pinned_actions.py` lists, with a comment that names the full release tag that names that commit, as `# v7.0.1` does, never a tag that moves, as `# v7` does. `python3 -I scripts/pinned_actions.py` checks them against GitHub, and no workflow may use a container image or an action of this repository's own until a check of them is built. Write a workflow in plain block YAML, each key plain on a line of its own with its value on that line, and a script after `run: |`: the check reads no other form, and fails on a line in one, since a YAML reader could find there a use that it would not (R34, DR-359, DR-360). So it also fails on forms that are sound, such as a quoted key, a `---` line, a plain value that runs on to the next line or an item `- |`: write them otherwise. A pull request that brings an action from another repository adds it to that list first, in a pull request of its own, since the base commit's copy of the check judges each pull request.

7. **Open the pull request** with the template, and keep it to one change.

## How a change is reviewed

Every change is reviewed by someone, a person or an agent, who did not build it. The rules are in [`CLAUDE.md`](CLAUDE.md), under Every change, and what each reviewer is told every time is the standing brief, [`review-brief`](.claude/skills/review-brief/SKILL.md), which is plain text that any reviewer can follow, with or without Claude Code. This section says what happens, in order.

1. **Threats at design.** Each design gets a threat review at design, before the design is approved, one reviewer for each trust boundary that it touches, as the threat model's method says.
2. **The four reviews.** Once the change is built, it gets a threat review against what was built, before the merge, and four reviews, each in a context apart from the builder's: a review of simplification, which looks for code that could be reused, shorter or clearer; a review of security, which looks for what the change lets someone do that they should not; a review of correctness, which looks for bugs and for broken rules of this repository; and a review that runs the change, which drives what was built, at its command line or in CI's logs, and checks that it does what its scenarios say. This repository runs the first three with Claude Code's `/simplify`, `/security-review` and `/code-review`, and a reviewer runs the change in place of its `/verify`, which only a person can start, but any reviewer who looks for the same things can do them.
3. **Full or short.** The review of correctness runs in full, with several reviewers, a check of each finding and a last look for what they missed, on a change that builds a part of the tool, changes a requirement of any capability but `project-standards`, or changes a file that steers, a workflow, `scripts/base_checks.py` or `scripts/reviewer_guard.py`. On any other change it may run by one reader, and a change that only adds tests, outside `tests/CLAUDE.md` and `tests/conftest.py`, and changes no line of a test that the default branch holds, may have one reviewer for all four reviews.
4. **Later commits.** Each commit made after the reviews gets a narrow review of its own, of that commit alone, unless it only applies what a review proposed in the review's own words and touches no file that steers, no test and not `scripts/reviewer_guard.py`, or merges the default branch; the last review reads every commit since the last one read.
5. **Findings.** Each review's findings, and then their resolutions, are comments of their own on the pull request, under one index comment that lists every open point and says how each review ran. Each finding is fixed, or answered with the reason, and one that is deferred becomes an issue, which, where it is about the tool, is named in the task that settles it or in a backlog item (DR-394). Only comments by the builder's account or the owner's count as a review's findings, its resolutions or the index.

If you contribute from outside the project, run the checks above, open your pull request, and answer the findings. You need not run the reviews yourself. Code from a pull request by someone outside the project runs only in CI's jobs, which hold no secret and no token that can write: the reviews read its diff as data from the default branch, and the review that runs the change reads those jobs' logs.

A review needs only read access, so give a reviewer of your own no token that can write. A comment is public as soon as it is posted, so a review's report holds nothing private, and a vulnerability goes to [`SECURITY.md`](SECURITY.md), never to a comment. The merge, and every decision, stay with the owner.

A reviewer that a session here starts, the full form's reviewers, checkers and last look among them, runs as `.claude/agents/reviewer.md`, and a hook of `.claude/settings.json`, whose program is `scripts/reviewer_guard.py`, refuses it each tool but Read, Grep, Glob, Skill, Bash and SubagentHandback, by which it hands in its report, and passes only a plain command of a program that its list gives, and of git and `gh` only what reads or works locally. It leaves every other call alone. A reviewer's first command is one that the hook refuses, so that it shows whether the hook runs. A project's cloud thread runs no hook of a repository, so a review there counts, and the index says that it ran unguarded, as it does where the definition does not load. In any other session a review whose first command was not refused does not count: the owner is told, and the review runs again. A review by a person, or outside Claude Code, counts as the index describes it. A pull request that changes the standing brief, the hook's program or any file of `.claude/agents/`, `.claude/commands/` or `.claude/skills/` but the skills that OpenSpec writes, changes nothing else but their tests and records, or the base commit's checks fail it.

A fork can follow the same steps with whatever reviewers it has, and can take the standing brief as it is: it names no person and no repository.

## What a pull request may not contain

This repository is public. Never commit session transcripts, session identifiers, cost figures measured on someone's private work, internal names or secrets. Test data is synthetic.

The same holds for issues and comments. Where one holds such text by mistake, a maintainer can delete a revision from an edit history on request, which recalls no notification or copy that GitHub already sent, such as an email to those who watch the repository: report a bug with a synthetic transcript line, as the bug form asks.

## Licence

By contributing you agree that your contribution is licensed under this repository's [licence](LICENSE). Before a contribution from outside the project is merged, its author will also be asked to agree to a contributor licence agreement, which backlog item [B-023](docs/backlog/B-023-a-contributor-licence-agreement.md) describes.
