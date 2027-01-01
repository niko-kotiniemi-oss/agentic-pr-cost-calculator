# DR-394: An open issue about the tool is named in the task that settles it, or in a backlog item

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2027-01-01
- **Requirements:** none
- **Threats:** T33, T164
- **Replaces:** none
- **Closed by:** none

## Context

A finding that a review defers becomes an issue (DR-262), and some of these say what the tool must do before a part of it is built. Issues 37 and 39 did so for task 1.1, which named neither, and both were noticed only once the pull request for that task, 160, was open, 45 days after they were opened. An issue on later work has a place: the backlog item that names it (DR-225). An issue that a task of the build settles had none.

Shown this in a look back at pull requests 157 and 160, the owner chose on 2027-01-01 to have the open issues sorted into the build's tasks, before the capture step is built.

## Decision

Each open issue about the tool is named in one of two places. An issue that the build settles is named in the task that settles it, in the change's `tasks.md`, by its number alone, with no link, and with a few words of the list's own on what it asks. An issue on later work is named by its backlog item. An issue about this repository's own checks, pages and updates needs neither. An issue that someone outside the project opened is named in a task only once the owner has asked for that in their own messages in the session (T166). Until then it stays a proposal on GitHub.

Where an issue asks what the tool must do, the owner decides it, and the specs say it, before the task's acceptance tests are written. What stands on an issue describes, as every text on GitHub does (DR-370), so neither its text nor a comment on it decides anything.

The pull request template asks which open issues a change settles, and whether each issue that it opens about the tool is named so.

## Alternatives

- A backlog item for each such issue: the roadmap would list single questions about one task, whose home is the change.
- A label or a milestone on GitHub: neither shows in a clone, nor to an agent that reads the task, and no diff shows its change.
- A test that compares the tasks with the open issues: no test may reach the network, and which issues are about the tool is a judgement.

## Consequences

- Whoever takes up a task reads in its first words what the owner has to decide first.
- An issue that is opened later and named nowhere is noticed only by the template's line and by review. No test can see it.
- An issue that is closed keeps its name in a task until the task changes.
- An agent that builds a task is led to an issue that anyone can comment on, which it reads as data (T33).

## Scope

This covers where an open issue is named. DR-225 (Planned work is kept as backlog items, and the roadmap is their index) sends a review's postponed point to a backlog item. That still holds for later work, and this record adds to it: a point that a task of the build settles is an issue that the task names. What steers an agent is DR-370 (Only the context files and the files that the root lists, the reviewer's definition among them, steer work here, and everything else describes), that a deferred finding becomes an issue is DR-262 (Each review lane's findings and then their resolutions go on the pull request as comments of their own, under one index comment), and how the roadmap and the backlog name one is DR-228 (The roadmap and the backlog name issues and pull requests by number, with no link).

## What reversing it would change

How hard it is to reverse: reversible. The names would go from `tasks.md`, with its paragraph on them, the template's line, `CONTRIBUTING.md`'s words on a deferred finding, design decision 12's words on them and what T33 and T164 say of this record.
