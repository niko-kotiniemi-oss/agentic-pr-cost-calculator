# The comment's block of figures for programs

The report's comment ends with a block of JSON that holds its figures, so that a program can read them without reading prose (R285, DR-296). This page gives the block's form, version 1: the tests hold the tables, the patterns, the steps and the lists of values below to the schema and the specs, and a sentence beside them is held by review alone. What the comment says to a person is in [the report comment's page](features/report-comment.md), and the ledger's own files are in [`docs/ledger-format.md`](ledger-format.md).

**Status:** designed, not built yet. No release has written a block of this form.

The block holds each figure, count and warning that the comment shows, and none that it does not show (R285). It names a figure by its field, and gives none of the sentences that every comment holds; the last section lists those that change what the figures mean.

## How a program finds the block

Anyone who can comment on a pull request can write a block of this form. A program reads the block only from the report's own comment, which these values tell:

| What | Value |
|---|---|
| The comment's first line | `<!-- agentic-pr-cost-calculator report -->` |
| Who posts the comment | `github-actions[bot]` |
| The language of the block's fence | `json` |

1. **Take the report's comments.** Read every comment of the pull request's conversation, which GitHub's REST API lists as those of the issue of the same number, each page of a listing that has several, and take those whose first line is exactly the marker above and that the account above posted. The account is the `login` that GitHub's REST API gives, with the type `Bot`. GitHub does not show the marker to a reader, and no other line of the report's comment holds it (R285).
2. **Go on with one comment alone.** Where there is none, the report has posted none yet, or posts none for this merge. Where there are two or more, read none of them, and say so, whatever their blocks hold: all but one are copies, and nothing in them tells which (T305).
3. **Take its block.** It is the one code block of the comment that opens with a line of three backticks and the language above, and it ends before the next line of three backticks alone. Where there is none, or more than one, read nothing, and say so.
4. **Check the block.** It is JSON that gives no field twice. Its `form` is one that the program knows, it is of that form's schema, `pull_request` is the number of the pull request that it stands on, and `merge_commit` is that pull request's merge commit as GitHub gives it. Where one of these is not so, read nothing, and say so.

A line of a comment can end in a line feed alone or after a carriage return, and both are read alike. The block's values are data: a program shows a name from it as text and never runs, opens or follows one.

These steps cannot tell the report's comment from one that another workflow of the same repository posts, since every workflow that uses its default token posts as the same account, nor see that someone who may edit comments has changed the block (T291, T305). Where the report has not posted yet, a copy can be the only comment; where it has, a copy beside it keeps a program from the figures. A program that needs more works the figures out again from the ledger files and the price table (R20).

## The block

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `form` | `1` | always | The version of this form | R285 |
| `pull_request` | number from 1 | always | The pull request's number | R285 |
| `merge_commit` | commit's id | always | The commit to which the merge moved the default branch, as its whole id | R285 |
| `tool_version` | release | always | The release of the tool that wrote the comment | R94 |
| `price_table_day` | day | always | The day on which the price table was last checked against its sources | R94, R294 |
| `currency` | currency | always | The currency of each cost and rate in the block, as its ISO 4217 code, `^[A-Z]{3}$` | R285, R288 |
| `total` | cost | always | The token cost and the CI cost together | R20, R284 |
| `total_is_lower_bound` | `true` or `false` | always | Whether the comment says that the total is a lower bound, as it does where the token cost is one, or where `complete` below is `false` | R64, R95, R157, R283 |
| `token_cost` | cost | always | What the model calls cost | R20 |
| `token_cost_is_lower_bound` | `true` or `false` | always | Whether the comment says that the token cost is a lower bound, and so each cost of a model, a token type and an activity type | R95, R157, R283 |
| `ci_cost` | cost | always | What the CI runs cost, which is incomplete where `complete` below is `false` | R20, R64 |
| `models` | models | always | The calls of each model and provider | R20, R283 |
| `token_types` | token types | always | The cost of each token type and kind of request, across the models | R20 |
| `activity_types` | activity types | always | The cost of the calls of each activity type | R20 |
| `ci` | CI minutes | always | The minutes of the CI runs | R20 |
| `counts` | counts | always | What was counted, and what was not | R20 |
| `warnings` | warnings | always | What the comment warns of | R285 |

The report writes the block on one line, with no space outside a value, so that the comment stays below its bound (R293). A reader takes any spacing and any order of the fields. A field is left out only where its table says when it is given. A release, a day and a name have the forms that [the ledger format](ledger-format.md) gives them. A list is empty where the comment has nothing to show for it.

**A number** is a whole number from `0` up to `9007199254740991`, the largest up to which a program that reads JSON's numbers as binary floating point, as JavaScript does, keeps each one.

**A cost** is one figure, or a range of two where the source did not give a cache write's lifetime (R15):

- a figure is `{"amount": "1.2350", "under_smallest": false}`: the amount as text with one to 25 digits before the point and four after it, `^(0|[1-9][0-9]{0,24})[.][0-9]{4}$`, rounded half up from the exact cost (R284). That is room for the counts of the largest ledger files that the report reads and the most minutes that a number here holds, each at the highest rate that this form holds. A cost above zero that rounds to `0.0000` is `{"amount": "0.0000", "under_smallest": true}`, and one of zero is `{"amount": "0.0000", "under_smallest": false}`;
- a range is `{"low": ..., "high": ...}`, each end a figure.

**A rate** is what one unit cost after every modifier, such as a region's multiplier, as exact decimal text with no exponent, up to nine digits before the point and up to 12 after it, `^(0|[1-9][0-9]{0,8})([.][0-9]{1,12})?$`, where a zero at its end says nothing. A price table with a rate that has no such form, by itself or after the modifiers that the table states for it, fails the tool's checks (R347). Where several rates applied, a rate is `{"low": ..., "high": ...}`, the lowest and the highest of them (R283). Cache writes whose lifetime the source did not give have such a pair too: the rates of the two lifetimes, one of which was theirs (R15). The unit is beside it, in `per`.

### A model

One row for each model and provider that the ledger files hold calls of. The calls whose provider was taken from the price table have a row of their own, beside that of the calls which name the provider themselves (R283).

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `model` | name | always | The model, or `unknown` | R17, R283 |
| `provider` | name | always | The provider, or `unknown` where neither the calls nor the price table names one | R283, R289 |
| `provider_from_table` | `true` or `false` | always | Whether the provider was taken from the price table, not from the calls | R283, R289 |
| `input_tokens` | number | always | The input tokens of all its calls, whether they have a cost or not | R283 |
| `output_tokens` | number | always | Their output tokens, likewise | R283 |
| `cached_tokens` | number | always | Their cache-write and cache-read tokens together, likewise | R283 |
| `cost` | cost or `null` | always | The cost of its calls that have one, or `null` where none has | R20, R283 |
| `prices` | prices | always | What each of its token types and kinds of request cost | R283 |
| `left_out` | rows of calls | always | Its calls that the cost leaves out | R14, R17, R61, R287, R289 |

### A price

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `item` | item | always | The token type or the kind of request, by the name of its field in a ledger file's entry | R15, R16, R283 |
| `count` | number | always | How many of them have this price, which leaves out those of the calls in `left_out` | R283 |
| `rate` | rate | always | What one unit cost | R283, R285 |
| `per` | unit | always | The unit: `million-tokens` or `request` | R285 |
| `cost` | cost | always | What they cost together | R283 |

### Calls left out of the cost

One row for each reason, so that the comment does not grow with the attributes that a pull request's calls have (T299).

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `reason` | reason | always | Why the calls have no cost, as below | R14, R17, R61, R287, R289 |
| `calls` | number | always | How many calls | R20 |
| `input_tokens` | number | always | Their input tokens | R17, R61, R287, R289 |
| `output_tokens` | number | always | Their output tokens | R17, R61, R287, R289 |
| `cached_tokens` | number | always | Their cache-write and cache-read tokens together | R17, R61, R287, R289 |
| `attributes` | attributes | where the reason is `unpriced-attribute` or `unpriced-combination` | Each value of an attribute that these calls have and that has no price, or none together with the rest, once | R61 |
| `first_day` | day | where the reason is `before-first-price` | The earliest day of the calls | R14 |
| `last_day` | day | where the reason is `before-first-price` | The latest day of the calls | R14 |

| Reason | Why the calls have no cost |
|---|---|
| `unknown-model` | Capture's price table did not list their model (R17) |
| `no-price` | The price table lists the model with no price, as for one that the adopter hosts (R287) |
| `no-row` | No row of the price table names the provider and the model together (R289) |
| `before-first-price` | The calls came before the model's first price (R14) |
| `unpriced-attribute` | The price table has no price for the value of an attribute (R61) |
| `unpriced-combination` | The price table does not state how the attributes combine, or how one combines with the rates for a long prompt (R16, R61) |

### An attribute

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `name` | attribute's name | always | The name of its field in a ledger file's entry: `service_tier`, `speed` or `inference_region` | R61 |
| `value` | name | always | What the entries give for it, or `unknown` | R61 |

### A token type

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `item` | item | always | The token type or the kind of request, as in a price, where a call that has a price used any of it | R15, R20 |
| `count` | number | always | How many of them have a price, across the models | R20 |
| `cost` | cost | always | What they cost together | R20 |

### An activity type

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `activity_type` | name | always | The activity type, as the ledger format names it | R20 |
| `cost` | cost or `null` | always | The cost of its calls that have one, or `null` where none has | R20 |

### The CI minutes

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `complete` | `true` or `false` | always | Whether every run and job was read and had finished; where `false`, the CI cost is not the whole | R64 |
| `minutes` | number | always | The minutes of every job attempt, each rounded up to a whole minute | R18, R20 |
| `unlisted_runner_minutes` | number | always | Those of the minutes that ran on runners which the price table does not list, and that have no cost | R20, R63 |
| `runners` | runners | always | The minutes on each runner type that the price table lists | R18 |

### A runner

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `runner` | name | always | The runner type, as the price table names it | R18 |
| `minutes` | number | always | The minutes of the job attempts on it | R18 |
| `rate` | rate | always | What one minute cost | R18, R285 |
| `per` | `minute` | always | The unit | R285 |
| `cost` | cost | always | What the minutes cost together | R18 |

### The counts

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `entries` | number | always | Ledger entries counted, one for each call | R20, R58 |
| `repeated_entries` | number | always | Entries not counted, since another entry that the pull request adds is identical | R20, R59 |
| `already_counted_entries` | number | always | Entries not counted, since the default branch held one for the same call before the merge; those of a file in `restored_files` are not among them | R20, R59 |
| `refused_lines` | number | always | Lines of ledger files that were refused, entries of one call that differ among them | R59, R102 |
| `refused_files` | number | always | Ledger files that were refused whole, each for what it is or holds | R23, R158 |
| `files_too_large` | number | always | Ledger files not counted, since those that the pull request adds were together too large to read; none of them is in `refused_files` | R66, R283 |
| `restored_files` | number | always | Ledger files that the pull request brings back, and none of whose entries is counted | R119 |
| `removed_or_changed_files` | number | always | Ledger files that the default branch held before the merge, and that the pull request removed or changed | R119 |
| `refused_calls` | number | always | Calls that capture refused | R95 |
| `calls_without_stop_reason` | number | always | Calls that capture read without a stop reason | R95 |
| `calls_with_unknown_usage_field` | number | always | Calls whose usage held a field that capture does not know | R95 |

### The warnings

Each is `true` where the comment gives the warning, and `false` where it does not, but for the one that gives a reason. A program that shows a cost shows its warnings with it, or says that there are some.

| Field | Type | Given | What it holds | Where it is decided |
|---|---|---|---|---|
| `no_usage_recorded` | `true` or `false` | always | No agent usage was recorded, since the pull request adds no ledger file | R20 |
| `something_not_counted` | `true` or `false` | always | The brief summary says that a figure is a lower bound or that something was not counted, for any of the reasons that R283's scenario "The summary says what the collapsed section counts as missing" lists | R283 |
| `token_cost_may_be_low` | `true` or `false` | always | The token cost may be low, since the usage of some calls held a field that capture does not know | R95 |
| `prices_may_have_changed` | `true` or `false` | always | A call that has a cost came after the price table's day, and prices may have changed since | R294 |
| `ledger_files_too_large` | `true` or `false` | always | The ledger files were too large to read, and none is counted | R66 |
| `left_out_consent` | `true` or `false` | always | The ledger files say that calls were left out for consent | R157 |
| `left_out_age` | `true` or `false` | always | The ledger files say that calls were left out for their age | R157 |
| `left_out_unknown_repository` | `true` or `false` | always | The ledger files say that calls whose repository could not be told were left out | R157 |
| `later_release` | `true` or `false` | always | Some ledger files come from a later release than the report, which may refuse what it cannot read | R193 |
| `diff_may_hide_ledger_files` | `true` or `false` | always | GitHub may hide the ledger files in the pull request's diff | R302 |
| `diff_may_show_pointers` | `true` or `false` | always | GitHub may show pointers in the ledger files' place there | R302 |
| `configuration_changed` | `true` or `false` | always | The pull request changed the tool's configuration file | R93 |
| `hook_file_changed` | `true` or `false` | always | The pull request changed the hook file | R93 |
| `settings_changed` | `true` or `false` | always | The pull request changed a project settings file that can register the hook | R93 |
| `workflow_changed` | `true` or `false` | always | The pull request changed a workflow | R93 |
| `hook_not_from_the_reports_commit` | `true` or `false` | always | The repository's hook does not come from the report's commit | R65 |
| `registration_does_not_run_the_hook_file` | `true` or `false` | always | The hook's registration does not run the repository's hook file | R202 |
| `tool_off_after_the_merge` | `false` or a reason | always | Why the tool is off after the merge: the configuration there is `missing`, `disabled`, `not-valid` or names `another-repository`; `false` where the tool is on | R172 |
| `repository_was_renamed` | `true` or `false` | always | The configuration gives an earlier name of this repository | R309 |

## An example

The figures and the names are made up, and the lines are broken for a reader.

```json
{
  "form": 1,
  "pull_request": 7,
  "merge_commit": "0123456789abcdef0123456789abcdef01234567",
  "tool_version": "1.0.0",
  "price_table_day": "2026-12-31",
  "currency": "USD",
  "total": {"amount": "0.8220", "under_smallest": false},
  "total_is_lower_bound": true,
  "token_cost": {"amount": "0.7500", "under_smallest": false},
  "token_cost_is_lower_bound": true,
  "ci_cost": {"amount": "0.0720", "under_smallest": false},
  "models": [
    {
      "model": "example-model",
      "provider": "example-provider",
      "provider_from_table": false,
      "input_tokens": 100000,
      "output_tokens": 20000,
      "cached_tokens": 500000,
      "cost": {"amount": "0.7500", "under_smallest": false},
      "prices": [
        {
          "item": "input_tokens",
          "count": 100000,
          "rate": "3",
          "per": "million-tokens",
          "cost": {"amount": "0.3000", "under_smallest": false}
        },
        {
          "item": "output_tokens",
          "count": 20000,
          "rate": "15",
          "per": "million-tokens",
          "cost": {"amount": "0.3000", "under_smallest": false}
        },
        {
          "item": "cache_read_tokens",
          "count": 500000,
          "rate": "0.30",
          "per": "million-tokens",
          "cost": {"amount": "0.1500", "under_smallest": false}
        }
      ],
      "left_out": []
    }
  ],
  "token_types": [
    {
      "item": "input_tokens",
      "count": 100000,
      "cost": {"amount": "0.3000", "under_smallest": false}
    },
    {
      "item": "output_tokens",
      "count": 20000,
      "cost": {"amount": "0.3000", "under_smallest": false}
    },
    {
      "item": "cache_read_tokens",
      "count": 500000,
      "cost": {"amount": "0.1500", "under_smallest": false}
    }
  ],
  "activity_types": [
    {
      "activity_type": "code-generation",
      "cost": {"amount": "0.7500", "under_smallest": false}
    }
  ],
  "ci": {
    "complete": true,
    "minutes": 12,
    "unlisted_runner_minutes": 0,
    "runners": [
      {
        "runner": "example-runner",
        "minutes": 12,
        "rate": "0.006",
        "per": "minute",
        "cost": {"amount": "0.0720", "under_smallest": false}
      }
    ]
  },
  "counts": {
    "entries": 4,
    "repeated_entries": 0,
    "already_counted_entries": 0,
    "refused_lines": 0,
    "refused_files": 0,
    "files_too_large": 0,
    "restored_files": 0,
    "removed_or_changed_files": 0,
    "refused_calls": 0,
    "calls_without_stop_reason": 1,
    "calls_with_unknown_usage_field": 0
  },
  "warnings": {
    "no_usage_recorded": false,
    "something_not_counted": false,
    "token_cost_may_be_low": false,
    "prices_may_have_changed": false,
    "ledger_files_too_large": false,
    "left_out_consent": false,
    "left_out_age": false,
    "left_out_unknown_repository": false,
    "later_release": false,
    "diff_may_hide_ledger_files": false,
    "diff_may_show_pointers": false,
    "configuration_changed": false,
    "hook_file_changed": false,
    "settings_changed": false,
    "workflow_changed": false,
    "hook_not_from_the_reports_commit": false,
    "registration_does_not_run_the_hook_file": false,
    "tool_off_after_the_merge": false,
    "repository_was_renamed": false
  }
}
```

## The schema

[`docs/schemas/comment-block-1.json`](schemas/comment-block-1.json) judges a block, by JSON Schema 2020-12, and keeps to the keywords and patterns that the tests list, and trials of its patterns in six languages found no difference (DR-379, A74). A program chooses the schema by `form`, and reads no block of a form that it does not know. The block has no `$schema` field, so that no program is led to fetch one from an address that a comment gives. The schema of a form that a release wrote does not change (R285).

### What the schema does not hold

- **Whose comment it is.** The steps above tell the report's comment (R96).
- **A field given twice.** Most JSON readers take the last of the two values and say nothing. The report writes none twice, so a program that can see one refuses the block.
- **How a whole number is written.** JSON Schema takes `5.0` for a whole number, and the report writes digits alone.
- **Whether the figures agree.** The report writes each from the same value as the comment's text (R285), and the schema does not add them up, nor compare a `low` with its `high` or a `first_day` with its `last_day`.
- **Whether a row stands twice.** The schema takes two rows of one model and provider, and the report writes one, or two that `provider_from_table` tells apart.
- **Which names there are.** The schema holds a name to its form, not to the price table's rows. A later release can add an activity type to version 1 of the ledger format, so a program takes one that it does not know (DR-378).
- **Which unit goes with an item.** A request is priced by `request`, and a token by `million-tokens`.
- **Which optional fields go with a reason.** The table of calls left out of the cost says it.
- **A day that the calendar does not have.** The pattern takes `2026-02-30`.

## What the figures do not say

- **A sum can differ.** Each cost is rounded from its own exact cost, so the parts can add up to another amount than the total (R284). A program that rounds the four decimals to cents can also differ by a cent from the comment's summary, which rounds the exact cost.
- **A rate with two ends does not say how many units had each.** The ledger files and the price table do.
- **The costs are an estimate, not a bill**, at the price of the providers' APIs, whatever plan the calls were paid with (R94, R282).
- **Some usage is in no figure.** Calls that no ledger file holds are neither counted nor flagged (R157), nor are the calls that Claude Code does not write to its transcript (R94), nor runs on commits that the pull request's head no longer holds (R62).
