"""Try a change's tests as CI's job `python (3.x)` runs them, before a push.

R356 in `project-standards`, design decision 33 of `add-pr-cost-calculator`, DR-395 and DR-396
give what it does. CI's newest Python is in no virtual environment, is a newer release than a
session's, and has a larger stack than a session's machine: each has failed a run of CI after
every test had passed on the machine of the build. So the script has the lock's own uv install
the Python release that it names, from the file and SHA-256 that it names for each system, into
a new temporary folder that it removes when it ends, installs the lock into that Python itself,
raises the stack's limit to CI's, and runs the tests that it is given with that Python, in the
hard surroundings that `tests/conftest.py` gives every run.

Run it with `python3 -I scripts/try_as_ci.py [test files or ids ...]` in the repository. With
none, it takes the test files that the branch changes since it left `main`. It reaches the
network in two steps alone, uv's fetch and pip's install of the lock. It exits with pytest's
status; with 7 where it ran no test, and 8 where it could not get the Python, naming why.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple, NoReturn

ROOT = Path(__file__).resolve().parents[1]
LOCK = "requirements-dev.txt"
# The release that the script tries, and the build of python-build-standalone that holds it,
# which Renovate proposes a newer one of after its wait; the hashes below are written by hand
# for each build, from the maker's list and any other source that gives them (DR-395).
VERSION = "3.15.3"
BUILD = "20261215"
# The build whose hashes FILES gives, which a test holds to BUILD: Renovate's pull request moves
# BUILD alone, so it fails until this is moved, with the new build's hashes, by hand.
HASHED = "20261215"
# The maker's releases, which uv is given as its mirror: uv would otherwise fetch a file that its
# list names there from a mirror of uv's own maker's, at another host (DR-395).
MIRROR = "https://github.com/astral-sh/python-build-standalone/releases/download"
RELEASE = f"{MIRROR}/{BUILD}/"
# The status with which it ends where it ran no test, and where it could not get the Python,
# past pytest's own, which end at 5.
NO_TEST = 7
NO_PYTHON = 8
# The stack's soft limit of CI's runner, as the job `python` printed it on pull request 174, in
# bytes: the try raises a smaller one to it, and no further, so that a recursion that runs away
# still ends.
CI_STACK = 16384 * 1024
# How long a stopped try waits for its tests' processes to end before it kills them.
GRACE = 5
# The install of the lock, as CI's job gives it, with none of the person's settings of pip's and
# no cache, so that it writes only into its Python. uv marks its Python as managed by uv, which
# pip then refuses to change but with the last flag: that Python is the script's own, in a
# folder that nothing else uses, and it is gone when the script ends.
PIP = [
    "-m",
    "pip",
    "install",
    "--require-hashes",
    "--only-binary",
    ":all:",
    "-r",
    LOCK,
    "--isolated",
    "--no-cache-dir",
    "--break-system-packages",
]


class Build(NamedTuple):
    """A system's file of the build: the system as uv names it, the build's own name for it,
    and the file's SHA-256."""

    os: str
    arch: str
    libc: str
    target: str
    sha256: str


# Each system and machine, as `platform.system()` and `platform.machine()` name them.
FILES: dict[tuple[str, str], Build] = {
    ("Linux", "x86_64"): Build(
        "linux",
        "x86_64",
        "gnu",
        "x86_64-unknown-linux-gnu",
        "8b24d2ebd7326059c68fabc9101526523421fc54b3a56e89e77b113111677da5",
    ),
    ("Linux", "aarch64"): Build(
        "linux",
        "aarch64",
        "gnu",
        "aarch64-unknown-linux-gnu",
        "f3cc37a6c2bc9e6e7b1dbae6c4b831a9c40721e06030b8421d0dc1669057e46d",
    ),
    ("Darwin", "x86_64"): Build(
        "macos",
        "x86_64",
        "none",
        "x86_64-apple-darwin",
        "db6b7cd50c3ef04829f2d188d1ca78c4c3a5779f3dc9818229d83d08686ad198",
    ),
    ("Darwin", "arm64"): Build(
        "macos",
        "aarch64",
        "none",
        "aarch64-apple-darwin",
        "84b278fa787bc1df60ca98b94e717170ac663718e63e0babaa5777d152578646",
    ),
    ("Windows", "AMD64"): Build(
        "windows",
        "x86_64",
        "none",
        "x86_64-pc-windows-msvc",
        "54093039080d089b12c3f769ce81cbe7f5b1508de1b228acd9f336d5d41d01ae",
    ),
    ("Windows", "ARM64"): Build(
        "windows",
        "aarch64",
        "none",
        "aarch64-pc-windows-msvc",
        "a42d463c7183f29fcdcacae8ffec343afd54d2479e0e756e60dae9b54e223254",
    ),
}
NOT_ANOTHER_WAY = (
    "so no newer Python was tried, and CI's job python (3.x) is the only check of it. Get no"
    " Python and no uv another way, such as by `uv python install` or `pip install uv`: stop and"
    " tell the owner."
)


class TryError(Exception):
    """What stopped the try, in words that name it, with the status to end with."""

    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.status = status


def address(build: Build, release: str = RELEASE) -> str:  # pragma: no mutate - text alone
    """Where the release gives a system's file."""
    return f"{release}cpython-{VERSION}%2B{BUILD}-{build.target}-install_only_stripped.tar.gz"


def downloads(build: Build, url: str) -> bytes:
    """The list of one Python that uv is given in place of its own, in uv's form: uv refuses
    the file unless its SHA-256 is the one listed."""
    major, minor, patch = (int(part) for part in VERSION.split("."))
    entry = {
        "name": "cpython",
        "arch": {"family": build.arch, "variant": None},
        "os": build.os,
        "libc": build.libc,
        "major": major,
        "minor": minor,
        "patch": patch,
        "prerelease": "",
        "url": url,
        "sha256": build.sha256,
        "variant": None,
        "build": BUILD,
    }
    return json.dumps({f"cpython-{VERSION}-{build.os}-{build.arch}-{build.libc}": entry}).encode()


def locked_uv_version(lock: Path) -> str:
    """The version of uv that the lock pins."""
    found = re.search(rb"^uv==(\S+)", lock.read_bytes(), re.MULTILINE)
    if found is None:
        raise TryError(f"{lock.name} pins no uv, " + NOT_ANOTHER_WAY, NO_PYTHON)
    return found.group(1).decode()


def uv_program(environ: Mapping[str, str], root: Path, python: str | None = None) -> str:
    """The first uv of the lock's version beside the Python that runs the script, in the
    clone's virtual environment or on PATH: the lock installs it beside its Python, whether
    in CI's, with no virtual environment, or in the one that the README makes. The Python is
    the one that runs the try when it is called, not when the script was read."""
    wanted = locked_uv_version(root / LOCK)
    # Windows alone names the folder so, where no job of CI runs yet (B-027).
    programs = "Scripts" if sys.platform == "win32" else "bin"  # pragma: no mutate - Windows
    places = [
        str(Path(sys.executable if python is None else python).parent),
        str(root / ".venv" / programs),
    ]
    if "PATH" in environ:
        places.append(environ["PATH"])
    for place in places:
        found = shutil.which("uv", path=place)
        if found is not None:
            said = subprocess.run([found, "--version"], capture_output=True, text=True)
            if said.stdout.split()[1:2] == [wanted]:
                return found
    raise TryError(
        f"found no uv {wanted}, the lock's, beside this Python, in .venv or on PATH, "
        + NOT_ANOTHER_WAY,
        NO_PYTHON,
    )


def own_environment(environ: Mapping[str, str], **given: str) -> dict[str, str]:
    """The environment with none of uv's settings, which could name another source, and no
    folder of the person's own packages or Python's own, with what is given."""
    kept = {name: value for name, value in environ.items() if not name.startswith("UV_")}
    for name in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        kept.pop(name, None)
    return {**kept, "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1", **given}


def tests_environment(environ: Mapping[str, str], python: Path) -> dict[str, str]:
    """What pip and the tests run with: the try's own, with the folder of the try's Python
    first on PATH, so that a `python3` or `pytest` that a test starts by its name is the try's."""
    path = os.pathsep.join([str(python.parent), *filter(None, [environ.get("PATH")])])
    return own_environment(environ, PATH=path)


def uv_environment(
    environ: Mapping[str, str], folder: Path, mirror: str = MIRROR
) -> dict[str, str]:
    """What uv runs with: no setting of uv's or of a file of its, a cache and a folder of data,
    where it keeps what it knows of credentials, of the try's own, and no colour, so that its
    message reads in a log as it is written."""
    kept = own_environment(
        environ,
        UV_NO_CONFIG="1",
        UV_PYTHON_INSTALL_MIRROR=mirror,
        UV_CACHE_DIR=str(folder / "cache"),
        XDG_DATA_HOME=str(folder / "data"),
        NO_COLOR="1",
    )
    for name in ("FORCE_COLOR", "CLICOLOR_FORCE"):
        kept.pop(name, None)
    return kept


def uv_install(uv: str, listed: Path, folder: Path) -> list[str]:
    """uv's command that installs the listed Python into folder and writes nowhere else: no
    link in the person's folder of programs, and nothing in Windows's registry."""
    return [
        uv,
        "python",
        "install",
        VERSION,
        "--no-bin",
        "--no-registry",
        "--install-dir",
        str(folder),
        "--python-downloads-json-url",
        str(listed),
    ]


def changed_tests(root: Path, environ: Mapping[str, str]) -> list[str]:
    """The test files that the branch adds or changes since it left main, committed or not,
    by git with none of the session's variables of git's, which could name another index."""
    own = {name: value for name, value in environ.items() if not name.startswith("GIT_")}

    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, env=own)

    for ref in ("origin/main", "main"):
        found = git("merge-base", "HEAD", ref)
        if found.returncode == 0:
            base = found.stdout.strip()
            break
    else:
        raise TryError(
            "found no commit where the branch left main (a shallow clone, or no main): name"
            " the tests to try",
            NO_TEST,
        )
    # A pathspec of git's own form, which git reads as paths with no `--` before it, and names
    # ended by a null, so that a name with a space in it stays one name.
    pattern = ":(glob)tests/test_*.py"
    changed = git("diff", "-z", "--name-only", "--diff-filter=d", base, pattern)
    new = git("ls-files", "-z", "--others", "--exclude-standard", pattern)
    tests = sorted({*changed.stdout.split("\0"), *new.stdout.split("\0")} - {""})
    if not tests:
        raise TryError(
            "the branch changes no test file since it left main: name the tests to try",
            NO_TEST,
        )
    return tests


def raise_stack() -> None:
    """Raise the stack's soft limit of the process that runs the tests to CI's, as far as the
    hard one allows, in that process before it starts pytest: CI's runner gives a larger one
    than a session's machine, and Python 3.15 reads data that nests deeper with it. A larger
    or no limit stays. Windows sets a program's stack when it is built."""
    # mypy, reading the code as on Windows, has no `resource` but under this test, and Windows
    # alone takes the other way, where no job of CI runs yet (B-027).
    if sys.platform != "win32":  # pragma: no mutate - Windows # pragma: no branch - Windows
        import resource

        soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
        wanted = CI_STACK if hard == resource.RLIM_INFINITY else min(hard, CI_STACK)
        if soft != resource.RLIM_INFINITY and soft < wanted:
            resource.setrlimit(resource.RLIMIT_STACK, (wanted, hard))


# What the process that runs the tests does first: Windows alone starts no function in it (B-027).
BEFORE_PYTEST = None if sys.platform == "win32" else raise_stack


def python_in(folder: Path, build: Build) -> Path:
    """The Python that uv installed into folder for a system's build."""
    name = "python.exe" if build.os == "windows" else f"bin/python{VERSION.rsplit('.', 1)[0]}"
    found = sorted(folder.glob(f"cpython-{VERSION}-*/{name}"))
    if not found:
        raise TryError(
            f"uv installed no Python {VERSION} into its folder, " + NOT_ANOTHER_WAY, NO_PYTHON
        )
    return found[0]


def run(
    tests: Sequence[str],
    *,
    system: str,
    machine: str,
    files: Mapping[tuple[str, str], Build] = FILES,
    mirror: str = MIRROR,
    environ: Mapping[str, str] = os.environ,
    root: Path = ROOT,
) -> int:
    """Try the tests as CI's newest Python runs them, and give the status to end with. A try
    that is stopped by a signal that a program can catch, as a command's time limit or a closed
    terminal stops it, ends every process that its tests started and removes its folder before
    it ends."""
    before = {number: signal.signal(number, stopped) for number in CAUGHT}
    try:
        return tried(
            tests,
            system=system,
            machine=machine,
            files=files,
            mirror=mirror,
            environ=environ,
            root=root,
        )
    finally:
        for number, handler in before.items():
            signal.signal(number, handler)


# The signals that stop a try beside SIGTERM and SIGINT, which Windows alone lacks (B-027).
STOPS_BEYOND_WINDOWS: list[signal.Signals] = []
if sys.platform != "win32":  # pragma: no branch - Windows
    STOPS_BEYOND_WINDOWS += [signal.SIGHUP, signal.SIGQUIT]
CAUGHT = [signal.SIGTERM, signal.SIGINT, *STOPS_BEYOND_WINDOWS]


def stopped(number: int, frame: object) -> NoReturn:
    """End the try as a shell gives a process that the signal stopped."""
    raise SystemExit(128 + number)


def tests_run(command: Sequence[str], root: Path, environ: Mapping[str, str]) -> int:
    """pytest's status, from a process group of its own, which ends with every process that it
    holds whether pytest ended, failed or the try was stopped."""
    process = subprocess.Popen(
        command, cwd=root, env=environ, preexec_fn=BEFORE_PYTEST, start_new_session=True
    )
    try:
        return process.wait()
    finally:
        ended(process)


def ended(process: subprocess.Popen[bytes]) -> None:
    """End each process left in the group: a signal to end, and after GRACE seconds one that
    no process can catch. A group that pytest left empty gets neither."""
    # Windows alone has no groups of processes, where no job of CI runs yet (B-027).
    if sys.platform == "win32":  # pragma: no mutate - Windows # pragma: no branch - Windows
        process.kill()  # pragma: no cover - Windows
    else:
        # A second signal to stop, as a second Ctrl-C, waits until the group has ended.
        held = {number: signal.signal(number, signal.SIG_IGN) for number in CAUGHT}
        try:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                process.wait()
                return
            with contextlib.suppress(subprocess.TimeoutExpired):
                process.wait(GRACE)
            deadline = time.monotonic() + GRACE
            while group_left(process.pid):
                # `>` waits no longer that counts, and a longer pause only ends the try later.
                if time.monotonic() >= deadline:  # pragma: no mutate - `>` waits no longer
                    break
                time.sleep(0.05)  # pragma: no mutate - a longer pause only ends the try later
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
        finally:
            for number, handler in held.items():
                signal.signal(number, handler)
    process.wait()


def group_left(group: int) -> bool:
    """Whether a process of the group is still there."""
    # Windows alone has no groups of processes, where no job of CI runs yet (B-027).
    if sys.platform != "win32":  # pragma: no mutate - Windows # pragma: no branch - Windows
        try:
            os.killpg(group, 0)
        except ProcessLookupError:
            return False
    return True


def tried(
    tests: Sequence[str],
    *,
    system: str,
    machine: str,
    files: Mapping[tuple[str, str], Build],
    mirror: str,
    environ: Mapping[str, str],
    root: Path,
) -> int:
    """The try itself, and the status to end with."""
    try:
        named = list(tests) or changed_tests(root, environ)
        build = files.get((system, machine))
        if build is None:
            raise TryError(
                f"the script names no file of Python {VERSION} for {system!r} on {machine!r}, "
                + NOT_ANOTHER_WAY,
                NO_PYTHON,
            )
        uv = uv_program(environ, root)
        with tempfile.TemporaryDirectory(prefix="try-as-ci-") as own:
            folder = Path(own)
            listed = folder / "pythons.json"  # pragma: no mutate - a name that uv alone reads
            listed.write_bytes(downloads(build, address(build)))
            installed = subprocess.run(
                uv_install(uv, listed, folder / "python"),
                env=uv_environment(environ, folder, mirror),
                capture_output=True,
                text=True,
            )
            if installed.returncode != 0:
                raise TryError(
                    f"uv did not install Python {VERSION}: {installed.stderr.strip()}\n"
                    + NOT_ANOTHER_WAY,
                    NO_PYTHON,
                )
            python = python_in(folder / "python", build)
            tests_env = tests_environment(environ, python)
            if subprocess.run([str(python), *PIP], cwd=root, env=tests_env).returncode:
                raise TryError(f"could not install {LOCK} into it, " + NOT_ANOTHER_WAY, NO_PYTHON)
            command = [str(python), "-m", "pytest", "-p", "no:cacheprovider", *named]
            status = tests_run(command, root, tests_env)
    except TryError as error:
        print(f"try_as_ci: {error}", file=sys.stderr)
        return error.status
    except (OSError, subprocess.SubprocessError) as error:
        # It may have tried nothing yet, or run the tests already, so it says neither.
        print(
            "try_as_ci: the try stopped on an error of the system, such as a program that could"
            " not start or a folder that could not be written or removed:"
            f" {error}; tell the owner.",
            file=sys.stderr,
        )
        return NO_PYTHON
    print(
        f"try_as_ci: ran pytest with {' '.join(named)} on Python {VERSION}, the release that"
        " this script pins, with no virtual environment and the stack's limit raised to CI's;"
        " CI's job python (3.x) may run a newer one, and runs every test."
    )
    return status


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=f"Try tests as CI's newest Python runs them, on Python {VERSION}."
    )
    parser.add_argument("tests", nargs="*", help="test files or ids; by default those changed")
    arguments = parser.parse_args(argv)
    return run(arguments.tests, system=platform.system(), machine=platform.machine())


if __name__ == "__main__":
    sys.exit(main())
