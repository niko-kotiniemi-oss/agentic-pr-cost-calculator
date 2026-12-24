# DR-340: The script that checked the sweep of B-022 is removed, now that the sweep has merged

- **Type:** process
- **Boundary:** inside
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-24
- **Requirements:** R330
- **Threats:** T202
- **Replaces:** none
- **Closed by:** none

## Context

`scripts/sweep_evidence.py` was written for one pull request, the sweep of B-022, which brought the documents to cite the specs. It compares the head with its merge base with the default branch, and has the mapping, `docs/evidence/B-022-mapping.md`, give a place for each clause that went between the two (design decision 19). That pull request merged on 2026-11-18 as `5f1c947`, where the script, run on 2026-12-24 against the commit before the merge, finds no problem. At every later head it fails, since the mapping describes the sweep's changes and not that head's (T202), as it did on `e4a5a48` on 2026-12-24.

R330 has the mutation gate hold each file of `scripts/`. mutmut 3.10.0 makes 818 mutants of this one, counted on 2026-12-24, and a run of the gate that was stopped before its end showed some that its tests do not catch. No workflow, script or check uses it, and its tests run it over repositories that they make, so they find a fault in the script alone, and none in the tool, in its documents or in the specs. On 2026-12-24, asked whether to remove it or to hold it, the owner said that it may go where it holds no added value, and that its tests are worth saving where they would find a regression later.

## Decision

The second of the four pull requests that build the mutation gate removes `scripts/sweep_evidence.py` and its tests, `tests/test_sweep_evidence.py`, and writes no test for its mutants. The mapping stays, as the evidence of what the documents held before the sweep, and names the commit and the command that run the comparison again. Git keeps the script and its tests.

## Alternatives

- Hold it by the gate as the other scripts, with the tests that its mutants still need: they would keep whole a check that can pass at no later head, and its mutants would run on each push.
- Keep it outside the gate, as `skeleton/` is (DR-338): R330 would gain an exception for a script that nothing runs.
- Change it to serve a later sweep too: neither the backlog nor the roadmap holds one, and DR-252 has a later page brought to the specs by a change of its own, with its own evidence, which can take the script back from git and fit it to a mapping of its own.

## Consequences

- T203 and T204, which concern how the script read paths and listed clauses, are retired. T173, T195, T198, T199, T201 and T202 say what it did for the sweep.
- The second of CI's jobs of the gate holds `scripts/windows_line_endings.py` alone, unless task 1.68, which compares the times of the four jobs, shares the files among them again. DR-339, which names the script among that job's files, keeps its text.
- A later sweep has no check that runs until its own change brings one, as since the sweep of B-022 merged (T202). `docs/CLAUDE.md` asks that change for evidence that no clause was lost, which DR-252 gave as a consequence and no file that steers said.

## Scope

This covers the one script that served the sweep of B-022. Which code the mutation gate holds is DR-338 (Mutation testing holds the scripts and the tool's code, and not the walking skeleton), and the route by which a page that the sweep left reaches the specs' rule is DR-252 (Each kind of sentence that the sweep of B-022 left reaches the specs' rule by its own route).

## What reversing it would change

How hard it is to reverse: reversible. Git holds the last form of the script and of its tests in the commit before the one that removes them. Once back, the gate holds the script as any new file of `scripts/`, so its tests would have to catch each of its mutants.
