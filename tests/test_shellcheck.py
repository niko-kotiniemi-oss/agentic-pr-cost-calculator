"""Every shell script that this repository writes passes the pinned ShellCheck.

R327 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-331 give
what these tests hold. The check runs only the binary in `.tools/`, where
`scripts/install_shellcheck.py` writes it, never one on the `PATH`, such as the one GitHub's
runner carries, and fails where it is missing or gives another version: what else `.tools/`
holds is trusted (T335). It runs it, with no configuration file
and no options from the environment, over every shell script that this repository writes,
found by its extension or its first line, outside the files that others write, such as the
vendored copy of Superpowers, and the test of this repository names each script examined.
"""

from __future__ import annotations

import os
import platform
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

import install_shellcheck
import pytest
from conventions import EXECUTABLE, FILE, written_by_others
from install_shellcheck import TOOLS
from test_conventions import git, plant, tracked_entries
from test_repository import ROOT
from test_spec_form import tree

# Each shell script that this repository writes, which the check examines (R327).
SCRIPTS = [
    ".claude/hooks/session-start.sh",
    "scripts/sync-superpowers.sh",
    "scripts/verify-openspec.sh",
]
# The extensions by which ShellCheck reads a file as a script of its shell, and the shells
# that a script's first line may run, directly, through `env` or as an applet of `busybox`:
# those that ShellCheck reads, and `mksh` and `zsh`, whose first lines it warns of, so that a
# script of either fails the check rather than passing it unexamined.
EXTENSIONS = (".sh", ".bash", ".bats", ".dash", ".ksh")
SHELLS = frozenset(
    {"sh", "ash", "bash", "bats", "dash", "ksh", "ksh88", "ksh93", "mksh", "oksh", "zsh"}
)
VERSION_LINE = re.compile(r"^version: (\S+)$", re.MULTILINE)
# A finding as ShellCheck's format `gcc` gives it.
FINDING = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+):\d+: \w+: (?P<message>.*) \[(?P<code>SC\d+)\]$", re.MULTILINE
)
# A directive, as ShellCheck reads one: a comment whose text begins `shellcheck`, giving pairs
# of a key and its value, and after a second `#` what its writer says of it, on a line of its
# own or beside code, after the word that opens a block or straight after `;`, `&`, `(`, `$(`
# or a case pattern's `)`. A directive that turns a warning off gives its reason there
# (T337). The check reads one wherever `#` and `shellcheck` stand on a line, whatever comes
# before them, a string's text and a comment after a command among them, which ShellCheck
# refuses, and reads each one of a line, the reason of one ending where the next begins:
# reading one more than ShellCheck reads fails the check, never passes it.
DIRECTIVE = re.compile(
    r"#\s*shellcheck\s+(?P<pairs>[^#]*)(?:#(?P<reason>(?:(?!#\s*shellcheck\s).)*))?"
)
# How long ShellCheck may take before the check stops it.
TIMEOUT = 120
# A script that ShellCheck warns of, with SC2086, which the check gives the binary with the
# scripts, so that a binary that warns of nothing fails the check rather than passing every
# script.
CANARY = "#!/bin/sh\necho $1\n"


def is_shell_script(path: str, first_line: bytes) -> bool:
    """Whether a file is a shell script: its name ends in an extension of EXTENSIONS, or its
    first line runs a shell, directly, through `env` or as an applet of `busybox`."""
    if path.endswith(EXTENSIONS):
        return True
    if not first_line.startswith(b"#!"):
        return False
    words = first_line[2:].decode("utf-8", "replace").split()
    if words and PurePosixPath(words[0]).name == "env":
        words = [word for word in words[1:] if not word.startswith("-")]
    if words and PurePosixPath(words[0]).name == "busybox":
        words = words[1:]
    return bool(words) and PurePosixPath(words[0]).name in SHELLS


def first_line(path: Path) -> bytes:
    with path.open("rb") as handle:
        return handle.readline()


def shell_scripts(root: Path) -> list[str]:
    """Each shell script that this repository writes: each file that git tracks as a file,
    never as a link or a submodule, outside the files that others write, whose name ends in a
    shell's extension or whose first line runs a shell."""
    return sorted(
        entry.path
        for entry in tracked_entries(root)
        if entry.mode in (FILE, EXECUTABLE)
        and not written_by_others(entry.path)
        and is_shell_script(entry.path, first_line(root / entry.path))
    )


def shellcheck_problems(tools: Path, root: Path = ROOT) -> list[str]:
    """What keeps the shell scripts under root from passing the pinned ShellCheck: no binary
    in tools, one of another version, or one that warns of nothing in CANARY, a script that
    it warns of, by its path, its line and its code, or no script to examine."""
    binary = install_shellcheck.binary(tools, platform.system())
    if not binary.is_file():
        return [f"{binary} holds no ShellCheck: run `python3 -I scripts/install_shellcheck.py`"]
    # Neither a configuration file nor the environment may turn a warning off (DR-331).
    environment = {key: value for key, value in os.environ.items() if key != "SHELLCHECK_OPTS"}
    try:
        asked = subprocess.run(
            [str(binary), "--version"],
            capture_output=True,
            text=True,
            check=False,
            env=environment,
            timeout=TIMEOUT,
        )
    except OSError as error:
        return [f"{binary} does not run: {error.strerror or error}"]
    version = VERSION_LINE.search(asked.stdout)
    if version is None:
        return [f"{binary} names no version, so it is not ShellCheck {install_shellcheck.VERSION}"]
    if version.group(1) != install_shellcheck.VERSION:
        return [f"{binary} is ShellCheck {version.group(1)}, not {install_shellcheck.VERSION}"]
    scripts = shell_scripts(root)
    if not scripts:
        return ["found no shell script that this repository writes, so the check examined nothing"]
    with tempfile.TemporaryDirectory() as folder:
        canary = Path(folder) / "canary.sh"
        canary.write_text(CANARY, encoding="utf-8")
        done = subprocess.run(
            [str(binary), "--norc", "--format=gcc", "--", str(canary), *scripts],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            env=environment,
            timeout=TIMEOUT,
        )
    if done.returncode not in (0, 1):
        said = done.stderr.strip()
        return [f"ShellCheck exited {done.returncode}" + (f": {said}" if said else "")]
    found = list(FINDING.finditer(done.stdout))
    if not any(each["path"] == str(canary) and each["code"] == "SC2086" for each in found):
        return [
            f"{binary} warned of nothing in a script that ShellCheck warns of, so it is not"
            " ShellCheck and the check would examine nothing"
        ]
    return [
        f"{each['path']}:{each['line']}: {each['code']} {each['message']}"
        for each in found
        if each["path"] != str(canary)
    ]


def directive_problems(root: Path, scripts: list[str]) -> list[str]:
    """Each directive of the scripts that turns off every warning, a range of them rather
    than each by its code, ShellCheck's extended analysis, whose warnings no code names, or a
    warning with no reason beside it, by the script's path and the line (T337)."""
    problems = []
    for path in scripts:
        lines = (root / path).read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            at = f"{path}:{number}"
            for found in DIRECTIVE.finditer(line):
                problems += pair_problems(at, found)
    return problems


def pair_problems(at: str, found: re.Match[str]) -> list[str]:
    """What a directive found at `at` turns off that the check refuses: every warning, a
    range of them, ShellCheck's extended analysis, or a warning with no reason beside it."""
    problems = []
    for pair in found["pairs"].split():
        key, _, value = pair.partition("=")
        if key == "extended-analysis" and value != "true":
            problems.append(
                f"{at}: a directive turns off ShellCheck's extended analysis, whose"
                " warnings no code names"
            )
        if key != "disable":
            continue
        codes = value.split(",")
        if "all" in codes:
            problems.append(f"{at}: a directive turns every warning off")
        elif any("-" in code for code in codes):
            problems.append(
                f"{at}: a directive turns off {value}, a range, rather than each"
                " warning by its code"
            )
        elif not re.search(r"\w", found["reason"] or ""):
            problems.append(f"{at}: a directive turns off {value} with no reason beside it")
    return problems


# --- This repository -----------------------------------------------------------------------


def test_every_shell_script_that_this_repository_writes_passes_shellcheck() -> None:
    assert shellcheck_problems(TOOLS) == []


def test_the_check_examines_each_shell_script_that_this_repository_writes() -> None:
    assert shell_scripts(ROOT) == SCRIPTS


def test_no_shell_script_turns_a_warning_off_without_its_reason() -> None:
    assert shell_scripts(ROOT), "found no shell script, so this examined nothing"
    assert directive_problems(ROOT, shell_scripts(ROOT)) == []


# --- The binary ----------------------------------------------------------------------------


def planted_binary(folder: Path, output: str, status: int = 0) -> Path:
    """A program in folder by ShellCheck's name that prints output and exits with status."""
    folder.mkdir(parents=True, exist_ok=True)
    binary = install_shellcheck.binary(folder, platform.system())
    binary.write_text(f"#!/bin/sh\nprintf '%s' '{output}'\nexit {status}\n", encoding="utf-8")
    binary.chmod(0o755)
    return binary


def test_no_shellcheck_in_tools_fails_whatever_the_path_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    on_path = tmp_path / "bin"
    planted_binary(on_path, f"version: {install_shellcheck.VERSION}\n")
    monkeypatch.setenv("PATH", f"{on_path}{os.pathsep}{os.environ.get('PATH', '')}")
    tools = tmp_path / ".tools"
    binary = install_shellcheck.binary(tools, platform.system())
    assert shellcheck_problems(tools, ROOT) == [
        f"{binary} holds no ShellCheck: run `python3 -I scripts/install_shellcheck.py`"
    ]


@pytest.mark.parametrize(
    ("output", "found"),
    [
        ("ShellCheck - shell script analysis tool\nversion: 0.10.0\n", "is ShellCheck 0.10.0"),
        ("version: 0.11.0.1\n", "is ShellCheck 0.11.0.1"),
        ("planted: no version here\n", "names no version"),
    ],
)
def test_a_shellcheck_of_another_version_fails_and_names_it(
    tmp_path: Path, output: str, found: str
) -> None:
    binary = planted_binary(tmp_path / ".tools", output)
    [problem] = shellcheck_problems(tmp_path / ".tools", ROOT)
    assert problem.startswith(f"{binary} {found}")


def test_a_shellcheck_that_does_not_run_is_named(tmp_path: Path) -> None:
    tools = tmp_path / ".tools"
    tools.mkdir()
    binary = install_shellcheck.binary(tools, platform.system())
    binary.write_bytes(b"\x7fELF not a program")
    binary.chmod(0o755)
    [problem] = shellcheck_problems(tools, ROOT)
    assert problem.startswith(f"{binary} does not run: ")


def test_a_binary_that_names_the_version_but_warns_of_nothing_fails(tmp_path: Path) -> None:
    root = plant(tmp_path / "clone", {"tools/clean.sh": CLEAN})
    binary = planted_binary(tmp_path / ".tools", f"version: {install_shellcheck.VERSION}\n")
    assert shellcheck_problems(tmp_path / ".tools", root) == [
        f"{binary} warned of nothing in a script that ShellCheck warns of, so it is not"
        " ShellCheck and the check would examine nothing"
    ]


def test_a_shellcheck_that_fails_otherwise_is_named(tmp_path: Path) -> None:
    root = plant(tmp_path / "clone", {"run.sh": "#!/bin/sh\necho ok\n"})
    tools = tmp_path / ".tools"
    planted_binary(tools, f"version: {install_shellcheck.VERSION}\n", status=4)
    assert shellcheck_problems(tools, root) == ["ShellCheck exited 4"]


# --- The scripts ---------------------------------------------------------------------------


# A script whose third line ShellCheck warns of, with SC2115, and of nothing else.
CLEAN = '#!/bin/bash\nfolder=$1\nrm -rf "$folder/"*\n'


def test_a_script_that_shellcheck_warns_of_fails_naming_it_its_line_and_its_code(
    tmp_path: Path,
) -> None:
    root = plant(tmp_path / "clone", {"tools/clean.sh": CLEAN})
    assert shellcheck_problems(TOOLS, root) == [
        'tools/clean.sh:3: SC2115 Use "${var:?}" to ensure this never expands to /* .'
    ]


def test_neither_a_configuration_file_nor_the_environment_turns_a_warning_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = plant(
        tmp_path / "clone",
        {".shellcheckrc": "disable=SC2115\n", "clean.sh": CLEAN},
    )
    monkeypatch.setenv("SHELLCHECK_OPTS", "--exclude=SC2115")
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / ".shellcheckrc").write_text("disable=SC2115\n", encoding="utf-8")
    [problem] = shellcheck_problems(TOOLS, root)
    assert problem.startswith("clean.sh:3: SC2115 ")


def test_a_tree_with_no_shell_script_fails_and_says_that_it_examined_nothing(
    tmp_path: Path,
) -> None:
    root = plant(tmp_path / "clone", {"README.md": "# A\n", "run.py": "#!/usr/bin/env python3\n"})
    assert shellcheck_problems(TOOLS, root) == [
        "found no shell script that this repository writes, so the check examined nothing"
    ]


def test_a_shell_script_is_found_by_its_extension_or_its_first_line(tmp_path: Path) -> None:
    root = plant(
        tmp_path / "clone",
        {
            "a.sh": "echo a\n",
            "a.bash": "echo a\n",
            "a.bats": "echo a\n",
            "a.dash": "echo a\n",
            "a.ksh": "echo a\n",
            "bin/h": "#!/usr/bin/env bats\necho h\n",
            "bin/b": "#!/bin/bash\necho b\n",
            "bin/c": "#!/usr/bin/env bash\necho c\n",
            "bin/d": "#! /bin/sh -e\necho d\n",
            "bin/e": "#!/usr/bin/env -S dash -e\necho e\n",
            "bin/f": "#!/usr/bin/env python3\nprint('f')\n",
            "bin/g": "#!/bin/bashful\necho g\n",
            "bin/i": "#!/bin/ash\necho i\n",
            "bin/j": "#!/usr/bin/env ash\necho j\n",
            "bin/k": "#!/bin/ksh88\necho k\n",
            "bin/l": "#!/bin/ksh93\necho l\n",
            "bin/m": "#!/usr/bin/oksh\necho m\n",
            "bin/n": "#!/bin/mksh\necho n\n",
            "bin/o": "#!/bin/busybox sh\necho o\n",
            "bin/p": "#!/usr/bin/env busybox sh\necho p\n",
            "bin/q": "#!/bin/busybox\necho q\n",
            "bin/r": "#!/bin/busybox httpd\necho r\n",
            "notes.txt": "A script starts with #!/bin/sh\n",
            "notes.shell": "echo not by its name\n",
            "vendor/superpowers/hooks/start.sh": "echo vendored\n",
            ".claude/skills/openspec-a/run.sh": "echo generated\n",
        },
    )
    (root / "untracked.sh").write_text("echo untracked\n", encoding="utf-8")
    assert shell_scripts(root) == [
        "a.bash",
        "a.bats",
        "a.dash",
        "a.ksh",
        "a.sh",
        "bin/b",
        "bin/c",
        "bin/d",
        "bin/e",
        "bin/h",
        "bin/i",
        "bin/j",
        "bin/k",
        "bin/l",
        "bin/m",
        "bin/n",
        "bin/o",
        "bin/p",
    ]


def test_a_tracked_link_or_submodule_is_not_read_as_a_script(tmp_path: Path) -> None:
    root = plant(tmp_path / "clone", {"real.sh": "echo real\n"}, links={"link.sh": "real.sh"})
    git(
        root, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},module.sh"
    ).check_returncode()
    assert shell_scripts(root) == ["real.sh"]


# --- Directives ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("# shellcheck disable=all", "run.sh:2: a directive turns every warning off"),
        (
            "# shellcheck disable=SC1000-SC9999 # the whole range, with a reason",
            "run.sh:2: a directive turns off SC1000-SC9999, a range, rather than each warning"
            " by its code",
        ),
        (
            "# shellcheck disable=SC2115",
            "run.sh:2: a directive turns off SC2115 with no reason beside it",
        ),
        (
            "  #shellcheck   disable=2115,SC2034 #",
            "run.sh:2: a directive turns off 2115,SC2034 with no reason beside it",
        ),
        (
            "# shellcheck source=/dev/null disable=SC2115 # -",
            "run.sh:2: a directive turns off SC2115 with no reason beside it",
        ),
        (
            "# shellcheck extended-analysis=false # the script is long",
            "run.sh:2: a directive turns off ShellCheck's extended analysis, whose warnings no"
            " code names",
        ),
        (
            "# shellcheck source=/dev/null extended-analysis=false",
            "run.sh:2: a directive turns off ShellCheck's extended analysis, whose warnings no"
            " code names",
        ),
    ],
)
def test_a_directive_that_turns_a_warning_off_without_its_reason_is_named(
    tmp_path: Path, line: str, problem: str
) -> None:
    root = tree(tmp_path / "clone", {"run.sh": f"#!/bin/bash\n{line}\necho run\n"})
    assert directive_problems(root, ["run.sh"]) == [problem]


def test_shellcheck_turns_warnings_off_by_the_directive_on_its_extended_analysis(
    tmp_path: Path,
) -> None:
    # One run over the script as it is, which ShellCheck warns of, and with the directive,
    # which it then does not.
    script = "#!/bin/bash\n{}exit 0\necho unreachable\n"
    root = plant(
        tmp_path / "clone",
        {
            "bare.sh": script.format(""),
            "off.sh": script.format("# shellcheck extended-analysis=false\n"),
        },
    )
    [problem] = shellcheck_problems(TOOLS, root)
    assert problem.startswith("bare.sh:3: SC2317 ")


# Where ShellCheck reads a directive beside code on its line, each `DIRECTIVE` here, which
# turns its warnings off for the command after it: after the word that opens a block, after a
# string whose text holds a directive, and straight after `;`, `&`, `(`, `$(` or a case
# pattern's `)`, with no space before its `#`.
BESIDE_CODE = [
    '{ DIRECTIVE\n  rm -rf "$folder/"*\n}\n',
    'if [ -n "$folder" ]; then DIRECTIVE\n  rm -rf "$folder/"*\nfi\n',
    'while [ -n "$folder" ]; do DIRECTIVE\n  rm -rf "$folder/"*\n  folder=\ndone\n',
    'clean() { DIRECTIVE\n  rm -rf "$folder/"*\n}\nclean\n',
    'true;DIRECTIVE\nrm -rf "$folder/"*\n',
    'true&DIRECTIVE\nrm -rf "$folder/"*\nwait\n',
    '(DIRECTIVE\n  rm -rf "$folder/"*\n)\n',
    'gone=$(DIRECTIVE\n  rm -rf "$folder/"*\n)\necho "$gone"\n',
    'case "$folder" in ?*)DIRECTIVE\n  rm -rf "$folder/"*\n  ;;\nesac\n',
    'if [ "$folder" != "x # shellcheck source=x # a note" ]; then DIRECTIVE\n'
    '  rm -rf "$folder/"*\nfi\n',
]


def beside_code(block: str, codes: str | None) -> str:
    """The script of a block, its directive turning off `codes`, or none where None."""
    directive = "" if codes is None else f"# shellcheck disable={codes}"
    return "#!/bin/bash\nfolder=$1\n" + block.replace("DIRECTIVE", directive)


@pytest.mark.parametrize("block", BESIDE_CODE)
def test_shellcheck_reads_a_directive_beside_code_on_its_line(tmp_path: Path, block: str) -> None:
    # One run over the block with no directive, which ShellCheck warns of, and with one.
    scripts = {"bare.sh": beside_code(block, None), "clean.sh": beside_code(block, "SC2115")}
    [problem] = shellcheck_problems(TOOLS, plant(tmp_path / "clone", scripts))
    assert problem.startswith("bare.sh:4: SC2115 ")


@pytest.mark.parametrize("block", BESIDE_CODE)
@pytest.mark.parametrize(
    ("codes", "problem"),
    [
        ("SC2115", "clean.sh:3: a directive turns off SC2115 with no reason beside it"),
        ("all", "clean.sh:3: a directive turns every warning off"),
    ],
)
def test_a_directive_beside_code_on_its_line_is_named(
    tmp_path: Path, block: str, codes: str, problem: str
) -> None:
    root = tree(tmp_path / "clone", {"clean.sh": beside_code(block, codes)})
    assert directive_problems(root, ["clean.sh"]) == [problem]


@pytest.mark.parametrize("block", BESIDE_CODE)
def test_a_directive_beside_code_on_its_line_with_its_reason_passes(
    tmp_path: Path, block: str
) -> None:
    root = tree(
        tmp_path / "clone",
        {"clean.sh": beside_code(block, "SC2115 # the folder is checked above")},
    )
    assert directive_problems(root, ["clean.sh"]) == []


@pytest.mark.parametrize(
    "line",
    [
        "# shellcheck disable=SC2115 # the caller checks that the folder is set",
        "# shellcheck disable=SC2115,SC2034 # both are read by the sourcing script",
        "# shellcheck source=/dev/null",
        "# shellcheck enable=all",
        "# shellcheck extended-analysis=true",
        "# ShellCheck disable=SC2115, which ShellCheck does not read as a directive",
        "echo '# a shellcheck note in a string'",
    ],
)
def test_a_directive_with_its_reason_or_one_that_turns_nothing_off_passes(
    tmp_path: Path, line: str
) -> None:
    root = tree(tmp_path / "clone", {"run.sh": f"#!/bin/bash\n{line}\necho run\n"})
    assert directive_problems(root, ["run.sh"]) == []
