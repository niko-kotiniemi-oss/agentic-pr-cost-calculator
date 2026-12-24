# DR-337: CI runs the mutation gate as four jobs side by side

- **Type:** technical
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the owner, 2026-12-01
- **Requirements:** R325, R330
- **Threats:** T343, T345
- **Replaces:** none
- **Closed by:** none

## Context

R330 has CI fail on each mutant that no test caught, and CI runs on each push to a pull request, and again on each edit of its title or description, since GitHub gives a change of its base branch the same event, `edited`, a cost that T70 accepts. mutmut 3.10.0, read on 2026-12-23, runs as many mutants at once as the machine has processors, and its `run` takes only that number and the names of the mutants to run, so a run is shared among machines only by naming each one's mutants. GitHub's standard runner for a public repository has 4 processors and 16 GB of memory, and is free, read on 2026-12-01. In the trial of 2026-12-01 on 043938e, on a machine with 4 processors, a run of one file's mutants took 4 minutes 7 seconds before its first mutant, in which mutmut ran the whole suite, and the mutants of `scripts/` took 153.2 minutes of a process's time in all. Once each mutant that no test caught is caught by a test, it is estimated to take from its file's median time of a caught mutant to its own time, or, for one that no test reached, its file's mean time of a surviving mutant: 106.5 to 197.6 minutes in all. On one runner, the gate would take about 30.7 to 53.5 minutes, against 3 minutes 37 seconds for the whole of CI's run on the default branch on 2026-11-30. On four, with the files shared by those times, the slowest would take about 12.0 to 17.2 minutes, and `scripts/wording.py`, whose mutants took 48.9 minutes of a process's time, bounds the job that holds it at about 11.9 to 16.4. On 2026-12-01, offered four jobs side by side on each push, one job on each push, or a run only after a merge to the default branch, the owner chose four jobs side by side.

## Decision

CI's workflow runs the gate, `scripts/mutation_gate.py`, in four jobs side by side on each push, and on each edit of the pull request's title or description, as it runs the tests, by one job of the workflow, `mutation`, whose matrix has an entry for each of the four, which names the files that it holds, so that the four together hold each file that the gate holds once. The files are shared among the jobs by their mutants' times, measured on the branch that builds the gate, and shared again when a job's time in CI grows well past the others'. A run that a later push or edit of the same pull request replaces is cancelled, by a `concurrency` group of the pull request's own that cancels the run in progress, so that the runs of the gate do not pile up, while each run on the default branch has a group of its own.

- A test fails where a file that the gate holds is named by no entry or by two, where an entry names a file that the gate does not hold, where a job of the gate sets no `timeout-minutes`, or more than 60, where one entry's failure would stop the others, and where the matrix adds entries to those four or leaves one of them out (R330). The job `ci` waits for each job of the gate, and none may be skipped or let fail, as the scenarios "A job that the job `ci` does not need fails CI" and "A job or a step that CI may skip or let fail fails CI" hold for every job of the workflow.
- No job stops the others when it fails, by the matrix's `fail-fast: false`, so that each names every mutant of its files that no test caught.
- Each job runs the gate inside the tests' network namespace, after the probe, under R325's rules on variables and working directories, and stops after 60 minutes, about three and a half times the slowest job's estimated time.

## Alternatives

- One job on each push: about 30.7 to 53.5 minutes for each push, estimated from the trial.
- A run only after a merge to the default branch: a pull request that weakens a test could merge, while R330 has each mutant that no test caught fail CI before it does.
- No `concurrency` group: the runs of a pull request's successive pushes and edits would each run the four jobs to their end, beside each other.
- No run of the gate on an edit of the pull request: `ci` would report on an edit without the gate having run, which T70 gives for the tests.
- Four jobs written out one after another: they would differ in their names and their lists of files alone, and a change of a step would be made in each, while a matrix, which the job `python` has too, keeps the steps in one place.
- More than four jobs: each runs the whole suite before its first mutant, and the job that holds `scripts/wording.py` would take as long as it does among four.
- Jobs that share a file's mutants by their functions' names, which mutmut's `run` takes: the jobs' lists would change with each function added or renamed, and no job could be held to whole files that git and the review see.

## Consequences

- Each push to a pull request, and each edit of its title or description, waits for the slowest of the four jobs, estimated at 12.0 to 17.2 minutes from the trial, while the rest of CI takes the minutes that it took before; an edit that takes out of a pull request's text what a tool added, as `CLAUDE.md` asks, starts such a run too.
- A new file of the folders that mutmut changes fails the test until an entry names it (T345), and a job whose files' mutants grow slows each push until its list changes, which only its time in CI shows.
- The four jobs run on runners of their own, free for a public repository, and each repeats the minutes before mutmut's first mutant.

## Scope

This covers where and when CI runs the gate. What the gate counts as caught is DR-335 (The mutation gate is a script that fails on each mutant that no test caught), how the tests run under mutmut is DR-336 (The tests run under mutmut as they run alone), and how the four jobs arrive, one with each pull request, is DR-339 (The mutation gate is built in four pull requests, one for each of CI's jobs).

## What reversing it would change

How hard it is to reverse: reversible. The job `mutation` in `.github/workflows/ci.yml`, the jobs that `ci` waits for, the workflow's `concurrency` group, and the test of the jobs' lists would change, and so would R330's scenario on the jobs.
