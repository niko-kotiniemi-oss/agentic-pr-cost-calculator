# DR-375: Renovate moves an open update onto a newer `main` only where the two conflict

- **Type:** process
- **Boundary:** incoming
- **Reversibility:** reversible
- **Status:** accepted
- **Decided by:** the change `add-pr-cost-calculator`, as the owner asked on 2026-12-31
- **Requirements:** none
- **Threats:** T76, T242, T329, T403
- **Replaces:** none
- **Closed by:** none

## Context

`main`'s ruleset requires a pull request to be up to date before it merges (DR-119). Renovate's setting `rebaseWhen` is `auto` where it is unset, which reads that rule and moves every open update onto the new `main` after each merge, and each move starts all of CI. Counted on 2026-12-31 from CI's runs on the pull requests #120, #138, #139, #144 and #145 created from 2026-12-27 to 2026-12-31 11:00 UTC, 27 of the 58 runs were of the same update moved to a newer `main`, with 1885 of the 3537 job minutes, while only the last run before a merge decides whether an update can merge. Of the 271 moves of an update that kept its version which CI's runs on Renovate's pull requests here show up to that day, git merges 259 without a conflict. Shown such a count in a look back at #120 and #138, one that also held two earlier updates, the owner chose on 2026-12-31 to have `rebaseWhen` set to `conflicted`.

The source of Renovate 45.47.1, the release that the text of #138 names as the one that wrote it, was read on 2026-12-31. With `conflicted`, Renovate builds an open update's branch again only where it conflicts with `main`, where what the update holds or how a release of Renovate writes it has changed, as with a newer version of the tool, or where someone asks for it by the box in the pull request's text or on the dependency dashboard. It then writes the lock again and drops every commit on the branch that is not its own. A branch that holds a commit by anyone else it leaves as it is, for a newer version of the tool too, until someone ticks that box. While every newer release of a tool that Renovate finds still waits out its 14 days, or gives no date (DR-350), it leaves the tool's open update as it is too, and answers a tick with a comment, "Rebase not applied". The dashboard then lists the update under "Pending Status Checks", where a tick takes the newest release at once, without the wait.

## Decision

`renovate.json` sets `rebaseWhen` to `conflicted` at its top level, and sets it nowhere else, nor `rebaseStalePrs` or `rebaseConflictedPrs`, the older names that Renovate rewrites into it, nor `keepUpdatedLabel`, which moves a labelled update after each merge. A test holds all of it. The owner chose the value; the keys that the test refuses beside it, and the steps below, are this change's.

The owner brings up to date the one update that they mean to merge next, and CI runs on that one alone:

- They tick the box at the end of the pull request's text, "If you want to rebase/retry this PR, check this box", and Renovate writes the update and its lock again on the newest `main`. The new lock can hold other packages than the one before, so they read the diff again.
- Where the branch holds a commit that is not Renovate's, such as the refreshed files of OpenSpec or Superpowers, the tick would drop it. The pull request's list of commits shows one, and so does Renovate's comment "Edited/Blocked Notification". So they press GitHub's **Update branch** button, which merges `main` into the branch, and merge the update soon after. Where such a branch conflicts, the button cannot help, and the conflict is resolved by hand on the branch, or the update is written again by the tick and its files refreshed again.
- Where Renovate answers the tick with "Rebase not applied", the update waits until Renovate applies it. If it is to merge before then, the button brings it up to date, once the release that it holds has been checked to be at least 14 days old and not withdrawn, on the package's page on PyPI, which gives its date and marks a withdrawn release as yanked, since the button keeps the lock as it was written. They do not tick it on the dependency dashboard under "Pending Status Checks", which ends the wait.

## Alternatives

- `rebaseWhen` left at `auto`: each merge starts a run of CI on every open update.
- DR-119's rule given up, so that no update needs to be moved: two pull requests could then take one record number, and an update could merge on a result from an older `main` (T76).
- GitHub's merge queue, under which `auto` means `conflicted`: every pull request would need a queue and a second event in CI's workflow, for one person's merges.
- The updates grouped into one pull request: one that fails would hold up the others, and the owner reads each update's diff on its own.
- `never`: an update that conflicts would wait until someone noticed.
- The button for every update, as issue 154 first had it: it merges the lock as text, so that uv never resolves what the merged lock holds together (T329), and Renovate leaves the branch alone from then on.
- Empty lines or comments between the lines of `requirements-dev.in`, so that updates of neighbouring tools stop conflicting: only 12 of the 271 moves were of an update that conflicted.
- A requirement and its scenarios, as R259 to R262 hold what Renovate proposes, skips and merges: this setting changes neither what Renovate proposes nor what may merge, which DR-119 holds, so a wrong value costs runs of CI, and the test and this record hold it.

## Consequences

- A merge starts no run of CI on another open update, but on one that it brings into conflict. An update that waits usually stands on an older `main`, and its checks say what held there; the ruleset refuses its merge until it is up to date (T76).
- An update of the tools' lock alone, which Renovate proposes each week (DR-332), has no version that changes. So while its pull request is open, it stays as it was written until it conflicts, a release of Renovate writes it otherwise, or the owner ticks its box.
- An update that waits can hold a release that was withdrawn after it was proposed. The tick writes it again before the merge, where Renovate applies it (T403).
- The daily check counts what Renovate does (R263), and Renovate now does less. For the 40 days up to 2026-12-31, with every move left out, the longest quiet time at a daily check would have been 4 days 2 hours, against 1 day 18 hours with them, so its five days stay as they are, with less room (T242).
- Renovate pins a version that a file gives as a range under a setting of its own, whose default moves such an update after each merge. The one file here that gives less than a full version is `.node-version`, and Renovate has proposed no pin of it here, so the setting stays.
- When Renovate edits its own pull request's title or text, CI still runs again (T70). Of the 58 runs, 17 were of a commit that had a run already, with 1092 job minutes. Some of them should stop: that text says when Renovate moves the update, and under `auto` the source has it change after a newer version, which `conflicted` does not. The rest stay. For the same reason, the merge of this change has Renovate edit once the text of the open updates that still say `Whenever PR is behind base branch`, which starts one run on each. It does not edit an update that waits or that holds someone else's commit.

## Scope

This covers when Renovate moves an open update onto a newer `main`, and how the owner brings one up to date. That a pull request must be up to date before it merges is DR-119 (Pull requests merge only when up to date with the default branch), what Renovate proposes and when is DR-028 (Renovate waits 14 days, and proposes vulnerability fixes at once), who merges is DR-080 (The owner decides every merge), and the daily check is DR-267 (A daily check fails when an update is overdue or Renovate has been quiet for five days).

## What reversing it would change

How hard it is to reverse: reversible. The line in `renovate.json` and its tests in `tests/test_repository.py` would go, with T403 and what T76, T242 and T329 say of this record. Renovate would then move every open update after the next merge. Renovate's settings are not part of the public surface, so the change would not be a breaking one for adopters.
