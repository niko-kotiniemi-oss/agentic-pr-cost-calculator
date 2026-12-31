# The ledger format, the configuration, the opt-in and the store

The form of each file that the tool writes or reads in a repository and on a person's machine, so that anyone can check one without the tool, and so that every release and every test takes the same values from one place (R156, DR-375). Each value and each field below is in a table, which the tests read. What a run or the report does with a file is in the specs, whose requirements the tables name.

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

## The ledger file

A ledger file is `.pr-cost/ledger/<YYYY-MM>/<name>.jsonl`: the month in UTC, and a name of 32 lowercase hexadecimal digits, drawn at random, which say nothing of its calls or its session (R10). It is UTF-8 with no byte order mark, and every value that the format allows is ASCII. Each line is one JSON object and ends in a line feed alone, the last line too (R306). The first line describes the file, and each line after it is the entry of one call.

Capture writes the fields in the order of the tables below, with no space outside a value. A reader takes any order and any spacing that JSON allows, so two entries that differ in those alone are identical (R59).

### The first line

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `ledger_format` | `1` | always | The version of the ledger format | R156 |
| `release` | release | always | The release of the capture step that wrote the file | R156, R193 |
| `refused_calls` | count | always | How many calls that capture refused this file counts | R5, R41, R44, R95 |
| `left_out_consent` | `true` or `false` | always | Whether calls were left out for consent | R155, R157 |
| `left_out_age` | `true` or `false` | always | Whether calls were left out for their age | R155, R157 |
| `left_out_unknown_repository` | `true` or `false` | always | Whether calls whose repository could not be told were left out | R155, R157 |

A release is three whole numbers joined by dots, each `0` or one to nine digits that do not start with `0`, as `1.0.0`.

A file can hold its first line alone, where calls were left out or refused and none was recorded (R81, DR-376). A copy of such a file under another name counts its refused calls again, since it holds no entry by which the report could tell the copy.

### What every later version keeps

A report reads the version and the release from a ledger file of any version (R156, R193), so every version keeps what that takes: the folder and the form of the file's name, UTF-8 with no byte order mark, lines that end in a line feed alone, a first line that is one JSON object, and in it `ledger_format`, a whole number written as digits alone, and `release`, in the form above. A release in another form, or given twice, names none. A later version may add fields to the first line, nested ones too, or change the others.

A version is fixed from the first file of it that reaches a default branch where the report runs (DR-375).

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

This table is the whole of what a ledger file publishes of a call. A count that the call has none of is `0`. A field that the source gives only sometimes is left out where it does not, never written as `null`. The name of the hash's field ends in `_id`, so that a secret scanner reads the hash as an identifier (DR-136); [the ledger's page](features/ledger.md) says what a hash does not hide. No field records how a call was paid (DR-377), and none holds a time of day, a path, a branch, a session or any text of the call (R4).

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

A later release can record another agent or activity type in this version of the format, and a report that does not know it refuses that line alone (R98, DR-377).

### How large a file grows

| Line | Bytes | In the size bound |
|---|---|---|
| A typical entry | `572` | `58661` |
| The largest entry that capture writes | `900` | `37282` |
| The largest first line | `171` | one for each file |

The counts of the largest file that the size bound allows add up to less than `9007199254740991`, the largest whole number up to which a program that reads JSON's numbers as binary floating point, as JavaScript does, keeps each one. The number of files has no bound: capture and the report read them all through one git process (R23, R45).

### The schemas

[`docs/schemas/ledger-1-first-line.json`](schemas/ledger-1-first-line.json) judges a file's first line, and [`docs/schemas/ledger-1-entry.json`](schemas/ledger-1-entry.json) each line after it, both by JSON Schema 2020-12. Each keeps to the keywords and patterns that every validator reads alike, so any validator of that draft gives the answer that the tests got (DR-378). A schema of a version that a release wrote does not change (R156).

### What no schema can hold

A schema judges one value at a time, as a JSON reader gives it. These are for the report's rules alone, and where a schema and the report differ, the report decides:

- **A field given twice.** Most JSON readers take the last of the two values and say nothing, and the report refuses the line (R35).
- **Which line is the first.** Each of the two schemas judges its kind of line, wherever it stands (R158).
- **The names that the report knows.** A model, a provider, a service tier, a speed or an inference region is one that its price table lists, or `unknown`, and an agent or an activity type one of its release (R98).
- **A day that the calendar does not have.** The pattern takes `2026-02-30`, which the report refuses (R35), as it refuses a day after the one on which it runs (R14).
- **How a whole number is written.** JSON Schema takes `5.0`, `5e0` and `-0` for whole numbers, and Python reads `4.0000000000000001` as 4. The report refuses each (R35).
- **Two entries of one call that differ.** The report refuses both (R59).
- **A line that a JSON reader does not read.** One that is not JSON or not UTF-8, that begins with a byte order mark, that gives a number thousands of digits long, or that nests deeper than the reader goes (R35, R102).
- **The file's bytes.** A carriage return anywhere in a line, a last line that no line feed ends, and the size bound (R66, R67, R306).
