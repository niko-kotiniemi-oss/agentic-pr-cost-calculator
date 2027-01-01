# Requirements

Every requirement the tool must meet, in one list. The specs under `openspec/` hold each requirement's full text and the scenarios that test it; this register is their index, so that what the tool must do can be read in one place. `tests/test_documentation.py` checks that the register and the specs hold the same requirements, each once.

Each requirement has one kind:

- **functional:** what the tool does.
- **behavioural:** how it responds to conditions, failures and inputs it must refuse.
- **non-functional:** a quality it must keep, such as privacy, security, compatibility, or how it is released and documented.

The capability names the spec that holds the requirement. Each capability is one feature, and each requirement is on its capability's page in [`features/`](features/README.md).

| ID | Kind | Capability | Requirement |
|---|---|---|---|
| R1 | behavioural | `switch-and-opt-in` | Capture runs only where the tool is on and the person has opted in |
| R2 | functional | `usage-capture` | Usage is recorded per model call |
| R3 | functional | `usage-capture` | Only calls made from this repository are recorded |
| R4 | non-functional | `ledger` | The ledger holds counts, never content |
| R5 | behavioural | `usage-capture` | Counts are whole numbers |
| R6 | functional | `activity-types` | Each entry carries an activity type |
| R7 | functional | `usage-capture` | Usage reaches the pull request with the agent's commits |
| R8 | behavioural | `usage-capture` | A ledger file is staged only for a commit whose branch and contents the step can tell |
| R9 | behavioural | `usage-capture` | A ledger file that no commit takes is taken back |
| R10 | behavioural | `ledger` | A ledger file is written once |
| R11 | behavioural | `usage-capture` | Runs at the same time keep every note whole |
| R12 | non-functional | `usage-capture` | The capture step is one self-contained file |
| R13 | behavioural | `usage-capture` | Capture never breaks or steers the session |
| R14 | functional | `pricing` | Prices are dated |
| R15 | functional | `pricing` | Every token type is priced at its own rate |
| R16 | functional | `pricing` | Price modifiers are applied |
| R17 | behavioural | `pricing` | An unknown model is reported, not guessed |
| R18 | functional | `ci-minutes` | Each job attempt's minutes are rounded up to a whole minute |
| R19 | functional | `switch-and-opt-in` | One file turns the tool on or off, and a pull request cannot turn off its own report |
| R20 | functional | `report-comment` | A merged pull request gets one report comment |
| R21 | behavioural | `report-comment` | The comment shows only what the report computed |
| R22 | functional | `ledger` | The ledger is the record |
| R23 | behavioural | `report-comment` | The report reads the ledger from git, within bounds |
| R24 | non-functional | `report-comment` | The report runs only trusted code, with the least it needs |
| R25 | non-functional | `releases-and-compatibility` | The tool runs on the oldest supported Python and on every later release |
| R26 | non-functional | `releases-and-compatibility` | The oldest supported Python and major updates change only on the owner's decision |
| R27 | non-functional | `releases-and-compatibility` | Releases are made from a tag that matches the version and the changelog |
| R28 | non-functional | `releases-and-compatibility` | Every release carries a software bill of materials |
| R29 | non-functional | `project-standards` | The documentation names everything the tool does |
| R30 | non-functional | `project-standards` | The tool connects only where its documentation says |
| R31 | non-functional | `project-standards` | Every threat is rated for impact and likelihood |
| R32 | behavioural | `releases-and-compatibility` | The capture step does nothing below its floors |
| R33 | non-functional | `project-standards` | Pull request text carries no private reference |
| R34 | non-functional | `project-standards` | Every pinned action is a commit its repository tagged |
| R35 | behavioural | `report-comment` | Each ledger line is held to the ledger format |
| R36 | behavioural | `switch-and-opt-in` | Capture reads the configuration file only as a regular file within its bound |
| R37 | behavioural | `switch-and-opt-in` | The person's opt-in is read only from their global configuration files |
| R38 | behavioural | `switch-and-opt-in` | The person's opt-in is read by git's rules |
| R39 | behavioural | `switch-and-opt-in` | A repository's own git configuration can turn capture off |
| R40 | behavioural | `switch-and-opt-in` | Consent holds for each recorded call |
| R41 | functional | `usage-capture` | A call is identified by its message id and read from its lines that give a stop reason |
| R42 | functional | `usage-capture` | A call with no stop reason is read from its last line once it is over |
| R43 | functional | `usage-capture` | A call with an unknown usage field is recorded and counted |
| R44 | functional | `usage-capture` | Capture reads only lines that end in a line break, and no one line holds it back |
| R45 | functional | `usage-capture` | Capture reads the branch's ledger files only from git |
| R46 | functional | `usage-capture` | Calls recorded with no branch checked out go only to a commit made the same way |
| R47 | functional | `usage-capture` | Capture keeps what it records inside the git common directory |
| R48 | behavioural | `usage-capture` | A substitution counts as a command before the commit |
| R49 | behavioural | `usage-capture` | A ledger file is staged in the worktree where its commit runs |
| R50 | behavioural | `usage-capture` | A ledger file is added despite ignore rules and sparse checkouts, unless git refuses it |
| R51 | behavioural | `usage-capture` | A run that comes again before the same command stages nothing twice |
| R52 | behavioural | `usage-capture` | A ledger file that a commit takes stays taken |
| R53 | non-functional | `usage-capture` | The capture step's first line names its release |
| R54 | non-functional | `usage-capture` | The capture step starts only git, from an absolute path |
| R55 | behavioural | `usage-capture` | The store is versioned: an earlier version is upgraded, an unknown one left alone |
| R56 | behavioural | `ledger` | The capture step stages only the ledger file it wrote |
| R57 | behavioural | `ledger` | A ledger file is noted before it is written |
| R58 | functional | `ledger` | Only the ledger files that the merge adds are counted |
| R59 | functional | `ledger` | Each call is counted at most once |
| R60 | functional | `ledger` | The job summary says how many ledger files a push without a comment removes or changes |
| R61 | functional | `pricing` | An unpriced attribute or combination is named, not guessed |
| R62 | functional | `ci-minutes` | Every job attempt of the pull request's own runs is counted |
| R63 | functional | `ci-minutes` | Minutes on a runner the price table does not list are counted, not priced |
| R64 | functional | `ci-minutes` | A CI cost missing any run or job is marked incomplete |
| R65 | functional | `report-comment` | A hook file that does not come from the report's commit is named, not quoted |
| R66 | behavioural | `report-comment` | A pull request's ledger files larger in total than the size bound are refused |
| R67 | behavioural | `report-comment` | Ledger files that the default branch already holds are read by capture's rules |
| R68 | non-functional | `report-comment` | The report runs only for the push that a merge makes to the default branch |
| R69 | non-functional | `report-comment` | A push gets a comment only when all its commits belong to one pull request |
| R70 | non-functional | `report-comment` | The report keeps to a call budget and a time limit |
| R71 | non-functional | `releases-and-compatibility` | Versions are semantic, and their numbers say what an adopter must do |
| R72 | non-functional | `releases-and-compatibility` | A release is not published when its bill of materials is missing or fails a check |
| R73 | non-functional | `project-standards` | Each feature's page matches its spec |
| R74 | non-functional | `project-standards` | Each proposal says how its outcome is validated |
| R75 | functional | `usage-capture` | A subagent's calls are read from its own transcript |
| R76 | functional | `usage-capture` | Capture works on the repository that holds the project directory |
| R77 | non-functional | `ledger` | A model name, provider or attribute value the price table does not list is recorded as unknown |
| R78 | functional | `usage-capture` | A call goes only to a commit in its worktree, on the branch it was recorded on |
| R79 | behavioural | `usage-capture` | Only git's commit subcommand counts as a commit |
| R80 | behavioural | `usage-capture` | A commit is a dry run when a dry-run option is left in effect |
| R81 | behavioural | `usage-capture` | A ledger file holds the new calls of its commit's worktree and branch |
| R82 | behavioural | `usage-capture` | Only a top-level commit in the foreground, after nothing but listed commands, takes a ledger file |
| R83 | behavioural | `usage-capture` | No ledger file is staged for a commit that names its paths |
| R84 | behavioural | `usage-capture` | A commit with nothing to commit and no git add, rm or mv before it takes no ledger file |
| R85 | behavioural | `usage-capture` | No ledger file is staged after a removal or move that may reach the ledger folder |
| R86 | behavioural | `usage-capture` | No ledger file is staged where the ledger path has a filter or a working-tree encoding |
| R87 | behavioural | `usage-capture` | A ledger file whose command is refused at a permission prompt or by a permission rule, blocked, cancelled or interrupted is taken back by a later run |
| R88 | behavioural | `usage-capture` | The registered command runs the hook file only when its checksum matches |
| R89 | behavioural | `usage-capture` | The capture step writes only its own words and numbers to standard error |
| R90 | behavioural | `usage-capture` | The capture step finishes within a time budget |
| R91 | functional | `switch-and-opt-in` | Capture reads the configuration in the working tree |
| R92 | functional | `switch-and-opt-in` | A missing or unreadable configuration file neither turns the tool on nor stops the report |
| R93 | functional | `switch-and-opt-in` | A change to the configuration, the hook file, its registration or a workflow is flagged |
| R94 | functional | `report-comment` | The comment says what its figure is and where it comes from |
| R95 | functional | `report-comment` | The comment counts refused calls and calls that may leave the token cost low |
| R96 | functional | `report-comment` | A report run again updates only its own comment |
| R97 | behavioural | `report-comment` | No text from the pull request or the jobs API is quoted |
| R98 | behavioural | `report-comment` | A ledger line naming a model, provider, attribute value, agent or activity type that the report does not know is refused |
| R99 | non-functional | `releases-and-compatibility` | Every copy of the oldest supported Python agrees with its one source |
| R100 | non-functional | `project-standards` | The register matches the specs, and every requirement is on a feature page |
| R101 | non-functional | `project-standards` | Workflows are checked against the documented permissions, actions and images |
| R102 | behavioural | `report-comment` | A refused ledger line is counted as refused, and no line stops the report |
| R103 | behavioural | `switch-and-opt-in` | Only an absolute XDG folder is read |
| R104 | behavioural | `switch-and-opt-in` | Only an absolute home folder is read |
| R105 | behavioural | `switch-and-opt-in` | The home configuration file decides over the XDG one |
| R106 | behavioural | `switch-and-opt-in` | Only some of git's true values turn capture on |
| R107 | behavioural | `switch-and-opt-in` | A run that finds both switches on notes its time and a fingerprint |
| R108 | behavioural | `switch-and-opt-in` | An interval when both switches were on begins and ends at a run |
| R109 | behavioural | `switch-and-opt-in` | An opt-out ends every session's interval and empties the store |
| R110 | behavioural | `switch-and-opt-in` | Ledger files are taken back and put back whatever the switches say |
| R111 | functional | `usage-capture` | The capture step's git commands stay offline |
| R112 | behavioural | `usage-capture` | An unquoted here-document in or before the commit stages nothing |
| R113 | behavioural | `usage-capture` | Only a ledger file that no run has found in a commit is taken back |
| R114 | behavioural | `usage-capture` | A take-back leaves the file for a later run while the index is in use |
| R115 | behavioural | `usage-capture` | Each take-back is noted |
| R116 | behavioural | `usage-capture` | A ledger file that a take-back removed is put back for a commit that holds it |
| R117 | behavioural | `usage-capture` | A put-back is tried once, and in no other case |
| R118 | non-functional | `usage-capture` | Capture reads both switches before it starts any program |
| R119 | functional | `ledger` | The comment says how many ledger files the pull request restores, removes or changes |
| R120 | functional | `ci-minutes` | Runs that the merge's push starts, and runs on other commits, are not counted |
| R121 | functional | `ci-minutes` | The report finds the pull request's runs with the fewest calls it can |
| R122 | non-functional | `releases-and-compatibility` | The public surface is kept in a manifest |
| R123 | non-functional | `releases-and-compatibility` | The release workflow compares the surface manifest with the previous release's |
| R124 | non-functional | `project-standards` | Each decision has a record of its own, in a fixed form |
| R125 | non-functional | `project-standards` | The index lists every record as the record has it |
| R126 | non-functional | `project-standards` | A decision record names only what exists |
| R127 | non-functional | `project-standards` | No document follows a closed record |
| R128 | non-functional | `project-standards` | A decision record holds plain text |
| R129 | non-functional | `project-standards` | An accepted record changes only to be closed |
| R130 | non-functional | `project-standards` | IDs that the default branch holds stay held or retired |
| R131 | non-functional | `project-standards` | A record and the threats it lists name each other |
| R132 | non-functional | `project-standards` | A removed threat's ID is retired, never used again |
| R133 | non-functional | `project-standards` | The records' folder holds only the records and their index |
| R134 | non-functional | `project-standards` | No attribute hides the diff of a record, the README, a file that steers, the guide, the threat model, a change's tasks or what the marketplace serves, or changes the plugin's checkout |
| R135 | non-functional | `project-standards` | The assumptions the design rests on are written down |
| R136 | non-functional | `project-standards` | The assumptions with the most at stake come first |
| R137 | non-functional | `project-standards` | The specs and pages use the glossary's words |
| R138 | non-functional | `project-standards` | Each term is defined once |
| R139 | non-functional | `project-standards` | Every version reproduces the golden set |
| R140 | non-functional | `project-standards` | Each fact's check can be followed |
| R141 | non-functional | `project-standards` | A golden figure changes only with the spec that gives it |
| R142 | non-functional | `project-standards` | Each ledger format that a release wrote keeps its golden figures |
| R143 | non-functional | `project-standards` | The assumptions give no other web address |
| R144 | behavioural | `switch-and-opt-in` | A call is inside an interval only when the line it answers and its first line are inside it |
| R145 | non-functional | `switch-and-opt-in` | A run that finds a switch off creates no store and notes no session |
| R146 | behavioural | `switch-and-opt-in` | An opt-out leaves committed ledger files to git |
| R147 | functional | `usage-capture` | A call's repository is told by its working directory alone |
| R148 | functional | `usage-capture` | A start run reads no transcript |
| R149 | non-functional | `usage-capture` | The store keeps only what attribution, deduplication and take-backs need |
| R150 | non-functional | `usage-capture` | The store keeps nothing past its retention window |
| R151 | non-functional | `usage-capture` | A store that holds nothing is removed |
| R152 | non-functional | `usage-capture` | The store is readable and writable by its owner alone |
| R153 | behavioural | `usage-capture` | A removed store lets no earlier call be recorded |
| R154 | non-functional | `usage-capture` | Capture keeps no copy of a transcript |
| R155 | functional | `usage-capture` | A ledger file says when calls of its sessions were left out |
| R156 | non-functional | `ledger` | Each ledger file states its format's version, and each version is published with a schema |
| R157 | functional | `report-comment` | The comment says when the ledger files flag calls left out |
| R158 | behavioural | `report-comment` | The report reads each ledger file by the version it states |
| R159 | non-functional | `project-standards` | The documentation says what stays published after an opt-out and what a hash does not hide |
| R160 | behavioural | `switch-and-opt-in` | Git's own reading of the opt-in can turn capture off, never on |
| R161 | behavioural | `switch-and-opt-in` | A run that began before an opt-out leaves nothing after it |
| R162 | behavioural | `switch-and-opt-in` | A change to the files that hold the opt-in is taken as an opt-out |
| R163 | non-functional | `ledger` | Every version of the ledger format names a call by the same id |
| R164 | non-functional | `project-standards` | The documentation says where an opt-in applies |
| R165 | behavioural | `usage-capture` | A call is placed by the line it answers, whichever run read that line |
| R166 | behavioural | `switch-and-opt-in` | A clock that moves back ends the session's intervals |
| R167 | behavioural | `usage-capture` | Capture reads each ledger file by the version that it states |
| R168 | behavioural | `report-comment` | Ledger files that the default branch already holds are read by the version they state |
| R169 | non-functional | `usage-capture` | Git runs without the session's git variables |
| R170 | non-functional | `usage-capture` | A ledger file's note keeps only what a take-back needs |
| R171 | behavioural | `switch-and-opt-in` | A configuration file with a key that the tool does not know, a key given twice or no `enabled` of `true` or `false` is not valid |
| R172 | functional | `switch-and-opt-in` | The report says when the configuration after the merge does not turn the tool on |
| R173 | non-functional | `project-standards` | Each requirement's text keeps OpenSpec's form |
| R174 | non-functional | `project-standards` | Each scenario of the specs keeps OpenSpec's form |
| R175 | non-functional | `project-standards` | Each heading and line of the specs is read as GitHub shows it |
| R176 | non-functional | `project-standards` | The specs hold only text that GitHub shows as it is |
| R177 | non-functional | `project-standards` | The tests of the specs' form read every spec that OpenSpec reads |
| R178 | non-functional | `project-standards` | CI checks that the tests read each spec as OpenSpec does |
| R179 | functional | `usage-capture` | The capture step also comes as a Claude Code plugin |
| R180 | functional | `usage-capture` | A plugin run works on each repository that it meets |
| R181 | behavioural | `usage-capture` | Where two copies of the capture step run in one session, each call is recorded once |
| R182 | behavioural | `switch-and-opt-in` | Having the plugin opts no one in |
| R183 | non-functional | `releases-and-compatibility` | Each release carries the plugin as a zip that its tag rebuilds |
| R184 | non-functional | `releases-and-compatibility` | The marketplace serves only a release's plugin |
| R185 | non-functional | `project-standards` | The documentation says how capture covers a project's cloud threads |
| R186 | non-functional | `project-standards` | The documentation says how an organization turns capture on for its members |
| R187 | non-functional | `project-standards` | The documentation gives both ways to install the plugin, the zip first |
| R188 | non-functional | `releases-and-compatibility` | The plugin declares nothing but its hooks |
| R189 | non-functional | `releases-and-compatibility` | A release is published only once its files are attached and checked |
| R190 | non-functional | `releases-and-compatibility` | The root marketplace file names only the tool's plugin, and changes alone |
| R191 | behavioural | `usage-capture` | An earlier release leaves a session to a later one |
| R192 | non-functional | `usage-capture` | Every release that writes a store version writes it the same way |
| R193 | functional | `report-comment` | The comment says when ledger files come from a later release than the report's |
| R194 | non-functional | `project-standards` | The documentation says how to turn capture off in a session that is running, and how to check it |
| R195 | non-functional | `project-standards` | The documentation says which release of the plugin runs, and what that changes |
| R196 | non-functional | `project-standards` | The documentation says where the plugin leaves a staged ledger file |
| R197 | non-functional | `usage-capture` | A plugin run lets git start a repository's configured programs only where its session runs git, or in the one that holds the project directory |
| R198 | non-functional | `project-standards` | The README opens with a short start |
| R199 | non-functional | `project-standards` | The README's short start says what an opt-in records and publishes |
| R200 | non-functional | `project-standards` | The README folds the detail that follows its short start |
| R201 | non-functional | `project-standards` | The README sends people only to this repository and to addresses that its test lists |
| R202 | functional | `report-comment` | The comment says when the hook's registration does not run the hook file |
| R203 | non-functional | `project-standards` | The README's section on adopting the tool takes the tool from a published release's commit |
| R204 | non-functional | `project-standards` | The README leaves each opt-in to the person, or to their organization |
| R205 | non-functional | `project-standards` | The README's status says when this repository's marketplace does not serve the plugin yet |
| R206 | non-functional | `project-standards` | The roadmap says what is now, next and later |
| R207 | non-functional | `project-standards` | Each backlog item says how far it is from being built |
| R208 | non-functional | `project-standards` | Every risk of the design is listed as a known limitation |
| R209 | non-functional | `project-standards` | The roadmap and the backlog link only this repository's own files |
| R210 | non-functional | `project-standards` | The roadmap, the backlog and the feature pages' roadmap sections hold no hidden text |
| R211 | non-functional | `project-standards` | A backlog item has its form |
| R212 | non-functional | `project-standards` | The README briefs developers on how work flows |
| R213 | non-functional | `project-standards` | The roadmap is the index of the open backlog items |
| R214 | non-functional | `project-standards` | Later says how work on an item starts |
| R215 | non-functional | `project-standards` | A backlog item names only what exists, and is not stale |
| R216 | non-functional | `project-standards` | A backlog item keeps its file, and its date moves with its text |
| R217 | non-functional | `project-standards` | The backlog's page says what an item is and is not |
| R218 | non-functional | `project-standards` | An item becomes agreed only by a change to its status |
| R219 | non-functional | `project-standards` | The guide says how the project builds, concern by concern |
| R220 | non-functional | `project-standards` | Each entry of the guide gives its principle and where the project stands |
| R221 | non-functional | `project-standards` | The guide links only this repository's own files and holds no hidden text |
| R222 | non-functional | `project-standards` | Each entry of the guide gives its source, what holds it and what it rests on |
| R223 | non-functional | `project-standards` | This repository holds no switch and no ledger file before its own capture is turned on |
| R224 | non-functional | `project-standards` | The documentation says which agents an opt-in records |
| R225 | behavioural | `switch-and-opt-in` | One opt-in covers every agent that the tool records |
| R226 | non-functional | `project-standards` | Where the guide says the project stands is held true |
| R227 | non-functional | `project-standards` | A gap to close before the build holds the build back |
| R228 | non-functional | `project-standards` | A principle of the guide changes alone |
| R229 | non-functional | `project-standards` | This repository holds no reusable workflow before the one that refuses other events |
| R230 | non-functional | `releases-and-compatibility` | A release's guide was read for it, and its text names the gaps that adopters rely on |
| R231 | non-functional | `project-standards` | A gap given to an agreed item changes that item |
| R232 | non-functional | `project-standards` | Each change's tasks are read as GitHub shows them |
| R233 | non-functional | `project-standards` | A gap of the guide closes only with its item |
| R234 | non-functional | `project-standards` | Nothing here registers the walking skeleton |
| R235 | behavioural | `project-standards` | The walking skeleton records only with its own switch and the opt-in |
| R236 | non-functional | `project-standards` | The kept transcript shape holds no values |
| R237 | non-functional | `project-standards` | The skeleton's workflow can do no more than post its comment |
| R238 | non-functional | `project-standards` | No release holds the walking skeleton |
| R239 | behavioural | `project-standards` | The walking skeleton never stalls or steers the agent |
| R240 | behavioural | `project-standards` | The walking skeleton stages only for a commit it recognises |
| R241 | functional | `project-standards` | The skeleton's report counts one merged pull request's calls once, at a test price |
| R242 | non-functional | `project-standards` | The walking skeleton says what it is |
| R243 | non-functional | `project-standards` | The skeleton's plugin declares nothing but its command hooks |
| R244 | non-functional | `project-standards` | Every threat is also rated as if its answer were not built |
| R245 | non-functional | `project-standards` | The risk register is written from the threat model |
| R246 | non-functional | `project-standards` | The risk register holds no hidden text |
| R247 | non-functional | `project-standards` | The risk register gives each risk its band |
| R248 | non-functional | `project-standards` | The risk register gives a row for each threat |
| R249 | non-functional | `project-standards` | Every high or critical risk has a further answer |
| R250 | non-functional | `project-standards` | A high or critical risk is lowered only with what lowers it |
| R251 | non-functional | `releases-and-compatibility` | A release is refused while a critical risk stands, and its text names its high risks |
| R252 | non-functional | `project-standards` | The context files are the root `CLAUDE.md` and the folder files that it names |
| R253 | non-functional | `project-standards` | The context files keep to their lengths |
| R254 | non-functional | `project-standards` | A folder file names the tool and says that the root wins |
| R255 | non-functional | `project-standards` | The context files hold no hidden text and import nothing |
| R256 | non-functional | `project-standards` | Claude Code's settings here, and the marketplace that they name, hold only what their tests list |
| R257 | non-functional | `project-standards` | Git ignores a personal instruction file and the worktree folders |
| R258 | non-functional | `project-standards` | The README and `CONTRIBUTING.md` say where a session starts |
| R259 | non-functional | `releases-and-compatibility` | Renovate keeps the development Python at the oldest supported release |
| R260 | non-functional | `releases-and-compatibility` | Renovate never merges on its own |
| R261 | non-functional | `releases-and-compatibility` | An update of OpenSpec or Superpowers says how its files are refreshed |
| R262 | non-functional | `releases-and-compatibility` | Renovate skips only the paths that its test lists, with no `includePaths` or `allowedVersions` |
| R263 | non-functional | `releases-and-compatibility` | A daily check warns the owner when Renovate stops proposing updates |
| R264 | non-functional | `project-standards` | Each record gives its boundary and how hard it is to reverse |
| R265 | non-functional | `project-standards` | A field added to every record leaves the rest of each record as it was |
| R266 | non-functional | `project-standards` | A record number held twice is mended by renumbering the later record |
| R267 | non-functional | `project-standards` | A record's decider gives no date before the owner's first brief |
| R268 | non-functional | `project-standards` | The files that this repository writes hold only printable ASCII |
| R269 | non-functional | `project-standards` | The files that others write hold no character that a reader cannot see |
| R270 | non-functional | `project-standards` | An image, a PDF or a video is tracked only with a record that names it |
| R271 | non-functional | `project-standards` | Python names follow PEP 8, as ruff's naming rules check them |
| R272 | non-functional | `project-standards` | The test of characters reads every file as git holds it, and prints only printable ASCII |
| R273 | non-functional | `project-standards` | The pages that this repository writes hold no text that GitHub hides |
| R274 | non-functional | `project-standards` | The repository's attributes set nothing but line endings |
| R275 | non-functional | `project-standards` | The vendored copy of Superpowers holds only what its pinned commit gives |
| R276 | non-functional | `project-standards` | A checkout writes line feeds whatever `core.autocrlf` says, and the checks read Windows line endings as git stages them |
| R277 | non-functional | `project-standards` | Every tracked path is one that Windows can write |
| R278 | non-functional | `project-standards` | What CI's commands print reaches the log as printable ASCII |
| R279 | non-functional | `project-standards` | The README says what the tool is for and which uses to avoid |
| R280 | non-functional | `project-standards` | How it works lists everything that comes in and goes out, each with its records |
| R281 | non-functional | `project-standards` | A diagram numbers its parts and explains each below it, and the README links the overview of how it works |
| R282 | functional | `report-comment` | The comment ends with a note on subscriptions |
| R283 | functional | `report-comment` | The comment opens with a brief summary and keeps the detail in a collapsed section |
| R284 | functional | `report-comment` | Each cost is shown to the cent in the summary and to four decimals in the detail |
| R285 | functional | `report-comment` | The comment holds its figures in a block that a program can read |
| R286 | behavioural | `report-comment` | The comment and the job summary hold no dollar sign and no tilde outside inline code |
| R287 | functional | `pricing` | A model that the price table lists without a price is counted under its name |
| R288 | behavioural | `pricing` | The price table states one currency |
| R289 | functional | `pricing` | A call is priced by its provider and its model |
| R290 | functional | `ledger` | Each entry names its UTC day, its agent and its provider |
| R291 | non-functional | `project-standards` | Each acceptance test names an expected error of its own |
| R292 | non-functional | `project-standards` | Every transcript fixture fits the kept shape, and every recorded response is dated |
| R293 | non-functional | `report-comment` | The comment stays under a size bound below the length that GitHub refuses |
| R294 | functional | `pricing` | The price table states the day it was last checked |
| R295 | non-functional | `pricing` | Each price row gives the day it was added, and is added in order |
| R296 | behavioural | `switch-and-opt-in` | The tool stays off in a repository that its configuration does not name |
| R297 | non-functional | `project-standards` | The README gives the commands that verify a release |
| R298 | non-functional | `project-standards` | An agent's text for GitHub is checked for private references before it is posted |
| R299 | non-functional | `project-standards` | A pull request that changes the vendored copy or the marketplace is also checked by its base commit's scripts |
| R300 | non-functional | `project-standards` | A name that the tool gives git is never read as an option |
| R301 | non-functional | `usage-capture` | The capture step keeps no transcript text and reads no secret |
| R302 | behavioural | `report-comment` | The comment says when the ledger files may be hidden in the pull request's diff |
| R303 | non-functional | `releases-and-compatibility` | Each security fix ships as a release with a security advisory |
| R304 | non-functional | `project-standards` | The bug form asks for no real transcript |
| R305 | functional | `usage-capture` | Before a push, calls that no commit carries go into a commit of their own |
| R306 | behavioural | `ledger` | A ledger file's lines end in a line feed alone |
| R307 | behavioural | `usage-capture` | The registered command finds a Python on each system and installs none |
| R308 | behavioural | `switch-and-opt-in` | Capture stays off in a clone whose `origin` names another repository |
| R309 | behavioural | `switch-and-opt-in` | The report stays off where the configuration names another repository |
| R310 | non-functional | `usage-capture` | Capture's git commands get only the environment they need |
| R311 | behavioural | `usage-capture` | Only a push of the checked-out branch gets the step's commit |
| R312 | non-functional | `usage-capture` | The step's own commit runs nothing and guesses no identity |
| R313 | behavioural | `usage-capture` | A commit of the step's whose push did not run is taken back |
| R314 | non-functional | `report-comment` | The report's workflow gives event data to commands only through the environment |
| R315 | non-functional | `project-standards` | The README says how to check what runs from a release |
| R316 | non-functional | `project-standards` | The hook reads what a command would post from where it lies |
| R317 | non-functional | `project-standards` | The base commit's checks trust nothing that the pull request's tree holds |
| R318 | non-functional | `releases-and-compatibility` | A security entry names its advisory in full, and is checked before the tag |
| R319 | behavioural | `releases-and-compatibility` | A version that a refused tag gave is never released |
| R320 | behavioural | `usage-capture` | The step's commit before a push signs with the person's own signer, and a repository can turn it off |
| R321 | non-functional | `project-standards` | Only the base commit's checks run on `pull_request_target`, and no workflow on `workflow_run` |
| R322 | non-functional | `project-standards` | The guard of an agent's text for GitHub also ships as a plugin |
| R323 | non-functional | `project-standards` | The base commit's checks read a path as a case-insensitive system writes it |
| R324 | non-functional | `project-standards` | Every Python development tool is installed from a lock that gives each package's hashes |
| R325 | non-functional | `project-standards` | No test and no process that it starts reaches the network |
| R326 | non-functional | `project-standards` | Property-based tests are derandomised in CI |
| R327 | non-functional | `project-standards` | Every shell script passes shellcheck |
| R328 | non-functional | `project-standards` | The scripts and the skeleton keep full branch coverage |
| R329 | non-functional | `project-standards` | ShellCheck is installed from its own release, pinned by each system's hash |
| R330 | non-functional | `project-standards` | The scripts survive mutation testing |
| R331 | non-functional | `project-standards` | The tests load only the pytest plugins that their test lists |
| R332 | non-functional | `project-standards` | The tests get none of the session's git variables |
| R333 | non-functional | `project-standards` | The generated skills are exactly what the pinned OpenSpec writes, kept as plain files |
| R334 | non-functional | `project-standards` | The check of the generated skills leaves a person's own files alone |
| R335 | non-functional | `project-standards` | OpenSpec's configuration steers agents only by what its test lists |
| R336 | non-functional | `project-standards` | OpenSpec's commands that reach outside ask first or are denied |
| R337 | non-functional | `project-standards` | An npm package's version is overridden only while its reason holds |
| R338 | non-functional | `project-standards` | A refresh of the files that others write names each character that their list refuses |
| R339 | non-functional | `project-standards` | The tests run in the same hard surroundings on every machine |
| R340 | non-functional | `project-standards` | The Python code is read as on Windows too |
| R341 | non-functional | `project-standards` | The commits since the base carry no private reference |
| R342 | non-functional | `project-standards` | The root `CLAUDE.md` says how a change is reviewed |
| R343 | non-functional | `project-standards` | The reviewer's standing brief is one skill written here |
| R344 | non-functional | `project-standards` | A hook of the shared settings refuses a reviewer's push and write to GitHub |
| R345 | non-functional | `project-standards` | A change to how a change is reviewed comes with only its tests and records |
| R346 | non-functional | `project-standards` | `CONTRIBUTING.md` says how a change is reviewed |
| R347 | non-functional | `pricing` | A price table holds no name and no rate that the tool's formats cannot |
| R348 | non-functional | `project-standards` | The README says how to review someone else's pull request |
| R349 | functional | `usage-capture` | The usage fields that the step knows are listed |
| R350 | behavioural | `usage-capture` | A line of a kind that the step does not know records nothing and hides no call |
| R351 | behavioural | `usage-capture` | A field of a hook's input that the step does not know changes nothing |
| R352 | non-functional | `project-standards` | The README says what an update of the tool changes |
| R353 | non-functional | `project-standards` | Every text of a transcript fixture says that it is made up |
| R354 | behavioural | `usage-capture` | The usage fields that the step knows and does not read are listed |
| R355 | behavioural | `usage-capture` | A line that the step cannot read as a call's is counted and holds nothing back |
| R356 | behavioural | `usage-capture` | An agent counts as stopped only by a hook's input |
| R357 | functional | `usage-capture` | A waiting call that was read without its stop reason is read again once a line gives one |
| R358 | behavioural | `usage-capture` | A line is read however deep a value in it nests |
| R359 | behavioural | `usage-capture` | A transcript is read on only where it still holds what was read |
| R360 | behavioural | `usage-capture` | A transcript that is read from its start again has no earlier call decided again |
| R361 | behavioural | `usage-capture` | An empty value of a call's usage is none |
| R362 | functional | `usage-capture` | The step is registered at its own events and at no other |
| R363 | behavioural | `usage-capture` | An earlier release takes a session over once the later one has missed two runs |
| R364 | non-functional | `usage-capture` | Every release that writes a store version runs at the events of the earlier ones |
| R365 | non-functional | `usage-capture` | The store keeps of a session only what its next run needs |
| R366 | non-functional | `releases-and-compatibility` | The hook file, the plugin and the bill of materials name the tool's licence alike |
| R367 | non-functional | `project-standards` | The README names the oldest Claude Code to use the tool with |
| R368 | behavioural | `usage-capture` | Each release keeps intervals of its own in a session |
| R369 | behavioural | `usage-capture` | An interval goes on past a configuration file that another release cannot read only where its own reads it within a minute |

IDs are stable: a requirement keeps its ID while it exists, and a new one takes the next free number, so the rows follow the order in which requirements were added rather than the order of the specs. A requirement that a later change removes leaves the table, and its ID is listed below with the change that removed it, never to be used again.

## Retired IDs

None yet. An entry names the ID and the change that removed it, as in "R7, removed by `change-name`".
