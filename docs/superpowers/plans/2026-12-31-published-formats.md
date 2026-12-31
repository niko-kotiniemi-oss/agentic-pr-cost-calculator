# Published Formats Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task, with superpowers:test-driven-development for each task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build task 1.2 of `add-pr-cost-calculator`: the ledger file, the configuration, the store and the comment's block for programs each have a written first format, held by a schema and by tests, before any code writes or reads one. And two pages that name an old version of `tar` stop naming one.

**Architecture:** Two pages hold the formats in prose and in tables that a machine reads, `docs/ledger-format.md` and `docs/comment-block.md`, and `docs/schemas/` holds one JSON Schema for each kind of line, for the store and for the block. `scripts/schema_form.py` holds every schema to the small language that all validators read alike. The tests build lines, check them with a standard validator, and place each scenario of the specs that judges a line: its schema refuses the line, or the page lists it as beyond any schema.

**Tech Stack:** Python 3.11 standard library for the script; pytest, `jsonschema` 4.26.0, `types-jsonschema` and `detect-secrets` 1.5.0 for the tests alone.

**Spec:** the design as the owner approved it, kept in the change's design decisions 15, 16, 25 and 29 and in the records DR-376 to DR-384; R5, R44, R45, R81, R149, R151, R152, R170, R192, R313 and R320 in `usage-capture`; R14 and R289 in `pricing`; R23, R35, R98, R102, R158, R193, R283, R285 and R302 in `report-comment`; R59, R156, R290 and R306 in `ledger`; R6 in `activity-types`; R171 and R296 in `switch-and-opt-in`; R122 and R123 in `releases-and-compatibility`.

## Global Constraints

- Every file that this repository writes holds printable ASCII and line feeds (R269). A requirement's text has at most 500 characters.
- `scripts/` stays on the standard library of Python 3.11 and later, under full branch coverage and the mutation gate.
- The count ceiling is 1000000000; the ledger's size bound 33554432 bytes; the configuration's 4096 bytes; the retention window 30 days; a name has 1 to 64 characters.
- A tool joins the lock at an exact version, with hashes, wheels only, files at least 14 days old and no new exemption, written by the header's own command with the lock's own `uv`.
- Each check is seen to fail for the expected reason before the code or page that passes it. Each commit stages each file by its path and leaves the suite passing.
- Nothing is pushed before #138, #139, #144 and #145, and the pull request for issue 154, are merged. The lock is then written again from `main`.

## Review Focus

- A text value that ends in a line feed, or holds a letter or digit that is not ASCII: refused by every validator, not by Python's alone.
- A count written as `true`, or a flag written as `1`: refused, though Python takes the two as equal.
- A schema that gains a keyword that no test reads: the check names it, wherever it lies in the schema.
- A scenario that a later change adds to a requirement that judges lines: a test fails until the scenario is placed.
- A page whose table changes and whose schema does not, or the reverse: a test names the value.
- A schema that nobody lists, or a rule on a value that two schemas give in different words: `tests/test_schemas.py` reads every file of the folder.

## Tasks

### Task 1: What must hold

**Files:** Modify the change's `specs/` for `usage-capture`, `report-comment`, `ledger`, `switch-and-opt-in`, `pricing` and `releases-and-compatibility`, its `design.md` (decisions 15, 16, 25 and 29) and `tasks.md` (1.2, 2.1, 3.1, 4.1, 4.2, 4.4, 4.6 and 6.1), `docs/requirements.md`, `docs/threat-model.md`, `docs/risk-register.md` (written by its script), `docs/assumptions/` (A13, A22, A53), `docs/decisions/README.md` and `CHANGELOG.md`. Create the records of the formats, from DR-376: seven, and an eighth that closes the record on what an entry names, whose rule on agents the design changes.

- [x] Write each requirement and scenario that the design lists, and check each text's length with `tests/test_spec_form.py`.
- [x] Write the seven records: the ledger's first format; a file that holds only its first line; how the formats are published and held; the validator and the scanner in the lock; the configuration's format; the store's first format and lock; the block's first form. The owner is named only for the choice on the card.
- [x] Write the design's threats and ratings, new ones from T404; run `python3 -I scripts/risk_register.py`.
- [x] Run `test_spec_form`, `test_decisions`, `test_threat_model`, `test_documentation`, `test_glossary`, `test_assumptions` and `scripts/verify-openspec.sh`; commit.

### Task 2: The two pages that name `tar`

**Files:** Modify design decision 29, threats T28, T66 and T357, assumptions A30 and A31, `docs/how-it-works.md`, the comment in `tests/test_openspec_tooling.py`, `docs/decisions/README.md`, and the record of the override that names tar 8.1.7, in its status and `Closed by` alone. Create the record that closes it.

- [x] Write the record: the closed record's whole decision with no version, and what 31 December showed. Its consequences say what became of each requirement, threat and record that rested on the closed one.
- [x] Move every citation; a search for the closed record's number and for `8.1.7` finds only closed records, task 1.69 and evidence.
- [x] Run the tests of the documents and `tests/test_openspec_tooling.py`; commit.

### Task 3: The lock

**Files:** Modify `requirements-dev.in`, `requirements-dev.txt` and `docs/how-it-works.md`; `tests/test_lock.py` only where it lists the tools.

- [x] Add `detect-secrets==1.5.0`, `jsonschema==4.26.0` and the newest `types-jsonschema` that is at least 14 days old; write the lock with the command of its header; install from it.
- [x] Compare the packages that the lock gains with those that the two tools' published requirements ask for, and keep the comparison for the pull request.
- [x] Run `tests/test_lock.py` and `mypy`; commit.

### Task 4: The small language of a schema

**Files:** Create `scripts/schema_form.py` and `tests/test_schema_form.py`.

**Interfaces, in `scripts/schema_form.py`:** `KEYWORDS: frozenset[str]`, the keywords that DR-379 names; `problems(schema: object) -> list[str]`, one line for each departure, with the place of each as a path such as `properties/model/pattern`, and an empty list where there is none; `read(path: Path) -> object`, the schema in a file, which refuses a key given twice.

- [x] Write the failing tests. Each of these is named with its place: a keyword that is not in `KEYWORDS`, at the root, in a property, in `$defs`, in `items`, in `anyOf` and in `not`; a root that is no object or whose `type` is not `object`; an object with no `additionalProperties` or with another value than `false` or a schema; a `$ref` that is not to this schema's own `$defs`, or names none that is there; a `$schema` other than 2020-12's; a text value held by neither `enum`, `const` nor a pattern; a pattern that does not begin with `^` and end with `$`, stands without its `not`, holds `\d`, `\w`, `\s`, `.` outside a class, a look-ahead, `*`, `+` or `{m,}`, or a character that is not ASCII. A schema that uses every keyword has no problem, and a property that is itself named `pattern` or `type` is a property.
- [x] Run them: each fails since the module is not there. Write the code; run them again.
- [x] Run the mutation gate over the script with `--tests tests/test_schema_form.py`; commit.

### Task 5: The ledger's format

**Files:** Create `docs/ledger-format.md` (DR-376 to DR-378), `docs/schemas/ledger-1-first-line.json`, `docs/schemas/ledger-1-entry.json`, `tests/ledger_lines.py` and `tests/test_ledger_format.py`.

**Interfaces:**
- in `tests/ledger_lines.py`, for this task and for tasks 2.1 and 4.2 of the change: `first_line(**changes: object) -> dict[str, object]` and `entry(**changes: object) -> dict[str, object]`, a valid line with the changes given, where the value `ABSENT` leaves a field out; `written(line: Mapping[str, object]) -> str`, the line as capture writes it, with its line feed;
- in `tests/test_ledger_format.py`: `table(page: str, heading: str) -> list[dict[str, str]]`, the rows of the first table under a heading; `PLACED: dict[str, Placed]`, by a scenario's name, either its lines and the schema that judges each, or the words of the page's list of what no schema can hold, or why the scenario judges no line.

- [x] Write the failing tests:
  - each value of the page's table (the ceiling, both size bounds, the depth, the window) is the one that the schemas or the design's constraints above give, and a page or schema with another value is named;
  - the fields of the page's two tables are those of the schemas, with the same ones required, and the activity types and the agents of the page are those of R6 and R290;
  - each schema is valid by the metaschema, and `schema_form.problems` finds nothing;
  - every scenario of R35, R98, R102, R158, R302 and R306 is in `PLACED` and each name in `PLACED` is a scenario of the specs; a scenario planted in a copy of a spec and placed nowhere is named;
  - each line that a placed scenario refuses is refused by its schema; each valid line, and each line at a boundary (counts 0 and the ceiling, names of 1 and 64 characters, each optional field present and absent, each release part `0` and nine digits), is accepted; the ceiling plus one, 65 characters, an empty name, a name and a hash with a last line feed, an Arabic digit, a full-width letter, `1` and `"true"` and `null` as a flag, `null` as an optional field, and `[]`, `7`, `"x"`, `true`, `false` and `null` as a line are refused;
  - a typical entry, the largest entry and the largest first line have the sizes that the page gives, and the sum of the counts that the size bound can hold stays below 9007199254740991;
  - detect-secrets, run in this process with its default settings, finds nothing in a file of the largest form with 200 entries, and finds the hash where its field's name does not end in `_id`.
- [x] Run them: each fails since the page or schema is not there. Write the page and the schemas; run them again; commit.

### Task 6: The configuration's and the store's formats

**Files:** Modify `docs/ledger-format.md` (DR-381 and DR-382) and `tests/test_ledger_format.py`. Create `docs/schemas/store-1.json` and `tests/test_store_format.py`.

- [x] Write the failing tests: the page's table of the configuration names the three keys that R171, R296 and R320 give, with their values; the store's table names each field of the schema, and each has its purpose and how long it is kept; a store with every field at its fullest and one with none of its optional fields are accepted; a field that the table does not name, at each level, is refused; a waiting call's entry is accepted by the ledger's own schema; a path of another form than the step writes, one with a last line feed among them, is refused; `null` is refused where the page gives `false`.
- [x] Run them, write the page and the schema, and run them again; commit.

### Task 7: The block's form

**Files:** Create `docs/comment-block.md` (DR-383), `docs/schemas/comment-block-1.json` and `tests/test_comment_block.py`.

- [x] Write the failing tests: the page's table names each field of the schema; the page gives the marker, the identity that posts the comment, the fence, and what a program does where two comments fit; a block with every field, one with a range for each cost and rate, one of a pull request with no agent usage and one with every warning are accepted; a cost with three or five decimals, a figure as a number, a rate with an exponent, a range with one end, an unknown warning and a block with `$schema` are refused; each warning of R285's text and each count of R20, R95 and R158 has its field.
- [x] Run them, write the page and the schema, and run them again; commit.

### Task 8: The pages and the gates

**Files:** Modify `docs/features/ledger.md`, `docs/features/report-comment.md`, `docs/features/switch-and-opt-in.md`, `docs/how-it-works.md`, `docs/patterns.md` ("Where we stand" of the entry on formats), `docs/requirements.md`, `docs/glossary.md` where a word of the tool's is new, `README.md` (its list of pages; the store on a drive that keeps no modes comes with task 4.4's README), `CHANGELOG.md` and `tasks.md`.

- [x] Write the pages; tick task 1.2.
- [x] Run every check of `CLAUDE.md`, once, and read each exit code; commit.

### Task 9: The pull request

- [x] Have the threats looked for again, against what was built, one reviewer for each of boundaries 2, 3, 5, 6 and 7, in contexts apart from this one; answer what they find, tests first.
- [ ] Once the four dependency updates and the pull request for issue 154 are merged: merge `main`, write the lock again from it with the lock's own `uv`, run every check again, run `pytest tests/test_repository.py -k commit`, and push.
- [ ] Open the pull request as a draft, read it back, and follow CI.
- [ ] Have the four reviews run, `/code-review max` in full from a session of its own; post the findings, then the resolutions, then the index.
- [ ] Hand it to the owner.
