"""A change's tests are tried as CI's newest Python runs them, before a push.

R356 and R357 in `project-standards`, design decision 33 of `add-pr-cost-calculator`, and DR-395,
DR-396, DR-397 and DR-399 give what these tests hold. `scripts/try_as_ci.py` has the lock's uv
install the Python that it names, from the file and SHA-256 that it names for each system, into a
temporary folder of its own, installs the lock into that Python, raises the stack's limit and runs
the tests that it is given. The tests give it a planted build, a folder whose `python` records how
it was started, in place of the maker's release, and the real uv of the lock, so that it is tested
whole with no network.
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
from collections.abc import Mapping
from pathlib import Path

import pytest
import try_as_ci
from test_conventions import git
from test_repository import ROOT, renovate
from try_as_ci import FILES, NO_PYTHON, NO_TEST, NOT_ANOTHER_WAY, PIP, VERSION, Build, TryError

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
  [ -z "$SLEEP" ] || exec sleep "$SLEEP"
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
        self.folder.mkdir()
        system, machine = platform.system(), platform.machine()
        build = FILES.get((system, machine), FILES[("Linux", "x86_64")])
        self.build = build._replace(sha256=sha256 or hashlib.sha256(archive).hexdigest())
        self.files = {(system, machine): self.build}
        name = try_as_ci.address(self.build, release="").replace("%2B", "+")
        (self.folder / name).write_bytes(archive)
        self.release = self.folder.as_uri() + "/"
        self.record = folder / "record.txt"
        self.home = folder / "home"
        self.home.mkdir()

    def environ(self, **given: str) -> dict[str, str]:
        return {
            **os.environ,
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
        release=planted.release,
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
    assert commands == [" ".join(PIP), "-m pytest tests/test_a.py tests/test_b.py::one"]
    last = said.strip().splitlines()[-1]
    assert f"Python {VERSION}" in last and "the release that this script pins" in last
    assert "tests/test_a.py tests/test_b.py::one" in last
    assert "CI's job python (3.x) may run a newer one, and runs every test" in last


@posix_only
@pytest.mark.parametrize("status", [1, 2, 5])
def test_the_try_ends_with_pytest_s_status(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], status: int
) -> None:
    planted = Planted(tmp_path, planted_build())
    ended, said = tried(planted, ["tests/test_a.py"], capsys, planted.environ(STATUS=str(status)))
    assert ended == status, said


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
    # uv writes no link to it in the person's own folders, which it does unless told not to.
    assert not (planted.home / "bin").exists()
    assert not (planted.home / ".local").exists()


@posix_only
def test_the_tests_run_with_the_stack_s_limit_raised_as_far_as_it_goes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # mypy reads the module as Windows lacks it, which the mark above keeps this test from.
    if sys.platform != "win32":
        import resource

        planted = Planted(tmp_path, planted_build())
        status, said = tried(planted, ["tests/test_a.py"], capsys)
        assert status == 0, said
        hard = resource.getrlimit(resource.RLIMIT_STACK)[1]
        (stack,) = [line.removeprefix("stack ") for line in planted.lines() if "stack " in line]
        assert stack == ("unlimited" if hard == resource.RLIM_INFINITY else str(hard // 1024))


@posix_only
def test_a_build_whose_hash_differs_is_refused_and_no_test_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build(), sha256="0" * 64)
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON, said
    assert not planted.record.exists()
    assert "no newer Python was tried" in said
    assert "Get no Python another way" in said and "stop and tell the owner" in said


@posix_only
def test_a_build_that_is_not_there_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build())
    for file in planted.folder.iterdir():
        file.unlink()
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON, said
    assert not planted.record.exists()


@posix_only
def test_a_lock_that_will_not_install_stops_the_try(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    python = PLANTED_PYTHON.replace("exit 0\n", 'case $* in *" pip "*) exit 1;; esac\nexit 0\n')
    planted = Planted(tmp_path, planted_build(python))
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON, said
    assert not any(line.startswith("-m pytest") for line in planted.lines())
    assert "could not install" in said and "no newer Python was tried" in said


def test_a_system_that_the_script_names_no_file_for_is_refused(
    capsys: pytest.CaptureFixture[str],
) -> None:
    status = try_as_ci.run(["tests/test_a.py"], system="Plan9", machine="mips", root=ROOT)
    assert status == NO_PYTHON
    said = capsys.readouterr().err
    assert "'Plan9' on 'mips'" in said and "no newer Python was tried" in said


def test_a_uv_that_is_not_the_lock_s_is_not_used(tmp_path: Path) -> None:
    lock = tmp_path / "requirements-dev.txt"
    lock.write_text("uv==0.0.1 \\\n    --hash=sha256:00\n", encoding="utf-8")
    with pytest.raises(TryError) as raised:
        try_as_ci.uv_program(os.environ, lock)
    assert str(raised.value) == "found no uv 0.0.1, the lock's, on PATH, " + NOT_ANOTHER_WAY
    assert raised.value.status == NO_PYTHON


def test_a_lock_that_pins_no_uv_is_named(tmp_path: Path) -> None:
    lock = tmp_path / "requirements-dev.txt"
    lock.write_text("pytest==9.2.0\n", encoding="utf-8")
    with pytest.raises(TryError) as raised:
        try_as_ci.uv_program(os.environ, lock)
    assert str(raised.value) == "requirements-dev.txt pins no uv, " + NOT_ANOTHER_WAY
    assert raised.value.status == NO_PYTHON


def test_the_lock_s_uv_is_found() -> None:
    found = try_as_ci.uv_program(os.environ, ROOT / "requirements-dev.txt")
    said = subprocess.run([found, "--version"], capture_output=True, text=True, check=True)
    assert said.stdout.split()[1] == try_as_ci.locked_uv_version(ROOT / "requirements-dev.txt")


def test_no_setting_of_uv_s_or_folder_of_the_person_s_packages_reaches_the_try() -> None:
    environ = {
        "UV_PYTHON_INSTALL_MIRROR": "https://elsewhere.example/",
        "UV_CONFIG_FILE": "/elsewhere/uv.toml",
        "PYTHONPATH": "/elsewhere",
        "PATH": "/bin",
    }
    given = try_as_ci.own_environment(environ, UV_NO_CONFIG="1")
    assert given == {"PATH": "/bin", "PYTHONNOUSERSITE": "1", "UV_NO_CONFIG": "1"}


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


def test_each_file_comes_from_the_maker_s_release_on_github() -> None:
    for build in FILES.values():
        assert try_as_ci.address(build).startswith(
            "https://github.com/astral-sh/python-build-standalone/releases/download/"
            f"{try_as_ci.BUILD}/cpython-{VERSION}%2B{try_as_ci.BUILD}-"
        ), build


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
    assert PIP[:3] == ["-m", "pip", "install"]
    assert "--require-hashes" in PIP
    assert PIP[PIP.index("--only-binary") + 1] == ":all:"
    assert PIP[PIP.index("-r") + 1] == "requirements-dev.txt"
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    ci = "python -m pip install --require-hashes --only-binary :all: -r requirements-dev.txt"
    assert ci in workflow
    assert " ".join(PIP).startswith(ci.removeprefix("python "))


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


def test_where_no_uv_is_on_path_none_is_used(tmp_path: Path) -> None:
    with pytest.raises(TryError, match="found no uv") as raised:
        try_as_ci.uv_program({"PATH": str(tmp_path)}, ROOT / "requirements-dev.txt")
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
def test_the_stack_s_soft_limit_is_raised_to_its_hard_one() -> None:
    code = (
        "import resource, try_as_ci\n"
        "hard = resource.getrlimit(resource.RLIMIT_STACK)[1]\n"
        "resource.setrlimit(resource.RLIMIT_STACK, (min(hard, 8388608), hard))\n"
        "try_as_ci.raise_stack()\n"
        "print(resource.getrlimit(resource.RLIMIT_STACK) == (hard, hard))\n"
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
    minutes = ci_jobs()["python"].get("timeout-minutes")
    assert isinstance(minutes, int) and isinstance(seconds, int)
    # The stack is printed with time to spare before the job ends.
    assert 0 < seconds * 2 <= minutes * 60


def test_the_python_jobs_print_the_stack_s_limit_before_the_tests() -> None:
    steps = ci_jobs()["python"]["steps"]
    assert isinstance(steps, list)
    runs = [step.get("run", "") for step in steps]
    printed = runs.index('echo "stack $(ulimit -S -s) $(ulimit -H -s)"')
    tests = next(index for index, run in enumerate(runs) if "-m pytest" in run)
    assert printed < tests


def test_a_test_that_runs_too_long_names_itself_while_it_runs(tmp_path: Path) -> None:
    (tmp_path / "test_slow.py").write_text(
        "import time\n\ndef test_that_sleeps():\n    time.sleep(3)\n", encoding="utf-8"
    )
    said = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-o", "faulthandler_timeout=1"]
        + ["test_slow.py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert "Timeout" in said.stderr and "test_that_sleeps" in said.stderr, said.stderr


# --- What each program is given ------------------------------------------------------------


def test_uv_s_environment_is_the_same_where_nothing_asks_for_colour() -> None:
    assert try_as_ci.uv_environment({"PATH": "/bin"}, Path("cache"))["NO_COLOR"] == "1"


def test_uv_runs_with_no_setting_of_its_own_a_cache_of_the_try_s_and_no_colour() -> None:
    environ = {"PATH": "/bin", "FORCE_COLOR": "1", "CLICOLOR_FORCE": "1", "UV_CACHE_DIR": "/c"}
    assert try_as_ci.uv_environment(environ, Path("cache")) == {
        "PATH": "/bin",
        "PYTHONNOUSERSITE": "1",
        "UV_NO_CONFIG": "1",
        "UV_CACHE_DIR": "cache",
        "NO_COLOR": "1",
    }


@posix_only
def test_each_program_is_started_as_the_try_needs_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    planted = Planted(tmp_path, planted_build())
    started: list[tuple[list[str], dict[str, object]]] = []
    real = subprocess.run

    def run(command: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        started.append((command, options))
        return real(command, **options)  # type: ignore[call-overload, no-any-return]

    monkeypatch.setattr(subprocess, "run", run)
    environ = planted.environ()
    status, said = tried(planted, ["tests/test_a.py"], capsys, environ)
    assert status == 0, said
    (_, version), (install, uv), (pip, pip_options), (pytest_, pytest_options) = started
    folder = Path(install[install.index("--install-dir") + 1]).parent
    assert folder.name.startswith("try-as-ci-")
    assert uv == {
        "env": try_as_ci.uv_environment(environ, folder / "cache"),
        "capture_output": True,
        "text": True,
    }
    assert version == {"capture_output": True, "text": True}
    assert pip == [pip[0], *PIP]
    assert pip_options == {"cwd": ROOT, "env": try_as_ci.own_environment(environ)}
    assert pytest_[1:] == ["-m", "pytest", "tests/test_a.py"]
    assert pytest_options == {
        "cwd": ROOT,
        "env": try_as_ci.own_environment(environ),
        "preexec_fn": try_as_ci.raise_stack,
    }
    # uv's message reads in a log as it is written.
    assert "\x1b" not in said


@posix_only
def test_uv_s_message_is_given_where_it_refuses_the_build(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = Planted(tmp_path, planted_build(), sha256="0" * 64)
    status, said = tried(planted, ["tests/test_a.py"], capsys)
    assert status == NO_PYTHON
    assert said.startswith(f"try_as_ci: uv did not install Python {VERSION}: ")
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


@posix_only
def test_the_stack_s_limit_is_set_to_its_hard_one(monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform != "win32":
        import resource

        set_to: list[tuple[int, tuple[int, int]]] = []
        monkeypatch.setattr(resource, "getrlimit", lambda which: (8, 64) if which == 3 else (0, 0))
        monkeypatch.setattr(resource, "RLIMIT_STACK", 3)
        monkeypatch.setattr(resource, "setrlimit", lambda which, to: set_to.append((which, to)))
        try_as_ci.raise_stack()
        assert set_to == [(3, (64, 64))]


@posix_only
def test_a_try_that_is_stopped_ends_its_tests_and_leaves_no_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    import signal
    import threading
    import time

    planted = Planted(tmp_path, planted_build())
    before = signal.getsignal(signal.SIGTERM)

    def stop_when_the_tests_run() -> None:
        while not (planted.record.exists() and "stack " in planted.record.read_text("utf-8")):
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGTERM)

    threading.Thread(target=stop_when_the_tests_run, daemon=True).start()
    started = time.monotonic()
    with pytest.raises(SystemExit) as ended:
        tried(planted, ["tests/test_a.py"], capsys, planted.environ(SLEEP="60"))
    assert ended.value.code == 128 + signal.SIGTERM
    assert time.monotonic() - started < 30
    (folder,) = {line.removeprefix("folder ") for line in planted.lines() if "folder " in line}
    assert not Path(folder).exists()
    # The tests' process is gone too.
    assert subprocess.run(["pgrep", "-f", "exec sleep 60|^sleep 60$"], check=False).returncode
    assert signal.getsignal(signal.SIGTERM) == before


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
