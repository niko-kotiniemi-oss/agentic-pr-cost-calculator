# The ledger format, the configuration, the opt-in and the store

The form of each file that the tool writes or reads in a repository and on a person's machine, so that anyone can check one without the tool, and so that every release and every test takes the same values from one place (R156, DR-376). The tests hold the tables, the patterns, the lists of values and the examples below to the schemas and the specs, and a sentence beside them is held by review alone. What a run or the report does with a file is in the specs, whose requirements the tables name.

**Status:** designed, not built yet. No release has written a file of any of these forms.

The block of figures that the report's comment carries for programs has a page of its own, [`docs/comment-block.md`](comment-block.md).

## Values

| Value | Number | What it bounds | Where it is decided |
|---|---|---|---|
| The count ceiling | `1000000000` | Each token count, each request count and the count of refused calls | R5, R35 |
| A ledger file's size bound | `33554432` | The bytes of each ledger file that capture reads, of the files that a pull request adds, taken together, and of each earlier ledger file that the report reads | R45, R66, R67 |
| How deep a line nests | `1` | A line is one object, whose values are text, whole numbers and `true` or `false` | R35 |
| The longest name | `64` | The characters of a name | R77, R98 |
| The configuration's size bound | `4096` | The bytes of `.pr-cost.json` | R36, R92 |
| The retention window | `30` | The days that the store keeps a call, a flag or a note | R150 |
| The runs that a later release misses | `2` | How many runs a later release misses before the session goes to an earlier one's copy | R363 |
| The time that a run may take | `60` | The seconds that each hook's timeout stays below, after which a run that has not come is missed | R362, R363 |
| The bytes that tell a place in a transcript | `4096` | How many bytes before a place the store keeps a hash of, or all where there are fewer | R359, DR-396 |

### The forms of a text

A text of one of these forms matches its pattern, and holds nothing but printable ASCII:

- **A release:** `^(0|[1-9][0-9]{0,8})([.](0|[1-9][0-9]{0,8})){2}$`, three whole numbers joined by dots, as `1.0.0` (R193)
- **A name:** `^[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}$` (R77, R98)
- **A day:** `^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`, a day of the calendar (R35)
- **A hash:** `^[0-9a-f]{64}$`, a SHA-256 hash (R2, R149)
- **A ledger file's path:** `^[.]pr-cost/ledger/[0-9]{4}-(0[1-9]|1[0-2])/[0-9a-f]{32}[.]jsonl$`, from the repository's root (R10, R23)
- **A commit's id:** `^([0-9a-f]{40}|[0-9a-f]{64})$`, the whole id (R170, R285)

## The ledger file

A ledger file is `.pr-cost/ledger/<YYYY-MM>/<name>.jsonl`: the month in UTC in which the run writes it, and a name of 32 lowercase hexadecimal digits, drawn at random, which say nothing of its calls or its session (R10). A file in the ledger folder under any other name is none (R23, R45, R67), since GitHub can fold a name such as `package-lock.json` in a pull request's diff, where a reviewer would not see what it holds (T411). A ledger file is UTF-8 with no byte order mark, and every value that the format allows is ASCII, also where a line writes it with one of JSON's escapes. Each line is one JSON object and ends in a line feed alone, the last line too (R306). The first line describes the file, and each line after it is the entry of one call.

Capture writes the fields in the order of the tables below, with no space outside a value. A reader takes any order and any spacing that JSON allows, so two entries that differ in those alone are identical (R59).

### The first line

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `ledger_format` | `1` | always | The version of the ledger format | R156 |
| `release` | release | always | The release of the capture step that wrote the file | R156, R193 |
| `refused_calls` | count | always | How many calls that capture refused this file counts | R5, R41, R44, R95, R350, R355 |
| `left_out_consent` | `true` or `false` | always | Whether calls were left out for consent | R155, R157 |
| `left_out_age` | `true` or `false` | always | Whether calls were left out for their age | R155, R157 |
| `left_out_unknown_repository` | `true` or `false` | always | Whether calls whose repository could not be told were left out | R155, R157 |

Of a release's three numbers, each is `0` or one to nine digits that do not start with `0`. The later of two is told by the first number in which they differ, as a number and not as text, so `1.10.0` is later than `1.9.0` (R191, R193).

A file can hold its first line alone, where calls were left out or refused and none was recorded (R81, DR-377). Such a file publishes that the person whose commit adds it used the agent there, on a day up to the commit's, also where the calls left out were made while their own capture was off (T106).

### What every later version keeps

A report reads the version and the release from a ledger file of any version (R156, R193), so every version keeps what that takes: the folder and the form of the file's name, UTF-8 with no byte order mark, lines that end in a line feed alone, a first line that is one JSON object, and in it `ledger_format`, a whole number written as digits alone, and `release`, in the form above. A release in another form, or given twice, names none. A later version may add fields to the first line, nested ones too, or change the others.

A version is fixed, and with it its schemas, from the first release that writes it, or from the first file of it that reaches a default branch where the report runs, whichever comes first (R156, DR-376).

### An entry

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `call_id` | hash | always | The SHA-256 hash of the call's message id, as 64 lowercase hexadecimal digits | R2, R163 |
| `utc_day` | day | always | The call's day in UTC, as `YYYY-MM-DD` | R2, R290 |
| `agent` | name | always | The agent that made the call | R290 |
| `provider` | name | always | The provider, as the price table names it, or `unknown` | R77, R290 |
| `model` | name | always | The model, as the price table names it, or `unknown` | R2, R77 |
| `subagent` | `true` or `false` | always | Whether a subagent made the call, rather than the main agent | R2, R75 |
| `activity_type` | name | always | The type of the first tool that the call invoked | R6 |
| `input_tokens` | count | always | Input tokens | R2 |
| `output_tokens` | count | always | Output tokens | R2 |
| `cache_read_tokens` | count | always | Cache-read tokens | R2 |
| `cache_write_5m_tokens` | count | always | Cache writes with a lifetime of five minutes | R2, R15 |
| `cache_write_1h_tokens` | count | always | Cache writes with a lifetime of one hour | R2, R15 |
| `cache_write_unknown_lifetime_tokens` | count | always | Cache writes whose lifetime the source did not give | R2, R15 |
| `service_tier` | name | where the source gives it | The service tier, as the price table names it, or `unknown` | R2, R77 |
| `speed` | name | where the source gives it | The speed, likewise | R2, R77 |
| `inference_region` | name | where the source gives it | The inference region, likewise | R2, R77 |
| `web_search_requests` | count | where the source gives it | Web searches that the provider ran for the call | R2, R16 |
| `web_fetch_requests` | count | where the source gives it | Web fetches that the provider ran for the call | R2, R16 |
| `read_without_stop_reason` | `true` or `false` | always | The mark for a call read from its last line, which gave no stop reason | R42, R95 |
| `unknown_usage_field` | `true` or `false` | always | The mark for a call whose usage held a field that capture does not know | R43, R95 |

This table is the whole of what a ledger file states of a call. A count that the call has none of is `0`. A field that the source gives only sometimes is left out where it does not, never written as `null`. The name of the hash's field ends in `_id`, so that a secret scanner reads the hash as an identifier (DR-136), and capture writes that field first, since detect-secrets passes over whatever looks random after an `_id` on the same line, a long name among it. A reader takes the fields in any order, so a file that another program wrote in another order has no such cover, and a name in the form of a known key is found in any order: capture writes only names that its price table lists (R77). [The ledger's page](features/ledger.md) says what a hash does not hide. No field records how a call was paid (DR-378), and none holds a time of day, a path, a branch, a session or any text of the call (R4).

**What the counts tell together.** The calls of one session can be told from another's all the same. With prompt caching, a call mostly reads from the cache what the call before it read and wrote, so its cache-read tokens are the sum of the cache-read and the cache-write tokens of the call before it. Whoever reads the ledger can follow those sums from call to call. They show how many sessions and subagents ran, the order of each one's calls and of their activity types, and, where a sum breaks off, often that the session paused for longer than the cache lasts, which is five minutes or an hour (T413, DR-385). They name no session and no time.

**A name** begins with a letter or a digit, and holds ASCII letters, digits, `.`, `_`, `:`, `@` and `-` alone, up to the longest name above. That is room for each form that the providers' documentation gives a model's identifier, such as `us.anthropic.claude-sonnet-4-5-20250929-v1:0` and `claude-haiku-4-5@20251001`. The form does not make a name safe to show, since an at sign can be followed by an account's name, so the report shows only the names that it knows, as code (R21, R98). A model whose identifier has another form is recorded as `unknown`.

**A count** is a whole number, written as digits alone, from `0` up to the count ceiling.

### The agents

| Agent | Since |
|---|---|
| `claude-code` | the first release |

### The activity types

| Activity type | The first tool that the call invoked |
|---|---|
| `code-generation` | One that edits or writes a file |
| `file-reading` | One that reads a file or searches files |
| `tooling` | A shell command |
| `mcp` | A tool of an MCP server |
| `subagent` | One that starts a subagent |
| `other` | One that the classification does not know |
| `conversation` | None |

A later release can record another agent or activity type in this version of the format, and a report that does not know it refuses that line alone (R98, DR-378).

### How large a file grows

| Line | Bytes | In the size bound |
|---|---|---|
| The smallest entry that the schema takes | `385` | `87154` |
| A typical entry | `572` | `58661` |
| The largest entry that capture writes | `900` | `37282` |
| The largest first line | `171` | one for each file |

The bytes count the line feed at a line's end. A line after the first, of fewer bytes than the smallest entry, is none, so a reader can refuse one before it parses it, which keeps a file of millions of blank or very short lines from costing it minutes (T18, T48).

The counts of the largest file that the size bound allows add up to less than `9007199254740991`, the largest whole number up to which a program that reads JSON's numbers as binary floating point, as JavaScript does, keeps each one. The number of files has no bound: capture and the report read them all through one git process (R23, R45).

### The schemas

[`docs/schemas/ledger-1-first-line.json`](schemas/ledger-1-first-line.json) judges a file's first line, and [`docs/schemas/ledger-1-entry.json`](schemas/ledger-1-entry.json) each line after it, both by JSON Schema 2020-12. Each keeps to the keywords and patterns that the tests list, and trials of the patterns in six languages found no difference (DR-379, A74). The tests run one validator, and others can still differ on how a whole number is written, as the list below says.

### An example

A file of a first line and two entries. The hashes and the figures are made up.

```json
{"ledger_format":1,"release":"1.0.0","refused_calls":0,"left_out_consent":false,"left_out_age":false,"left_out_unknown_repository":false}
{"call_id":"e0b041fb132980ed844d3e230e14707843664dab9c12e79f0658259679bef4cf","utc_day":"2026-12-31","agent":"claude-code","provider":"unknown","model":"example-model","subagent":false,"activity_type":"file-reading","input_tokens":12,"output_tokens":310,"cache_read_tokens":18000,"cache_write_5m_tokens":950,"cache_write_1h_tokens":0,"cache_write_unknown_lifetime_tokens":0,"service_tier":"unknown","read_without_stop_reason":false,"unknown_usage_field":false}
{"call_id":"f903b2243851f46aa769a8f9396fbec29cda6138035baeb17d370bb2a9888cd6","utc_day":"2026-12-31","agent":"claude-code","provider":"unknown","model":"example-model","subagent":true,"activity_type":"conversation","input_tokens":4,"output_tokens":1200,"cache_read_tokens":0,"cache_write_5m_tokens":0,"cache_write_1h_tokens":0,"cache_write_unknown_lifetime_tokens":0,"service_tier":"unknown","read_without_stop_reason":false,"unknown_usage_field":false}
```

### What no schema can hold

A schema judges one value at a time, as a JSON reader gives it. These are for the report's rules alone, and where a schema and the report differ, the report decides:

- **A field given twice.** Most JSON readers take the last of the two values and say nothing, and the report refuses the line (R35).
- **Which line is the first.** Each of the two schemas judges its kind of line, wherever it stands (R158).
- **The names that the report knows.** A model, a provider, a service tier, a speed or an inference region is one that its price table lists, or `unknown`, and an agent or an activity type one of its release (R98).
- **A day that the calendar does not have.** The pattern takes `2026-02-30`, which the report refuses (R35), as it refuses a day after the one on which it runs (R14).
- **How a whole number is written.** JSON Schema takes `5.0`, `5e0` and `-0` for whole numbers, and Python reads `4.0000000000000001` as 4, which a program that keeps exact decimals does not. The report refuses each (R35).
- **Two entries of one call that differ.** The report refuses both (R59).
- **A line that a JSON reader does not read.** One that is not JSON or not UTF-8, that begins with a byte order mark, or that gives a number of more digits, or nests deeper, than the reader goes, which differs from one reader to another: Python's takes 4300 digits by default. Where a reader does give a value of such a number or nesting, the schema refuses it (R35, R102). A file of no bytes has no first line to read, and the report refuses it (R158).
- **The file's bytes.** A carriage return anywhere in a line, a last line that no line feed ends, and the size bound (R66, R67, R306).

## The configuration file

`.pr-cost.json`, at the repository's root, turns the tool on (R19). It is one JSON object with these keys and no other:

| Key | Values | Given | Where it is decided |
|---|---|---|---|
| `enabled` | `true` or `false` | always | R171 |
| `repository` | `owner/name`, in the form that R296 gives | where `enabled` is `true`, and held to its form wherever it is given | R296 |
| `commit_before_push` | `true` or `false` | where the repository turns the commit before a push off, or says that it is on | R320 |

The file is UTF-8. One byte order mark at its start is passed over, as the carriage return of a line that ends in CRLF is, since programs on Windows write both, and a file in UTF-16 is not valid. Capture and the report read its bytes by this one rule (R171, DR-381). An example, for a repository `your-name/your-repository`:

```json
{
  "enabled": true,
  "repository": "your-name/your-repository"
}
```

What makes a file not valid is in R171, R296 and R320, and what the tool does with one that is missing, too large or not valid in R19, R36 and R92.

## The person's opt-in

A person turns their own capture on with the key `pr-cost.capture`, in their own global git configuration, and an agent turns it on for no one (R204). Which files the capture step reads it from, and which values turn capture on or off, are in the specs, in `switch-and-opt-in` (R1, R37, R103, R160). [The page on the switch and the opt-in](features/switch-and-opt-in.md) says what an opt-in records and publishes.

## Where the store lies

The store is one file on the person's own machine, in the repository's git common directory, and never in a commit. It holds what the capture step has to remember from one run to the next (R149). [How capture works](features/usage-capture.md) says what each run does with it.

| What | Value | Where it is decided |
|---|---|---|
| Its folder, where the system numbers users | `pr-cost-<uid>` | R152 |
| Its folder elsewhere | `pr-cost` | R152 |
| Its file | `store.json` | R11 |
| Its lock | `store.lock` | R11, R192 |
| How the lock is held, where the system has it | `flock` | R11, R192 |
| How the lock is held on Windows | `msvcrt.locking` | R11, R192 |
| The folder's mode | `0700` | R152 |
| The files' mode | `0600` | R152 |

`<uid>` is the number of the user that the run belongs to. Windows keeps no such modes, and neither do some file systems elsewhere, such as a Windows drive under the Windows Subsystem for Linux: there the store is as open as the git common directory around it (R152, DR-396).

**What departs from the form.** A waiting call's entry, and a note's path or worktree, that are not as this page gives them cost that call or note alone (R4, R152). Any other departure costs the whole store (R153), and a version that a run does not know costs nothing (R55).

**The lock** is held on the whole file by `flock`, and by `msvcrt.locking` on the file's first byte. The system lets go of both when the process ends (R11). Every release takes this lock and no other, since two kinds of lock on one file do not keep each other out (R192, DR-396). The lock goes with the store's folder once the store holds nothing (R151), last of all: Windows removes no file that a run holds open, so a run there lets go of the lock first, and where another run has it open by then, that run removes it.

## The store

The store is one JSON object, in version 1 of its format, and [`docs/schemas/store-1.json`](schemas/store-1.json) is its schema. A hash is not anonymity: whoever holds the value can compute it. A time is in whole milliseconds since the start of 1970 in UTC, up to the end of the year 9999. A ledger file's path is written with `/` on every system, and a transcript's is the one by which the run opens it, as `C:\Users\...` on Windows. A field that would be empty is `false` or an empty list, and `null` stands nowhere. The file is UTF-8 with no byte order mark and holds ASCII alone: any other character stands as JSON's escape for it, so that a name whose bytes are no UTF-8 is kept too.

The table says how long a run keeps each field while the person's own capture is on. The first run that finds it off removes all of it at once, but what a take-back or a put-back still needs (R109).

| Field | Type | Given | What it holds | Why | How long it is kept |
|---|---|---|---|---|---|
| `version` | `1` | always | The version of the store's format | A release that does not know it leaves the store alone, and a later one upgrades it (R55) | As long as the store |
| `fingerprint` | hash | always | The fingerprint that the last run that found both switches on noted | The next such run compares its own with it (R107) | Until the next such run |
| `sessions` | sessions, by their hashes | always | The notes of each session, by the hash of its id | Consent holds for each call, and each call is placed (R40, R144) | Until no run of the session came within the retention window (R150) |
| `waiting` | waiting calls | always | The recorded calls that no commit has taken | A call goes only to a commit in its worktree, on its branch (R78, R81) | Until a commit takes the call, or its day is past the window |
| `flags` | flags due | always | The flags that no ledger file has given | The next ledger file for that worktree and branch gives the flag, and no other does (R155) | Until that file is staged, or the flag's day is past the window |
| `refused` | refused calls due | always | The refused calls that no ledger file has counted | The next ledger file for that worktree and branch counts the call, once (R5, R41), and the session's next one a line too long to read (R44) or one that cannot be read (R355) | Until that file is staged, or the call's day is past the window |
| `taken` | days, by their calls' hashes | always | The day of each call that a commit took or counted as refused, by the hash of its message id | A call is never staged or counted again (R5, R52) | Until its day is past the window |
| `staged` | staged files | always | The ledger files that a run staged and no run has resolved | A later run takes back a file that no commit took (R9, R87) | Until a run finds a commit that holds the file or takes it back, or, for the step's own commit, finds its push over |
| `taken_back` | take-backs | always | The ledger files that a run took back | The file is put back for a commit that holds it (R116, R170) | Until the file is put back or forgotten, or the note is past the window |

### What each hash is taken of

A hash is the SHA-256 of these bytes and no others, with no line feed and no name of the field, since copies of two releases find each other's notes by it (R192, DR-396):

| What | The bytes |
|---|---|
| A session's id, an agent's id, a message's id and a `tool_use_id` | The text as the agent gives it, in UTF-8 |
| A transcript's file name | The name of its file without the folder that holds it, such as `<session id>.jsonl`, in the bytes that the file system gives, or in UTF-8 on Windows, with its case as it stands |
| What stands before a place in a transcript | As many bytes right before that place as the limits above give, or every byte from the file's start where there are fewer, as the file holds them |
| A worktree's name | The name of its folder in `worktrees/` of the git common directory, in the bytes that the file system gives, or in UTF-8 on Windows |
| A branch's name | The whole name of its ref, such as `refs/heads/main`, in the bytes that git gives, on every system |
| The fingerprint | What R107 lists, as the capture step writes it, which a test holds for each version (R192) |

### What every later version of the store keeps

A run reads the version from a store of any version, so every version is one JSON object in the file named above, with `version`, a whole number from 1 up, written as digits alone. A run that reads another number than it knows leaves the store alone (R55), and one that can read no such number from it treats the store as removed (R153).

### A session

| Field | Type | Given | What it holds | Why | How long it is kept |
|---|---|---|---|---|---|
| `intervals` | intervals | always | The times during which both switches were on | A call is recorded only where it answers a line inside one (R40, R144) | With the session |
| `transcripts` | transcripts, by their hashes | always | How far runs read each transcript, by the hash of its file's name, which it keeps where Claude Code moves it (R359) | No call is recorded twice, and each is placed by the line it answers (R165) | With the session |
| `unknown_repository` | `true` or `false` | always | Whether calls whose repository could not be told wait to be flagged | The session's next ledger file here says so (R155) | Until that file is staged |
| `latest_time` | time | always | The latest time that a run noted or that a line gave | A clock that moved back is seen (R166) | With the session |
| `release` | release or `false` | always | The release whose copy the session is left to: the latest whose runs keep intervals in it, or an earlier one that it was handed to since. `false` while it has no interval, as after a first run that finds its clock behind a line that it reads (R166) | A copy of an earlier release leaves the session to that one (R191) | With the session |
| `missed` | `true`, `false` or time | always | `false` where that release has missed no run, `true` where it has missed one, and where it has missed two the time of the run that showed the second | The session goes to an earlier release over a minute after the second (R363) | Until a run of that release finds both switches on, or the session is handed over |
| `last_run` | time | always | When the session's last run came, of whichever release | The retention window is counted from it (R150) | With the session |

### An interval

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `release` | release | always | The release whose runs keep it | No run of another release carries it on, or ends it for a configuration file that it cannot read (R368) |
| `began` | time | always | When the run that began it came, or the last run of another release's interval that it goes on from | A call that answers an earlier line is outside it (R40, R144, R368) |
| `last_run` | time | always | When its last run came | An interval that ends does so there (R108), and a run of an earlier release that begins or carries on an interval over a minute after it counts as missed (R363) |
| `ended` | `true`, `false` or `clock` | always | Whether it has ended, or `clock`, in place of either, once a run has found its clock earlier than `latest_time` | A later run of its release that finds both switches on begins another (R108), and no call read since is placed inside one with `clock` (R166) |
| `unread` | time or `false` | always | When the first run of another release since `last_run` came, over a minute after it, that found the configuration file not valid to it, or `false` where none did | The interval's own release goes on with it only where its next run comes within a minute after that (R369) |

### A transcript

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `read_to` | byte | always | Where the next run reads on | No run reads a line's calls twice (R165) |
| `read_before` | hash | always | The hash of what stands right before `read_to` | A run reads on only where the file still holds what was read, and from its start where it does not (R359) |
| `open_from` | byte | always | Where the earliest line begins that a call not yet recorded may answer | The next run reads again from there (R165) |
| `latest_line` | time or `false` | always | The latest time that a line gave that a run read, or `false` where none gave one. It never goes back | A run that reads the transcript from its start again knows what runs had read (R360) |
| `decided_to` | time or `false` | always | What `latest_line` was when a run last read the transcript from its start again, or `false` where none did | No run decides again what the lines up to then hold, however many runs the second reading takes (R360) |
| `not_over` | hash or `false` | always | The id of the message of the call that runs had read and left as not over yet, or `false` where there is none. It stays as it is while a run reads again what was decided, until that call is decided or the file has been read to its end without it | That call is decided where its transcript is read from its start again (R360) |
| `long_lines` | lines too long to read | always | The lines that no run could finish within its time budget | No one line holds capture back, and each is counted once (R44). They go where the transcript is read from its start again, since each is a place in what it held (R360) |

### A line too long to read

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `begins` | byte | always | Where it begins | The next run passes it over (R44) |
| `ends` | byte | once a run has passed it | The byte after its line feed | A run that reads again passes it over whole (R44) |

### A waiting call

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `entry` | entry | always | The call's entry, as its ledger file will hold it | A run writes it into a ledger file, once it has checked it again (R152) |
| `session` | hash | always | The id of the session whose run recorded it, or, for a call that came back with a file, of the one whose command the file was staged for | It says whose the note is, as R149 has each note say. The call goes to any session's commit in its worktree, on its branch (R81) |
| `worktree` | hash or `false` | always | The worktree's name, or `false` for the main worktree | The call goes only to a commit there (R78, R81) |
| `branch` | hash or `false` | always | The branch's name, or `false` where none was checked out | The call goes only to a commit there (R78, R81) |

### A flag due

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `reason` | `consent` or `age` | always | Why the calls were left out | The ledger file has a flag for each reason (R155) |
| `session` | hash | always | The session's id | A run tells whose it is (R149, DR-398) |
| `worktree` | hash or `false` | always | The worktree's name, or `false` for the main worktree | The flag goes only to a ledger file for there (R155) |
| `branch` | hash or `false` | always | The branch's name, or `false` where none was checked out | The flag goes only to a ledger file for there (R155) |
| `day` | day | always | The day on which a run last raised it | The retention window (R150) |

### A refused call due

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `session` | hash | always | The session's id | A run tells whose it is (R149, DR-398) |
| `worktree` | hash or `false` | for a call, and not for a line too long to read or one that cannot be read | The worktree's name, or `false` for the main worktree | The count goes only to a ledger file for there (R5), or, for such a line, to the session's next one (R44, R355) |
| `branch` | hash or `false` | with `worktree`, and never without it | The branch's name, or `false` where none was checked out | The count goes only to a ledger file for there (R5) |
| `call` | hash | where a line gave a message id | The call's message id | The call is counted once, however often it is read (R5) |
| `day` | day | always | The call's day, or the run's where the line gave none | The retention window (R150) |

### A staged file

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `path` | ledger file's path | always | The file's path in the worktree | A run takes the file back from there, and acts on no path of another form (R152) |
| `worktree_name` | plain text or `false` | always | The name of the worktree's folder in the git common directory, or `false` for the main worktree | Git runs in that worktree (R170) |
| `branch` | hash or `false` | always | The branch that the file was staged for, or `false` where none was checked out | Its calls go back to that branch (R78) |
| `session` | hash | always | The session whose command it was staged for | A run tells whether the command is its own session's, and the notes that go back carry it (R87, R170) |
| `agent` | hash or `false` | always | The id of the subagent that ran the command, or `false` for the session's own agent | A run tells whether the agent that ran it has stopped (R87, R356) |
| `tool_use_id` | hash | always | The `tool_use_id` of the command | A run tells that the command is over (R9, R87) |
| `transcript` | plain text | always | The path of the session's transcript | A run of another session reads there whether the command is over (R87, R170) |
| `flags` | flags due | always | The flags that the file gives | They wait again once the file is taken back (R155) |
| `unknown_repository` | `true` or `false` | always | Whether the file gives the session's flag for calls whose repository could not be told | It waits again once the file is taken back (R155) |
| `refused` | refused calls due | always | The refused calls that the file counts | They wait again once the file is taken back (R5) |
| `calls` | entries | always | The file's entries | They wait again once the file is taken back (R9) |
| `noted` | time | always | When the run noted the file | A file noted longer ago than the retention window is taken back (R150) |
| `commit` | commit's id | where the step made the commit itself, before a push | The step's own commit, noted before the branch moves to it, so that a run that is killed in between leaves none that no note names | A run of any session takes that commit back where its push did not run (R313) |

### A take-back

| Field | Type | Given | What it holds | Why |
|---|---|---|---|---|
| `path` | ledger file's path | always | The file's path in the worktree | The file is put back there (R116) |
| `worktree_name` | plain text or `false` | always | The worktree's name, as for a staged file | Git runs in that worktree (R170) |
| `commit` | commit's id | always | The commit that was checked out | The file is put back only for another one (R116) |
| `removed_from_index` | `true` or `false` | always | Whether the run removed the file from the index | It is put back only where it was removed (R116) |
| `removed_from_working_tree` | `true` or `false` | always | Whether the run removed the file from the working tree | It is put back only where it was removed (R116) |
| `noted` | time | always | When the run took the file back | The retention window (R150) |

### What the store's schema cannot hold

A store that departs from one of these, but for the last, is not of the form either (R153):

- **The keys of an object by hashes.** Each key of `sessions`, of `transcripts` and of `taken` is a hash.
- **A worktree without its branch.** A refused call due gives both or neither.
- **A day that the calendar does not have.** The pattern takes `2026-02-30`.
- **Values that contradict each other.** An interval whose last run came before it began, an `open_from` after its `read_to`, a `decided_to` later than the `latest_line` beside it, a `latest_line`, an interval's last run, an `unread` or a second missed run later than its session's `latest_time`, two open intervals of one release, a session's `release` with no interval of its own, or `false` where the session has an interval or a missed run, a second missed run no more than a minute after the last run of that release's last interval, an `unread` no more than a minute after the `last_run` beside it or in an interval that has ended, a line too long to read that ends before it begins or begins after `read_to`, and a call that waits twice.
- **A field given twice, and how a whole number is written.** As for a ledger file.
- **A transcript's path and a worktree's name.** The person's machine gives them, in characters of any alphabet, so the schema takes any text there. A worktree's name is still that of a folder in this repository's `worktrees/`, with no separator in it, and a note that gives another is dropped (R152). They are the plain texts that name the person's own things, beside a ledger file's path and a commit's id, and each goes with its note (R170).
