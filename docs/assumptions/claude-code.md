# Claude Code

The assumptions about Claude Code: what its transcripts hold, when its hooks run and what they receive, and what a session loads. No test may reach Claude Code (DR-090), so a fact here is documented, with the page that says it, or not yet checked. [The index](README.md) lists every assumption, the most at stake first, and says how a fact is checked.

## A1. Claude Code keeps each session's transcript where the capture step can read it while the session lasts.

- **Rests on it:** R2, R7, R52, R87, T2, T8, T10, T19, T131, DR-003, DR-008, DR-316, DR-014, DR-033, DR-053, DR-055, DR-110, DR-172, DR-184
- **If it is wrong:** If the transcript were kept elsewhere or in another form, capture would find nothing it can read, and no usage would reach a pull request (T8). If a transcript moved, or lost its earlier calls, at a resume or a change of worktree, a later run would miss a command's result, so a staged ledger file would wait (T10), or would record again calls that the branch holds (T19).
- **Fact:** Claude Code writes each session's transcript as JSON lines, one JSON object per line, in a file on the machine that runs the session.
  - **Relied on:** R2, T8, DR-003, DR-110, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw it in a project's cloud thread, under `~/.claude/projects/` in a folder named after the thread's folder, with one JSON object on every line
- **Fact:** A cloud session's machine is thrown away when the session ends, and the transcript goes with it.
  - **Relied on:** R7, T8, DR-008, DR-316, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since its session had not ended when its observations were written
- **Fact:** Reading transcripts after a session has ended is slow for a long pull request, and needs access that a CI job does not have.
  - **Relied on:** R7, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** A transcript stays at the path the capture step noted, so a later run in the same repository, from that session or another, can still read it there.
  - **Relied on:** R87, T10, DR-014, DR-053
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw each transcript stay where capture found it for the whole session, through its pauses and resumes
- **Fact:** A session resumed in a fresh clone of its branch, at the same path, still has its earlier calls in its transcript, with the same message ids.
  - **Relied on:** R2, R52, T2, T19, T131, DR-033, DR-055, DR-184
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since it did not resume in a fresh clone
- **Fact:** Claude Code moves a session's transcript when the session enters or leaves a worktree, so the path each run of that session receives is where the transcript is now.
  - **Relied on:** R87, T10, DR-014, DR-053
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 used no worktree, so could not tell

## A2. A transcript line gives its call's model, usage, time and current directory, in fields whose meaning stays put.

- **Rests on it:** R2, R3, R6, R14, R15, R16, R40, R41, R43, R61, R76, R77, R78, R94, R95, R108, R109, R144, R147, R165, R289, R290, T1, T2, T5, T6, T7, T9, T10, T17, T27, T38, T39, T82, T104, T108, T128, T293, DR-002, DR-003, DR-012, DR-029, DR-032, DR-033, DR-052, DR-057, DR-092, DR-110, DR-135, DR-155, DR-168, DR-172, DR-199, DR-302
- **If it is wrong:** Calls would be refused, priced wrongly or under-counted, and the comment would show it only as a count, if at all (T39, T9, T27). A line's time out of step with the step's clock would place calls in or out of an interval when both switches were on (T38), and a line that named another directory, or none, would sort calls to the wrong repository, so work in another one could be published here (T2, T82).
- **Fact:** Each assistant line in a transcript carries the model's name and a usage block with input, output, cache-write and cache-read token counts.
  - **Relied on:** R2, R15, T6, T39, DR-003, DR-033, DR-110, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw both on every assistant line, in the session's transcript and its subagent's
- **Fact:** A call's cache-write tokens are split into two lifetimes, five minutes and one hour, where the transcript gives the split.
  - **Relied on:** R2, R15, T39, DR-155
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the split on every assistant line, adding up to the cache-write total on each
- **Fact:** A call's usage gives its service tier, speed, inference region and server-side tool requests, under field names the capture step can know in advance.
  - **Relied on:** R2, R16, R61, R77, T9
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw all four, as `service_tier`, `speed`, `inference_geo` and `server_tool_use`
- **Fact:** A call that Claude Code makes through Amazon Bedrock or Google Vertex AI is billed by that provider at its own rates, and its lines may or may not name the provider; a model's name alone does not tell which provider a call went to.
  - **Relied on:** R289, R290, T293, DR-302
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks, from the kept transcript shape and Claude Code's documentation, whether the lines name it; none will check the bill, since no test may reach a provider
- **Fact:** A call whose line gives no price attribute is billed at the standard rate, so an attribute that is not recorded adds nothing to the call's cost.
  - **Relied on:** R16, R61, T9
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** The usage a transcript holds for a call is the usage the provider bills for it.
  - **Relied on:** R2, R94, R95, T9, T27, DR-002, DR-032
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since it saw no bill
- **Fact:** Claude Code adds fields to a call's usage over time, at its top level or nested in it, before the capture step knows them.
  - **Relied on:** R43, R95, T39, DR-135
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw usage fields that the specs do not name, `output_tokens_details`, `iterations` and `fallback_credit`, which `tests/fixtures/transcript-shape.json` keeps
- **Fact:** The usage fields the capture step knows keep their meaning in later versions, and a field it does not know can only add to a call's cost.
  - **Relied on:** R43, R95, T39, DR-135
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, from one run
- **Fact:** The transcript shapes that the synthetic fixtures copy are the ones that Claude Code writes.
  - **Relied on:** DR-003, DR-092, DR-172
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks it in part; the walking skeleton's run on 2026-11-17 wrote transcripts whose field paths and types `tests/fixtures/transcript-shape.json` keeps, with Claude Code version `2.1.326`, read that day in the run's project but not in its own thread, whose version may differ
- **Fact:** Every transcript line carries a timestamp, with its offset, in a form the capture step can read, except some that Claude Code writes for its own bookkeeping.
  - **Relied on:** R2, R14, R40, R108, T5, T38, DR-052, DR-168
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw every timestamp given in UTC with a `Z` suffix, and some bookkeeping line types in the session's transcript with none, though which types could not be told from its observations
- **Fact:** A line's timestamp is the time its call was made, on a correct clock that is the same clock the capture step reads when it runs.
  - **Relied on:** R40, R108, R109, T17, T38, DR-052, DR-168
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** The line that a call answers, the nearest up the chain of parents that the call's first line names that gives the person's prompt, a tool's result or a compaction's summary, is in the same transcript, and was written, by its timestamp, no later than the call's first line.
  - **Relied on:** R144, R165, T38, T104, DR-168
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code marks the transcript lines that it writes for its own bookkeeping, those that give a hook's output and its system lines, so that a run can tell them from the person's prompt, a tool's result and a compaction's summary.
  - **Relied on:** R144, T38, T104, DR-168
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code's transcripts name each line's working directory, Claude's current directory at the time of the call, and write a call's usage on its lines, the final usage on a line that gives its stop reason wherever such a line is written.
  - **Relied on:** R3, R41, R76, R78, R147, T2, T7, T10, T82, T108, T128, DR-012, DR-057, DR-199
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw every assistant line name Claude's current directory at the time of its call, and every subagent's line name the clone it worked in
- **Fact:** Claude Code keeps a `cd` from one command to the next only while it stays inside the project directory and the directories added to the session, resets it after a command that leaves them, and never keeps one for a subagent.
  - **Relied on:** R3, T2, T128, DR-057
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw Claude's current directory go back to the thread's folder after a command that left the project's folders, and after a pause and resume (A70)
- **Fact:** The branch that a transcript line names can differ from the branch that is checked out when its call is made.
  - **Relied on:** R78, DR-012
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw every line of both transcripts name one branch, neither the default branch nor the work branch, though each was checked out in turn
- **Fact:** Each tool call in a transcript names its tool, the names of the edit, write, read, search, shell and subagent tools are known in advance, and an MCP tool can be recognised from its name.
  - **Relied on:** R6, T1, DR-029
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the shell, read, write, edit, subagent and search tools under their usual names, and each MCP tool by its `mcp__` prefix
- **Fact:** A call's lines come in the order of its content blocks, so the first tool named on its lines is the first tool the call invoked.
  - **Relied on:** R6, DR-029
  - **Checked:** not yet: none will, since no test may reach Claude Code

## A3. Hooks get enough time to finish, and every adopter's Claude Code has the hook events and the condition that the tool registers.

- **Rests on it:** R7, R10, R11, R13, R44, R87, R90, R181, R298, T8, T10, T13, T14, T19, T42, T130, T194, T319, DR-014, DR-030, DR-036, DR-127, DR-172, DR-197, DR-206, DR-315
- **If it is wrong:** Runs cut short would leave calls unrecorded, stores torn and ledger files staged, for the design's whole-file writes and take-backs to absorb (T42, T8, T10), and a run that blocked its command would stall the agent (T14). A Claude Code that lacks an event or the condition would skip it, and calls would wait or never be recorded, with nothing to say why (T8). If the plugin's runs and the hook file's did not run side by side as the design expects, two copies in one session would still share the store, each run within its own budget (T130).
- **Fact:** Claude Code runs the hooks that match an event in parallel.
  - **Relied on:** R10, R11, R181, T13, T130, T194, DR-036, DR-127, DR-206
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** A command hook's default timeout is 600 seconds on `PreToolUse`, `PostToolUse` and `Stop`, and a `PreToolUse` command hook that times out does not block the tool call unless it sets `onFailure` to `block`.
  - **Relied on:** R13, R90, R298, T14, T42, T319, DR-036, DR-315
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** `SessionEnd` hooks share a budget of 1.5 seconds, which Claude Code raises to match a longer `timeout` that the settings give a hook, up to 60 seconds.
  - **Relied on:** R87, R90, T8, T10, DR-014
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** A timeout that a plugin's hook sets does not raise the budget that `SessionEnd` hooks share.
  - **Relied on:** R90, DR-197
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-09
- **Fact:** One run's time budget is enough to read a session's transcripts to their end.
  - **Relied on:** R44, R90, T8, T19, T42, DR-172
  - **Checked:** not yet: `add-pr-cost-calculator` task 4.5 checks it in part, at the fixtures' scale; the walking skeleton's run on 2026-11-17 saw every run read the transcripts, at that run's small scale, with no error and no line that it could not read
- **Fact:** Every adopter's Claude Code supports all the hook events that the tool registers, and the `if` field.
  - **Relied on:** R7, T8, DR-030, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw `PreToolUse`, `PostToolUse`, `Stop`, `SubagentStop` and `SessionEnd` run, did not reach `PostToolUseFailure`, and did not exercise the `if` field, which the skeleton's hooks do not use

## A4. A hook's input gives the directories, the paths and the command text that capture needs, and a hook that exits with success and prints nothing steers nothing.

- **Rests on it:** R3, R13, R43, R49, R51, R54, R55, R76, R82, R89, R298, R307, R308, T2, T6, T8, T10, T14, T39, T44, T46, T317, T319, T322, DR-007, DR-013, DR-031, DR-057, DR-128, DR-135, DR-187, DR-188, DR-314, DR-315
- **If it is wrong:** Capture could stage a ledger file in the wrong worktree, where no commit takes it, or fail to match a later run to its command, so ledger files wait or are staged twice (T10, T8). If a quiet success could still steer the agent, or a failure could stop the session, the hook could stall or redirect the agent's work (T14), and if the project directory named another folder, calls could be judged against the wrong repository (T2).
- **Fact:** A hook's input gives as `cwd` the directory Claude is working in: a worktree's root after Claude enters the worktree, and the new directory after Claude runs `cd`.
  - **Relied on:** R49, T10, DR-013
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** A hook's input gives the transcript's path, and a `PreToolUse` input gives the Bash command's text, as the command will run, and the call's `tool_use_id`.
  - **Relied on:** R51, R82, T8, T10, DR-013, DR-128
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the transcript's path reach every run, the subagent's own transcript reach the run at `SubagentStop`, and the command's text reach `PreToolUse`, while the skeleton reads no `tool_use_id`
- **Fact:** Claude never sees the standard error of a hook that exits 0.
  - **Relied on:** R89, T14, DR-031
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** No one sees the standard error of a hook that succeeds, so only the ledger and the comment can show what the step refused or did not know.
  - **Relied on:** R43, R89, R308, T6, T39, T322, DR-031, DR-135
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since capture wrote nothing to standard error, though nothing from it reached the agent's view
- **Fact:** A hook that exits with success and prints nothing on standard output does not steer the agent, while exit 2, or JSON on standard output, can block a call or send Claude back to work. A hook that fails otherwise lets the command and the session go on, unless it sets `onFailure` to `block`.
  - **Relied on:** R13, R298, T14, T319, DR-031, DR-315
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** A command hook runs in the current directory, or, where that no longer exists, in the first that still exists of the directory the session started in, the project root, the home directory and the system's temporary directory.
  - **Relied on:** R54, R76, T46, DR-188
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** Claude Code gives each hook `${CLAUDE_PROJECT_DIR}`, the project root where the session started, which stays put when Claude enters a worktree.
  - **Relied on:** R3, R55, R76, T2, T44, DR-057, DR-187
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** Claude Code runs a hook's command with `sh -c` on macOS and Linux, in Git Bash on Windows, or in PowerShell where Git Bash is not installed, and in a PowerShell command rewrites `${CLAUDE_PROJECT_DIR}` into PowerShell's `${env:NAME}` form.
  - **Relied on:** R13, T14, DR-007, DR-031
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** Where Git Bash is not installed, Claude Code runs a hook's command in PowerShell, and its documentation does not say whether that is Windows PowerShell 5.1 or PowerShell 7; a hook may name its shell as `bash` or `powershell`.
  - **Relied on:** R307, T317, DR-314
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-24

## A5. What a session loads comes from its settings and the branch it starts on, and a project's settings cannot set the variables that name a person's home folder or the `XDG_*` variables.

- **Rests on it:** R1, R37, R93, R103, R104, R160, R169, R194, R334, R336, T3, T33, T34, T35, T36, T41, T60, T66, T119, T134, T156, T223, T225, T226, T230, T232, T233, T234, T235, T236, T237, T360, T361, T362, T386, T394, DR-022, DR-041, DR-050, DR-071, DR-081, DR-093, DR-126, DR-142, DR-143, DR-145, DR-183, DR-186, DR-188, DR-201, DR-202, DR-244, DR-258, DR-259, DR-343, DR-346, DR-347
- **If it is wrong:** If a person's own pick of an environment took precedence over a repository's, the README's advice to keep it with the clone's local settings would be more than needed, and if the local settings did not, a person could not keep a repository's choice of environment from opting them in (T156). If a project's settings could set `HOME`, the `XDG_*` variables, or on Windows `HOMEDRIVE`, `HOMEPATH` or `USERPROFILE`, a repository could point both the step's reading of the opt-in and git's at configuration files of its own, to opt every contributor in or to hide an opt-out, so their usage would be published without their consent (T3, T119), as a hook that its settings register already could by changing the person's own configuration (A62). On Windows, such a folder could lie on a network path, which the step's check that the folder exists would reach. If a session loaded more from its branch than the rules expect, the rules that keep sessions off untrusted branches would not be enough (T34, T35, T66), and if the vendored skills did not load, agents would build without them unless they read their files (T35). If a settings file's `env` could not replace the session's `GIT_CONFIG_` variables, the README would warn of an undoing that cannot happen, and nothing else would change (R194, T134). If a folder's `CLAUDE.md` loaded at other moments than these facts say, or a later release changed when, an agent could take a folder's rules as in front of it when they are not, which the root's rule to read a folder's file unless its text is in front of the agent answers (T223, T235, DR-259), and if a project's cloud thread loaded none, as the documentation of projects says, the folder files would reach the owner's sessions only when the agent reads them, and another repository's would not load beside these (T232). If a file that these facts leave out loaded as instructions, or a context file could hide text in a way that they do not name, it would steer without the review that the root's list of what steers asks for (T225, T226). If a setting, a variable or an agent's definition kept the context files from loading in more ways than these, more sessions and agents would work without the rules than the threat model names (T230, T233, T234), and if a memory or a project's instructions loaded at other moments, a moved rule's old wording would reach other sessions (T236). If a thread could not add a repository partway through its task, or listed fewer skills than these facts say, another repository's rules and skills would reach work here by fewer routes than T232 names, and if Claude could start Claude Code's own `/verify`, a review lane could run it without the person (T232). If Claude Code read a project's servers from more files than `.mcp.json`, or started them without asking in more kinds of session than these facts say, a server that a pull request adds could run with fewer checks than T237 names (T237).
- **Fact:** Environment variables that a repository's `.claude/settings.json` sets reach every process Claude Code starts, hooks included.
  - **Relied on:** R37, R160, R169, T3, T36, T119, DR-071, DR-183, DR-188
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code applies a repository's `.claude/settings.local.json` over its `.claude/settings.json`, hooks and environment variables among what it can set, and keeps it out of git only when Claude Code itself writes the file, so a repository can track one, which then needs the folder's trust as the other does.
  - **Relied on:** R93, T60, T119, DR-186, DR-188
  - **Checked:** documented: <https://code.claude.com/docs/en/settings>, read 2026-11-03
- **Fact:** An Anthropic-hosted environment's ID that a repository's `.claude/settings.json` gives in `remote.defaultEnvironmentId` takes precedence over the environment that a person picks with `/remote-env`, which Claude Code writes to their user settings, for the cloud sessions that `claude --cloud` starts from that clone, while the same key in the clone's `.claude/settings.local.json` takes precedence over the repository's.
  - **Relied on:** R194, T156
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, <https://code.claude.com/docs/en/settings>, <https://code.claude.com/docs/en/settings-reference>, read 2026-11-10
- **Fact:** A value that a settings file's `env` sets replaces the same variable exported in the shell that Claude Code starts from, though not one that the Claude Desktop app or a self-hosted environment's runner sets when it starts the session, and the variables that project and local settings cannot set do not include git's `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>` or `GIT_CONFIG_VALUE_<n>`.
  - **Relied on:** R194, T3, T134, DR-201
  - **Checked:** documented: <https://code.claude.com/docs/en/settings-reference>, read 2026-11-10
- **Fact:** Claude Code does not let a project's settings set `HOME` or the `XDG_*` variables, as its documentation says.
  - **Relied on:** R1, R37, R103, R104, T3, T41, T119, DR-050, DR-183, DR-202
  - **Checked:** documented: <https://code.claude.com/docs/en/settings-reference>, read 2026-11-01
- **Fact:** Claude Code does not let a project's settings set `HOMEDRIVE`, `HOMEPATH` or `USERPROFILE`, from which the step and git take the home folder on Windows when `HOME` is not set.
  - **Relied on:** R104, T3, T119, DR-183
  - **Checked:** not yet: none will, since no test may reach Claude Code, and its documentation, read 2026-11-08, names `HOME`, `TMPDIR`, `TMP`, `TEMP` and the `XDG_*` variables among the folder variables that a project's settings cannot set, but none of these three
- **Fact:** `/clear` and compaction rerun the session-start hooks from the working tree, so a branch checked out during a session acts like one the session started on.
  - **Relied on:** T34, T35, DR-081, DR-142
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** A session loads `CLAUDE.md`, skills, settings and hooks from the branch it starts on, and its start-up hooks run with the session's credentials, in a cloud session installing the development tools with the owner's account.
  - **Relied on:** T34, T35, T66, T386, T394, DR-081, DR-126, DR-145, DR-244
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code loads at a session's start the `CLAUDE.md` and `CLAUDE.local.md` of the folder where the session starts and of each folder above it, and those of a folder below it once Claude reads, writes or edits a file in that folder, a read including a view of one such file by `cat`, `nl`, `bat`, `batcat`, `head`, `tail`, `sed -n`, `grep`, `egrep`, `fgrep` or `rg` with no pipe or redirect; after a compaction it loads the file at the project's root again, and a lower folder's only once a file there is opened again.
  - **Relied on:** T223, T233, T235, DR-259
  - **Checked:** documented: <https://code.claude.com/docs/en/memory>, <https://code.claude.com/docs/en/tools-reference>, read 2026-11-19
- **Fact:** A lower folder's `CLAUDE.md` also loads for a view of one of its files that is joined to other commands by `&&` or `;`, and for no view whose output is piped, that names its file from a folder that it changes into first, or that edits a file in place, and for no search by Claude Code's own search tool.
  - **Relied on:** T223, T235
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; in a project's cloud thread on 2026-11-19, Claude Code 2.1.328 loaded a folder's file for a view joined to other commands by `&&` or `;`, and for none of the others
- **Fact:** A project's cloud thread starts with the root `CLAUDE.md` of each repository of the project loaded, whether or not its task touches that repository.
  - **Relied on:** T34, T232, T233
  - **Checked:** documented: <https://code.claude.com/docs/en/claude-projects>, read 2026-11-19
- **Fact:** A project's cloud thread can add a repository to itself partway through its task, whose `CLAUDE.md` was not there when the thread started, and the next thread starts without it.
  - **Relied on:** T232, T233
  - **Checked:** documented: <https://code.claude.com/docs/en/claude-projects>, read 2026-11-19
- **Fact:** A project's cloud thread loads none of a repository's skills, `.mcp.json` servers or `.claude/settings.json`, the plugins that the settings enable and their `claudeMdExcludes` among it, as the documentation of projects says.
  - **Relied on:** T232, T237, DR-258
  - **Checked:** documented: <https://code.claude.com/docs/en/claude-projects>, read 2026-11-19
- **Fact:** In a project's cloud thread, the skills that Claude can run include those under `.claude/skills/` of each of the project's repositories, and a skill of another repository's can share its name with a command that the root `CLAUDE.md` names.
  - **Relied on:** T232
  - **Checked:** not yet: none will, since no test may reach Claude Code; in a project's cloud thread on 2026-11-19, Claude Code 2.1.328 listed this repository's skills and another repository's, a skill named `verify` among them, while the documentation of projects, read that day, says that a thread loads no repository's skills
- **Fact:** In a project's cloud thread, a `CLAUDE.md` below a repository's root loads as it does in other sessions.
  - **Relied on:** T223, T232, T235
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; in a project's cloud thread on 2026-11-19, Claude Code 2.1.328 loaded this repository's `docs/CLAUDE.md` and `tests/CLAUDE.md` when Claude read files in those folders, while the documentation of projects, read that day, says that a thread loads no `CLAUDE.md` below a repository's root
- **Fact:** A folder added to a session with `--add-dir` loads its `CLAUDE.md` files only while the variable `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` is set to `1`.
  - **Relied on:** T233
  - **Checked:** documented: <https://code.claude.com/docs/en/memory>, read 2026-11-19
- **Fact:** Claude Code's built-in Explore and Plan agents start without the `CLAUDE.md` files that a session loads at its start, as does an agent whose definition sets `omitClaudeMd`, while other subagents start with them, and a lower folder's file loads for such an agent when it works with a file there; a skill whose front matter sets `context: fork` runs its steps in the agent that it names.
  - **Relied on:** T232, T234
  - **Checked:** documented: <https://code.claude.com/docs/en/sub-agents>, read 2026-11-19
- **Fact:** A subagent does not start with the files of the lower folders that the agent which started it has loaded.
  - **Relied on:** T223
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; in a project's cloud thread on 2026-11-19, a general-purpose subagent that Claude Code 2.1.328 started reported that its context held the root `CLAUDE.md` of each of the project's repositories, and neither `docs/CLAUDE.md` nor `tests/CLAUDE.md`, which the agent that started it had loaded
- **Fact:** Claude Code skips each `CLAUDE.md` whose path a pattern of the setting `claudeMdExcludes` matches, a setting that a person's, a project's, a clone's local or an organization's managed settings can hold, and loads no `CLAUDE.md` while the variable `CLAUDE_CODE_DISABLE_CLAUDE_MDS` is set to `1`, nor any `CLAUDE.md`, skill, plugin or hook while `CLAUDE_CODE_SAFE_MODE` is set to `1`; with the instructions setting `managed-only`, which it reads only from a person's own settings, a settings file given at launch or an organization's managed settings, it leaves the project's `CLAUDE.md` files out at launch and still loads a lower folder's `CLAUDE.md` on demand.
  - **Relied on:** T230
  - **Checked:** documented: <https://code.claude.com/docs/en/memory>, <https://code.claude.com/docs/en/env-vars>, read 2026-11-19
- **Fact:** Claude Code loads as instructions, beside a folder's `CLAUDE.md`, its `CLAUDE.local.md` and the rules files under its `.claude/rules/`, and an `AGENTS.md` where no `CLAUDE.md` or `CLAUDE.local.md` is in the session's folder or above it, or where a setting asks for both; a subagent that works in a worktree under `.claude/worktrees/` keeps the instruction files of the conversation that started it, and loads neither the `CLAUDE.md` nor the rules at that worktree's root.
  - **Relied on:** T225
  - **Checked:** documented: <https://code.claude.com/docs/en/memory>, <https://code.claude.com/docs/en/worktrees>, read 2026-11-19
- **Fact:** Claude Code drops a block-level HTML comment from a `CLAUDE.md` before the agent reads it, and reads `@` followed by a path as an import of that file, whose text loads with it.
  - **Relied on:** T226
  - **Checked:** documented: <https://code.claude.com/docs/en/memory>, read 2026-11-19
- **Fact:** Claude Code loads the start of its own memory of a repository into each session there, and each of a project's cloud threads starts with the project's memory and with its instructions, text that a person sets or asks Claude to change.
  - **Relied on:** T236
  - **Checked:** documented: <https://code.claude.com/docs/en/memory>, <https://code.claude.com/docs/en/claude-projects>, read 2026-11-19
- **Fact:** `.claude/settings.json` makes Claude Code load the vendored Superpowers skills into a session that starts in the clone's folder and reads the repository's settings, and a session started outside the repository does not have them.
  - **Relied on:** T33, T35, DR-142, DR-143, DR-258
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** A Claude Code plugin does not install itself in a fresh session, and a repository's own session-start hook can install one for everyone.
  - **Relied on:** DR-022, DR-041
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code's own `/simplify`, `/security-review` and `/code-review` are commands that a session here can run, in a context separate from the one that built the change.
  - **Relied on:** DR-093
  - **Checked:** not yet: `add-pr-cost-calculator` task 5.1 checks it, by running them
- **Fact:** Claude Code's own `/verify` is a skill that Claude cannot start on its own, so that a person starts it.
  - **Relied on:** DR-093, T232
  - **Checked:** documented: <https://code.claude.com/docs/en/sub-agents>, read 2026-11-19
- **Fact:** Claude Code reads the MCP servers of a project from a `.mcp.json` at its root, a server that runs as a local command among them, asks before it uses them in an interactive session, and loads them without asking in a `claude -p` run, an Agent SDK session or a cloud session outside a project's threads.
  - **Relied on:** T237
  - **Checked:** documented: <https://code.claude.com/docs/en/mcp>, read 2026-11-19
- **Fact:** Claude Code refuses a command that a `deny` rule of its settings matches, and asks before one that an `ask` rule on a command's text matches, whatever an `allow` rule or the mode would let run, in auto mode too, each part of a joined command read by itself and past the variables set before it; `*` in a rule stands for any text, a rule for `Bash` does not hold for PowerShell, and no rule reads what a script or another program starts.
  - **Relied on:** R336, T361, T362, DR-346, DR-347
  - **Checked:** documented: <https://code.claude.com/docs/en/permissions>, <https://code.claude.com/docs/en/permission-modes>, read 2026-12-25
- **Fact:** An `ask` or a `deny` rule wins over the `allowed-tools` of a skill's front matter, with which a skill lets its tools run without a prompt.
  - **Relied on:** R336, T361, T362, DR-346, DR-347
  - **Checked:** not yet: none will, since no test may reach Claude Code; its documentation of skills, read 2026-12-25, says so of the commands that a skill's own text runs as it loads, and that a skill's grant lets a tool run without asking, as an `allow` rule does
- **Fact:** Where a person's own skill and a project's share a name, Claude Code runs the person's own.
  - **Relied on:** R334, T360, DR-343
  - **Checked:** documented: <https://code.claude.com/docs/en/skills>, read 2026-12-25

## A6. The agent runs git in forms that capture recognises, and acts on GitHub as the owner's own account.

- **Rests on it:** R7, R26, R33, R48, R52, R56, R79, R80, R82, R87, R112, T8, T10, T19, T32, T62, T64, T65, T189, T233, DR-007, DR-316, DR-013, DR-014, DR-030, DR-034, DR-035, DR-055, DR-070, DR-111, DR-128, DR-140, DR-141, DR-144
- **If it is wrong:** Commits made in other forms, through a wrapper, an alias, another tool or a person, would get no ledger file, so their calls would wait for a later commit or reach none (T8), and a change of branch made that way would send calls to the next branch (T19). If an agent could not read back and remove a link that a tool adds, private references would reach the public repository (T32, T65), as they would from a session that works here without the root, which says to remove one (T233), and if agent sessions had an identity of their own, rulesets could hold what only `CLAUDE.md` holds today (T64).
- **Fact:** Claude Code applies the aliases and functions of the person's shell start-up file to every Bash command, so git run through one of them does not match the hook's condition.
  - **Relied on:** R7, R82, T8, T19, T189, DR-030
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** The agent's Bash command runs in a shell that reads it as a POSIX shell does: quoting, here-documents, substitutions, `&&`, `;`, `||`, pipes, `&`, subshells and groups.
  - **Relied on:** R48, R79, R82, R112, T8, T10, DR-034, DR-128
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code's PowerShell tool is on by default on Windows for claude.ai and Console accounts, always on there without Git Bash, and can be turned on elsewhere, and hooks registered for Bash never run for its commands.
  - **Relied on:** R7, T8, T19, DR-007
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** The agent itself makes the pull request's commits, through the Bash tool, with a command whose text runs `git commit`.
  - **Relied on:** R7, R82, T8, DR-316, DR-013, DR-128
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the agent and its subagent commit through the Bash tool, each with a command whose text ran `git commit`
- **Fact:** Claude writes its commits in forms that capture recognises: `git` as a top-level command in the foreground, not behind a wrapper, an alias or another command's output.
  - **Relied on:** R82, T8, T10, T19, DR-013, DR-030, DR-034
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the agent run git as a top-level command, with no alias or wrapper, often joined to a `cd` or another command by `&&` and sometimes inside a script that it wrote, and commit the skeleton's own files with `-F`, on purpose, in a form that capture does not recognise, while its subagent committed only in the recognised form that it was asked for
- **Fact:** An agent that finds an unfamiliar `.pr-cost/` file staged, in its status or in its commit leaves it alone, and does not unstage, delete or clean it up.
  - **Relied on:** R52, R56, R87, T8, T10, DR-013, DR-014, DR-035, DR-055
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the subagent report the ledger file in its commit and leave it alone
- **Fact:** Agent sessions act on GitHub as the owner's own account, so GitHub cannot tell an agent's approval, merge, tag or settings change from the owner's.
  - **Relied on:** R26, T62, T64, DR-111, DR-140, DR-141, DR-144
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw the pull request opened through GitHub's API by the account that later merged it and that the workflow's runs named as their actor, with nothing on GitHub to tell the agent's actions from the owner's
- **Fact:** Tools that Claude Code sessions use can add a link to a Claude session, or an identifier from one, to a commit or a pull request's text.
  - **Relied on:** R33, T32, T65, T233, DR-070
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw session links added to the commit trailers that the agent wrote and to the pull request's text, and that text rewritten after it was opened with another footer that also linked to the session
- **Fact:** An agent can read back the text it posted and remove such a link before it does harm.
  - **Relied on:** R33, T32, T65, DR-070
  - **Checked:** not yet: none will, since no test may reach Claude Code; where an agent does not remove one, `tests/test_repository.py::test_no_commit_beyond_the_base_carries_a_private_reference` and the base commit's check of a pull request's text, `tests/test_private_references.py::test_the_command_fails_and_names_what_it_found_without_the_text`, fail on it once it is pushed or posted
- **Fact:** The shell splits a Bash command's text into its separate commands by rules that the text alone shows.
  - **Relied on:** R79, R80, T8, T10, DR-128
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.2 checks it

## A69. Claude Code loads the plugin into a project's cloud threads and a person's terminal sessions, runs its hooks there, and registers the hooks of one plugin of a given name.

- **Rests on it:** R179, R182, R185, R188, R322, T8, T59, T130, T135, T141, T185, T319, DR-197, DR-203, DR-206, DR-315
- **If it is wrong:** If the plugin did not load into a project's cloud threads, or its hooks did not run there, those threads would record nothing, as before the plugin, with nothing to say why (T8), and if a plugin added in a project's settings reached the threads already running, the pages that say it reaches only new threads would send a person to a new thread where the one already open would do (R185). If another copy of the same name loaded in place of the person's with no sign, or the two loaded together, the person could not tell what runs (T135), and if two copies of one name both ran their hooks, each event would run the step twice, which the shared store records once (T130, DR-206). If a plugin loaded in place ran from a copy, or a copied one from its source folder, the checksum that the plugin's command carries would guard another file than the one that runs (T59). If a plugin could run what a key, a file at a default path or a handler beyond those that the checks read declares, it could run what its zip's list of files and its checksum do not show (R188, T141).
- **Fact:** Claude Code loads into each new cloud thread of a project the plugins that the person adds in the project's settings, and a change there reaches new threads only.
  - **Relied on:** R179, R185, R322, T8, T185, T319, DR-197, DR-203, DR-315
  - **Checked:** documented: <https://code.claude.com/docs/en/claude-projects>, read 2026-11-09
- **Fact:** A plugin turned on for a person's claude.ai account, among them those that their organization turns on for its members, loads in their terminal sessions signed in with that account, hooks included, and one that the organization marks as required loads even if the person turned it off.
  - **Relied on:** R179, R182, T8, DR-197
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/loading>, read 2026-11-09
- **Fact:** The plugin's hooks run in a project's cloud thread, from the copy synced from the person's account, at the same events as a repository's hooks run elsewhere, with the condition `Bash(git *)` holding as it does there.
  - **Relied on:** R179, T8, DR-197
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 saw the uploaded plugin's hooks run in a project's cloud thread at each event that it registers and that the run reached, with one log line for each event, from the build whose capture script was, by SHA-256, that of the commit the run was made from, and did not exercise `Bash(git *)`, which the skeleton's hooks do not use
- **Fact:** Claude Code registers the hooks of one enabled plugin of a given name, the copy that managed settings turn on or else the one that it loads first, and `/plugin` names that copy in a terminal session, while a cloud session offers no `/plugin` command.
  - **Relied on:** T130, T135, DR-197, DR-206
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/loading>, <https://code.claude.com/docs/en/claude-code-on-the-web>, read 2026-11-09
- **Fact:** A plugin loaded in place, as with `--plugin-dir`, from a skills folder or from a marketplace added by a local path, runs from its source folder, whose changes reach the session at its next start or at `/reload-plugins`, while every other marketplace plugin is copied into Claude Code's cache and loads from the copy.
  - **Relied on:** T59, DR-197
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/loading>, read 2026-11-09
- **Fact:** A plugin's manifest can declare MCP servers, which can come from an address, monitors and the plugins that it depends on, Claude Code also reads MCP servers from `.mcp.json` and monitors from `monitors/monitors.json` in the plugin's folder, and a hooks file can hold handlers that are not commands, among them HTTP hooks, which send an event's input to an address.
  - **Relied on:** R188, T141, DR-197
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/manifest-reference>, <https://code.claude.com/docs/en/plugins/components>, <https://code.claude.com/docs/en/hooks>, read 2026-11-09
- **Fact:** A plugin's hooks get `CLAUDE_PLUGIN_ROOT`, the folder that Claude Code loaded the plugin from, and `CLAUDE_PROJECT_DIR`, so that the plugin's command can name the step's file in the plugin's own folder.
  - **Relied on:** R179, DR-197
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/components>, read 2026-11-09

## A73. Claude Code loads a subagent's definition from a clone's `.claude/agents/` as a session starts, a project's cloud thread among them, and runs the `PreToolUse` hook in the definition's own front matter before each of that subagent's tool calls, refusing a call where the hook exits 2.

- **Rests on it:** T393, T397, T398, T399, DR-368
- **If it is wrong:** If a project's cloud thread did not load the reviewer's definition, or loaded it and did not run its hook, a reviewer there would have no guard but its rules, and T393's further answer would hold nothing where the reviews run (DR-368). If a hook's exit 2 did not refuse the call, a refused push would run.
- **Fact:** A project subagent is a Markdown file in `.claude/agents/` whose front matter can name its tools and give hooks scoped to it, a `PreToolUse` hook among them, which runs before each of the subagent's tool calls when it is started through the Agent tool; a hook that exits 2 refuses the call; and a definition's hooks are skipped until the folder that holds it is trusted, where trusting a folder above it is not enough and a session started with `-p` does not count, with only an error in the debug log.
  - **Relied on:** T393, T397, DR-368
  - **Checked:** documented: <https://code.claude.com/docs/en/sub-agents>, read 2026-12-29
- **Fact:** A hook's matcher `*` matches every tool, a connector's among them; a command hook's `shell` of `bash` runs it in Git Bash on Windows and in `sh` elsewhere, where without it Windows without Git Bash runs it in PowerShell; and with `onFailure` of `block`, from Claude Code 2.1.295, a hook that fails or times out blocks the call, where without it only exit status 2 does.
  - **Relied on:** T398, T399, DR-368
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-12-29
- **Fact:** A project's cloud thread loads the definitions in each clone's `.claude/agents/` from the branch that the clone is on as the thread starts, and not one written there later in the session.
  - **Relied on:** T393, DR-368
  - **Checked:** not yet: none will, since a thread loads a definition only from the default branch, so that the first review in a project's cloud thread after the merge observes it, by the definition's first command, which the hook refuses; a thread on 2026-12-29 listed the definitions that another clone's default branch holds, and did not find one written into this clone during the session
- **Fact:** Claude Code runs the hook of the reviewer's definition, as `.claude/agents/reviewer.md` gives it, in a session started on this repository, on every tool of the reviewer, including where it runs in the background, and refuses the calls that the hook refuses.
  - **Relied on:** T393, T397, T398, T399, DR-368
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.75 checks it, in a session that the owner starts on this change's branch, which also records whether the folder was trusted and the reviewer's tools

## A72. A person adds the plugin on claude.ai by uploading a zip or by adding a GitHub repository as a marketplace, whose plugins then update from its default branch when the person checks for updates or turns on syncing, with nothing to accept.

- **Rests on it:** R183, R184, R187, R190, T132, T133, T136, T138, T140, T143, T185, T192, T266, DR-203, DR-204, DR-205
- **If it is wrong:** If claude.ai read a marketplace from another file or another branch than the one that CI checks, the check would hold one folder while the marketplace served another (T132, DR-204, DR-205). If the marketplace's updates waited for the person to accept them, the README's account of the two ways to install the plugin would be wrong (R187), and if an uploaded zip were not what runs, the checksum that the person checked would not be of what runs (T133). If an entry's fields acted otherwise than the documentation says, the check of the root file would hold less than it claims (R190, T140), and if a pinned ref did, the README's account of a pin would be wrong (R187, T138), and if a person's plugin did not update as described, the release that writes their ledger files would not be the one that the README describes (T136). If Claude Code cloned a marketplace otherwise than with the person's own git, the line endings that the person's git writes would not reach the plugin's folder, and T143 would have one route fewer. If Claude Code kept its clone of a marketplace, or its copy of a plugin, in a folder whose path on Windows is longer than 100 characters, a clone of this repository's marketplace there could pass the limits that Windows sets on a path's length, which the rule on tracked paths leaves room for only below that length (T266).
- **Fact:** On claude.ai a person adds a plugin to their account by uploading a `.zip` that holds one `.claude-plugin/plugin.json`, or by adding a GitHub repository as a marketplace by its address.
  - **Relied on:** R183, R187, T133, T185, T192, DR-203
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it, since the pages that say so are claude.ai's own, on a host that the assumptions' test does not list; the walking skeleton's run on 2026-11-17 saw the owner add the plugin by uploading its zip, while adding it as a marketplace was not tried
- **Fact:** A marketplace's file is `.claude-plugin/marketplace.json` at its repository's root, unless a settings entry names another path.
  - **Relied on:** R184, T132, DR-205
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/marketplace-reference>, read 2026-11-09
- **Fact:** A marketplace that a person adds on claude.ai by its repository's address is read from the repository's default branch, and a new version of its plugin reaches the person's account when they check for updates, or by itself once they turn on syncing, with nothing to accept once it has synced.
  - **Relied on:** R184, R187, T132, T136, DR-203, DR-204
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it, since the page that says so is claude.com's own, on a host that the assumptions' test does not list
- **Fact:** `/plugin marketplace add owner/repo#ref` pins a marketplace to a branch or a tag, and the documentation does not say which it takes when a branch and a tag share the name.
  - **Relied on:** R187, T138, DR-203, DR-205
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/install>, read 2026-11-09
- **Fact:** Claude Code clones a marketplace that a person adds from its command line with the git on their machine and the credentials that its configuration gives, such as their credential helpers and `core.sshCommand`.
  - **Relied on:** T143
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/install>, read 2026-11-09
- **Fact:** Claude Code keeps its clone of a marketplace, and its copy of each plugin, in folders below the person's home folder, whose own paths on Windows, with the home folder's, hold no more than 100 characters.
  - **Relied on:** T266
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 records in which folders they lie
- **Fact:** Claude Code combines a marketplace's entry for a plugin with the plugin's manifest: with `strict` at its default, it appends the entry's commands, agents and skills to the plugin, and the entry's hooks replace the manifest's per event, while `"strict": false` beside any of those stops the plugin loading, and `"defaultEnabled": false` starts it turned off.
  - **Relied on:** R190, T140, DR-205
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/marketplace-reference>, read 2026-11-09
- **Fact:** Claude Code takes a plugin's version from its manifest, then from its marketplace entry, and, for a plugin that a Git-hosted marketplace lists by a relative path, from the commit of its installed folder, while a plugin from a marketplace that claude.ai hosts takes the version that claude.ai records, and it copies only a plugin's own folder, leaving out the files outside it.
  - **Relied on:** R183, R184, DR-204
  - **Checked:** documented: <https://code.claude.com/docs/en/plugins/loading>, read 2026-11-09

## A70. A project's cloud thread starts in a folder that holds each of its clones directly inside it, and its machine pauses after a turn and resumes with its files.

- **Rests on it:** R180, R185, R308, T120, T128, T131, T193, T232, T233, T322, DR-197, DR-198, DR-199, DR-307
- **If it is wrong:** If a thread's clones lay deeper in its folder, a plugin's start run would meet none of them, so a thread's first calls in a clone would be left out and flagged for consent until a run met that clone (R180, DR-198). If more of a thread's calls named its folder than the design expects, its figure would be lower still (T128). If a pause rebuilt the machine instead of resuming it, every pause would lose the calls that wait for a commit (T131), and if a resume changed what the fingerprint of the opt-in's files holds, every pause would end the session's interval and drop those calls, with a flag for consent (T120). If a thread started elsewhere than in a folder above its clones, which clones' context files load at its start, and so how far another repository's rules reach work here, would differ from what the threat model says (T232, T233).
- **Fact:** A cloud session with several repositories starts in a folder above its clones.
  - **Relied on:** R180, T193, DR-198
  - **Checked:** documented: <https://code.claude.com/docs/en/settings>, read 2026-11-09
- **Fact:** A project's cloud thread, with one repository or several, starts in a folder that holds each clone directly inside it and is in no repository, and that folder is the project directory that its hooks get.
  - **Relied on:** R180, T128, T232, T233, DR-198, DR-199
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 saw a thread start in a folder that held its clone directly inside it and was in no repository
- **Fact:** A thread's calls name that folder as their working directory until Claude moves into a clone, and a subagent's calls name it too.
  - **Relied on:** T128, DR-199
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 saw its calls name that folder until Claude moved into the clone, and again whenever Claude's directory went back to it, while its subagent, started after the move, named the clone, so whether a subagent's calls name the folder could not be told
- **Fact:** A new thread's start run comes before its first prompt is written to the transcript.
  - **Relied on:** R180, DR-198
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 could not tell, since the skeleton registers no start hook
- **Fact:** A thread's sandbox pauses between turns and resumes when the thread continues, and one that cannot be resumed continues from a fresh clone.
  - **Relied on:** T131, DR-197
  - **Checked:** documented: <https://code.claude.com/docs/en/claude-projects>, read 2026-11-09
- **Fact:** After a thread's machine pauses and resumes, Claude's current directory is the thread's folder again, whatever clone Claude had moved into, so the calls that follow name that folder until Claude moves into a clone again.
  - **Relied on:** R185, T128, DR-199
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 saw it after a resume
- **Fact:** A pause runs the session-end hooks and the resume runs the start hooks, with the same session and transcript, and a resumed machine keeps its files.
  - **Relied on:** T131, DR-197
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 saw the session-end hooks run while the thread waited between turns, as a pause runs them, and the machine resume with its files, while whether the resume ran start hooks could not be told, since the skeleton registers none
- **Fact:** A resumed machine keeps the device and inode numbers, sizes and modification times of the person's global git configuration files, so that a pause and a resume change nothing that the fingerprint of the opt-in's files holds.
  - **Relied on:** T120, T131
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 could not tell, since it did not read those details of the files
- **Fact:** A cloud session's clone has an `origin` remote whose URL, as git gives it without the session's `GIT_` variables, is an address on `github.com` that names the repository.
  - **Relied on:** R308, T322, DR-307
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; a cloud session on 2026-11-24 gave such an address

## A71. A line in a cloud environment's setup script reaches the global git configuration of each new session in that environment, and an organization can share an environment with its members.

- **Rests on it:** R1, R185, R186, R194, R199, T3, T4, T116, T134, T145, T154, T155, T185, T230, DR-201, DR-202, DR-212
- **If it is wrong:** If the line did not reach a session's global git configuration, or Claude Code's own setup of a session wrote over it, a person who added it would record nothing, with nothing to say why (R185, DR-201). If a shared environment's setup script did not run in each member's session there, the organization's option would opt no one in (R186, T134). If an environment's variables did not reach a running session's hooks, or the `GIT_CONFIG_` variables that a cloud session sets for itself replaced them, the opt-out that the README gives for an environment would not turn capture off there (R194, T3, T134). If `/hooks` did not run in a cloud session, a person there could not see the hooks that run, as the README says they can (R186, R194). If a restored machine ran the setup script again, an opt-out made in a running session would last only until its next restore (T154). If a member could change a shared environment, or a shared personal environment changed its ID, the README's section on organizations would say what does not hold (R186, T134), and if `CLAUDE_CODE_REMOTE` were `true` on a person's own computer, the organization's hook that the README gives would write the opt-in there too (T155), and if a `SessionStart` hook did not run again after `/clear` or a compaction, an opt-out in a running session would hold longer than the README says (R194, T3, T134, T155). If a cloud session's pushes and pull requests were not the person's, what a session spends would be traced to the person by less than the README's short start says (R199, T4, T116, T145, DR-212). If an environment's variables did not reach Claude Code itself, none of them could keep the context files from loading in its sessions (T230).
- **Fact:** A cloud environment's setup script runs as root, before Claude Code starts, the first time a session starts in the environment, and the files that it writes are the starting point of the environment's later sessions until the script or the allowed hosts change or that snapshot expires after about seven days, and it does not run again when an idle machine is restored.
  - **Relied on:** R1, R185, T154, T185, DR-201
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, read 2026-11-09
- **Fact:** `git config --global` in the setup script writes the global git configuration of the user who runs the session, and Claude Code's own setup of a session leaves the line there.
  - **Relied on:** R1, R185, T3, DR-201
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 saw the line reach the session's global git configuration from the file in the home folder, and Claude Code's own setup leave it there
- **Fact:** An existing session reads an environment's variables again when its machine is restored or rebuilt, so that a change to them reaches it from then on, while a change to the setup script reaches it only when its machine is rebuilt.
  - **Relied on:** R194, T3, T134, T230
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, read 2026-11-09
- **Fact:** An environment's variables reach the hooks that its sessions run, and the `GIT_CONFIG_` variables that a cloud session sets for itself leave those that the environment sets in force, in a hook's environment and in the shell of the commands that the agent runs, so that git reads there the `GIT_CONFIG_` variables that the environment sets.
  - **Relied on:** R194, T3, T134
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; in a project's cloud thread on 2026-11-10, whose environment sets none, Claude Code started the agent's shell with the session's own pairs from the first index, while its own process started with no `GIT_CONFIG_` variable; the walking skeleton's run on 2026-11-17 could not tell, since the skeleton does not look for them
- **Fact:** An Owner of a Team or Enterprise organization can create an environment shared with every member, which appears in each member's selector, and an organization's default fills a member's selector until they pick another, while a project's threads use the project's environment.
  - **Relied on:** R186, T134, DR-202
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, read 2026-11-09
- **Fact:** A member sees a shared environment's configuration read-only, and only an Owner edits it; an Owner can also share an environment of their own, which keeps its ID, so that the sessions that already use it are unaffected, and every member can then start sessions in it; and a Claude Tag channel's sessions use the organization's shared or self-hosted environments, as its default environment can be.
  - **Relied on:** R186, T134
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, read 2026-11-10
- **Fact:** A cloud session's environment carries `CLAUDE_CODE_REMOTE` as `true`, and it is never `true` on a person's own computer.
  - **Relied on:** R186, T155
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, read 2026-11-10
- **Fact:** An organization's server-managed settings run their hooks in its members' sessions in Anthropic-hosted environments, as its managed settings run theirs in their terminal sessions, and `/hooks` labels each hook with where it comes from.
  - **Relied on:** R186, T134, T155, DR-202
  - **Checked:** documented: <https://code.claude.com/docs/en/cloud-environments>, <https://code.claude.com/docs/en/hooks>, read 2026-11-09
- **Fact:** A `SessionStart` hook runs as a session starts or resumes, and again after `/clear` or a compaction.
  - **Relied on:** R186, R194, T3, T134, T155
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-11
- **Fact:** `/hooks` runs in a cloud session and lists the hooks that run there.
  - **Relied on:** R186, R194
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; the walking skeleton's run on 2026-11-17 could not tell, since its steps did not call for `/hooks`
- **Fact:** Projects are not offered on Team or Enterprise plans yet.
  - **Relied on:** R186, DR-202
  - **Checked:** documented: <https://code.claude.com/docs/en/claude-projects>, read 2026-11-09
- **Fact:** A cloud session's commits name the author that git's global configuration there gives, `Claude` with the address `noreply@anthropic.com`, while the pushes and the pull requests that carry them are made with the person's own GitHub account.
  - **Relied on:** R199, T4, T116, T145, DR-212
  - **Checked:** not yet: `add-pr-cost-calculator` task 7.2 checks it; in a project's cloud thread on 2026-11-10, git's global configuration gave that name and address, and the walking skeleton's run on 2026-11-17 saw its commits name that author, and its pushes and pull request made with the person's account
- **Fact:** A cloud session reads neither the person's own Claude Code settings nor a plugin's options, which Claude Code keeps there.
  - **Relied on:** DR-201
  - **Checked:** documented: <https://code.claude.com/docs/en/settings>, <https://code.claude.com/docs/en/plugins/manifest-reference>, read 2026-11-09

## A25. Claude Code keeps the hook registrations it read at session start.

- **Rests on it:** R88, T59, DR-022, DR-211
- **If it is wrong:** A branch checked out during a session could change the registered command and the checksum that it carries, so that branch's hook file would run with the session's credentials, and T59's answer would not hold (T59). Claude Code's documentation says that it normally picks up direct edits to hooks in settings files, as a checkout that changes `.claude/settings.json` may be taken to be.
- **Fact:** Claude Code keeps the hook registrations it read at session start, so a hook file that a checkout changes is compared with the checksum the session started with (T59).
  - **Relied on:** R88, T59, DR-022, DR-211
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks it
- **Fact:** Claude Code normally picks up direct edits to hooks in settings files through its file watcher.
  - **Relied on:** T59
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01

## A61. A session that starts in a repository's folder runs the hooks that the repository's settings register, once the folder is trusted, unless it is a cloud thread of a project or a cloud session with several repositories.

- **Rests on it:** R7, R298, R322, T8, T65, T66, T319, T333, T334, T361, T362, T393, T394, T395, DR-126, DR-172, DR-315, DR-330, DR-346, DR-347
- **If it is wrong:** The calls of a session that starts in the repository's trusted folder and runs none of its hooks are never recorded, and the comment shows less than was used, with nothing to say why (T8). If a project's cloud thread ran the repository's hooks, the further answer to T65, a hook, would hold there too (T65).
- **Fact:** A cloud session with one repository, outside a project's threads, reads that repository's `.claude/settings.json`, since the file is part of the clone and the session starts inside it.
  - **Relied on:** R7, T8, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/settings>, read 2026-11-01
- **Fact:** In a cloud thread of a project, none of a repository's `.claude/settings.json` hooks, permission rules or `env` apply, and a cloud session with several repositories reads only the `enabledPlugins` and `extraKnownMarketplaces` keys of each repository's file.
  - **Relied on:** R7, R298, R322, T8, T65, T66, T319, T333, T334, T361, T362, T393, T394, T395, DR-126, DR-172, DR-315, DR-330, DR-346, DR-347, `add-pr-cost-calculator` task 7.1
  - **Checked:** documented: <https://code.claude.com/docs/en/settings>, read 2026-11-01
- **Fact:** An interactive session holds back the hooks of every settings file until the person accepts the folder's workspace trust dialog, while a `-p` or SDK session treats the folder as trusted.
  - **Relied on:** R7, T8, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01

## A36. Claude Code writes a call as lines that share one message id, with the call's final usage on each line that gives its stop reason.

- **Rests on it:** R2, R4, R11, R41, R42, R59, R95, T4, T7, T19, T27, DR-032, DR-033, DR-053, DR-131, DR-136
- **If it is wrong:** A call could be counted more than once, merged with another, read from partial usage or refused, and the figure would drift with no clear warning (T7, T19). If message ids could be guessed, or were held by others, a public entry could be linked to a session or a person (T4).
- **Fact:** Claude Code can write one call over several transcript lines that share its message id, and the earlier lines can give partial usage.
  - **Relied on:** R41, T7, DR-033
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw calls written over several lines that share one message id, in both transcripts, but no earlier line with partial usage
- **Fact:** Every line of a call that gives a stop reason gives the same final usage.
  - **Relied on:** R41, T7, DR-032, DR-033
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw it on every call
- **Fact:** Every call's lines follow one of three shapes: every line gives a stop reason, only the last line does, or no line does.
  - **Relied on:** R41, R42, R95, T7, DR-032, DR-033
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw only the shape in which every line gives a stop reason, since every call ended in a tool call
- **Fact:** The lines of a call that give no stop reason only ever under-count it, never over-count it.
  - **Relied on:** R42, R95, T7, T27, DR-032
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** What the lines of a call with no stop reason leave out is small enough to accept.
  - **Relied on:** R95, T7, DR-032
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** A call is over once a later call follows it in the same transcript, or once its agent has stopped, because the lines of different calls do not interleave.
  - **Relied on:** R42, T7, DR-032, DR-033
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw no lines of different calls interleave
- **Fact:** A message id belongs to one call only: every line that carries it is part of that call.
  - **Relied on:** R2, R41, R59, T7, T19, DR-033, DR-131, DR-136
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** A call that appears in more than one transcript carries the same message id, the same usage and the same facts in each.
  - **Relied on:** R11, R59, T7, T19, DR-033, DR-131
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since no message id was in both transcripts
- **Fact:** Message ids are neither public nor guessable, so the SHA-256 hash of one links a public ledger entry to nothing for anyone who does not hold the transcript.
  - **Relied on:** R2, R4, T4, DR-053, DR-136
  - **Checked:** not yet: none will, since no test may reach Claude Code

## A37. Claude Code only appends whole lines to a transcript, soon after each call.

- **Rests on it:** R7, R44, R108, T7, T8, T19, T42, DR-168, DR-172
- **If it is wrong:** A run that reads on from where the last one stopped would skip, repeat or misread calls, or read a call from a partial line (T42, T7). A long lag would carry calls made just before a commit to the next commit or to none (T8), and calls made before a change of branch to the next branch (T19).
- **Fact:** Claude Code only appends whole lines to a transcript and never rewrites or cuts earlier ones, so a run can read on from where the last one stopped.
  - **Relied on:** R44, R108, T7, T42, DR-168, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since the skeleton reads each transcript whole at each run and keeps no position or hash of what it read
- **Fact:** Claude Code ends every finished transcript line with a line break, so a line without one is still being written.
  - **Relied on:** R44, T7, T42, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw both transcripts end with a line break, while the skeleton drops what follows the last line break without counting it, so whether a run met a partial line could not be told
- **Fact:** Claude Code writes the transcript asynchronously, so the transcript can lag behind the conversation.
  - **Relied on:** R44, T42, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** A finished call's lines are on disk by a later run of the capture step, though not always by the time the hooks that follow the call run.
  - **Relied on:** R7, R44, T8, T19, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell whether a lag hid a finished call from the hooks that followed it

## A38. A subagent's calls are in a transcript of their own, and the transcripts leave out only the calls that Claude Code makes for its own tools.

- **Rests on it:** R2, R3, R11, R75, R78, R94, T8, T13, T40, DR-004, DR-012, DR-057, DR-138, DR-172
- **If it is wrong:** Calls that capture cannot find, or cannot tell from the main agent's, would be missing from the figure or counted under the wrong agent (T8). If the calls missing from the figure were more, or cost more, than those of Claude Code's own tools, the figure would be lower than the comment says by more than it suggests (T40).
- **Fact:** Claude Code writes a subagent's calls to a transcript of its own, in a `subagents/` folder under the session's, marked so that they can be told from the main agent's calls.
  - **Relied on:** R2, R75, T8, DR-138
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw them in a `subagents/` folder under the session's folder, each line marked as a sidechain and carrying an agent id, which the main transcript's lines did not, and the subagent's calls kept and staged for its commit
- **Fact:** Claude Code creates its worktrees under `.claude/worktrees/` inside the repository's folder, and a subagent may work in one of them.
  - **Relied on:** R3, R11, R78, T13, DR-012, DR-057
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 used no worktree, so could not tell
- **Fact:** A line's working directory still exists when capture runs, except a worktree that Claude Code removes when a subagent finishes without changes.
  - **Relied on:** R78, T8, DR-012
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** A review that runs inside a session, such as `/code-review` or `/security-review`, writes its calls, and those of the subagents it starts, to that session's transcripts.
  - **Relied on:** R94, DR-004
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code makes some model calls for its own tools, such as its WebFetch tool's, without writing them to the transcript.
  - **Relied on:** R94, T40, DR-172
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks it; the walking skeleton's run on 2026-11-17 could not tell, since it ran no web fetch or web search
- **Fact:** The only model calls Claude Code leaves out of the transcript are those its own tools make.
  - **Relied on:** R94, T40, DR-172
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks it in part; the walking skeleton's run on 2026-11-17 could not tell, since it ran no web fetch or web search
- **Fact:** The model calls that Claude Code makes for its own tools are a small part of a session's cost.
  - **Relied on:** R94, T40, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code

## A39. Claude Code's hooks behave as its documentation describes.

- **Rests on it:** R7, R9, R42, R49, R51, R75, R82, R87, R113, R116, R148, T8, T10, T19, T38, T191, DR-013, DR-014, DR-030, DR-034, DR-138, DR-172
- **If it is wrong:** Runs that came at other moments, or not at all, would leave calls waiting for a later run, so they could reach no commit (T8), and a ledger file staged for a commit that was refused at a permission prompt or by a permission rule, blocked, cancelled or failed could stay staged while the person's git commands meet it (T10). A condition that matched fewer git commands would miss commits and changes of branch, so calls would wait or go to the wrong branch (T19).
- **Fact:** `Stop` runs when the main agent finishes responding, `SessionEnd` runs when a session ends, as when the person exits or runs `/clear`, and `PostToolUse` or `PostToolUseFailure` runs after each Bash call that ran.
  - **Relied on:** R7, R87, T8, T10, T191, DR-014, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** `SessionStart` runs when a session starts, is resumed or forked, and when it is cleared or compacted. At a session's start its hooks run in the background while the person can already type, Claude's first response waits for them, and a prompt sent meanwhile reaches Claude only once they have finished, what such a hook prints on standard output becomes context for Claude, and it cannot block the session.
  - **Relied on:** R148, T38, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-02
- **Fact:** In an interactive session, the first prompt is written to the transcript after the start run has noted its time, unless the person sends it the moment the session starts, while a session whose first prompt is given before it starts, as with `claude -p`, the Agent SDK or a cloud session, may write it before.
  - **Relied on:** R148, T38, DR-172
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** `StopFailure` runs instead of `Stop` when a turn ends in an API error.
  - **Relied on:** R7, T8, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** `SubagentStop` runs whenever a subagent finishes, including the agents Claude Code runs for its own features, and names the subagent's own transcript as `agent_transcript_path`.
  - **Relied on:** R42, R75, T8, DR-138, DR-172
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** `PreToolUse` runs, and finishes, before a Bash command starts and before any permission prompt.
  - **Relied on:** R7, R49, T10, T19, DR-013
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 saw `PreToolUse` and `PostToolUse` run before and after each Bash call that capture acted on, while whether `PreToolUse` comes before a permission prompt could not be told
- **Fact:** A `Bash(git *)` condition is checked against each command a Bash input is made of, `$()` included, matches git only as Claude wrote it, and lets the hook run when Claude Code cannot tell what the input runs. On any other event, a hook with a condition never runs.
  - **Relied on:** R7, T8, T19, DR-030
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** A Bash call refused at a permission prompt or by a rule, blocked by another hook, or cancelled while it runs gets no `PostToolUse` or `PostToolUseFailure` run, and an interrupt runs no `Stop`.
  - **Relied on:** R9, R87, T10, DR-014
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** Claude Code writes a result into the transcript for a Bash command that was refused at a permission prompt or by a permission rule, blocked or cancelled.
  - **Relied on:** R87, T10, DR-014
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks it; the walking skeleton's run on 2026-11-17 could not tell, since no call was refused, blocked or cancelled
- **Fact:** A blocked call's reason comes back to Claude as the call's error, and a cancelled call's result carries the interruption message.
  - **Relied on:** R87, T10, DR-014
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01
- **Fact:** `PreToolUse` runs again, with the same `tool_use_id`, when a call that another hook deferred is resumed.
  - **Relied on:** R51, T10, DR-013
  - **Checked:** not yet: none will, since no test may reach Claude Code; the walking skeleton's run on 2026-11-17 could not tell, since no call was deferred
- **Fact:** When another hook's deferral of a call ends the Claude Code process, a session-end run follows and can take back the ledger file staged for that call.
  - **Relied on:** R87, T10, DR-014
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.1 checks it; the walking skeleton's run on 2026-11-17 could not tell, since no call was deferred
- **Fact:** A Bash command that the agent runs in the background returns its result at once, while the command still runs.
  - **Relied on:** R82, T8, DR-034
  - **Checked:** not yet: none will, since no test may reach Claude Code
- **Fact:** Claude Code moves a command that reaches its timeout to the background, and returns its result while the command still runs.
  - **Relied on:** R113, R116, T10
  - **Checked:** not yet: none will, since no test may reach Claude Code

## A62. A repository opened in Claude Code can already run any hook its own settings register, including one that changes a person's git configuration.

- **Rests on it:** R1, R37, R39, T3, T84, T112, T135, DR-050, DR-183, DR-202
- **If it is wrong:** If a repository could not already run such a hook, the capture step's own hook would ask a person for trust that they had not given, and T3's residual would need an answer instead (T3). While it holds, the capture step adds no trust beyond that.
- **Fact:** Claude Code runs a command hook with the person's full user permissions, so that it can change any file their account can.
  - **Relied on:** R1, R37, R39, T3, T84, T112, T135, DR-050, DR-183, DR-202
  - **Checked:** documented: <https://code.claude.com/docs/en/hooks>, read 2026-11-01

