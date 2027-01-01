## Purpose

Give each merged pull request one short, readable comment saying what it cost, computed by trusted code that reads the pull request's files only as data.

## ADDED Requirements

### Requirement: A merged pull request gets one report comment

When a pull request merges with the tool on before or after its merge, the report SHALL post one comment giving the total cost; the cost by model, by token type and by activity type; the CI minutes and their cost, and how many ran on runners that the price table does not list; and how many ledger entries it counted, and how many entries and files it did not count, for each reason that this capability and `ledger` give, or that no agent usage was recorded where it adds no ledger file.

#### Scenario: The comment states the totals

- **WHEN** a pull request with ledger files and CI runs merges
- **THEN** one comment is posted with the token cost, the CI cost and their total

#### Scenario: The comment gives the token cost by activity type

- **WHEN** a pull request's ledger files hold calls of more than one activity type
- **THEN** the comment gives the token cost of each activity type that they hold

#### Scenario: An activity type whose calls have no price is named with no cost

- **WHEN** every call of one activity type is of a model that the price table lists with no price, and calls of another activity type have a price
- **THEN** the comment and its block name the first activity type as one with no cost, and never give it a cost of zero

#### Scenario: Every figure follows from the ledger, the price table and the jobs API

- **WHEN** the figures of a pull request's comment are worked out again from the ledger as the default branch holds it before and after the merge, the price table at the report's own commit and the jobs API's responses for the pull request's runs, as of the day the report ran
- **THEN** each is the figure that the comment's block gives

#### Scenario: A pull request without ledger files says so

- **WHEN** a pull request that adds no ledger file merges
- **THEN** the comment gives the CI cost and says that no agent usage was recorded

### Requirement: The comment says what its figure is and where it comes from

The report's comment (see "A merged pull request gets one report comment") SHALL give the price table's date and the tool's version and state that the figure is an API-equivalent estimate, not a bill, that it counts the usage that the pull request's commits carry and the CI runs on those commits, and that it counts no model call that Claude Code leaves out of the transcript, naming kinds such as auto mode's safety checks and calls for its tools and features, a conversation's summary or a mod.

#### Scenario: The comment says what the figure is

- **WHEN** the report posts its comment
- **THEN** the comment says that the figure is an API-equivalent estimate and not a bill, that it counts the usage the pull request's commits carry and the CI runs on those commits, that it counts no model call that Claude Code leaves out of the transcript, naming as such kinds auto mode's safety checks and the calls for its own tools, for its own features, such as a session's title, a recap or a suggested prompt, for a conversation's summary and for a mod, and names the price table's date and the tool's version

### Requirement: The comment ends with a note on subscriptions

The comment SHALL end by saying that a subscription may include this usage, so that the figure is what the same usage would cost through the API.

#### Scenario: The comment ends with the note on subscriptions

- **WHEN** the report posts its comment
- **THEN** its last line of prose says that a subscription may include this usage, and that the figure is what the same usage would cost through the API

### Requirement: The comment opens with a brief summary and keeps the detail in a collapsed section

The comment SHALL open with a brief summary giving, for each model and provider, marked where taken from the table, its input, output and cached tokens (cache writes and reads together) and cost, or that it has none; then the CI cost and the total; that the figure is an estimate, not a bill; and whenever a figure is a lower bound or anything was not counted, that it is so. A collapsed section after it SHALL give every figure, with each model, provider and token type's tokens, rates and cost.

#### Scenario: The summary gives each model's tokens and cost

- **WHEN** a pull request's ledger files hold calls of two models and CI runs
- **THEN** the collapsed section gives each of the brief summary's figures again, to four decimals, and the comment opens with one line for each model and provider, giving its input and output tokens, its cache-write and cache-read tokens together as its cached tokens, and its cost, then the CI cost and the total, before any collapsed section

#### Scenario: A provider taken from the price table is marked in the brief summary

- **WHEN** a pull request's ledger files hold calls whose provider is `unknown`, priced at their model's default provider's rates
- **THEN** the brief summary's line for them names that provider and says that it was taken from the price table, not from the calls

#### Scenario: Calls whose provider the table gave have a line of their own

- **WHEN** a pull request's ledger files hold calls of one model that name its default provider, and calls of that model whose provider is `unknown`
- **THEN** the brief summary and the collapsed section give the two apart, each with its own tokens and cost, and mark only the second as taken from the price table

#### Scenario: The brief summary says that the figure is not a bill

- **WHEN** the report posts its comment
- **THEN** the line that says that the figure is an API-equivalent estimate and not a bill stands in the brief summary, outside the collapsed section

#### Scenario: A model with no price or no priced row is shown in the brief summary

- **WHEN** a pull request's ledger files hold calls of a model that the price table lists with no price, and calls of a model whose provider and model no price row names
- **THEN** the brief summary gives each one's tokens on its own line, and says that the first has no price and that the second's cost is missing

#### Scenario: The detail gives each token type's rate

- **WHEN** a pull request's ledger files hold calls of one model with input, output, cache-write and cache-read tokens
- **THEN** the collapsed section gives, for each of those token types, its tokens, its rate, the price table's currency and its cost

#### Scenario: The detail gives each runner type's minutes, rate and cost

- **WHEN** a pull request's runs have jobs on two runner types that the price table lists at different rates
- **THEN** the collapsed section gives, for each of the two, its minutes, its rate and its cost

#### Scenario: A token type at several rates shows the lowest and the highest

- **WHEN** a pull request's ledger files hold calls of one model whose input tokens were priced at three rates, as before and after a price change and at a fast speed
- **THEN** the collapsed section gives those tokens on one line, with their count, the lowest and the highest of the rates and their cost together

#### Scenario: The summary says what the collapsed section counts as missing

- **WHEN**, in turn, the comment's collapsed section counts refused lines, refused files, files over the size bound, calls that capture refused, calls read without a stop reason, calls with a usage field that capture does not know, calls of a model that capture recorded as unknown, calls whose provider and model no row names, calls before their model's first price, calls with an unpriced attribute or combination, calls of a model listed with no price, minutes on runners that the price table does not list, or a CI listing that was not complete, or flags calls left out
- **THEN** each time the brief summary says, outside the collapsed section, that the figure is a lower bound or that something was not counted, and that the detail says what

#### Scenario: The collapsed section is well formed

- **WHEN** the report posts its comment
- **THEN** it holds one `<details>` element with one `<summary>`, neither with an attribute, a blank line after `</summary>` and one before `</details>`, every code fence of three backticks at the start of its line, and no `<` outside code but those four tags and the report's marker, one HTML comment on a line of its own, so that "under" is written as a word

### Requirement: Each cost is shown to the cent in the summary and to four decimals in the detail

Each cost SHALL be shown in the price table's currency, as its code, to two decimals in the brief summary and to four in the collapsed section and the job summary, each rounded half up from its own exact cost, worked out from rates read as exact decimals, never in binary floating point, never summed from rounded figures. A cost above zero that rounds to zero SHALL be shown as under the smallest amount, and beside the total the comment SHALL say that it can differ from the sum of the shown parts.

#### Scenario: A summary cost is rounded half up to the cent

- **WHEN** a model's exact cost is 1.235 in the price table's currency, `USD`
- **THEN** the brief summary shows it as `USD 1.24`, and the collapsed section shows it as `USD 1.2350`

#### Scenario: A total is rounded from its exact cost

- **WHEN** two models' exact costs are 0.004 and 0.004, and the CI runs used no minutes
- **THEN** the brief summary shows each as under `USD 0.01` and the total as `USD 0.01`, and says, beside the total, that a total can differ from the sum of its shown parts

#### Scenario: A total can differ from its shown parts by more than one cent

- **WHEN** four models' exact costs are 0.005 each, and the CI runs used no minutes
- **THEN** the brief summary shows each as `USD 0.01` and the total as `USD 0.02`, and says, beside the total, that a total can differ from the sum of its shown parts

#### Scenario: A rate is read exactly

- **WHEN** a call's 50000 input tokens are priced at a rate of 0.30 `USD` per million tokens, written so in the price table
- **THEN** the brief summary shows its cost as `USD 0.02` and the collapsed section as `USD 0.0150`

#### Scenario: The job summary shows each cost as the collapsed section does

- **WHEN** the report writes its job summary for a pull request whose model's exact cost is 1.235
- **THEN** the job summary shows it as `USD 1.2350`

#### Scenario: A cost of zero is shown as zero

- **WHEN** a pull request's CI runs used no minutes and its ledger files hold no calls
- **THEN** the brief summary shows the CI cost and the total as `USD 0.00`, not as under `USD 0.01`

#### Scenario: A range is rounded at each end

- **WHEN** a cost is a range because the source did not give a cache lifetime (see "Every token type is priced at its own rate" in `pricing`), with exact ends 0.00005 and 0.125
- **THEN** the brief summary shows it from under `USD 0.01` to `USD 0.13`, and the collapsed section from `USD 0.0001` to `USD 0.1250`, each end rounded half up from its own exact cost

#### Scenario: Half a cent rounds up, not to even

- **WHEN** a model's exact cost is 0.125
- **THEN** the brief summary shows it as `USD 0.13`, not `USD 0.12`

### Requirement: The comment holds its figures in a block that a program can read

The collapsed section SHALL end with a fenced JSON block holding its form's version, its pull request and merge commit, the currency in a field of its own and each figure, count and warning the comment shows, from the same values as its text: each cost as its four-decimal figure, one under the smallest amount as zero with a flag, a range as its two ends. Its form SHALL be published with a JSON Schema, and SHALL say how a program finds the report's own comment.

#### Scenario: The block holds what the comment shows

- **WHEN** the report posts its comment
- **THEN** each figure, count and warning in the block is the one that the comment shows for it, written from the same value, the block leaves out none that the comment shows, and it holds none that the comment does not show, but for its form's version, its currency, its pull request and merge commit and the keys that name what each figure belongs to

#### Scenario: The block gives a cost below the smallest amount as a flag, and a range as its two ends

- **WHEN** the comment shows one cost as under `USD 0.0001` and another as a range
- **THEN** the block gives the first as `0.0000` with a flag that it is under the smallest amount, and the second as its two ends in two fields

#### Scenario: The block gives a rate with its unit

- **WHEN** the comment shows a rate that a modifier changed, and a token type priced at several rates
- **THEN** the block gives each rate as exact decimal text after every modifier, beside the unit that it prices, and the several rates as the lowest and the highest

#### Scenario: The block's form names how a program finds the report's comment

- **WHEN** the published form of the block is read
- **THEN** it says that a program reads the block only from the one comment whose first line is the report's marker (see "A report run again updates only its own comment") and that the identity the report's workflow posts as posted, and only when the block's pull request number and merge commit are those of the pull request it reads, that a block in any other comment is not the report's, and that a program that finds two comments with that first line from that identity reads neither, whatever their blocks hold

#### Scenario: The report's comment begins with its marker

- **WHEN** the report posts its comment, or updates it
- **THEN** the comment's first line is the report's marker, and no other line holds it

#### Scenario: A released block form's schema does not change

- **WHEN** a pull request changes the schema of a block form that a published release wrote
- **THEN** the checks fail

#### Scenario: The block validates against its published schema

- **WHEN** the block of any comment that the golden set holds is checked against the published schema of its form's version
- **THEN** it validates

### Requirement: The comment and the job summary hold no dollar sign and no tilde outside inline code

The comment and the report's job summary SHALL hold no dollar sign and no tilde outside inline code and code blocks fenced with backticks, and no code block fenced with tildes, so that GitHub shows no amount as a formula or as struck through.

#### Scenario: No amount is read as a formula or struck through

- **WHEN** the report posts a comment and writes its job summary for a pull request with costs in every part
- **THEN** neither holds a dollar sign or a tilde outside inline code and code blocks fenced with backticks, and each currency is written as its code

#### Scenario: A dollar sign in the block for programs passes

- **WHEN** a string of the block for programs holds a dollar sign
- **THEN** the check passes it

### Requirement: The comment stays under a size bound below the length that GitHub refuses

The largest comment that the price table allows, with every model, provider, token type, runner and activity type that it lists and every count and flag set, SHALL be shorter than a size bound that the design gives below the length at which GitHub's API refuses a comment, so that the report never fails to post its comment because of its length.

#### Scenario: The largest comment fits the bound

- **WHEN** the report writes the comment for a pull request with calls of every model through every provider that the price table lists, with every token type, runner and activity type, every value of every attribute, priced or not, every count and every flag
- **THEN** the comment is shorter than the bound, and a test that the price table's checks run fails otherwise

### Requirement: The comment counts refused calls and calls that may leave the token cost low

The report's comment (see "A merged pull request gets one report comment") SHALL give the number of calls that capture refused; the number of calls that capture read without a stop reason, and, when there are any, that the token cost is a lower bound; and the number of calls whose usage held a field that capture does not know, and, when there are any, that the token cost may be low.

#### Scenario: Calls that capture refused are counted in the comment

- **WHEN** the ledger files that a pull request adds count calls that capture refused
- **THEN** the comment gives their number

#### Scenario: Calls read without a stop reason are counted in the comment

- **WHEN** the ledger files that a pull request adds count calls that capture read without a stop reason
- **THEN** the comment gives their number, and says that the token cost is a lower bound

#### Scenario: Calls with a usage field that capture does not know are counted in the comment

- **WHEN** the ledger files that a pull request adds count calls whose usage held a field that capture does not know
- **THEN** the comment gives their number, and says that the token cost may be low

#### Scenario: A restored or copied ledger file adds no counts or flags

- **WHEN** a pull request adds a ledger file that is counted as restored, or one that holds at least one entry, each of which the default branch already held before the merge
- **THEN** the comment counts none of that file's counts and none of its flags

#### Scenario: A mark on an entry that is not counted is not counted

- **WHEN** a pull request adds an entry, marked as read without a stop reason, for a call that the default branch already held before the merge
- **THEN** the comment's count of calls read without a stop reason leaves that entry out

### Requirement: The comment says when the ledger files flag calls left out

When a pull request's ledger files say that calls were left out, for consent, for their age or because their repository could not be told (see "A ledger file says when calls of its sessions were left out" in `usage-capture`), the report's comment SHALL say, for each reason, that its ledger files say so, with no count, and that the token cost, each of its parts and the total are then lower bounds.

#### Scenario: Calls left out for consent are flagged in the comment

- **WHEN** a ledger file that a pull request adds says that calls were left out for consent
- **THEN** the comment says that the pull request's ledger files say that capture could not show that some calls were made while it was on, says nothing of capture being off, gives no count of them, and says that the token cost, its parts and the total are lower bounds

#### Scenario: Calls whose repository could not be told are flagged in the comment

- **WHEN** a ledger file that a pull request adds says that calls whose repository could not be told were left out
- **THEN** the comment says that the pull request's ledger files say so, gives no count of them, and says that the token cost, its parts and the total are lower bounds

#### Scenario: Calls left out for their age are flagged in the comment

- **WHEN** a ledger file that a pull request adds says that calls were left out for their age
- **THEN** the comment says that the pull request's ledger files say that some calls waited too long for a commit to be recorded, gives no count of them, and says that the token cost, its parts and the total are lower bounds

#### Scenario: A pull request whose every call was left out says so

- **WHEN** each ledger file that a pull request adds holds only a first line that says that calls whose repository could not be told were left out
- **THEN** the comment says so, says that the token cost and the total are lower bounds, and does not say that no agent usage was recorded

#### Scenario: A comment with no flag still says what it does not count

- **WHEN** no ledger file that a pull request adds says that calls were left out
- **THEN** the comment still says that calls that no ledger file holds are neither counted nor flagged

### Requirement: A report run again updates only its own comment

When the report runs again, it SHALL update its earlier comment (see "A merged pull request gets one report comment"), and SHALL update only a comment that its own identity wrote.

#### Scenario: Running the report twice posts one comment

- **WHEN** the report runs again for a pull request that already has its comment
- **THEN** the existing comment is updated and no second one is posted

#### Scenario: A planted marker does not redirect the update

- **WHEN** a comment written by someone else carries the report's marker
- **THEN** that comment is left unchanged, and the report posts or updates its own

### Requirement: A hook file that does not come from the report's commit is named, not quoted

When the hook file at the path that the README gives is missing from the merged commit, or differs from the hook file at the tool's commit that the report runs, the comment SHALL say that the repository's hook does not come from the report's commit, and SHALL quote nothing from that file.

#### Scenario: A hook from another commit than the report's is named

- **WHEN** the hook file in the merged commit differs from the hook file at the tool's commit that the report runs, as when an update moved the workflow's pin and left the hook behind
- **THEN** the comment says that the repository's hook does not come from the report's commit, and quotes nothing from the file

### Requirement: The comment says when the hook's registration does not run the hook file

When `.claude/settings.json` or `.claude/settings.local.json` at the merged commit, each read as a blob within a size bound of their own, registers the hook's command with a checksum other than the SHA-256 of the hook file at that commit, with each CRLF taken as LF, the comment SHALL say that the hook's registration does not run the repository's hook file and SHALL quote nothing from either file, and a settings file that the report cannot read SHALL NOT stop it.

#### Scenario: A registration whose checksum is not the hook file's is named

- **WHEN** the merged commit's `.claude/settings.json` or `.claude/settings.local.json` registers the hook's command with the checksum of another release's hook file, as when a maintainer pins one release and copies the registration from the README of another
- **THEN** the comment says that the hook's registration does not run the repository's hook file, and quotes nothing from either file

#### Scenario: A registration whose checksum is the hook file's is not named

- **WHEN** the merged commit's registration carries the SHA-256 of the hook file at that commit, with each CRLF taken as LF
- **THEN** the comment says nothing of the registration

#### Scenario: A settings file that the report cannot read does not stop it

- **WHEN** the merged commit's `.claude/settings.json` or `.claude/settings.local.json` is a symbolic link or is not a regular file, is larger than the settings files' size bound, is not JSON that the report can read, as when its arrays nest so deep that Python's JSON reader raises an error on it, or is JSON in which a value on the way to a hook's command is not of the type it has in a registration, such as a list at its top or a number for `hooks`
- **THEN** the comment is posted, says nothing of a registration in that file and quotes nothing from it

### Requirement: The comment says when ledger files come from a later release than the report's

When a ledger file that the merge adds names, on its first line, a later release of the capture step than the report's own, whatever version of the ledger format it states, the comment SHALL say that some ledger files come from a later release than the report, so that lines or files that the report cannot read may be refused, and SHALL quote nothing from them.

#### Scenario: Ledger files of a later release are named, not quoted

- **WHEN** a pull request adds a ledger file whose first line names a later release than the report's, as the plugin's can when it follows the person's account while the repository pins an earlier release
- **THEN** the comment says that some ledger files come from a later release than the report, and quotes nothing from them

#### Scenario: A ledger file of a later format is named too

- **WHEN** a pull request adds a ledger file whose first line states a version of the ledger format that the report does not read and names a later release than the report's
- **THEN** the comment counts it as a refused file, says that some ledger files come from a later release than the report, and quotes nothing from it

#### Scenario: A later release is told by its numbers

- **WHEN** a pull request adds a ledger file whose first line names the release `1.10.0`, and the report's own is `1.9.0`, and in turn the other way round
- **THEN** the comment says that some ledger files come from a later release than the report for the first alone

#### Scenario: A release that is not in the format's form names no release

- **WHEN** a ledger file's first line gives its release as `9.9`, as `v9.9.9`, as `09.9.9`, as `9.9.9-rc.1`, with a part of ten digits, as a number, or twice
- **THEN** the comment counts it as a refused file, does not say that it comes from a later release, and quotes nothing from it

### Requirement: The comment shows only what the report computed

The comment, the report's job summary and what the report writes to its log SHALL hold only numbers, the report's own fixed text, and the model, provider, attribute, runner and agent names, the activity types and the currency code that the price table or the ledger format lists, shown as code in the comment and the job summary.

#### Scenario: A runner label with markup is not shown

- **WHEN** a job's runner labels, as the jobs API gives them, hold a link, an image, an @-mention or a workflow command
- **THEN** none of that text is in the comment, the job summary or the log

### Requirement: No text from the pull request or the jobs API is quoted

The comment, the report's job summary and what the report writes to its log SHALL NOT quote ledger lines, file names, branch names, job names, runner labels the price table does not list, or any other text from the pull request or from the jobs API, so that no such text is read as Markdown in the comment or the job summary, or as a workflow command, such as `::error::`, in the log.

#### Scenario: Refused ledger lines are counted, not shown

- **WHEN** some ledger lines that the pull request adds are not valid entries
- **THEN** the comment says how many were refused, and none of them is quoted in the comment, the job summary or the log

### Requirement: A ledger line naming a model, provider, attribute value, agent or activity type that the report does not know is refused

A ledger line that names a model, a provider or an attribute value that the price table does not list, other than `unknown`, or an agent or an activity type that the report's release does not know, SHALL be refused, and only that line, so that a later agent or activity type needs no new version of the ledger format.

#### Scenario: A name with markup is not shown as written

- **WHEN** a ledger line names a model with a link, an image, an @-mention or a workflow command in it
- **THEN** the line is refused, and none of that text is in the comment, the job summary or the log

#### Scenario: A provider with markup is not shown as written

- **WHEN** a ledger line names a provider with a link, an image, an @-mention or a workflow command in it
- **THEN** the line is refused and counted as refused, and none of that text is in the comment, the job summary or the log

#### Scenario: An activity type that the report does not know is refused

- **WHEN** a ledger line that a pull request adds gives an activity type that the report's release does not know, with markup in it or none
- **THEN** the line is refused and counted as refused, and none of its text is in the comment, the job summary or the log

#### Scenario: An agent that the report does not know is refused

- **WHEN** a ledger line names an agent that the report's release does not know, `unknown` among them
- **THEN** the line is refused and counted as refused, and the agent's value is not in the comment, the job summary or the log

#### Scenario: A later release's agent costs an earlier report only its own lines

- **WHEN** a pull request adds a ledger file, of a version of the ledger format that the report reads, whose lines name two agents, one of which only a later release than the report's records
- **THEN** the report counts the lines of the agent that it knows, and counts the others as refused lines

### Requirement: The report reads the ledger from git, within bounds

The report SHALL read ledger files only as blobs from git, through one git process, never through the working tree. It SHALL refuse a path in the ledger folder that the default branch holds after the merge and did not hold before it, and that is not a regular file or not named as the ledger format has it, and SHALL learn each blob's size before reading it. It SHALL fetch the default branch's history up to the push's commit, and the pull request's head, as `refs/pull/<number>/head`.

#### Scenario: A ledger file that is a link is refused

- **WHEN** a pull request adds a symbolic link in the ledger folder
- **THEN** the report reads nothing through it, and the comment counts it as a refused file

#### Scenario: A file that is not named as a ledger file is refused

- **WHEN** a pull request adds, in the ledger folder, regular files of valid lines at paths that the ledger format does not give, such as `package-lock.json` in a month's folder and a file in a folder `node_modules`
- **THEN** the comment counts each as a refused file, and none of their entries is counted

#### Scenario: The report reads the ledger from git, not from a working tree

- **WHEN** the report runs where a working tree holds, at the path of a ledger file that the merge adds, a file whose contents differ from that file's blob
- **THEN** the report counts the blob's entries and none of that file's

#### Scenario: The report reads many ledger files through one git process

- **WHEN** a pull request adds a thousand ledger files, empty ones among them
- **THEN** the report starts as many git processes to read them as for a pull request that adds one

#### Scenario: The report fetches what it reads

- **WHEN** the report starts in a clone that holds neither the pull request's head nor the default branch's history before the push's commit
- **THEN** it fetches the default branch's history up to the push's commit and `refs/pull/<number>/head`, and reads the ledger files from what it fetched

### Requirement: A pull request's ledger files larger in total than the size bound are refused

The report SHALL refuse a pull request's ledger files (see "Only the ledger files that the merge adds are counted" in `ledger`) when they are larger in total than the size bound that the ledger format documents, which capture applies to each ledger file it reads, and SHALL then still report the CI cost.

#### Scenario: Ledger files too large in total are refused

- **WHEN** the ledger files that a pull request adds exceed the size bound
- **THEN** the comment says the ledger files were too large to read, and gives the CI cost

### Requirement: Ledger files that the default branch already holds are read by capture's rules

The report SHALL read the ledger files that the default branch's first-parent history held before the merge by the rules that capture applies to those it reads: it SHALL skip a path in the ledger folder that is not a regular file or not named as the ledger format has it, and a file larger than the size bound that the format documents, and SHALL skip a line that does not match the ledger format, counting it neither as an entry nor as a refused line of the pull request.

#### Scenario: An oversized ledger file that the default branch holds does not stop the report

- **WHEN** the default branch's first-parent history held, before the merge, a ledger file larger than the size bound
- **THEN** the report reads nothing of that file, and posts its comment

#### Scenario: A submodule in the default branch's ledger folder does not stop the report

- **WHEN** the default branch's first-parent history held, before the merge, a submodule or a symbolic link in the ledger folder
- **THEN** the report reads nothing through it, and posts its comment

#### Scenario: An earlier file that is not named as a ledger file holds no call

- **WHEN** the default branch held before the merge, in the ledger folder, a regular file of valid entries at a path that the ledger format does not give, and the pull request adds an entry for one of their calls
- **THEN** the report counts that entry

#### Scenario: An unreadable line in an earlier ledger file does not stop the report

- **WHEN** a ledger file that the default branch held before the merge holds a line that does not match the ledger format
- **THEN** the report skips that line, counts it neither as an entry nor as a refused line of the pull request, and posts its comment

#### Scenario: An earlier ledger file's valid lines keep their calls beside an unreadable one

- **WHEN** a ledger file that the default branch held before the merge holds a line that does not match the ledger format beside valid entries, and the pull request adds an entry for one of their calls
- **THEN** the report does not count that entry

#### Scenario: An earlier line that names what the report does not know keeps its call

- **WHEN** a ledger file that the default branch held before the merge holds an entry of the ledger format whose model or agent the report does not know, and the pull request adds another entry for that call, which names ones that it knows
- **THEN** the report does not count the added entry

### Requirement: Ledger files that the default branch already holds are read by the version they state

The report SHALL read each ledger file that the default branch's first-parent history held before the merge by the version that its first line states, and SHALL skip one whose first line states no version or a version that it does not read, counting none of it as the pull request's and giving in its job summary how many it skipped.

#### Scenario: An earlier ledger file is read by the version it states

- **WHEN** the default branch held, before the merge, a ledger file of an earlier version that the report reads, and the pull request adds an entry for a call that it holds
- **THEN** the report reads that file's call ids by its version's rules, and does not count that entry

#### Scenario: An earlier ledger file of a version the report does not read is skipped and counted in the job summary

- **WHEN** the default branch held, before the merge, a ledger file whose first line states a version that the report does not read
- **THEN** the report reads nothing of that file, counts none of it as the pull request's, says in its job summary how many such files it skipped, and posts its comment

### Requirement: The report runs only trusted code, with the least it needs

The report SHALL run only the tool's own code, from the commit at which the calling workflow pins the tool, and SHALL read the pull request's files only as data, never running, importing or installing anything from them. It SHALL use the workflow's own token, with no permissions beyond reading the repository and its Actions data and writing pull request comments, and SHALL never write the token to its output: its log, its job summary or its comment.

#### Scenario: No secret is configured

- **WHEN** the workflow runs in a repository that has added no secret for the tool
- **THEN** the report completes

#### Scenario: Nothing from the pull request is run

- **WHEN** a merged pull request adds a Python module, a script or a requirements file
- **THEN** the report neither runs, imports nor installs any of them

#### Scenario: The token never reaches the output

- **WHEN** the report runs, whether it succeeds or fails
- **THEN** none of its log, its job summary and its comment contains the token


### Requirement: The report's workflow gives event data to commands only through the environment

The reusable workflow and each composite action that it uses SHALL hold no `${{` in a `run:` or in an input that an action runs as code, SHALL write no value that comes from the event or from `inputs` to `$GITHUB_ENV`, `$GITHUB_OUTPUT` or `$GITHUB_PATH`, and SHALL give such a value to a command only through `env:`, never as an argument, the report reading it from its environment or the event file. A test SHALL fail and name the step otherwise, and fail when it reads no step.

#### Scenario: Event data reaches the report's commands only through the environment

- **WHEN** the reusable workflow or a composite action that it uses holds any `${{` in a `run:`, such as `github.head_ref`, `github['event']`, `toJSON(github)`, an input or a step's output, or in an input that an action runs as code, writes a value from the event or from `inputs` to `$GITHUB_ENV`, `$GITHUB_OUTPUT` or `$GITHUB_PATH`, or passes one as an argument
- **THEN** a test fails and names the step

#### Scenario: A check of the workflow that reads no step fails

- **WHEN** the test of the reusable workflow's steps finds no step to read
- **THEN** it fails, and says that it read no step

### Requirement: The report runs only for the push that a merge makes to the default branch

The report SHALL run only for a push that a merge makes to the default branch, and SHALL refuse every other event, including when the workflow that calls it was triggered by something else. It SHALL tell such a push by its event being `push` and its `github.ref` being `refs/heads/` followed by the default branch's name, so that neither another event that runs on the default branch nor a push of a tag named like the default branch passes.

#### Scenario: A fork's pull request gets its report

- **WHEN** a pull request opened from a fork merges
- **THEN** its report comment is posted

#### Scenario: Another event is refused

- **WHEN** the report is run for a `pull_request`, `pull_request_target`, `workflow_dispatch`, `workflow_run` or `merge_group` event, or for a push to a branch other than the default branch
- **THEN** it posts nothing, and its job fails

#### Scenario: A tag named like the default branch is refused

- **WHEN** the report is run for a push of a tag whose name is the default branch's name, such as `refs/tags/main` when the default branch is `main`
- **THEN** it posts nothing, and its job fails

### Requirement: A push gets a comment only when all its commits belong to one pull request

The report SHALL comment only when every commit that the push adds to the default branch's first-parent history belongs to one pull request. A push that merges no pull request SHALL get no comment. A push that merges more than one pull request, as a merge queue can, or that adds commits of no pull request beside a merge, SHALL get none either, since it cannot tell which ledger files and runs belong to which. In each case, the report SHALL say so in its job summary, and its job SHALL succeed.

#### Scenario: A push that merges no pull request gets no comment

- **WHEN** a commit is pushed straight to the default branch, without a pull request
- **THEN** no comment is posted, the job summary says that the push merged no pull request, and the job succeeds

#### Scenario: A push that merges several pull requests gets no comment

- **WHEN** one push to the default branch merges two pull requests
- **THEN** no comment is posted, and the job summary says that the push merged more than one pull request

#### Scenario: A push that adds other commits beside a merge gets no comment

- **WHEN** one push to the default branch adds a pull request's merge and a commit that belongs to no pull request
- **THEN** no comment is posted, and the job summary says that the push holds commits of no pull request

### Requirement: The report keeps to a call budget and a time limit

The report SHALL make no more calls to GitHub's API than the call budget that the README gives, and its job SHALL have a time limit. When the budget runs out before the report can tell which pull request the push merges, it SHALL post no comment, and SHALL say so in its job summary.

#### Scenario: A push with more commits than the call budget allows gets no comment

- **WHEN** a push to the default branch adds more commits to its first-parent history than the report's call budget lets it look up
- **THEN** no comment is posted, and the job summary says that the report could not tell which pull request the push merged

#### Scenario: Ledger files of lines too short to be an entry do not keep the report from its comment

- **WHEN** a pull request adds a ledger file at the size bound whose every line after the first is blank or, in turn, holds one character, such as `x`, `[` or `0`, and the default branch held ten more like it before the merge
- **THEN** the report posts its comment within its time limit, and counts each of the added file's lines after the first as a refused line

### Requirement: Each ledger line is held to the ledger format

The report SHALL read each line of the ledger files that the merge adds (see "Only the ledger files that the merge adds are counted" in `ledger`) against the ledger format, and SHALL refuse every line that does not match it, among them a line with a count that is not a whole number from zero up to the ceiling, or that is `true`, `false`, not-a-number or too large to hold, a field given twice or not named by the format, nesting deeper than the format allows, or a day that is not a date.

#### Scenario: A ledger count that is not a whole number within the ceiling is refused

- **WHEN** a ledger line that the pull request adds gives a count that is negative, a fraction, text, or one more than the ceiling
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger count given as `true` or `false` is refused

- **WHEN** a ledger line that the pull request adds gives a count as `true` or as `false`
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger count given as not-a-number is refused

- **WHEN** a ledger line that the pull request adds gives a count as `NaN`, which Python's JSON reader reads as not-a-number
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger count too large to hold is refused

- **WHEN** a ledger line that the pull request adds gives a count as `1e999`, which Python's JSON reader reads as infinity, or as a whole number thousands of digits long, which it refuses to read
- **THEN** that line is refused, counted as refused, and not counted as an entry, and the report goes on

#### Scenario: A whole number that is not written as digits alone is refused

- **WHEN** a ledger line that the pull request adds gives a count as `5.0`, as `5e0`, as `-0` or as `4.0000000000000001`, which Python's JSON reader reads as 4
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger flag that is not `true` or `false` is refused

- **WHEN** a ledger line that the pull request adds gives one of its flags as `1`, which Python takes as equal to `true`, as `0`, as the text `true` or as `null`
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger field given as `null` is refused

- **WHEN** a ledger line that the pull request adds gives as `null` a field that the format lets a line leave out
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger line that gives a field twice is refused

- **WHEN** a ledger line that the pull request adds gives one field twice, which Python's JSON reader would read as the last of the two values
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger line with a field that the format does not name is refused

- **WHEN** a ledger line that the pull request adds holds a field that the ledger format does not name
- **THEN** that line is refused, counted as refused, and not counted as an entry

#### Scenario: A ledger line nested too deeply is refused

- **WHEN** a ledger line that the pull request adds nests arrays or objects deeper than the format allows, including so deep that Python's JSON reader raises an error on it
- **THEN** that line is refused, counted as refused, and not counted as an entry, and the report goes on

#### Scenario: A ledger day that is not a date is refused

- **WHEN** a ledger line that the pull request adds gives a day that is not a date in the calendar, such as `2026-02-30`
- **THEN** that line is refused, counted as refused, and not counted as an entry

### Requirement: The report reads each ledger file by the version it states

The report SHALL read each ledger file that the merge adds by the rules of the version of the ledger format that its first line states (see "Each ledger file states its format's version, and each version is published with a schema" in `ledger`), and SHALL count as a refused file, using none of its entries, counts or flags, a ledger file whose first line states no version or a version that the report does not read, or breaks its version's rules.

#### Scenario: A ledger file of an earlier version is read by that version's rules

- **WHEN** a pull request adds a ledger file that an earlier release's capture step wrote in an earlier version of the ledger format
- **THEN** the report reads its lines by that version's rules

#### Scenario: A ledger file of a version the report does not read is refused

- **WHEN** a ledger file that the pull request adds states a version of the ledger format that the report does not read, or states none
- **THEN** none of its entries is counted, and the comment counts it as a refused file

#### Scenario: A ledger file whose first line breaks its version's rules is refused

- **WHEN** a ledger file that the pull request adds states, on its first line, a version that the report reads, but gives a flag twice, a count above the ceiling, a field that the version does not have, or a value of another kind than the version allows
- **THEN** none of its entries, counts or flags is used, and the comment counts it as a refused file

#### Scenario: A ledger file that is not plain UTF-8 is refused

- **WHEN** a ledger file that the pull request adds begins with a UTF-8 byte order mark, or is written in UTF-16
- **THEN** none of its entries, counts or flags is used, and the comment counts it as a refused file

#### Scenario: A ledger file of no bytes is refused

- **WHEN** a ledger file that the pull request adds holds no byte at all
- **THEN** the comment counts it as a refused file, as one whose first line states no version

#### Scenario: A ledger file that holds only its first line is read

- **WHEN** a ledger file that the pull request adds holds a valid first line and no entry
- **THEN** the comment counts it as no refused file, and counts its refused calls and its flags

#### Scenario: A first line anywhere but first is refused

- **WHEN** a line shaped as a ledger file's first line comes after that file's first line
- **THEN** that line is counted as a refused line, and nothing that it states is used

#### Scenario: A version is matched exactly, and chooses no code by its value

- **WHEN** a ledger file's first line states its version as `true`, as `1.0`, as a string, as the name of a module or as a number thousands of digits long
- **THEN** the file is refused, and the report imports nothing and looks nothing up by that value

### Requirement: A refused ledger line is counted as refused, and no line stops the report

A refused ledger line SHALL NOT be counted as an entry, it SHALL be counted as refused, and no line, however it is malformed, SHALL stop the report.

#### Scenario: An unreadable ledger line is counted and the report completes

- **WHEN** a ledger file that the pull request adds holds, among valid lines, a line that is not JSON or is not valid UTF-8
- **THEN** that line is counted as refused, the valid lines are counted, and the comment is posted

#### Scenario: A byte order mark inside a ledger file is refused with its line

- **WHEN** a line after the first of a ledger file that the pull request adds begins with a UTF-8 byte order mark
- **THEN** that line is counted as refused, and the file's other lines are counted

### Requirement: The comment says when the ledger files may be hidden in the pull request's diff

When `git check-attr --source`, at the merged commit or at the pull request's head and reading no global, system or `info` attributes, gives a ledger file that the pull request adds `linguist-generated`, `-diff`, `binary`, a `diff` driver or a `filter`, by its name or through a macro, the comment SHALL say that GitHub may hide the ledger files in the pull request's diff, or show a pointer in their place, so that a reviewer may not have seen them, and SHALL quote nothing from any attributes file.

#### Scenario: A ledger marked as generated is named

- **WHEN** the merged commit's `.gitattributes`, or one in a folder on the ledger path, gives `.pr-cost/**` the attribute `linguist-generated`
- **THEN** the comment says that GitHub may hide the ledger files in the pull request's diff

#### Scenario: A ledger with no such attribute is not named

- **WHEN** no attributes file gives a ledger file that the pull request adds `linguist-generated`, `-diff`, `binary`, a `diff` driver or a `filter`, or one gives it `-linguist-generated`
- **THEN** the comment says nothing about the diff hiding the ledger files

#### Scenario: An attribute set only at the pull request's head is named

- **WHEN** the pull request's head gives `.pr-cost/**` the attribute `-diff`, and its last push removes that line, so that the merged commit gives none
- **THEN** the comment says that GitHub may hide the ledger files in the pull request's diff

#### Scenario: A macro that sets `linguist-generated` is named

- **WHEN** the merged commit's root `.gitattributes` defines a macro that sets `linguist-generated`, and gives it to `.pr-cost/**`
- **THEN** the comment says that GitHub may hide the ledger files in the pull request's diff

#### Scenario: Attributes from outside the repository change nothing

- **WHEN** the runner's global attributes file, its system attributes file and the clone's `info/attributes` give `.pr-cost/**` the attribute `binary`, and the repository's own attributes give it none
- **THEN** the comment says nothing about the diff hiding the ledger files

#### Scenario: A ledger file stored as an LFS pointer is named and refused

- **WHEN** the merged commit's `.gitattributes` gives `*.jsonl` the attributes `filter=lfs diff=lfs merge=lfs -text`, and a ledger file that the pull request adds is a Git LFS pointer
- **THEN** the comment says that GitHub may show a pointer in the ledger files' place, and counts that file as a refused file, using none of its text
