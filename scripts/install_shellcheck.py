"""Install the ShellCheck that the check of the shell scripts runs, from its own release.

R327 and R329 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and
DR-331 give what it does. It names one release of ShellCheck and, for each system and machine
that it supports, the file of that release and its SHA-256, which the release itself gives
nowhere. It fetches the file for the system that it runs on, reads it whole and refuses it
unless its SHA-256 is the one named. Only then does it read the one member that holds the
binary, by its exact name and only as a regular file, and write it through a temporary file
in `.tools/`, renamed into place, so that a run that fails leaves no new or partial binary
there, and the one already there as it was. Windows on ARM takes the binary for Windows on
x86-64, which Windows 11 runs by emulation.

Run it with `python3 -I scripts/install_shellcheck.py`. `--from FOLDER` reads the release's
files from a folder in place of the release, and `--into FOLDER` writes the binary there in
place of `.tools/` at the repository's root. It uses the standard library only. Exit 0 when
it wrote the binary, and 1, naming what it refused, when it did not.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import os
import platform
import stat
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

# The release, which Renovate proposes a newer one of after its wait; the hashes below are
# written by hand for each release, since the release gives none (DR-331).
VERSION = "0.11.0"
RELEASE = f"https://github.com/koalaman/shellcheck/releases/download/v{VERSION}/"
ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
# How long fetching a file may take, in seconds, before the script gives up.
TIMEOUT = 60.0


class Release(NamedTuple):
    """A file of the release, its SHA-256 and the member of it that holds the binary."""

    name: str
    sha256: str
    member: str


TAR_MEMBER = f"shellcheck-v{VERSION}/shellcheck"
WINDOWS = Release(
    f"shellcheck-v{VERSION}.zip",
    "8a4e35ab0b331c85d73567b12f2a444df187f483e5079ceffa6bda1faa2e740e",
    "shellcheck.exe",
)
# Each system and machine, as `platform.system()` and `platform.machine()` name them, with
# the file of the release that holds its binary.
FILES: dict[tuple[str, str], Release] = {
    ("Linux", "x86_64"): Release(
        f"shellcheck-v{VERSION}.linux.x86_64.tar.xz",
        "8c3be12b05d5c177a04c29e3c78ce89ac86f1595681cab149b65b97c4e227198",
        TAR_MEMBER,
    ),
    ("Linux", "aarch64"): Release(
        f"shellcheck-v{VERSION}.linux.aarch64.tar.xz",
        "12b331c1d2db6b9eb13cfca64306b1b157a86eb69db83023e261eaa7e7c14588",
        TAR_MEMBER,
    ),
    ("Darwin", "x86_64"): Release(
        f"shellcheck-v{VERSION}.darwin.x86_64.tar.xz",
        "3c89db4edcab7cf1c27bff178882e0f6f27f7afdf54e859fa041fca10febe4c6",
        TAR_MEMBER,
    ),
    ("Darwin", "arm64"): Release(
        f"shellcheck-v{VERSION}.darwin.aarch64.tar.xz",
        "56affdd8de5527894dca6dc3d7e0a99a873b0f004d7aabc30ae407d3f48b0a79",
        TAR_MEMBER,
    ),
    ("Windows", "AMD64"): WINDOWS,
    ("Windows", "ARM64"): WINDOWS,
}
# What a member of each other kind is, by the type that tar gives it.
TAR_KINDS = {
    tarfile.SYMTYPE: "a symbolic link",
    tarfile.LNKTYPE: "a hard link",
    tarfile.DIRTYPE: "a folder",
}


class InstallError(Exception):
    """What the script refused, in words that name it."""


def binary(tools: Path, system: str) -> Path:
    """Where the script writes ShellCheck's binary for a system."""
    return tools / ("shellcheck.exe" if system == "Windows" else "shellcheck")


def tar_member(release: Release, data: bytes) -> bytes:
    """The bytes of the binary's member of a tar archive compressed with xz."""
    try:
        archive = tarfile.open(fileobj=io.BytesIO(data), mode="r:xz")
    except tarfile.CompressionError as error:
        raise InstallError(
            f"this Python cannot read xz, the compression of {release.name}: {error}"
        ) from error
    except tarfile.TarError as error:
        raise InstallError(f"{release.name} cannot be read as its archive: {error}") from error
    with archive:
        try:
            member = archive.getmember(release.member)
        except KeyError:
            raise InstallError(f"{release.name} holds no member {release.member}") from None
        extracted = archive.extractfile(member) if member.isreg() else None
        if extracted is None:
            kind = TAR_KINDS.get(member.type, "a special file")
            raise InstallError(
                f"{release.name} holds {release.member} as {kind}, not as a regular file"
            )
        return extracted.read()


def zip_kind(mode: int) -> str:
    """What a zip member is, by the file type in its mode, where it is not a regular file."""
    if stat.S_ISLNK(mode):
        return "a symbolic link"
    if stat.S_ISDIR(mode):
        return "a folder"
    return "a special file" if stat.S_IFMT(mode) else "a member with no file type"


def zip_member(release: Release, data: bytes) -> bytes:
    """The bytes of the binary's member of a zip archive."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as error:
        raise InstallError(f"{release.name} cannot be read as its archive: {error}") from error
    with archive:
        try:
            member = archive.getinfo(release.member)
        except KeyError:
            raise InstallError(f"{release.name} holds no member {release.member}") from None
        mode = member.external_attr >> 16
        if not stat.S_ISREG(mode):
            raise InstallError(
                f"{release.name} holds {release.member} as {zip_kind(mode)}, not as a regular file"
            )
        return archive.read(member)


def install(
    system: str,
    machine: str,
    fetch: Callable[[str], bytes],
    tools: Path,
    files: Mapping[tuple[str, str], Release] = FILES,
) -> Path:
    """Write ShellCheck's binary for a system and a machine into tools, from the file that
    fetch gives for its name, once its SHA-256 is the one named, and give its path. Raises
    InstallError, having written nothing, where it refuses the file or its member."""
    release = files.get((system, machine))
    if release is None:
        raise InstallError(
            f"ShellCheck {VERSION} has no file named here for {system!r} on {machine!r}"
        )
    try:
        data = fetch(release.name)
    except (OSError, http.client.HTTPException) as error:
        raise InstallError(f"could not fetch {release.name}: {error}") from error
    found = hashlib.sha256(data).hexdigest()
    if found != release.sha256:
        raise InstallError(f"{release.name} has the SHA-256 {found}, not {release.sha256}")
    reader = zip_member if release.name.endswith(".zip") else tar_member
    content = reader(release, data)
    target = binary(tools, system)
    try:
        tools.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=tools, prefix=f".{target.name}.")
    except OSError as error:
        raise InstallError(f"could not write into {tools}: {error.strerror or error}") from error
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(content)
        os.chmod(temporary, 0o755)
        os.replace(temporary, target)
    except OSError as error:
        Path(temporary).unlink(missing_ok=True)
        raise InstallError(f"could not write {target}: {error.strerror or error}") from error
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    return target


def fetch_from_release(name: str) -> bytes:
    """A file of the release, fetched from GitHub."""
    with urllib.request.urlopen(RELEASE + name, timeout=TIMEOUT) as response:
        data: bytes = response.read()
        return data


def fetch_from(folder: Path) -> Callable[[str], bytes]:
    """What reads each file of the release from a folder that holds them."""

    def fetch(name: str) -> bytes:
        return (folder / name).read_bytes()

    return fetch


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=f"Install ShellCheck {VERSION} from its release, pinned by its SHA-256."
    )
    parser.add_argument(
        "--from",
        dest="source",
        type=Path,
        help="a folder that holds the release's files, read in place of the release",
    )
    parser.add_argument(
        "--into",
        type=Path,
        default=TOOLS,
        help="the folder that the binary is written to, .tools at the root by default",
    )
    arguments = parser.parse_args(argv)
    fetch = fetch_from(arguments.source) if arguments.source else fetch_from_release
    system, machine = platform.system(), platform.machine()
    try:
        written = install(system, machine, fetch, arguments.into, FILES)
    except InstallError as error:
        print(f"install_shellcheck: {error}", file=sys.stderr)
        return 1
    print(f"install_shellcheck: wrote ShellCheck {VERSION} for {system} on {machine} to {written}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
