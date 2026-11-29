"""Every shell script that this repository writes passes the pinned ShellCheck.

R327 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-331 give
what these tests hold. The check runs only the binary that `scripts/install_shellcheck.py`
wrote to `.tools/`, never one on the `PATH`, such as the one GitHub's runner carries, and
fails where it is missing or gives another version. It runs it, with no configuration file
and no options from the environment, over every shell script that this repository writes,
found by its extension or its first line, outside the files that others write, such as the
vendored copy of Superpowers, and the test of this repository names each script examined.
"""

from __future__ import annotations

import os
import platform
import re
import subprocess
from pathlib import Path, PurePosixPath

import install_shellcheck
import pytest
from conventions import written_by_others
from test_conventions import plant, tracked_entries
from test_repository import ROOT

TOOLS = ROOT / ".tools"
# Each shell script that this repository writes, which the check examines (R327).
SCRIPTS = [
    ".claude/hooks/session-start.sh",
    "scripts/sync-superpowers.sh",
    "scripts/verify-openspec.sh",
]
# The shells that a script's first line may run, directly or through `env`.
SHELLS = frozenset({"sh", "bash", "dash", "ksh", "zsh"})
VERSION_LINE = re.compile(r"^version: (\S+)$", re.MULTILINE)
# A finding as ShellCheck's format `gcc` gives it.
FINDING = re.compile(
    r"^(?P<path>.+?):(?P<line>\d+):\d+: \w+: (?P<message>.*) \[(?P<code>SC\d+)\]$", re.MULTILINE
)
# A directive, as ShellCheck reads one: a comment on a line of its own whose text begins
# `shellcheck`, giving pairs of a key and its value, and after a second `#` what its writer
# says of it. A directive that turns a warning off gives its reason there (T337).
DIRECTIVE = re.compile(r"^\s*#\s*shellcheck\s+(?P<pairs>[^#]*)(?:#(?P<reason>.*))?$")
LINK = "120000"
SUBMODULE = "160000"
# How long ShellCheck may take before the check stops it.
TIMEOUT = 120


def is_shell_script(path: str, first_line: bytes) -> bool:
    """Whether a file is a shell script: its name ends in `.sh`, or its first line runs a
    shell, directly or through `env`."""
    if path.endswith(".sh"):
        return True
    if not first_line.startswith(b"#!"):
        return False
    words = first_line[2:].decode("utf-8", "replace").split()
    if words and PurePosixPath(words[0]).name == "env":
        words = [word for word in words[1:] if not word.startswith("-")]
    return bool(words) and PurePosixPath(words[0]).name in SHELLS


def first_line(path: Path) -> bytes:
    with path.open("rb") as handle:
        return handle.readline()


def shell_scripts(root: Path) -> list[str]:
    """Each shell script that this repository writes: each file that git tracks, outside the
    files that others write, whose name ends in `.sh` or whose first line runs a shell."""
    return sorted(
        entry.path
        for entry in tracked_entries(root)
        if entry.mode not in (LINK, SUBMODULE)
        and not written_by_others(entry.path)
        and is_shell_script(entry.path, first_line(root / entry.path))
    )


def shellcheck_problems(tools: Path, root: Path = ROOT) -> list[str]:
    """What keeps the shell scripts under root from passing the pinned ShellCheck: no binary
    in tools, one of another version, a script that it warns of, by its path, its line and
    its code, or no script to examine."""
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
    done = subprocess.run(
        [str(binary), "--norc", "--format=gcc", "--", *scripts],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
        env=environment,
        timeout=TIMEOUT,
    )
    problems = [
        f"{found['path']}:{found['line']}: {found['code']} {found['message']}"
        for found in FINDING.finditer(done.stdout)
    ]
    if done.returncode not in (0, 1) or (done.returncode == 1 and not problems):
        said = done.stderr.strip()
        problems.append(f"ShellCheck exited {done.returncode}" + (f": {said}" if said else ""))
    return problems


def directive_problems(root: Path, scripts: list[str]) -> list[str]:
    """Each directive of the scripts that turns off every warning, a range of them rather
    than each by its code, or a warning with no reason beside it, by the script's path and
    the line (T337)."""
    problems = []
    for path in scripts:
        lines = (root / path).read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, 1):
            found = DIRECTIVE.match(line)
            if found is None:
                continue
            at = f"{path}:{number}"
            for pair in found["pairs"].split():
                key, _, value = pair.partition("=")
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
            "bin/b": "#!/bin/bash\necho b\n",
            "bin/c": "#!/usr/bin/env bash\necho c\n",
            "bin/d": "#! /bin/sh -e\necho d\n",
            "bin/e": "#!/usr/bin/env -S dash -e\necho e\n",
            "bin/f": "#!/usr/bin/env python3\nprint('f')\n",
            "bin/g": "#!/bin/bashful\necho g\n",
            "notes.txt": "A script starts with #!/bin/sh\n",
            "notes.shell": "echo not by its name\n",
            "vendor/superpowers/hooks/start.sh": "echo vendored\n",
            ".claude/skills/openspec-a/run.sh": "echo generated\n",
        },
    )
    (root / "untracked.sh").write_text("echo untracked\n", encoding="utf-8")
    assert shell_scripts(root) == ["a.sh", "bin/b", "bin/c", "bin/d", "bin/e"]


def test_a_tracked_link_is_not_read_as_a_script(tmp_path: Path) -> None:
    root = plant(tmp_path / "clone", {"real.sh": "echo real\n"}, links={"link.sh": "real.sh"})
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
    ],
)
def test_a_directive_that_turns_a_warning_off_without_its_reason_is_named(
    tmp_path: Path, line: str, problem: str
) -> None:
    root = plant(tmp_path / "clone", {"run.sh": f"#!/bin/bash\n{line}\necho run\n"})
    assert directive_problems(root, ["run.sh"]) == [problem]


@pytest.mark.parametrize(
    "line",
    [
        "# shellcheck disable=SC2115 # the caller checks that the folder is set",
        "# shellcheck disable=SC2115,SC2034 # both are read by the sourcing script",
        "# shellcheck source=/dev/null",
        "# shellcheck enable=all",
        "# ShellCheck disable=SC2115, which ShellCheck does not read as a directive",
        "echo '# a shellcheck note in a string'",
    ],
)
def test_a_directive_with_its_reason_or_one_that_turns_nothing_off_passes(
    tmp_path: Path, line: str
) -> None:
    root = plant(tmp_path / "clone", {"run.sh": f"#!/bin/bash\n{line}\necho run\n"})
    assert directive_problems(root, ["run.sh"]) == []
