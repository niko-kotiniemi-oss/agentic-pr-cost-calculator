"""Every shell script that this repository writes passes the pinned ShellCheck.

R327 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-331 give
what these tests hold. The check runs only the binary in `.tools/`, where
`scripts/install_shellcheck.py` writes it, never one on the `PATH`, such as the one GitHub's
runner carries, and fails where it is missing or gives another version: what else `.tools/`
holds is trusted (T335). It runs it, with no configuration file
and no options from the environment, over every shell script that this repository writes,
found by its extension or its first line, outside the files that others write, such as the
vendored copy of Superpowers, and the test of this repository names each script examined.
It runs two of ShellCheck's optional checks too, which name a failure that a script hides, and
fails where ShellCheck does not run one of them (DR-351, T364).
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
DIRECTIVE = re.compile(r"#\s*shellcheck\s+(?P<text>(?:(?!#\s*shellcheck\s).)*)", re.DOTALL)
# The one form in which the check takes a directive: pairs that spaces part, no value of which
# holds a space, a quote, a `#` or an `=`, and then a reason. ShellCheck reads more forms,
# such as a value in quotes, one that holds a `#` or a tab as a part of a value,
# since only a space or a line feed ends one for ShellCheck, and the check refuses each
# rather than follow how ShellCheck reads it.
FORM = re.compile(
    r"""(?P<pairs>[a-z-]+=[^\s"'#=]+(?:\x20+[a-z-]+=[^\s"'#=]+)*)(?:\x20+\#(?P<reason>.*))?""",
    re.DOTALL,
)
# How long ShellCheck may take before the check stops it.
TIMEOUT = 120
# A script that ShellCheck warns of, with SC2086 and with the code of each optional check in
# OPTIONAL, which the check gives the binary with the scripts, so that a binary that warns of
# nothing, or that does not run one of those checks, fails the check rather than passing every
# script.
CANARY = """#!/bin/sh
set -e
echo $1
touch "$(mktemp)"
write() { touch "$1"; }
if write "$2"; then echo written; fi
"""
# ShellCheck's optional checks that the check runs, for failures that a script hides, each
# with the code by which ShellCheck warns of the line of CANARY that is there for it (DR-351).
OPTIONAL = {
    "check-extra-masked-returns": "SC2312",
    "check-set-e-suppressed": "SC2310",
}
# A code as a directive gives it, and one by which ShellCheck says how it read a script, from
# SC1000 to SC1999: with some of these off it can read no line of a script and say nothing
# (T337).
CODE = re.compile(r"(?:SC)?[0-9]+")
READING = re.compile(r"(?:SC)?0*1[0-9]{3}")
# The one form in which a script calls `mktemp`: with a path below the folder that `TMPDIR`
# names, or `/tmp` where it names none (R339).
PLACED = re.compile(r'''mktemp(?: -[dq]+)* "\$\{TMPDIR:-/tmp\}/[^"]+"''')
UNPLACED = (
    'calls mktemp with no path that starts with "${TMPDIR:-/tmp}/", without which mktemp can'
    " pass over TMPDIR, as macOS's can"
)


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
    in tools, one of another version, or one that warns of nothing in CANARY, an optional check
    that it did not run there, a script that it warns of, by its path, its line and its code,
    or no script to examine."""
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
            [
                str(binary),
                "--norc",
                "--format=gcc",
                f"--enable={','.join(OPTIONAL)}",
                "--",
                str(canary),
                *scripts,
            ],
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
    planted = {each["code"] for each in found if each["path"] == str(canary)}
    if "SC2086" not in planted:
        return [
            f"{binary} warned of nothing in a script that ShellCheck warns of, so it is not"
            " ShellCheck and the check would examine nothing"
        ]
    off = [
        f"ShellCheck did not warn of the line planted for its optional check {name}, so it did"
        " not run that check"
        for name, code in OPTIONAL.items()
        if code not in planted
    ]
    return off + [
        f"{each['path']}:{each['line']}: {each['code']} {each['message']}"
        for each in found
        if each["path"] != str(canary)
    ]


def directive_problems(root: Path, scripts: list[str]) -> list[str]:
    """Each directive of the scripts that turns off every warning, a range of them rather
    than each by its code, ShellCheck's extended analysis, whose warnings no code names, a
    code by which ShellCheck says how it read the script, or a warning with no reason beside
    it or for the whole script, and each in another form than FORM, by the script's path and
    the line (T337)."""
    problems = []
    for path in scripts:
        # ShellCheck ends a line at a line feed alone, and `read_text` at a carriage return too.
        lines = (root / path).read_bytes().decode("utf-8").split("\n")
        # ShellCheck reads a directive that no command stands above as holding for the whole
        # script, and a line that is blank, a comment or a backslash alone as no command.
        whole = True
        for number, line in enumerate(lines, 1):
            at = f"{path}:{number}"
            whole = whole and line.strip(" \t\\")[:1] in ("", "#")
            for found in DIRECTIVE.finditer(line):
                form = FORM.fullmatch(found["text"].strip())
                if form is None:
                    problems.append(f"{at}: a directive is in a form that the check does not read")
                else:
                    problems += pair_problems(at, form, whole=whole)
    return problems


def pair_problems(at: str, found: re.Match[str], *, whole: bool) -> list[str]:
    """What a directive found at `at`, which holds for the whole script or not, turns off that
    the check refuses: every warning, a range of them, ShellCheck's extended analysis, a code
    of READING, or a warning with no reason beside it or for the whole script."""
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
        elif not all(CODE.fullmatch(code) for code in codes):
            problems.append(f"{at}: a directive turns off {value}, which holds what is no code")
        elif any(READING.fullmatch(code) for code in codes):
            problems.append(
                f"{at}: a directive turns off {value}, by which ShellCheck says how it read the"
                " script"
            )
        elif not re.search(r"\w", found["reason"] or ""):
            problems.append(f"{at}: a directive turns off {value} with no reason beside it")
        elif whole:
            problems.append(
                f"{at}: a directive turns off {value} above the script's first command, so for"
                " the whole script"
            )
    return problems


# --- This repository -----------------------------------------------------------------------


def test_every_shell_script_that_this_repository_writes_passes_shellcheck() -> None:
    assert shellcheck_problems(TOOLS) == []


def test_the_check_examines_each_shell_script_that_this_repository_writes() -> None:
    assert shell_scripts(ROOT) == SCRIPTS


def unplaced(root: Path) -> list[str]:
    """Each line, but a comment, of a shell script that this repository writes that calls
    `mktemp` in another form than PLACED, so that its temporary folder can lie elsewhere than
    where the session's do (R339)."""
    return [
        f"{path}:{number} {UNPLACED}"
        for path in shell_scripts(root)
        for number, line in enumerate((root / path).read_text("utf-8").splitlines(), 1)
        if "mktemp" in PLACED.sub("", line) and not line.lstrip().startswith("#")
    ]


def test_each_shell_script_makes_its_temporary_folder_where_tmpdir_says() -> None:
    assert unplaced(ROOT) == []
    calls = [(ROOT / path).read_text("utf-8").count("mktemp") for path in SCRIPTS]
    assert sum(calls) > 0, "no shell script calls mktemp"


@pytest.mark.parametrize(
    ("line", "named"),
    [
        ('work="$(mktemp -d)"', True),
        ("work=$(mktemp)", True),
        ('work="$(mktemp -d "/tmp/tmp.XXXXXXXXXX")"', True),
        ('work="$(mktemp -d "$TMPDIR/tmp.XXXXXXXXXX")"', True),
        ("work=$(mktemp -d ${TMPDIR:-/tmp}/tmp.XXXXXXXXXX)", True),
        ('work="$(mktemp -d -t tmp.XXXXXXXXXX)"', True),
        ('a=$(mktemp "${TMPDIR:-/tmp}/a.XXXXXX") b=$(mktemp)', True),
        ('work="$(mktemp -d "${TMPDIR:-/tmp}/tmp.XXXXXXXXXX")"', False),
        ('file=$(mktemp "${TMPDIR:-/tmp}/tmp.XXXXXXXXXX")', False),
        ("  # What mktemp makes is removed at the end.", False),
    ],
)
def test_a_shell_script_that_leaves_the_place_of_its_temporary_folder_open_is_named(
    tmp_path: Path, line: str, named: bool
) -> None:
    root = plant(tmp_path / "clone", {"run.sh": f"#!/bin/bash\n{line}\n"})
    assert unplaced(root) == ([f"run.sh:2 {UNPLACED}"] if named else [])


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
        # The pinned version and more, whichever version is pinned.
        (
            f"version: {install_shellcheck.VERSION}.1\n",
            f"is ShellCheck {install_shellcheck.VERSION}.1",
        ),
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


# What ShellCheck's own checks pass and its two optional ones name (DR-351): the line of the
# first build of `scripts/verify-openspec.sh` for OpenSpec 2 that could have given the clone
# as the folder to remove, that of a later one that went on past a write that failed, and a
# variable that takes what a function gives, where bash goes on past a failure in the function.
HIDDEN = {
    "SC2312": '#!/usr/bin/env bash\nset -euo pipefail\nSCRATCH="$(cd "$(mktemp -d)" && pwd -P)"\n'
    "trap 'rm -rf \"$SCRATCH\"' EXIT\n",
    "SC2310": "#!/usr/bin/env bash\nset -euo pipefail\nwrapper() { echo one; echo two; }\n"
    'if ! { mkdir "$1" && wrapper >"$1/cli" && chmod +x "$1/cli"; }; then\n  exit 2\nfi\n',
    "SC2311": "#!/usr/bin/env bash\nset -euo pipefail\nwrapper() { cat one; echo two; }\n"
    "text=$(wrapper)\nprintf '%s' \"$text\"\n",
}


@pytest.mark.parametrize(("code", "line"), [("SC2312", 3), ("SC2310", 4), ("SC2311", 4)])
def test_a_failure_that_a_script_hides_fails_naming_it_its_line_and_its_code(
    tmp_path: Path, code: str, line: int
) -> None:
    root = plant(tmp_path / "clone", {"tools/build.sh": HIDDEN[code]})
    problems = shellcheck_problems(TOOLS, root)
    assert problems and all(
        each.startswith(f"tools/build.sh:{line}: {code} ") for each in problems
    ), problems


@pytest.mark.parametrize("name", sorted(OPTIONAL))
def test_an_optional_check_that_shellcheck_does_not_know_fails_and_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """ShellCheck refuses a name that it does not know, such as one that a later release
    renames, and examines nothing."""
    root = plant(tmp_path / "clone", {"clean.sh": "#!/bin/sh\necho ok\n"})
    assert shellcheck_problems(TOOLS, root) == []
    known = OPTIONAL[name]
    monkeypatch.delitem(OPTIONAL, name)
    monkeypatch.setitem(OPTIONAL, f"{name}-renamed", known)
    [problem] = shellcheck_problems(TOOLS, root)
    assert problem.startswith("ShellCheck exited ")
    assert f"{name}-renamed" in problem


@pytest.mark.parametrize("name", sorted(OPTIONAL))
def test_an_optional_check_that_does_not_warn_of_its_planted_line_fails_and_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """Another of ShellCheck's optional checks stands in for one that runs and no longer warns
    of the line planted for it."""
    root = plant(tmp_path / "clone", {"clean.sh": "#!/bin/sh\necho ok\n"})
    known = OPTIONAL[name]
    monkeypatch.delitem(OPTIONAL, name)
    monkeypatch.setitem(OPTIONAL, "add-default-case", known)
    assert shellcheck_problems(TOOLS, root) == [
        "ShellCheck did not warn of the line planted for its optional check add-default-case, so"
        " it did not run that check"
    ]


def test_neither_a_configuration_file_nor_the_environment_turns_a_warning_off(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = plant(
        tmp_path / "clone",
        {
            ".shellcheckrc": "disable=SC2115\n",
            ".editorconfig": "[*.sh]\nshellcheck.disable = SC2115\n",
            "clean.sh": CLEAN,
        },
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
        *(
            (
                f"# shellcheck disable={code} # a reason",
                f"run.sh:2: a directive turns off {code}, by which ShellCheck says how it read"
                " the script",
            )
            for code in ("SC1000", "SC1999", "1072", "SC01072", "SC2115,SC1072")
        ),
        (
            "# shellcheck disable=SC2115,style # a reason",
            "run.sh:2: a directive turns off SC2115,style, which holds what is no code",
        ),
        (
            "# shellcheck extended-analysis=false # the script is long",
            "run.sh:2: a directive turns off ShellCheck's extended analysis, whose warnings no"
            " code names",
        ),
        (
            "# shellcheck extended-analysis=local",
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


# Directives that ShellCheck obeys, each of which turns SC2115 off, in a form that the check
# does not read: a value in quotes, one that holds a `#`, and a character that parts words
# elsewhere, and a line for some readers, but no value here.
UNTAKEN = [
    'disable="all" # a reason',
    'disable="SC2034,SC2115" # a reason',
    "source=a#b disable=all",
    'source="a#b" disable=SC2115 # a reason',
    "source=/dev/null\t# disable=all",
    "source=/dev/null\v# disable=all",
    "source=/dev/null\N{NO-BREAK SPACE}# disable=all",
    "source=/dev/null\r disable=all",
]
# And those that ShellCheck itself refuses, as it reads no code in the value, and then reads no
# more of the script: a space in a value, and two pairs with nothing between.
REFUSED = [
    "disable='all x' # a reason",
    'disable="SC2115 " # a reason',
    "disable=SC2034disable=all # a reason",
]


@pytest.mark.parametrize("text", UNTAKEN)
def test_a_directive_in_a_form_that_the_check_does_not_read_is_named(
    tmp_path: Path, text: str
) -> None:
    script = CLEAN.replace("rm", f"# shellcheck {text}\nrm")
    root = plant(tmp_path / "clone", {"bare.sh": CLEAN, "off.sh": script})
    [problem] = shellcheck_problems(TOOLS, root)
    assert problem.startswith("bare.sh:3: SC2115 ")
    assert directive_problems(root, ["bare.sh", "off.sh"]) == [
        "off.sh:3: a directive is in a form that the check does not read"
    ]


@pytest.mark.parametrize("text", REFUSED)
def test_a_directive_that_shellcheck_cannot_read_is_named_by_it_and_by_the_check(
    tmp_path: Path, text: str
) -> None:
    script = CLEAN.replace("rm", f"# shellcheck {text}\nrm")
    root = plant(tmp_path / "clone", {"off.sh": script})
    problems = shellcheck_problems(TOOLS, root)
    assert any(each.startswith("off.sh:3: SC1073 ") for each in problems), problems
    assert directive_problems(root, ["off.sh"]) == [
        "off.sh:3: a directive is in a form that the check does not read"
    ]


def test_a_form_feed_parts_no_line_of_a_script(tmp_path: Path) -> None:
    script = "#!/bin/bash\n# shellcheck source=a\fb disable=all\n"
    root = tree(tmp_path / "clone", {"run.sh": script})
    assert directive_problems(root, ["run.sh"]) == [
        "run.sh:2: a directive is in a form that the check does not read"
    ]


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
    root = tree(tmp_path / "clone", {"run.sh": f"#!/bin/bash\nset -e\n{line}\necho run\n"})
    assert directive_problems(root, ["run.sh"]) == []


# Lines above a directive that ShellCheck takes as no command, so that it reads the directive
# as holding for the whole script, and lines that it takes as one.
NO_COMMAND = ["", "# A note.\n", "\n  \n# A note.\n\n", "\\\n", "  \\\n# A note.\n\t\\\n"]
COMMANDS = ["set -e\n", ":\n", "# A note.\nset -e\n\n# A note.\n"]


@pytest.mark.parametrize("above", [*NO_COMMAND, *COMMANDS])
def test_a_directive_for_a_whole_script_is_named_where_shellcheck_reads_it_as_one(
    tmp_path: Path, above: str
) -> None:
    script = f"#!/bin/bash\nDIRECTIVE\n{CLEAN.removeprefix('#!/bin/bash')}"
    planted = f"{above}# shellcheck disable=SC2115 # the folder is checked"
    root = plant(tmp_path / "clone", {"clean.sh": script.replace("DIRECTIVE", planted)})
    whole = above in NO_COMMAND
    # ShellCheck itself warns of the later line only where the directive is not for them all.
    assert (shellcheck_problems(TOOLS, root) == []) is whole
    line = 2 + above.count("\n")
    assert directive_problems(root, ["clean.sh"]) == (
        [
            f"clean.sh:{line}: a directive turns off SC2115 above the script's first command,"
            " so for the whole script"
        ]
        if whole
        else []
    )


def test_a_directive_that_turns_off_what_shellcheck_could_not_read_is_named(
    tmp_path: Path,
) -> None:
    """bash reads such a function and ShellCheck does not, so that with these codes off it
    warns of no line of the script, those above the directive among them."""
    codes = "SC1064,SC1072,SC1073"
    function = "greet() if true; then echo hello; fi\ngreet\n"
    directive = f"# shellcheck disable={codes} # bash reads this form\n"
    root = plant(
        tmp_path / "clone",
        {"bare.sh": CLEAN + function, "off.sh": CLEAN + directive + function},
    )
    problems = shellcheck_problems(TOOLS, root)
    assert problems and all(each.startswith("bare.sh:") for each in problems), problems
    assert directive_problems(root, ["bare.sh", "off.sh"]) == [
        f"off.sh:4: a directive turns off {codes}, by which ShellCheck says how it read the script"
    ]
