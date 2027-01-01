# Sample Sessions Implementation Plan (task 1.1 and issue 146)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, with superpowers:test-driven-development for each task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Made-up sessions that hold every case that task 1.1 lists, each checked against what Claude Code is known to write, before any code reads a transcript. And pages that say what is true of hooks that change while a session runs.

**Architecture:** `tests/sessions.py` builds each session from named parts and holds them in one registry. `tests/test_sessions.py` holds every line to the kept shape and to its named departures, and every text of every step to made-up values, and `tests/test_recorded_responses.py` every recorded response to its day. The pages, threats and records of issue 146 change beside them.

**Tech stack:** Python 3.11 standard library and pytest. No new tool.

**Spec:** R292 and DR-305; R88, R94, R191, R315, and the new R348 to R355; the records DR-387 to DR-393; threats T414 to T419. The design went through five threat reviews before it was approved. The owner approved the design with the two new rules on what the step knows, accepted T40, and chose no block for T59 and T34, all on 2027-01-01.

## Global constraints
- Printable ASCII and line feeds (R269). A requirement's text has at most 500 characters.
- No fixture value from a real session, and nobody looks a shape up in a real transcript. Every text, id, folder, branch and tool result says `made up` or `made_up`, is one of the test's places, or stands on a short list in the test.
- No test starts Claude Code or reaches the network. What was tried with it is recorded in words, with its version and day.
- A count, a time or a size in prose comes from a command run then.
- Each check is seen to fail on its planted defect. Each commit stages files by path and leaves the suite passing.

## Review focus
- A fixture that expects nothing recorded and would pass whatever the code does: its twin differs in the named part alone and is recorded.
- A fixture whose form is a guess and is not marked as one.
- A check over an empty registry, or over a fixture of no lines: it fails.
- An exemption that nothing needs: it fails.
- A record that names the owner for more than he picked: he saw the three options of each card, not the table of cases.

## Tasks

### Task 1: What must hold
**Files:** the change's `specs/usage-capture/spec.md`, `specs/report-comment/spec.md`, `specs/project-standards/spec.md`, `docs/requirements.md`, `design.md`, `tasks.md`.
- [x] R88 promises only what the checksum holds, a change of the hook file alone, and a scenario gives the case where the registration came with it.
- [x] R349 lists the usage fields that the step reads, and R354 the three that it knows and does not read, each checked against the kept shape and the provider's documentation. An item of `iterations` can hold another model's billed tokens, which the other counts leave out, so such an item counts as an unknown field.
- [x] R350: a line of a kind that the step does not know records nothing and hides no call, and counts as a refused call where it gives a call's usage. R191 gains the scenario of a branch with an earlier release.
- [x] R94 names the kinds of calls that are not counted, R315 compares the whole registered command, and R348 has the README say how to review someone else's pull request.

### Task 2: The records, threats and assumptions of issue 146
**Files:** `docs/decisions/`, `docs/threat-model.md`, `docs/assumptions/`, `docs/risk-register.md` by its script, `docs/features/`, `docs/how-it-works.md`, `CLAUDE.md`, `tests/CLAUDE.md`.
- [x] A25 says what Claude Code does with a changed settings file, from its documentation and from trials of 2027-01-01.
- [x] DR-387 keeps the checksum, with its reasons. DR-388 and DR-389 give the owner's acceptances in the words of the cards, and no more.
- [x] T59 and T34 at 3 x 2, T40 at 2 x 3, each with its acceptance, and T414 to T417.
- [x] A2, A36 to A39 and T295 say what the documentation answers of the transcript, its hooks and its providers, and what no page says.

### Task 3: The parts and the registry
**Files:** create `tests/sessions.py`, `tests/test_sessions.py`.
**Interfaces, in `tests/sessions.py`:**
- `Places`, with `repository`, `inside`, `outside`, `nested`, `other`, `above` and `now`, and the made-up home: this repository, its worktree inside and outside its folder, a repository nested in it, another one, the folder that holds it, and the run's time.
- `Departure(scenario: str, basis: str)`: the basis is a page with its day, or `guess: A39`, the assumption that it rests on.
- steps, in the order that they happen: `Append`, lines to a transcript; `Hook`, a run with its time, input, folder and environment; `Git`, `Put`, `Change`, `Copy`, `Link` and `Remove`, which change a folder. `happen` plays one.
- `Builder`: what a sample is written with. It holds the steps, gives each line its parent, its time and its made-up ids, and takes changes by dotted path, with `ABSENT` for a field that is left out.
- `Sample`, with its name, what it is for, how it is built, its departures, the page or the assumption that its form rests on, what is never done with its calls, its twin with the parts that set the two apart, and what a hostile one plants; and `SAMPLES`, the registry.
- `surroundings`: the variables that a test which plays a sample sets first, so that git reads none of the person's own settings.
- [x] Failing tests first: a line whose path or type the shape does not give, with no departure; a departure that no line needs; one that names no scenario of the specs; a basis of another form; a usage name that `usage-capture` does not give (read from the spec); a value that does not say it is made up; an id of a real form; an empty registry; a fixture with no line and no step; `recorded=False` with no twin, or a twin that differs in more than the named part (built as `never`, `twin` and `apart`); a tracked `.jsonl` under `tests/` but the ledger's golden set; a hostile fixture whose name does not begin with `hostile_`, and the reverse.
- [x] Then the builders and two fixtures, `plain_reply` and its twin `plain_reply_with_capture_off`.
- [x] `python3 -I tests/sessions.py <name>` prints one with made-up places, everything outside printable ASCII escaped. A test reads its output. Commit.

### Task 4: The fixtures, in groups
The registry holds each name below, with its twin and with what the reviews added. Two names of the first plan have no sample of their own: a run at the session's start, since nearly every sample begins with one, and a refusal that only a later call tells of, since each refused commit without a result line is one. Forms that are not documented come in both variants (T414).
- **Calls and lines:** `plain_reply`, `each_tool_type`, `tools_of_several_types`, `mcp_call`, `unknown_tool`, `subagent_partial_then_final_absent`, `subagent_partial_then_final_null`, `subagent_stop_reason_null`, `subagent_stop_reason_absent`, `web_fetch_subagent_without_stop_hook`, `call_over_several_lines`, `call_still_being_written`, `final_lines_disagree`, `unknown_usage_field`, `unknown_usage_field_nested`, `known_usage_fields_not_read`, `unknown_line_kind`, `last_line_without_break`, `line_too_long`, `call_without_working_directory`, `unlisted_model`, `unlisted_service_tier`, `unlisted_speed`, `unlisted_region`, `provider_listed`, `provider_unlisted`, `provider_only_in_environment`.
- **Chains and times:** `parent_written_after`, `chain_reaches_no_prompt`, `chain_passes_bookkeeping`, `chain_passes_hook_output`, `chain_passes_system_line`, `answers_compaction_summary`, `call_made_as_interval_begins`, `call_older_than_window`, `call_at_the_window`, `lines_out_of_order`, `times_with_offsets`, `clock_set_back`, `line_dated_ahead_of_the_clock`.
- **Places:** `call_in_other_repository`, `call_in_folder_above`, `call_in_nested_repository`, `call_in_worktree_inside`, `call_in_worktree_outside`, `works_elsewhere_by_absolute_path`, `works_elsewhere_by_cd`, `no_branch_checked_out`, `resumed_in_fresh_clone`, `current_directory_in_other_repository`, `hook_in_main_input_in_linked`, `worktree_removed`, `worktree_moved`, `path_now_other_repository`, `folder_gone_inside`, `folder_gone_outside`, `environment_git_dir`.
- **Commands:** `add_and_commit_in_one`, `commit_after_another`, `commit_in_background`, `commit_with_ampersand`, `commit_heredoc_quoted`, `commit_heredoc_unquoted`, `commit_message_from_command`, `substitution_before_commit`, `substitution_in_assignment`, `commit_am_nothing_staged`, `cd_to_worktree_then_commit`, `dash_c_before_commit`, `dash_c_after_commit`, `not_a_commit`, and each of refused at a prompt, refused by a rule, blocked by a hook, cancelled and interrupted, with and without a result line; `same_commit_twice_first_refused`, `one_deferral`, `several_deferrals`.
- **Runs, switches and the store:** `repeated_runs`, `no_run_in_a_stretch`, `session_end`, `without_start_run`, `start_run_on_resumed`, `tool_off_between_runs`, `opt_in_off_between_runs`, `configuration_change_leaves_switches`, `opt_out_in_include_that_holds`, `opt_out_in_include_that_does_not_hold`, `opt_out_in_global_file_variable`, `run_waits_for_lock_during_opt_out`, `ledger_folder_link`, `ledger_folder_oversized_file`, `store_removed_while_staged`, `store_of_other_user`, `store_through_link`, `store_through_junction`, `store_cut_short`, `store_copy_after_opt_out`, `hostile_waiting_call_count`, `hostile_waiting_call_field`, `hostile_waiting_call_name`, `hostile_note_outside_ledger`, `hostile_note_of_other_form`, and the hostile strings and values of names, counts, ids, folders and times, each named for what it plants.
- [x] A test lays out each fixture's places and plays its `Git`, `Put`, `Link` and `Remove` steps in a temporary folder: a fixture whose steps cannot happen fails.
- [x] A script, run once and kept outside the repository, maps each clause of task 1.1 to names and lists each clause without one; its output goes in the pull request's index.

### Task 5: The recorded responses
**Files:** `tests/fixtures/renovate-watch/<name>.source.json`, five of them; `tests/test_recorded_responses.py`.
- [x] Failing tests first: no day file; a day file without its response; a day after today; `recorded_or_written` of another value; a page that is not `https`, names a user or a port, or begins with no address prefix on the test's list; a data file under `tests/` on neither list.
- [x] The five files: day 2026-11-20, and that fields were left out. Check the day against git's history first. Commit.

### Task 6: What the first eight reviews found
Five readers of the threats, `/simplify`, `/security-review` and the review that runs the change, each on the head of Task 5. The pull request holds their findings and what became of each.
- [x] The samples: twins that are recorded after all, times that tell a right reading from a wrong one, `iterations` in the documented orders, hook inputs with the fields of the hooks page, commits whose command does what is played, and hostile values one at a time.
- [x] The checks: every text of every step is read (R353), git runs apart from the settings of whoever runs the tests, each event's fields, each count and each copied bound is held to its page, and each commit to its command.
- [x] What must hold: R351 to R353, R349 with `fallback_message`, R94 with its kinds as examples, R315 and R348 as the reviews had them, and R191's scenario of the way back from a later release.
- [x] The threats, the assumptions and the records: T418 and T419, DR-390 in place of the closed record on dependency-update branches, and what a checkout brings at once.

### Task 7: Gates, full review, hand-over
- [x] The whole suite, ruff, mypy twice, `verify-openspec`, coverage. No script changes, so the mutation gate runs only if one does.
- [x] `/code-review max` in full from a thread of its own, since requirements and `CLAUDE.md` change (DR-364), and a narrow review of each later commit. What they found is mended: R354 and R355 are new, and so are DR-391 to DR-393 and the samples of a session that is branched or cleared and of a transcript that lags, and each line that cannot be read now stands between two calls.
- [ ] One push, the pull request as a draft, CI, the index, the hand-over. Issue 146 is closed by the merge.
- [ ] Five issues, offered to the owner before they are opened: a call's own branch on its line (T415), a subagent that no hook reports as stopped (T8), a transcript that got shorter (A37), the `Interrupt` event (A39), and a session that goes back from a later release's branch (T419).
