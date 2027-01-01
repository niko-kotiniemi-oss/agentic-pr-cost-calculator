"""A change's tests are tried as CI's newest Python runs them, before a push.

R356 and R357 in `project-standards`, design decision 33 of `add-pr-cost-calculator`, and DR-395,
DR-396, DR-397 and DR-399 give what these tests hold. `scripts/try_as_ci.py` has the lock's uv
install the Python that it names, from the file and SHA-256 that it names for each system, into a
temporary folder of its own, installs the lock into that Python, raises the stack's limit to CI's
and runs the tests that it is given. The tests give it a planted build, a folder whose `python`
records how it was started, in place of the maker's release, and the real uv of the lock, so that it
is tested whole with no network.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
from collections.abc import Mapping
from pathlib import Path

import pytest
import try_as_ci
from test_conventions import git
from test_repository import ROOT, renovate
from try_as_ci import (
    BUILD,
    FILES,
    NO_PYTHON,
    NO_TEST,
    NOT_ANOTHER_WAY,
    PIP,
    VERSION,
    Build,
    TryError,
)

MAJOR_MINOR = ".".join(VERSION.split(".")[:2])
SHA256 = re.compile(r"[0-9a-f]{64}")
# The systems and machines that the script names a file for, as `platform.system()` and
# `platform.machine()` give them: Linux, macOS and Windows on x86-64 and on ARM (R356).
SUPPORTED = {
    ("Linux", "x86_64"),
    ("Linux", "aarch64"),
    ("Darwin", "x86_64"),
    ("Darwin", "arm64"),
    ("Windows", "AMD64"),
    ("Windows", "ARM64"),
}
# The planted Python: it writes each command line that it is started with, its folder, and,
# for pytest, the stack's limit, to the file that RECORD names, and ends with STATUS for pytest.
PLANTED_PYTHON = """#!/bin/sh
printf '%s\\n' "$*" >> "$RECORD"
printf 'folder %s\\n' "$(cd "$(dirname "$0")" && pwd)" >> "$RECORD"
case $* in
*" pytest "*|"-m pytest"*)
  printf 'stack %s\\n' "$(ulimit -s)" >> "$RECORD"
  [ -z "$SLEEP" ] || { sleep "$SLEEP" & exec sleep "$SLEEP"; }
  exit "${STATUS:-0}"
  ;;
esac
exit 0
"""
SETTINGS = (
    b"# system configuration generated and used by the sysconfig module\nbuild_time_vars = {\n}\n"
)
posix_only = pytest.mark.skipif(
    sys.platform == "win32", reason="the planted Python is a shell script, no program on Windows"
)


def planted_build(python: str = PLANTED_PYTHON) -> bytes:
    """A build in python-build-standalone's form, whose Python is the planted one."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as archive:
        for folder in ("python", "python/bin", "python/lib", f"python/lib/python{MAJOR_MINOR}"):
            info = tarfile.TarInfo(folder)
            info.type, info.mode = tarfile.DIRTYPE, 0o755
            archive.addfile(info)
        # uv reads the build's settings, which it rewrites for the folder, in the form that the
        # build writes them, with its first line.
        settings = f"python/lib/python{MAJOR_MINOR}/_sysconfigdata__planted.py"
        for name, data, mode in (
            (f"python/bin/python{MAJOR_MINOR}", python.encode(), 0o755),
            (settings, SETTINGS, 0o644),
        ):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), mode
            archive.addfile(info, io.BytesIO(data))
    return out.getvalue()


class Planted:
    """A planted release and what the script is given to try it."""

    def __init__(self, folder: Path, archive: bytes, sha256: str | None = None) -> None:
        self.folder = folder / "release"
        (self.folder / BUILD).mkdir(parents=True)
        system, machine = platform.system(), platform.machine()
        build = FILES.get((system, machine), FILES[("Linux", "x86_64")])
        self.build = build._replace(sha256=sha256 or hashlib.sha256(archive).hexdigest())
        self.files = {(system, machine): self.build}
        # uv fetches the list's address on the maker's release from the mirror that it is given.
        name = try_as_ci.address(self.build, release="").replace("%2B", "+")
        (self.folder / BUILD / name).write_bytes(archive)
        self.mirror = self.folder.as_uri()
        self.record = folder / "record.txt"
        self.home = folder / "home"
        self.home.mkdir()

    def environ(self, **given: str) -> dict[str, str]:
        other = self.home.parent / "other-uv"
        other.mkdir(exist_ok=True)
        (other / "uv").write_text("#!/bin/sh\necho uv 0.0.1\n", encoding="utf-8")
        (other / "uv").chmod(0o755)
        return {
            **os.environ,
            # A uv of another version first on PATH, which the try passes over for the lock's.
            "PATH": os.pathsep.join([str(other), os.environ.get("PATH", "")]),
            "RECORD": str(self.record),
            "HOME": str(self.home),
            "XDG_BIN_HOME": str(self.home / "bin"),
            "XDG_DATA_HOME": str(self.home / "data"),
            **given,
        }

    def lines(self) -> list[str]:
        return self.record.read_text(encoding="utf-8").splitlines()


def tried(
    planted: Planted,
    tests: list[str],
    capsys: pytest.CaptureFixture[str],
    environ: Mapping[str, str] | None = None,
) -> tuple[int, str]:
    """The status and the whole output of a try of these tests with the planted build."""
    status = try_as_ci.run(
        tests,
        system=platform.system(),
        machine=platform.machine(),
        files=planted.files,
        mirror=planted.mirror,
        environ=planted.environ() if environ is None else environ,
        root=ROOT,
    )
    out, err = capsys.readouterr()
    return status, out + err


# --- The try -------------------------------------------------------------------------------


@posix_only
def test_the_pinned_python_gets_the_lock_and_runs_the_named_tests(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build())
    status, said = tried(planted, ["tests/test_a.py", "tests/test_b.py::one"], capsys)
    assert status == 0, said
    lines = planted.lines()
    commands = [line for line in lines if not line.startswith(("folder ", "stack "))]
    assert commands == [
        " ".join(PIP),
        "-m pytest -p no:cacheprovider tests/test_a.py tests/test_b.py::one",
    ]
    assert said.strip().splitlines()[-1] == (
        f"try_as_ci: ran pytest with tests/test_a.py tests/test_b.py::one on Python {VERSION},"
        " the release that this script pins, with no virtual environment and the stack's limit"
        " raised to CI's; CI's job python (3.x) may run a newer one, and runs every test."
    )


@posix_only
@pytest.mark.parametrize("status", [1, 2, 5])
def test_the_try_ends_with_pytest_s_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], status: int
) -> None:
    planted = Planted(tmp_path, planted_build())
    ended, said = tried(planted, ["tests/test_a.py"], capsys, planted.environ(STATUS=str(status)))
    assert ended == status, said
    # A try whose tests fail leaves no folder either.
    assert not no_folder_left(planted)


def no_folder_left(planted: Planted) -> list[str]:
    """The folders of the try that are still there: each that its Python ran from, and any of
    the try's in the temporary folder."""
    ran = {line.removeprefix("folder ") for line in planted.lines() if line.startswith("folder ")}
    own = Path(tempfile.gettempdir()).glob("try-as-ci-*")
    return sorted({*filter(os.path.exists, ran), *map(str, own)})


@posix_only
def test_the_python_lies_in_a_folder_of_its_own_that_is_gone_at_the_end(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build())
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == 0, said
    folders = {line.removeprefix("folder ") for line in planted.lines() if "folder " in line}
    assert len(folders) == 1
    (folder,) = folders
    assert not Path(folder).exists()
    assert not Path(folder).is_relative_to(ROOT)
    # uv writes no link to it, and nothing else, in the person's own folders, which it does
    # unless told not to.
    assert sorted(path.name for path in planted.home.iterdir()) == []


@posix_only
def test_the_tests_run_with_the_stack_s_limit_raised_to_ci_s(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # mypy reads the module as Windows lacks it, which the mark above keeps this test from.
    if sys.platform != "win32":
        import resource

        planted = Planted(tmp_path, planted_build())
        status, said = tried(planted, ["tests/test_a.py"], capsys)
        assert status == 0, said
        soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
        wanted = raised(soft, hard)
        (stack,) = [line.removeprefix("stack ") for line in planted.lines() if "stack " in line]
        assert stack == ("unlimited" if wanted == resource.RLIM_INFINITY else str(wanted // 1024))


def raised(soft: int, hard: int) -> int:
    """The soft limit that the try gives its tests, with RLIM_INFINITY as -1."""
    if soft == -1:
        return soft
    return max(soft, try_as_ci.CI_STACK if hard == -1 else min(hard, try_as_ci.CI_STACK))


@posix_only
def test_a_build_whose_hash_differs_is_refused_and_no_test_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build(), sha256="0" * 64)
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON, said
    assert not planted.record.exists()
    # uv read the file and refused it, rather than the try finding no uv.
    assert f"uv did not install Python {VERSION}" in said
    assert said.rstrip().endswith(NOT_ANOTHER_WAY)


@posix_only
def test_a_build_that_is_not_there_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build())
    for file in (planted.folder / BUILD).iterdir():
        file.unlink()
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON, said
    assert not planted.record.exists()
    assert f"uv did not install Python {VERSION}" in said
    assert said.rstrip().endswith(NOT_ANOTHER_WAY)
    # A fetch that fails leaves nothing of uv's in the person's folders either.
    assert sorted(path.name for path in planted.home.iterdir()) == []


@posix_only
def test_a_lock_that_will_not_install_stops_the_try(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    python = PLANTED_PYTHON.replace("exit 0\n", 'case $* in *" pip "*) exit 1;; esac\nexit 0\n')
    planted = Planted(tmp_path, planted_build(python))
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON, said
    assert not any(line.startswith("-m pytest") for line in planted.lines())
    assert "could not install" in said and said.rstrip().endswith(NOT_ANOTHER_WAY)


def test_a_system_that_the_script_names_no_file_for_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    status = try_as_ci.run(["tests/test_a.py"], system="Plan9", machine="mips", root=ROOT)
    assert status == NO_PYTHON
    said = capsys.readouterr().err
    assert "'Plan9' on 'mips'" in said and said.rstrip().endswith(NOT_ANOTHER_WAY)


NO_UV = "found no uv 0.0.1, the lock's, beside this Python, in .venv or on PATH, "


def a_uv(folder: Path, version: str) -> Path:
    """A planted uv in this folder that gives this version."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "uv").write_text(f"#!/bin/sh\necho uv {version}\n", encoding="utf-8")
    (folder / "uv").chmod(0o755)
    return folder / "uv"


def a_root(folder: Path, version: str = "0.0.1") -> Path:
    """A clone whose lock pins this version of uv."""
    folder.mkdir()
    lock = folder / "requirements-dev.txt"
    lock.write_text(f"uv=={version} \\\n    --hash=sha256:00\n", encoding="utf-8")
    return folder


def test_a_uv_that_is_not_the_lock_s_is_not_used(tmp_path: Path) -> None:
    root = a_root(tmp_path / "root")
    with pytest.raises(TryError) as raised:
        try_as_ci.uv_program({"PATH": str(tmp_path)}, root, str(tmp_path / "python"))
    assert str(raised.value) == NO_UV + NOT_ANOTHER_WAY
    assert raised.value.status == NO_PYTHON


@posix_only
@pytest.mark.parametrize("place", ["beside this Python", "in .venv", "on PATH"])
def test_the_lock_s_uv_is_found_beside_this_python_in_the_clone_s_environment_or_on_path(
    tmp_path: Path, place: str
) -> None:
    root = a_root(tmp_path / "root")
    beside, venv, on_path = tmp_path / "python", root / ".venv" / "bin", tmp_path / "path"
    # A uv of another version in each place that comes before the one where the lock's is.
    places = {"beside this Python": beside, "in .venv": venv, "on PATH": on_path}
    order = list(places)
    for name in order[: order.index(place)]:
        a_uv(places[name], "0.0.2")
    found = a_uv(places[place], "0.0.1")
    environ = {"PATH": str(on_path)}
    assert try_as_ci.uv_program(environ, root, str(beside / "python3")) == str(found)


@posix_only
def test_a_uv_of_another_version_in_every_place_is_not_used(tmp_path: Path) -> None:
    root = a_root(tmp_path / "root")
    for folder in (tmp_path / "python", root / ".venv" / "bin", tmp_path / "path"):
        a_uv(folder, "0.0.2")
    with pytest.raises(TryError) as raised:
        try_as_ci.uv_program(
            {"PATH": str(tmp_path / "path")}, root, str(tmp_path / "python" / "python3")
        )
    assert str(raised.value) == NO_UV + NOT_ANOTHER_WAY


def test_the_refusal_forbids_a_uv_got_another_way_too() -> None:
    assert "Get no Python and no uv another way" in NOT_ANOTHER_WAY
    assert "`pip install uv`" in NOT_ANOTHER_WAY and "stop and tell the owner" in NOT_ANOTHER_WAY


def test_a_lock_that_pins_no_uv_is_named(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    (root / "requirements-dev.txt").write_text("pytest==9.2.0\n", encoding="utf-8")
    with pytest.raises(TryError) as raised:
        try_as_ci.uv_program(os.environ, root)
    assert str(raised.value) == "requirements-dev.txt pins no uv, " + NOT_ANOTHER_WAY
    assert raised.value.status == NO_PYTHON


@posix_only
def test_the_python_beside_which_uv_is_looked_for_is_the_one_that_runs_the_try_then(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A Python named after the script was read, as a run of the tests in a process that ran
    # others before gives one, is the one beside which its uv lies.
    root = a_root(tmp_path / "root")
    found = a_uv(tmp_path / "python", "0.0.1")
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python" / "python3"))
    assert try_as_ci.uv_program({}, root) == str(found)


def test_the_lock_s_uv_is_found() -> None:
    # With no PATH at all: the lock installs uv beside the Python that runs the tests.
    found = try_as_ci.uv_program({}, ROOT)
    said = subprocess.run([found, "--version"], capture_output=True, text=True, check=True)
    assert said.stdout.split()[1] == try_as_ci.locked_uv_version(ROOT / "requirements-dev.txt")


def test_no_setting_of_uv_s_or_folder_of_the_person_s_packages_reaches_the_try() -> None:
    environ = {
        "UV_PYTHON_INSTALL_MIRROR": "https://elsewhere.example/",
        "UV_CONFIG_FILE": "/elsewhere/uv.toml",
        "PYTHONPATH": "/elsewhere",
        "PYTHONHOME": "/elsewhere",
        "VIRTUAL_ENV": "/home/.venv",
        "PATH": "/bin",
    }
    given = try_as_ci.own_environment(environ, UV_NO_CONFIG="1")
    assert given == {
        "PATH": "/bin",
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "UV_NO_CONFIG": "1",
    }


def test_a_python_or_pytest_that_a_test_starts_is_the_try_s() -> None:
    # A test that starts `python3` or `pytest` by its name gets the try's, not the session's.
    environ = {"PATH": os.pathsep.join(["/home/.venv/bin", "/bin"]), "VIRTUAL_ENV": "/home/.venv"}
    given = try_as_ci.tests_environment(environ, Path("/own/python/bin/python3.15"))
    assert given == {
        "PATH": os.pathsep.join(["/own/python/bin", "/home/.venv/bin", "/bin"]),
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }


# --- Which tests ---------------------------------------------------------------------------


NO_CHANGE = "the branch changes no test file since it left main: name the tests to try"


def repository(folder: Path) -> Path:
    """A repository whose `main` holds one test file, with a branch checked out."""
    folder.mkdir()
    for args in (
        ("init", "-q", "-b", "main"),
        ("config", "user.email", "test@example.invalid"),
        ("config", "user.name", "Test"),
    ):
        assert git(folder, *args).returncode == 0
    (folder / "tests").mkdir()
    (folder / "tests" / "test_old.py").write_text("x = 1\n", encoding="utf-8")
    (folder / "scripts").mkdir()
    (folder / "scripts" / "a.py").write_text("x = 1\n", encoding="utf-8")
    assert git(folder, "add", "tests/test_old.py", "scripts/a.py").returncode == 0
    assert git(folder, "commit", "-q", "-m", "first").returncode == 0
    assert git(folder, "checkout", "-q", "-b", "work").returncode == 0
    return folder


def test_with_no_test_named_it_takes_the_test_files_that_the_branch_changes(
    tmp_path: Path,
) -> None:
    root = repository(tmp_path / "repo")
    (root / "tests" / "test_old.py").write_text("x = 2\n", encoding="utf-8")
    (root / "tests" / "test_new.py").write_text("x = 1\n", encoding="utf-8")
    (root / "tests" / "helper.py").write_text("x = 1\n", encoding="utf-8")
    (root / "scripts" / "a.py").write_text("x = 2\n", encoding="utf-8")
    assert try_as_ci.changed_tests(root, os.environ) == [
        "tests/test_new.py",
        "tests/test_old.py",
    ]


def test_a_test_file_that_the_branch_removes_is_not_taken(tmp_path: Path) -> None:
    root = repository(tmp_path / "repo")
    (root / "tests" / "test_old.py").unlink()
    with pytest.raises(TryError) as raised:
        try_as_ci.changed_tests(root, os.environ)
    assert str(raised.value) == NO_CHANGE
    assert raised.value.status == NO_TEST


def test_a_branch_that_changes_no_test_file_runs_no_test(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = repository(tmp_path / "repo")
    (root / "scripts" / "a.py").write_text("x = 2\n", encoding="utf-8")
    status = try_as_ci.run([], system="Plan9", machine="mips", root=root)
    assert status == NO_TEST
    assert capsys.readouterr().err == f"try_as_ci: {NO_CHANGE}\n"


def test_a_clone_with_no_main_runs_no_test(tmp_path: Path) -> None:
    root = repository(tmp_path / "repo")
    assert git(root, "branch", "-q", "-D", "main").returncode == 0
    with pytest.raises(TryError) as raised:
        try_as_ci.changed_tests(root, os.environ)
    assert str(raised.value) == (
        "found no commit where the branch left main (a shallow clone, or no main): name the"
        " tests to try"
    )
    assert raised.value.status == NO_TEST


def test_the_command_line_gives_the_tests_to_the_try(monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[object] = []

    def run(tests: list[str], **rest: object) -> int:
        given.append(tests)
        return 3

    monkeypatch.setattr(try_as_ci, "run", run)
    assert try_as_ci.main(["tests/test_a.py", "tests/test_b.py"]) == 3
    assert given == [["tests/test_a.py", "tests/test_b.py"]]


# --- What the script names -----------------------------------------------------------------


def test_the_script_names_a_file_and_a_sha_256_for_each_supported_system() -> None:
    assert set(FILES) == SUPPORTED
    for build in FILES.values():
        assert SHA256.fullmatch(build.sha256), build
    assert len({build.sha256 for build in FILES.values()}) == len(FILES)


# The maker's name of each system's build, from the system, the machine and the C library that
# uv names it by.
TARGETS = {
    ("linux", "gnu"): "{arch}-unknown-linux-gnu",
    ("macos", "none"): "{arch}-apple-darwin",
    ("windows", "none"): "{arch}-pc-windows-msvc",
}


def address_problems(files: Mapping[tuple[str, str], Build]) -> list[str]:
    """Each file whose address is not exactly the maker's file of this build on its release on
    GitHub, or whose name for the system is not the one that its other fields give."""
    problems = []
    for build in files.values():
        form = TARGETS.get((build.os, build.libc))
        if form is None or build.target != form.format(arch=build.arch):
            problems.append(f"{build.target} is not the maker's name for {build[:3]}")
        expected = (
            "https://github.com/astral-sh/python-build-standalone/releases/download/"
            f"{try_as_ci.BUILD}/cpython-{VERSION}%2B{try_as_ci.BUILD}-{build.target}"
            "-install_only_stripped.tar.gz"
        )
        given = try_as_ci.address(build)
        segments = urllib.parse.urlsplit(given).path.split("/")
        if given != expected or any(part in {".", ".."} for part in segments):
            problems.append(f"{given} is not on the maker's release")
    return problems


def test_each_file_comes_from_the_maker_s_release_on_github() -> None:
    assert address_problems(FILES) == []


@pytest.mark.parametrize(
    "target",
    [
        "x/../../elsewhere/cpython-3.15.3%2B20261215-x86_64-unknown-linux-gnu",
        "x86_64-unknown-linux-musl",
        "aarch64-unknown-linux-gnu",
    ],
)
def test_a_file_from_elsewhere_than_the_maker_s_release_is_named(target: str) -> None:
    build = FILES[("Linux", "x86_64")]._replace(target=target)
    assert address_problems({("Linux", "x86_64"): build}) != []


def test_hashed_names_the_build_that_the_script_names() -> None:
    """Renovate's pull request moves BUILD alone, which fails here until HASHED is moved by hand
    beside the new build's hashes. It holds the name alone: no test ties the hashes themselves to
    a build without the network (DR-395)."""
    assert try_as_ci.HASHED == try_as_ci.BUILD


def test_renovate_s_pattern_reads_no_other_line_of_the_script() -> None:
    text = (ROOT / "scripts" / "try_as_ci.py").read_text(encoding="utf-8")
    assert text.count('BUILD = "') == 1


def test_uv_is_given_the_file_and_its_hash_and_nothing_else() -> None:
    build = FILES[("Linux", "x86_64")]
    listed = json.loads(try_as_ci.downloads(build, "https://example.invalid/a.tar.gz").decode())
    assert listed == {
        f"cpython-{VERSION}-linux-x86_64-gnu": {
            "name": "cpython",
            "arch": {"family": "x86_64", "variant": None},
            "os": "linux",
            "libc": "gnu",
            "major": int(VERSION.split(".")[0]),
            "minor": int(VERSION.split(".")[1]),
            "patch": int(VERSION.split(".")[2]),
            "prerelease": "",
            "url": "https://example.invalid/a.tar.gz",
            "sha256": build.sha256,
            "variant": None,
            "build": try_as_ci.BUILD,
        }
    }


def test_the_lock_is_installed_as_ci_installs_it() -> None:
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    ci = "python -m pip install --require-hashes --only-binary :all: -r requirements-dev.txt"
    assert ci in workflow
    assert " ".join(PIP).startswith(ci.removeprefix("python "))


def test_pip_reads_none_of_the_person_s_settings_and_keeps_no_cache() -> None:
    assert "--isolated" in PIP and "--no-cache-dir" in PIP


def test_uv_is_told_to_write_nowhere_but_its_folder() -> None:
    command = try_as_ci.uv_install("uv", Path("list.json"), Path("python"))
    assert "--no-bin" in command and "--no-registry" in command
    assert command[command.index("--install-dir") + 1] == "python"
    assert command[command.index("--python-downloads-json-url") + 1] == "list.json"


def test_a_build_of_another_name_is_no_build_of_the_script_s() -> None:
    assert Build("linux", "x86_64", "gnu", "t", "0" * 64) != FILES[("Linux", "x86_64")]


# --- Renovate's rule -----------------------------------------------------------------------


# The rule that proposes the maker's newer builds for the build that the script names, after
# Renovate's wait like every other update (R356, DR-395).
PYTHON_RULE = {
    "customType": "regex",
    "managerFilePatterns": ["/^scripts/try_as_ci\\.py$/"],
    "matchStrings": ['BUILD = "(?<currentValue>[0-9]{8})"'],
    "depNameTemplate": "astral-sh/python-build-standalone",
    "datasourceTemplate": "github-releases",
    "versioningTemplate": "loose",
}


def python_rule_problems(config: object) -> list[str]:
    """What keeps Renovate from proposing the maker's newer builds."""
    managers = config.get("customManagers") if isinstance(config, dict) else None
    for manager in managers if isinstance(managers, list) else []:
        held = {key: value for key, value in manager.items() if key != "description"}
        if held == PYTHON_RULE:
            return []
    return ["renovate.json holds no custom manager that proposes the BUILD of try_as_ci.py"]


def test_renovate_proposes_the_maker_s_newer_builds() -> None:
    assert python_rule_problems(renovate()) == []


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"customManagers": [{**PYTHON_RULE, "datasourceTemplate": "github-tags"}]},
        {"customManagers": [{**PYTHON_RULE, "matchStrings": ["(?<currentValue>.+)"]}]},
        {"customManagers": [{**PYTHON_RULE, "enabled": False}]},
        [],
    ],
)
def test_a_missing_or_changed_rule_for_the_build_is_named(config: object) -> None:
    assert python_rule_problems(config) != []


def test_the_rule_reads_the_build_that_the_script_names() -> None:
    text = (ROOT / "scripts" / "try_as_ci.py").read_text(encoding="utf-8")
    pattern = PYTHON_RULE["matchStrings"][0].replace("?<currentValue>", "?P<currentValue>")
    found = re.findall(pattern, text)
    assert found == [try_as_ci.BUILD]


def test_where_no_uv_is_anywhere_none_is_used(tmp_path: Path) -> None:
    root = a_root(tmp_path / "root")
    with pytest.raises(TryError, match="found no uv") as raised:
        try_as_ci.uv_program({"PATH": str(tmp_path)}, root, str(tmp_path / "python3"))
    assert raised.value.status == NO_PYTHON


def test_a_folder_in_which_uv_installed_no_python_stops_the_try(tmp_path: Path) -> None:
    (tmp_path / f"cpython-{VERSION}-linux-x86_64-gnu" / "bin").mkdir(parents=True)
    with pytest.raises(TryError, match=f"uv installed no Python {VERSION}") as raised:
        try_as_ci.python_in(tmp_path, FILES[("Linux", "x86_64")])
    assert raised.value.status == NO_PYTHON


@pytest.mark.parametrize(
    ("system", "name"),
    [(("Windows", "AMD64"), "python.exe"), (("Linux", "x86_64"), f"bin/python{MAJOR_MINOR}")],
)
def test_the_python_is_found_where_uv_installs_it_for_each_system(
    tmp_path: Path, system: tuple[str, str], name: str
) -> None:
    build = FILES[system]
    python = tmp_path / f"cpython-{VERSION}-{build.os}-{build.arch}-{build.libc}" / name
    python.parent.mkdir(parents=True)
    python.write_bytes(b"")
    # The other system's Python too, which is not the one.
    other = "bin/python" if name == "python.exe" else "python.exe"
    (tmp_path / f"cpython-{VERSION}-other" / other).parent.mkdir(parents=True, exist_ok=True)
    assert try_as_ci.python_in(tmp_path, build) == python


@posix_only
def test_the_stack_s_soft_limit_is_raised_to_ci_s() -> None:
    code = (
        "import resource, try_as_ci\n"
        "hard = resource.getrlimit(resource.RLIMIT_STACK)[1]\n"
        "infinite = hard == resource.RLIM_INFINITY\n"
        "soft = 8388608 if infinite else min(hard, 8388608)\n"
        "resource.setrlimit(resource.RLIMIT_STACK, (soft, hard))\n"
        "try_as_ci.raise_stack()\n"
        "wanted = try_as_ci.CI_STACK if infinite else min(hard, try_as_ci.CI_STACK)\n"
        "given = (max(wanted, soft), hard)\n"
        "print(resource.getrlimit(resource.RLIMIT_STACK) == given)\n"
    )
    environ = {**os.environ, "PYTHONPATH": str(ROOT / "scripts")}
    said = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, env=environ, check=False
    )
    assert (said.returncode, said.stdout.strip()) == (0, "True"), said.stderr


def test_the_script_runs_as_a_program() -> None:
    said = subprocess.run(
        [sys.executable, "-I", str(ROOT / "scripts" / "try_as_ci.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert said.returncode == 0, said.stderr
    assert f"Python {VERSION}" in said.stdout


# --- CI's time limit -----------------------------------------------------------------------


def ci_jobs() -> dict[str, dict[str, object]]:
    import yaml

    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text("utf-8"))
    jobs: dict[str, dict[str, object]] = workflow["jobs"]
    return jobs


def test_the_python_jobs_end_after_a_time_limit_that_a_slow_test_names_itself_before() -> None:
    import tomllib

    settings = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    seconds = settings["tool"]["pytest"]["ini_options"]["faulthandler_timeout"]
    assert isinstance(seconds, int)
    for job in ("python", "windows-line-endings"):
        minutes = ci_jobs()[job].get("timeout-minutes")
        assert isinstance(minutes, int), job
        # The stack is printed with time to spare before the job ends.
        assert 0 < seconds * 2 <= minutes * 60, job


def test_the_python_jobs_print_the_stack_s_limit_before_the_tests() -> None:
    steps = ci_jobs()["python"]["steps"]
    assert isinstance(steps, list)
    runs = [step.get("run", "") for step in steps]
    printed = runs.index('echo "stack $(ulimit -S -s) $(ulimit -H -s)"')
    tests = next(index for index, run in enumerate(runs) if "-m pytest" in run)
    assert printed < tests


def test_a_test_that_runs_too_long_names_itself_while_it_runs(tmp_path: Path) -> None:
    # The test says when it ends, so that the name is shown to come while it still runs.
    (tmp_path / "test_slow.py").write_text(
        "import sys, time\n\ndef test_that_sleeps():\n    time.sleep(3)\n"
        "    sys.__stderr__.write('ENDED\\n')\n",
        encoding="utf-8",
    )
    # With the repository's own settings, but a shorter time, so that a setting of theirs that
    # took the name away would fail this.
    settings = ["-c", str(ROOT / "pyproject.toml"), "--rootdir", str(tmp_path)]
    said = subprocess.run(
        [sys.executable, "-m", "pytest", *settings, "-p", "no:cacheprovider", "-s"]
        + ["-o", "faulthandler_timeout=1", "test_slow.py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert said.returncode == 0, said.stdout + said.stderr
    named = said.stderr.find("Timeout")
    assert 0 <= named < said.stderr.find("test_that_sleeps") < said.stderr.find("ENDED"), (
        said.stderr
    )


# --- What each program is given ------------------------------------------------------------


def test_the_try_s_own_statuses_and_pip_s_words_are_these() -> None:
    # Past pytest's own, which end at 5 (R356).
    assert (NO_TEST, NO_PYTHON) == (7, 8)
    # uv's Python says that another program manages it, and pip refuses it without this.
    assert "--break-system-packages" in PIP


def test_the_mirror_that_uv_is_given_is_the_start_of_the_release_s_address() -> None:
    mirror = try_as_ci.uv_environment({}, Path("own"))["UV_PYTHON_INSTALL_MIRROR"]
    assert try_as_ci.RELEASE == f"{mirror}/{try_as_ci.BUILD}/"


def test_uv_s_environment_is_the_same_where_nothing_asks_for_colour() -> None:
    assert try_as_ci.uv_environment({"PATH": "/bin"}, Path("own"))["NO_COLOR"] == "1"


def test_uv_runs_with_no_setting_of_its_own_a_cache_and_data_of_the_try_s_and_no_colour() -> None:
    environ = {
        "PATH": "/bin",
        "FORCE_COLOR": "1",
        "CLICOLOR_FORCE": "1",
        "UV_CACHE_DIR": "/c",
        "XDG_DATA_HOME": "/home/data",
    }
    assert try_as_ci.uv_environment(environ, Path("own")) == {
        "PATH": "/bin",
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "UV_NO_CONFIG": "1",
        # uv would fetch the maker's files from a mirror of its own maker's, not from the release.
        "UV_PYTHON_INSTALL_MIRROR": "https://github.com/astral-sh/python-build-standalone/releases/download",
        "UV_CACHE_DIR": str(Path("own") / "cache"),
        "XDG_DATA_HOME": str(Path("own") / "data"),
        "NO_COLOR": "1",
    }


@posix_only
def test_each_program_is_started_as_the_try_needs_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    planted = Planted(tmp_path, planted_build())
    started: list[tuple[list[str], dict[str, object]]] = []
    real, real_popen = subprocess.run, subprocess.Popen

    def run(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        started.append((command, options))
        return real(command, **options)  # type: ignore[call-overload, no-any-return]

    def popen(command: list[str], **options: object) -> subprocess.Popen[bytes]:
        # subprocess.run starts its own by Popen too: only the tests' one is started alone.
        if options.get("start_new_session"):
            started.append((command, options))
        return real_popen(command, **options)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "Popen", popen)
    environ = planted.environ()
    status, said = tried(planted, ["tests/test_a.py"], capsys, environ)
    assert status == 0, said
    (_, version), (install, uv), (pip, pip_options), (pytest_, pytest_options) = started
    folder = Path(install[install.index("--install-dir") + 1]).parent
    assert folder.name.startswith("try-as-ci-")
    assert uv == {
        "env": try_as_ci.uv_environment(environ, folder, planted.mirror),
        "capture_output": True,
        "text": True,
    }
    assert version == {"capture_output": True, "text": True}
    assert pip == [pip[0], *PIP]
    tests_env = try_as_ci.tests_environment(environ, Path(pip[0]))
    assert pip_options == {"cwd": ROOT, "env": tests_env}
    # pytest keeps no cache of its own in the clone.
    assert pytest_ == [pip[0], "-m", "pytest", "-p", "no:cacheprovider", "tests/test_a.py"]
    assert pytest_options == {
        "cwd": ROOT,
        "env": tests_env,
        "preexec_fn": try_as_ci.raise_stack,
        "start_new_session": True,
    }
    # uv's message reads in a log as it is written.
    assert "\x1b" not in said


@posix_only
def test_a_program_that_cannot_be_started_ends_the_try_with_its_own_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    planted = Planted(tmp_path, planted_build())
    missing = tmp_path / "no-such-uv"
    monkeypatch.setattr(try_as_ci, "uv_install", lambda uv, listed, folder: [str(missing)])
    status = try_as_ci.run(
        ["tests/test_a.py"],
        system=platform.system(),
        machine=platform.machine(),
        files=planted.files,
        mirror=planted.mirror,
        environ=planted.environ(),
        root=ROOT,
    )
    out, said = capsys.readouterr()
    # On the error output, where a failure goes, with nothing on the rest.
    assert (status, out) == (NO_PYTHON, "")
    assert said.startswith(SYSTEM_ERROR)
    assert str(missing) in said


# What the try says where the system fails it, whatever failed: it may have tried nothing yet, or
# run the tests already, so it says neither.
SYSTEM_ERROR = (
    "try_as_ci: the try stopped on an error of the system, such as a program that could not"
    " start or a folder that could not be written or removed: "
)


def test_a_folder_that_cannot_be_made_is_said_to_be_the_system_s_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def full(**given: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(tempfile, "TemporaryDirectory", full)
    planted = Planted(tmp_path, planted_build())
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON
    assert said == SYSTEM_ERROR + "[Errno 28] No space left on device; tell the owner.\n"


@posix_only
def test_uv_s_message_is_given_where_it_refuses_the_build(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build(), sha256="0" * 64)
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON
    assert said.startswith(f"try_as_ci: uv did not install Python {VERSION}: ")
    # A refusal after the try's folder was made leaves none.
    assert not list(Path(tempfile.gettempdir()).glob("try-as-ci-*"))
    assert "0" * 64 in said and "\x1b" not in said


def test_the_branch_s_changes_are_read_from_where_it_left_the_remote_s_main(
    tmp_path: Path,
) -> None:
    root = repository(tmp_path / "repo")
    (root / "tests" / "test_old.py").write_text("x = 2\n", encoding="utf-8")
    assert git(root, "commit", "-q", "-am", "second").returncode == 0
    # The remote's main holds the branch's commit already, and the clone's own main does not.
    head = git(root, "rev-parse", "HEAD").stdout.decode().strip()
    assert git(root, "update-ref", "refs/remotes/origin/main", head).returncode == 0
    with pytest.raises(TryError) as raised:
        try_as_ci.changed_tests(root, os.environ)
    assert str(raised.value) == NO_CHANGE
    assert git(root, "update-ref", "-d", "refs/remotes/origin/main").returncode == 0
    assert try_as_ci.changed_tests(root, os.environ) == ["tests/test_old.py"]


def test_a_test_file_that_git_ignores_is_not_taken(tmp_path: Path) -> None:
    root = repository(tmp_path / "repo")
    (root / ".git" / "info" / "exclude").write_text("tests/test_ignored.py\n", encoding="utf-8")
    (root / "tests" / "test_ignored.py").write_text("x = 1\n", encoding="utf-8")
    (root / "tests" / "test_new.py").write_text("x = 1\n", encoding="utf-8")
    assert try_as_ci.changed_tests(root, os.environ) == ["tests/test_new.py"]


def test_git_s_variables_of_the_session_do_not_lead_the_reading_elsewhere(
    tmp_path: Path,
) -> None:
    root = repository(tmp_path / "repo")
    (root / "tests" / "test_new.py").write_text("x = 1\n", encoding="utf-8")
    environ = {**os.environ, "GIT_DIR": str(tmp_path / "elsewhere")}
    assert try_as_ci.changed_tests(root, environ) == ["tests/test_new.py"]


def test_the_command_line_gives_this_machine_s_system(monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[dict[str, object]] = []

    def run(tests: list[str], **rest: object) -> int:
        given.append(rest)
        return 0

    monkeypatch.setattr(try_as_ci, "run", run)
    assert try_as_ci.main([]) == 0
    assert given == [{"system": platform.system(), "machine": platform.machine()}]


def test_the_command_line_says_what_the_script_does(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as ended:
        try_as_ci.main(["--help"])
    assert ended.value.code == 0
    words = " ".join(capsys.readouterr().out.split())
    assert f"Try tests as CI's newest Python runs them, on Python {VERSION}." in words
    assert re.search(r"\btest files or ids; by default those changed\b", words), words


def test_a_test_file_whose_name_holds_a_space_stays_one_name(tmp_path: Path) -> None:
    root = repository(tmp_path / "repo")
    (root / "tests" / "test_b -p evil.py").write_text("x = 1\n", encoding="utf-8")
    assert try_as_ci.changed_tests(root, os.environ) == ["tests/test_b -p evil.py"]


def test_git_reads_the_given_environment(tmp_path: Path) -> None:
    root = repository(tmp_path / "repo")
    (root / "tests" / "test_new.py").write_text("x = 1\n", encoding="utf-8")
    home = tmp_path / "home"
    home.mkdir()
    (home / "ignored").write_text("tests/test_new.py\n", encoding="utf-8")
    (home / ".gitconfig").write_text(
        f"[core]\n\texcludesFile = {(home / 'ignored').as_posix()}\n", encoding="utf-8"
    )
    with pytest.raises(TryError):
        try_as_ci.changed_tests(root, {**os.environ, "HOME": str(home)})


MIB = 1024 * 1024


@posix_only
@pytest.mark.parametrize(
    ("limits", "set_to"),
    [
        ((8 * MIB, -1), [(3, (16 * MIB, -1))]),
        ((8 * MIB, 12 * MIB), [(3, (12 * MIB, 12 * MIB))]),
        ((8 * MIB, 64 * MIB), [(3, (16 * MIB, 64 * MIB))]),
        ((16 * MIB, -1), []),
        ((32 * MIB, -1), []),
        ((-1, -1), []),
    ],
    ids=["no hard limit", "a hard one below CI's", "a hard one above", "CI's", "more", "none"],
)
def test_the_stack_s_limit_is_raised_to_ci_s_and_no_further(
    monkeypatch: pytest.MonkeyPatch,
    limits: tuple[int, int],
    set_to: list[tuple[int, tuple[int, int]]],
) -> None:
    if sys.platform != "win32":
        import resource

        given: list[tuple[int, tuple[int, int]]] = []
        monkeypatch.setattr(resource, "getrlimit", lambda which: limits if which == 3 else (0, 0))
        monkeypatch.setattr(resource, "RLIMIT_STACK", 3)
        monkeypatch.setattr(resource, "RLIM_INFINITY", -1)
        monkeypatch.setattr(resource, "setrlimit", lambda which, to: given.append((which, to)))
        try_as_ci.raise_stack()
        assert given == set_to


def test_ci_s_stack_is_the_one_that_its_job_printed() -> None:
    """The job `python` printed `stack 16384 unlimited`, in kilobytes, on pull request 174."""
    assert try_as_ci.CI_STACK == 16384 * 1024


@posix_only
@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP", "SIGINT", "SIGQUIT"])
def test_a_try_that_is_stopped_ends_its_tests_and_leaves_no_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    import signal
    import threading
    import time

    number = getattr(signal, name)
    planted = Planted(tmp_path, planted_build())

    def own(number: int, frame: object) -> None:
        """A handler of the test's own, which the try must give back."""

    before = signal.signal(number, own)
    # A time that no other process of the machine sleeps for, by which to find the tests' own.
    sleep = str(600 + os.getpid() % 1000)

    def stop_when_the_tests_run() -> None:
        while not (planted.record.exists() and "stack " in planted.record.read_text("utf-8")):
            time.sleep(0.05)
        os.kill(os.getpid(), number)

    threading.Thread(target=stop_when_the_tests_run, daemon=True).start()
    started = time.monotonic()
    with pytest.raises(SystemExit) as ended:
        tried(planted, ["tests/test_a.py"], capsys, planted.environ(SLEEP=sleep))
    assert ended.value.code == 128 + number
    assert time.monotonic() - started < 30
    (folder,) = {line.removeprefix("folder ") for line in planted.lines() if "folder " in line}
    assert not Path(folder).exists()
    # The tests' process is gone, and so is the one that it started.
    left = subprocess.run(["pgrep", "-f", f"sleep {sleep}$"], capture_output=True, check=False)
    assert left.returncode == 1, left.stdout
    assert signal.getsignal(number) is own
    signal.signal(number, before)


# A process that the tests leave, which ends a moment after it is asked to, by writing the file
# that ENDED names.
TAKES_A_MOMENT = """  sh -c 'trap "sleep 1; echo ended > \\"\\$ENDED\\"; exit 0" TERM
    while :; do sleep 0.1; done' &
  sleep 0.5
  exit "${STATUS:-0}"
"""


@posix_only
def test_a_process_of_the_tests_that_takes_a_moment_to_end_is_let_end(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import time

    python = PLANTED_PYTHON.replace('  exit "${STATUS:-0}"\n', TAKES_A_MOMENT, 1)
    planted = Planted(tmp_path, planted_build(python))
    ended = tmp_path / "ended"
    started = time.monotonic()
    status, said = tried(planted, ["tests/test_a.py"], capsys, planted.environ(ENDED=str(ended)))
    assert status == 0, said
    # It was asked to end, not killed, and the try waited only while a process was left.
    assert ended.read_text("utf-8") == "ended\n"
    assert time.monotonic() - started < try_as_ci.GRACE


@posix_only
def test_tests_that_do_not_end_when_asked_are_killed_once_the_grace_is_over(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import signal
    import threading
    import time

    sleep = str(600 + os.getpid() % 1000)
    python = PLANTED_PYTHON.replace('[ -z "$SLEEP" ] ||', 'trap "" TERM; [ -z "$SLEEP" ] ||', 1)
    planted = Planted(tmp_path, planted_build(python))

    def stop_when_the_tests_run() -> None:
        while not (planted.record.exists() and "stack " in planted.record.read_text("utf-8")):
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGTERM)

    threading.Thread(target=stop_when_the_tests_run, daemon=True).start()
    started = time.monotonic()
    with pytest.raises(SystemExit) as ended:
        tried(planted, ["tests/test_a.py"], capsys, planted.environ(SLEEP=sleep))
    assert ended.value.code == 128 + signal.SIGTERM
    assert time.monotonic() - started < 2 * try_as_ci.GRACE + 10
    left = subprocess.run(["pgrep", "-f", f"sleep {sleep}$"], capture_output=True, check=False)
    assert left.returncode == 1, left.stdout


@posix_only
def test_a_second_signal_while_the_tests_end_still_ends_them(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import signal
    import threading
    import time

    sleep = str(600 + os.getpid() % 1000)
    python = PLANTED_PYTHON.replace('[ -z "$SLEEP" ] ||', 'trap "" TERM; [ -z "$SLEEP" ] ||', 1)
    planted = Planted(tmp_path, planted_build(python))

    def stop_twice() -> None:
        while not (planted.record.exists() and "stack " in planted.record.read_text("utf-8")):
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGINT)
        # A second Ctrl-C, while the tests are given their grace.
        time.sleep(1)
        os.kill(os.getpid(), signal.SIGINT)

    threading.Thread(target=stop_twice, daemon=True).start()
    with pytest.raises(SystemExit) as ended:
        tried(planted, ["tests/test_a.py"], capsys, planted.environ(SLEEP=sleep))
    assert ended.value.code == 128 + signal.SIGINT
    left = subprocess.run(["pgrep", "-f", f"sleep {sleep}$"], capture_output=True, check=False)
    assert left.returncode == 1, left.stdout


@posix_only
def test_a_second_signal_as_the_group_is_first_signalled_still_ends_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import signal

    # Windows, where mypy also reads this, has no groups of processes.
    if sys.platform == "win32":
        pytest.skip("Windows has no groups of processes")
    sleep = str(600 + os.getpid() % 1000)
    before = {number: signal.signal(number, try_as_ci.stopped) for number in try_as_ci.CAUGHT}
    process = subprocess.Popen(["sleep", sleep], start_new_session=True)
    real = os.killpg

    def killpg(group: int, number: int) -> None:
        # A second Ctrl-C comes just as the group is sent its signal to end.
        if number == signal.SIGTERM:
            os.kill(os.getpid(), signal.SIGINT)
        real(group, number)

    monkeypatch.setattr(os, "killpg", killpg)
    try:
        try:
            try_as_ci.ended(process)
        finally:
            for number, handler in before.items():
                signal.signal(number, handler)
        # Whether ended() ended it, read before this test ends it itself.
        ended_it = process.poll() is not None
        left = subprocess.run(["pgrep", "-f", f"sleep {sleep}$"], capture_output=True, check=False)
    finally:
        # A test that fails leaves no process for the next one to find.
        if process.poll() is None:
            process.kill()
            process.wait()
    assert ended_it
    assert left.returncode == 1, left.stdout


@posix_only
def test_a_process_that_the_tests_leave_is_ended_when_they_end(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    sleep = str(600 + os.getpid() % 1000)
    python = PLANTED_PYTHON.replace(
        '  exit "${STATUS:-0}"', f'  sleep {sleep} &\n  exit "${{STATUS:-0}}"'
    )
    planted = Planted(tmp_path, planted_build(python))
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == 0, said
    left = subprocess.run(["pgrep", "-f", f"sleep {sleep}$"], capture_output=True, check=False)
    assert left.returncode == 1, left.stdout


# --- The root's rules ---------------------------------------------------------------------

THE_TRY = (
    "Right before each push that holds a commit that changes a Python file, or a merge of `main`,"
    " run `python3 -I scripts/try_as_ci.py`: its pass is not the check before work is called"
    " complete, and the review's index says where it tried no newer Python (DR-396)."
)
ONLY_BY_ITS_SCRIPT = (
    "Install a development tool only from the lock, ShellCheck by `scripts/install_shellcheck.py`,"
    " the try's Python by `scripts/try_as_ci.py`: where the start hook's install or a script fails,"
    " stop and tell the owner rather than install another way."
)


@pytest.mark.parametrize("sentence", [THE_TRY, ONLY_BY_ITS_SCRIPT], ids=["the try", "its Python"])
def test_the_root_asks_for_the_try_and_gets_its_python_by_the_script_alone(sentence: str) -> None:
    """The script's refusal says the same, for an agent that reads it alone (DR-399)."""
    assert sentence in " ".join((ROOT / "CLAUDE.md").read_text(encoding="utf-8").split())
