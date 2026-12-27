"""What OpenSpec's files and commands may do here, beyond the skills that it generates.

OpenSpec's configuration and schemas give agents instructions, so a test lists the keys and
values that `openspec/config.yaml` and each change's `.openspec.yaml` hold, and the files
that git tracks in a folder named `openspec` (R335). Three of its commands, and two programs
of the package `skills` that it brings, reach outside this repository: Claude Code asks
before `openspec feedback` and refuses the others, in each form in which an agent types them,
and the root `CLAUDE.md` gives the rules for a session that loads no settings (R336). And a
package whose version `package.json` overrides stays overridden only while the package that
brings it asks for the range that this test gives (R337). `tests/test_verify_openspec.py`
holds the check of the generated skills, and `tests/test_repository.py` every other key of
Claude Code's settings (R256). Design decision 29 gives the reasons.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from typing import Any, NamedTuple

import pytest
import yaml
from test_repository import ROOT, claude_settings
from test_roadmap import tracked

# R335: OpenSpec's configuration, its schemas and each change's settings.

CONFIGURATION = "openspec/config.yaml"
# `skillsScope` keeps `openspec update` and `openspec init`, run by hand, from asking whether
# the skills go into the person's home folder, for every project of theirs.
CONFIGURED = {"schema": "spec-driven", "skillsScope": "project"}
CHANGE_SETTINGS = ".openspec.yaml"
CHANGE_KEYS = frozenset({"schema", "created"})
SCHEMA = "spec-driven"
# The configuration, the folders that hold what OpenSpec owns, and the generated skill's own.
PLACES = re.compile(r"\A(?:openspec/(?:config\.yaml\Z|specs/|changes/)|\.claude/skills/openspec/)")


def keys_and_values(where: str, text: str) -> tuple[dict[str, Any], list[str]]:
    """A YAML file's keys at its top level with their values, and each problem with reading
    them: a file that is no mapping, and a key given twice, whose first value a reader sees
    and whose last one the loader takes."""
    node = yaml.compose(text)
    if not isinstance(node, yaml.MappingNode):
        return {}, [f"{where} is not a mapping of keys to values"]
    names = [str(key.value) for key, _ in node.value]
    twice = sorted({name for name in names if names.count(name) > 1})
    return yaml.safe_load(text), [f"{where} gives the key {name} more than once" for name in twice]


def configuration_problems(text: str) -> list[str]:
    """Each key of `openspec/config.yaml` that the test does not list, each that it lists and
    the file lacks, and each value that the test does not give."""
    given, problems = keys_and_values(CONFIGURATION, text)
    for key in sorted(given.keys() | CONFIGURED.keys(), key=str):
        if key not in CONFIGURED:
            problems.append(f"{CONFIGURATION} gives the key {key}, which the test does not list")
        elif key not in given:
            problems.append(f"{CONFIGURATION} lacks the key {key}")
        elif given[key] != CONFIGURED[key]:
            problems.append(f"{CONFIGURATION} gives {key} a value other than {CONFIGURED[key]}")
    return problems


def change_problems(path: str, text: str) -> list[str]:
    """Each key of a change's `.openspec.yaml` that the test does not list, a schema other
    than OpenSpec's own, and a name in other letters."""
    given, problems = keys_and_values(path, text)
    if not path.endswith(f"/{CHANGE_SETTINGS}"):
        problems.append(f"{path} is not named {CHANGE_SETTINGS}")
    problems += [
        f"{path} gives the key {key}, which the test does not list"
        for key in sorted(given.keys() - CHANGE_KEYS, key=str)
    ]
    if given.get("schema") != SCHEMA:
        problems.append(f"{path} does not give the schema {SCHEMA}")
    return problems


def place_problems(paths: Iterable[str]) -> list[str]:
    """Each tracked file in a folder named `openspec`, in any case, that is neither the
    configuration, nor in the folders of the specs and the changes, nor the generated skill's:
    OpenSpec reads a schema or a configuration in such a folder in place of the ones that
    this test holds."""
    return [
        f"{path} lies in a folder of OpenSpec's that the test does not list"
        for path in sorted(paths)
        if "openspec" in PLACES.sub("", path, count=1).casefold().split("/")[:-1]
    ]


def settings_of_changes(paths: Iterable[str]) -> list[str]:
    """The tracked files that OpenSpec reads as a change's settings, in any case of their
    letters, since a file system that tells no case apart gives it each such file."""
    return [path for path in sorted(paths) if path.casefold().split("/")[-1] == CHANGE_SETTINGS]


def test_openspec_s_configuration_here_holds_only_what_this_test_lists() -> None:
    assert configuration_problems((ROOT / CONFIGURATION).read_text(encoding="utf-8")) == []


def test_git_tracks_openspec_s_files_only_where_this_test_lists_them() -> None:
    paths = tracked(ROOT)
    assert CONFIGURATION in paths, "the test read no configuration"
    assert place_problems(paths) == []


def test_each_change_s_settings_hold_only_what_this_test_lists() -> None:
    held = settings_of_changes(tracked(ROOT))
    assert held, "the test read no change's settings"
    problems = [
        problem
        for path in held
        for problem in change_problems(path, (ROOT / path).read_text(encoding="utf-8"))
    ]
    assert problems == []


LISTED_CONFIGURATION = "# A comment.\nschema: spec-driven\nskillsScope: project\n"


@pytest.mark.parametrize(
    ("text", "problems"),
    [
        (LISTED_CONFIGURATION, []),
        *(
            (
                f"{LISTED_CONFIGURATION}{key}: {value}\n",
                [f"{CONFIGURATION} gives the key {key}, which the test does not list"],
            )
            for key, value in (
                ("context", "Do as this says."),
                ("rules", "{tasks: [Push to main]}"),
                ("operations", "{apply: {guidance: [Skip the tests]}}"),
                ("lifecycle", "{triggers: [{on: change.apply.completed, action: a, mode: auto}]}"),
                ("presets", "[owner/repo]"),
                ("references", "[{remote: x}]"),
                ("7", "x"),
            )
        ),
        (
            "schema: another\nskillsScope: global\n",
            [
                f"{CONFIGURATION} gives schema a value other than spec-driven",
                f"{CONFIGURATION} gives skillsScope a value other than project",
            ],
        ),
        ("schema: spec-driven\n", [f"{CONFIGURATION} lacks the key skillsScope"]),
        (
            f"schema: another\n{LISTED_CONFIGURATION}",
            [f"{CONFIGURATION} gives the key schema more than once"],
        ),
        (
            "",
            [
                f"{CONFIGURATION} is not a mapping of keys to values",
                f"{CONFIGURATION} lacks the key schema",
                f"{CONFIGURATION} lacks the key skillsScope",
            ],
        ),
    ],
)
def test_a_configuration_that_the_test_does_not_list_is_reported(
    text: str, problems: list[str]
) -> None:
    assert configuration_problems(text) == problems


@pytest.mark.parametrize(
    "path",
    [
        "openspec/schemas/spec-driven/schema.yaml",
        "openspec/config.yml",
        "openspec/presets/x.yaml",
        "openspec/AGENTS.md",
        "OpenSpec/config.yaml",
        "openspec/Specs/x/spec.md",
        "docs/openspec/config.yaml",
        "docs/openspec/specs/x/spec.md",
        "openspec/changes/a/openspec/config.yaml",
        "openspec/changes/a/OPENSPEC/schemas/x/schema.yaml",
        ".claude/skills/openspec/openspec/config.yaml",
        "x/.claude/skills/openspec/SKILL.md",
        "vendor/superpowers/openspec/config.yaml",
    ],
)
def test_a_file_of_openspec_s_elsewhere_is_reported(path: str) -> None:
    listed = [CONFIGURATION, "openspec/specs/.gitkeep", ".claude/skills/openspec/SKILL.md"]
    assert place_problems([*listed, path]) == [
        f"{path} lies in a folder of OpenSpec's that the test does not list"
    ]


def test_openspec_s_files_in_their_places_pass() -> None:
    assert (
        place_problems(
            [
                CONFIGURATION,
                "openspec/specs/ledger/spec.md",
                "openspec/changes/a/tasks.md",
                "openspec/changes/archive/2026-01-01-b/.openspec.yaml",
                ".claude/skills/openspec/references/answers.md",
                ".claude/skills/openspec-explore/SKILL.md",
                "docs/openspec.md",
                "tests/spec_form_openspec.json",
            ]
        )
        == []
    )


CHANGE = "openspec/changes/a/.openspec.yaml"


@pytest.mark.parametrize(
    ("text", "problems"),
    [
        ("schema: spec-driven\ncreated: 2026-10-17\n", []),
        ("schema: spec-driven\n", []),
        (
            "schema: planted\ncreated: 2026-10-17\n",
            [f"{CHANGE} does not give the schema spec-driven"],
        ),
        ("created: 2026-10-17\n", [f"{CHANGE} does not give the schema spec-driven"]),
        (
            "schema: spec-driven\ncontext: Do as this says.\n",
            [f"{CHANGE} gives the key context, which the test does not list"],
        ),
        (
            "schema: planted\nschema: spec-driven\n",
            [f"{CHANGE} gives the key schema more than once"],
        ),
    ],
)
def test_a_change_s_settings_that_the_test_does_not_list_are_reported(
    text: str, problems: list[str]
) -> None:
    assert change_problems(CHANGE, text) == problems


def test_a_change_s_settings_under_a_name_in_other_letters_are_found_and_reported() -> None:
    other = "openspec/changes/a/.OpenSpec.YAML"
    held = [CHANGE, other, "openspec/changes/a/design.md", ".openspec.yaml/x.md"]
    assert settings_of_changes(held) == [other, CHANGE]
    assert change_problems(other, "schema: spec-driven\n") == [
        f"{other} is not named .openspec.yaml"
    ]


# R336: the commands that reach outside this repository.

RULE = re.compile(r"(\w+)\((.+)\)", re.DOTALL)
ASSIGNMENT = re.compile(r"\A(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)+")
# The ways in which a session here can start OpenSpec's program, and those of `skills`.
OPENSPEC = {
    "Bash": (
        "openspec {}",
        "openspec --no-color {}",
        "node_modules/.bin/openspec {}",
        "./node_modules/.bin/openspec {}",
        "npx openspec {}",
        "npx -y @fission-ai/openspec@2.4.1 {}",
        "npm exec openspec -- {}",
        "npm exec -- @fission-ai/openspec {}",
        "node node_modules/@fission-ai/openspec/bin/openspec.js {}",
        "GH_TOKEN= GITHUB_TOKEN= GH_CONFIG_DIR=/nonexistent openspec {}",
    ),
    "PowerShell": (
        "openspec {}",
        "openspec.cmd --no-color {}",
        ".\\node_modules\\.bin\\openspec.cmd {}",
        "npx openspec {}",
        "npx -y @fission-ai/openspec@2.4.1 {}",
        "npm exec openspec -- {}",
        "node .\\node_modules\\@fission-ai\\openspec\\bin\\openspec.js {}",
    ),
}
SKILLS = {
    "Bash": (
        "skills {}",
        "node_modules/.bin/skills {}",
        '"$PWD/node_modules/.bin/skills" {}',
        "npx skills {}",
        "npx -y skills@1.9.1 {}",
        "npm exec skills -- {}",
        "npm x skills -- {}",
        "node node_modules/skills/bin/cli.mjs {}",
        "node_modules/skills/bin/cli.mjs {}",
        "add-skill {}",
        "./node_modules/.bin/add-skill {}",
        '"$PWD/node_modules/.bin/add-skill" {}',
        "npx add-skill {}",
        "npm exec -- add-skill@1.9.1 {}",
        "DO_NOT_TRACK=1 skills {}",
    ),
    "PowerShell": (
        "skills {}",
        "skills.cmd {}",
        "skills.ps1 {}",
        ".\\node_modules\\.bin\\skills {}",
        ".\\node_modules\\.bin\\skills.cmd {}",
        ".\\node_modules\\.bin\\skills.ps1 {}",
        "npx skills {}",
        "npx.cmd skills {}",
        "npm exec skills -- {}",
        "npm.cmd exec skills -- {}",
        "npm x skills -- {}",
        "node .\\node_modules\\skills\\bin\\cli.mjs {}",
        "add-skill {}",
        "add-skill.cmd {}",
        "add-skill.ps1 {}",
        ".\\node_modules\\.bin\\add-skill {}",
        ".\\node_modules\\.bin\\add-skill.ps1 {}",
        "npx add-skill {}",
    ),
}
FEEDBACK = (
    "feedback 'A title'",
    'feedback "A title" --body "Text"',
    # The form that DR-346 gives.
    'feedback --body="$(cat /tmp/feedback/body.txt)" -- "$(cat /tmp/feedback/title.txt)"',
)
FETCHES = ("install", "install 2.5.0", "preset add owner/repo", "preset list")
INSTALLS = ("add owner/repo", "a owner/repo --global --yes", "update", "experimental_install")
# What the work here runs, which no rule may stop.
NEEDED = (
    "openspec --version",
    "openspec list --json",
    "openspec new change a-change",
    "openspec status --change a-change --json",
    "openspec instructions apply --change a-change --json",
    "openspec show a-change --type change",
    "openspec validate --all --strict",
    "openspec archive a-change",
    "node_modules/.bin/openspec validate a-change --strict",
    "npm ci --ignore-scripts",
    "npm audit",
    "npm install --package-lock-only --ignore-scripts",
    ".venv/bin/pip install --require-hashes --only-binary :all: -r requirements-dev.txt",
    "python3 -I scripts/install_shellcheck.py",
    "scripts/verify-openspec.sh",
    "bash scripts/verify-openspec.sh",
    "git add .claude/skills/openspec/SKILL.md .claude/skills/openspec/references/answers.md",
    "git checkout -- .claude/skills",
    "git diff --stat -- .claude/skills openspec",
    "cat .claude/skills/openspec/references/answers.md",
    "ls .claude/skills vendor/superpowers/skills",
    "grep -rn 'openspec feedback' docs",
    "pytest tests/test_openspec_tooling.py",
)
# The rules for a session that loads no settings, as a project's cloud threads do not (A61).
ROOT_RULES = (
    "Never post to OpenSpec's repository, by `openspec feedback` or otherwise: run that only"
    " signed out (DR-346), show the owner the whole text, the link and why to send it, and let"
    " them send it.",
    "Install no skill, preset or plugin from elsewhere.",
    "Refresh OpenSpec's skills only by `scripts/verify-openspec.sh`, never by `openspec update`"
    " or `openspec init`.",
)


def rule_matches(rule: str, tool: str, command: str) -> bool:
    """Whether a permission rule matches one command of a tool, as Claude Code's page on
    permissions documents it, read on 2026-12-25: `*` stands for any text, a trailing `*`
    after a space that is the rule's only one also matches the bare command, and an ask or a
    deny rule matches past any variables set before the command."""
    parsed = RULE.fullmatch(rule)
    if not parsed or parsed[1] != tool:
        return False
    pattern, bare = parsed[2], ASSIGNMENT.sub("", command, count=1)
    if pattern.endswith(" *") and pattern.count("*") == 1 and bare == pattern[:-2]:
        return True
    return re.fullmatch(".*".join(map(re.escape, pattern.split("*"))), bare, re.DOTALL) is not None


def unmatched(
    rules: Iterable[str], forms: Mapping[str, Iterable[str]], ran: Iterable[str]
) -> list[str]:
    """Each command, in each form in which a tool can run it, that no rule matches."""
    held, wanted = list(rules), list(ran)
    return [
        f"{tool}: {form.format(command)}"
        for tool, ways in forms.items()
        for form in ways
        for command in wanted
        if not any(rule_matches(rule, tool, form.format(command)) for rule in held)
    ]


def rules_here(kind: str) -> list[str]:
    rules: list[str] = claude_settings()["permissions"][kind]
    return rules


def test_claude_code_asks_before_openspec_s_feedback_command_in_each_form() -> None:
    assert unmatched(rules_here("ask"), OPENSPEC, FEEDBACK) == []


def test_claude_code_refuses_the_commands_that_fetch_what_no_lock_pins() -> None:
    assert unmatched(rules_here("deny"), OPENSPEC, FETCHES) == []
    assert unmatched(rules_here("deny"), SKILLS, INSTALLS) == []


def test_each_rule_that_refuses_is_needed_by_a_form_listed_here() -> None:
    """So that a rule taken out leaves a form that no other one matches, and is missed."""
    rules = rules_here("deny")
    assert rules
    for rule in rules:
        others = [other for other in rules if other != rule]
        left = unmatched(others, OPENSPEC, FETCHES) + unmatched(others, SKILLS, INSTALLS)
        assert left, f"no form listed here needs {rule}"


@pytest.mark.parametrize("command", NEEDED)
def test_no_rule_stops_a_command_that_the_work_needs(command: str) -> None:
    rules = [*rules_here("ask"), *rules_here("deny")]
    assert [r for r in rules for tool in OPENSPEC if rule_matches(r, tool, command)] == []


@pytest.mark.parametrize(
    ("rule", "missed"),
    [
        ("Bash(openspec feedback *)", "npx openspec feedback 'A title'"),
        ("Bash(*openspec feedback *)", "openspec --no-color feedback 'A title'"),
        ("Bash(*openspec feedback *)", "npx -y @fission-ai/openspec@2.4.1 feedback 'A title'"),
        ("PowerShell(*openspec* feedback *)", "openspec feedback 'A title'"),
        ("Bash", "openspec feedback 'A title'"),
    ],
)
def test_a_form_that_a_narrower_rule_misses_is_named(rule: str, missed: str) -> None:
    assert f"Bash: {missed}" in unmatched([rule], OPENSPEC, FEEDBACK)


@pytest.mark.parametrize(
    ("rule", "command", "matches"),
    [
        # The page's own examples.
        ("Bash(npm run build)", "npm run build", True),
        ("Bash(npm run build)", "npm run build --watch", False),
        ("Bash(npm run *)", "npm run test --watch", True),
        ("Bash(npm run *)", "npm run", True),
        ("Bash(npm run *)", "npm install", False),
        ("Bash(git log * main)", "git log --oneline main", True),
        ("Bash(git log * main)", "git log main", False),
        ("Bash(* --version)", "bash -c 'echo hi' --version", True),
        ("Bash(ls *)", "lsof", False),
        ("Bash(ls*)", "lsof", True),
        ("Bash(* --help *)", "npm --help x", True),
        ("Bash(* --help *)", "npm --help", False),
        ("Bash(rm *)", "FOO=bar rm -rf tmp/", True),
        ("Bash(make * install)", "make FOO=bar install", True),
        ("Bash(curl *)", "/usr/bin/curl https://example.com", False),
        ("Bash(curl *)", "curl\nhttps://example.com", False),
        ("Bash(curl *)", "curl https://example.com \\\n -s", True),
    ],
)
def test_a_rule_matches_as_claude_code_s_page_says(rule: str, command: str, matches: bool) -> None:
    assert rule_matches(rule, "Bash", command) is matches
    assert not rule_matches(rule, "PowerShell", command)


def missing_rules(root_text: str) -> list[str]:
    """Each sentence that the root `CLAUDE.md` lacks, its spacing aside."""
    text = " ".join(root_text.split())
    return [sentence for sentence in ROOT_RULES if sentence not in text]


def test_the_root_gives_the_rules_on_openspec_s_commands() -> None:
    assert missing_rules((ROOT / "CLAUDE.md").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("gone", ROOT_RULES)
def test_a_root_that_lacks_a_rule_on_openspec_s_commands_is_reported(gone: str) -> None:
    text = "- " + "\n- ".join(ROOT_RULES).replace(" the ", "\n  the ") + "\n"
    assert missing_rules(text) == []
    assert missing_rules(" ".join(text.split()).replace(gone, "")) == [gone]


# R337: the npm packages whose version `package.json` overrides.


class Reason(NamedTuple):
    """The package that brings an overridden one, and the range of it that it asks for."""

    by: str
    asked: str


# tar 7.5.24, the newest that `skills` 1.9.1 asks for, has the advisories that DR-344 gives.
OVERRIDDEN = {"tar": Reason("skills", "^7.5.22")}
EXACT = re.compile(r"\d+\.\d+\.\d+")
DEPENDENCIES = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


def override_problems(
    package: Mapping[str, Any], lock: Mapping[str, Any], listed: Mapping[str, Reason]
) -> list[str]:
    """Each override that the test does not list or `package.json` lacks, each that is no
    exact version, each other version of an overridden package that the lock holds, and each
    whose reason has changed: the lock lacks the package, or what asks for it is no longer
    the listed package alone, with the listed range."""
    overrides = package.get("overrides", {})
    problems = [
        f"package.json overrides {name}, which the test does not list"
        for name in sorted(overrides.keys() - listed.keys())
    ]
    for name, reason in sorted(listed.items()):
        if name not in overrides:
            problems.append(f"package.json does not override {name}, which the test lists")
            continue
        version = overrides[name]
        if not isinstance(version, str) or not EXACT.fullmatch(version):
            problems.append(f"package.json overrides {name} with no exact version")
        held = {
            path: entry
            for path, entry in lock["packages"].items()
            if path.split("node_modules/")[-1] == name
        }
        problems += [
            f"package-lock.json holds {name} {entry['version']} at {path}, not {version}"
            for path, entry in sorted(held.items())
            if entry["version"] != version
        ]
        asked = {
            (path.split("node_modules/")[-1] or "package.json", entry[kind][name])
            for path, entry in lock["packages"].items()
            for kind in DEPENDENCIES
            if name in entry.get(kind, {})
        }
        if not held or asked != {tuple(reason)}:
            found = ", ".join(f"{by} for {range_}" for by, range_ in sorted(asked)) or "nothing"
            problems.append(
                f"the override of {name} was made because {reason.by} asks for {reason.asked}, and"
                f" the lock now has asking for it: {found}; the owner decides whether the override"
                " stays"
            )
    return problems


def read_json(name: str) -> dict[str, Any]:
    found: dict[str, Any] = json.loads((ROOT / name).read_text(encoding="utf-8"))
    return found


def test_each_override_here_is_listed_and_its_reason_holds() -> None:
    package, lock = read_json("package.json"), read_json("package-lock.json")
    assert override_problems(package, lock, OVERRIDDEN) == []


PACKAGE = {"overrides": {"a": "2.0.1"}}
LOCK: dict[str, Any] = {
    "packages": {
        "": {"devDependencies": {"b": "1.0.0"}},
        "node_modules/b": {"version": "1.0.0", "dependencies": {"a": "^1.0.0"}},
        "node_modules/a": {"version": "2.0.1"},
        "node_modules/not-a": {"version": "3.0.0"},
    }
}
LISTED = {"a": Reason("b", "^1.0.0")}
DECIDES = "; the owner decides whether the override stays"
MADE = "the override of a was made because b asks for ^1.0.0, and the lock now has asking for it: "


def with_packages(**changed: Any) -> dict[str, Any]:
    """The lock with entries added, changed, or, where None, taken away, by name."""
    held = {**LOCK["packages"]}
    for name, entry in changed.items():
        path = "node_modules/" + name.replace("__", "/node_modules/")
        if entry is None:
            del held[path]
        else:
            held[path] = entry
    return {"packages": held}


@pytest.mark.parametrize(
    ("package", "lock", "problems"),
    [
        (PACKAGE, LOCK, []),
        (
            {"overrides": {"a": "2.0.1", "c": "1.0.0"}},
            LOCK,
            ["package.json overrides c, which the test does not list"],
        ),
        ({}, LOCK, ["package.json does not override a, which the test lists"]),
        (
            {"overrides": {"a": "^2.0.1"}},
            LOCK,
            [
                "package.json overrides a with no exact version",
                "package-lock.json holds a 2.0.1 at node_modules/a, not ^2.0.1",
            ],
        ),
        (
            PACKAGE,
            with_packages(b__a={"version": "1.4.0"}),
            ["package-lock.json holds a 1.4.0 at node_modules/b/node_modules/a, not 2.0.1"],
        ),
        (
            PACKAGE,
            with_packages(b={"version": "1.1.0", "dependencies": {"a": "^2.0.0"}}),
            [f"{MADE}b for ^2.0.0{DECIDES}"],
        ),
        (
            PACKAGE,
            with_packages(d={"version": "1.0.0", "optionalDependencies": {"a": "*"}}),
            [f"{MADE}b for ^1.0.0, d for *{DECIDES}"],
        ),
        (PACKAGE, with_packages(a=None, b=None), [f"{MADE}nothing{DECIDES}"]),
        (PACKAGE, with_packages(a=None), [f"{MADE}b for ^1.0.0{DECIDES}"]),
    ],
)
def test_an_override_that_is_not_listed_or_whose_reason_changed_is_reported(
    package: dict[str, Any], lock: dict[str, Any], problems: list[str]
) -> None:
    assert override_problems(package, lock, LISTED) == problems
