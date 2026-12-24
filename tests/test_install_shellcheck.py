"""ShellCheck is installed from its own release, pinned by each system's hash.

R329 in `project-standards`, design decision 27 of `add-pr-cost-calculator` and DR-331 give
what these tests hold. `scripts/install_shellcheck.py` names one release and, for each
supported system and machine, its file and SHA-256; it refuses a file whose hash differs,
reads only the binary's member, by its exact name and as a regular file, and writes it to
`.tools/` alone. The tests give it planted archives in place of the release, so that it is
tested whole with no network, and read Renovate's rule that proposes its newer releases.
"""

from __future__ import annotations

import hashlib
import http.client
import io
import os
import platform
import re
import stat
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from collections.abc import Callable, Mapping
from pathlib import Path

import install_shellcheck
import pytest
from install_shellcheck import FILES, TAR_MEMBER, VERSION, InstallError, Release, install
from test_conventions import git
from test_repository import ROOT, renovate

BINARY = b"#!/bin/sh\necho planted shellcheck\n"
# The systems and machines that the script supports, as `platform.system()` and
# `platform.machine()` give them: Linux, macOS and Windows on x86-64 and on ARM (R329).
SUPPORTED = {
    ("Linux", "x86_64"),
    ("Linux", "aarch64"),
    ("Darwin", "x86_64"),
    ("Darwin", "arm64"),
    ("Windows", "AMD64"),
    ("Windows", "ARM64"),
}
SHA256 = re.compile(r"[0-9a-f]{64}")


def tar_xz(*members: tarfile.TarInfo | tuple[str, bytes]) -> bytes:
    """A tar archive compressed with xz that holds these members: a name and its bytes as a
    regular file, or a member as it is given."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:xz") as archive:
        for member in members:
            if isinstance(member, tarfile.TarInfo):
                archive.addfile(member)
            else:
                name, data = member
                info = tarfile.TarInfo(name)
                info.size, info.mode = len(data), 0o755
                archive.addfile(info, io.BytesIO(data))
    return out.getvalue()


def special(name: str, kind: bytes, target: str = "") -> tarfile.TarInfo:
    """A tar member of a kind other than a regular file, such as a link or a folder."""
    info = tarfile.TarInfo(name)
    info.type, info.linkname = kind, target
    return info


def a_zip(*members: tuple[str, bytes, int]) -> bytes:
    """A zip archive that holds these members, each with its name, its bytes and its mode."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data, mode in members:
            info = zipfile.ZipInfo(name)
            info.external_attr = mode << 16
            archive.writestr(info, data)
    return out.getvalue()


def table(
    name: str, data: bytes, member: str, at: tuple[str, str] = ("Linux", "x86_64")
) -> dict[tuple[str, str], Release]:
    """A planted table that names one file, for the system and machine `at`, with the hash of
    its bytes."""
    return {at: Release(name, hashlib.sha256(data).hexdigest(), member)}


def fetcher(files: Mapping[str, bytes]) -> Callable[[str], bytes]:
    def fetch(name: str) -> bytes:
        return files[name]

    return fetch


def everything_in(folder: Path) -> list[str]:
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*"))


# --- The real table ----------------------------------------------------------------------


def table_problems(files: Mapping[tuple[str, str], Release]) -> list[str]:
    """Each supported system and machine that the table gives no file and hash for, and each
    file that is not of the named release or whose hash is not a SHA-256."""
    problems = [
        f"no file and hash for {system} on {machine}"
        for system, machine in sorted(SUPPORTED - set(files))
    ]
    for (system, machine), each in sorted(files.items()):
        if not each.name.startswith(f"shellcheck-v{VERSION}."):
            problems.append(f"{system} on {machine}: {each.name} is no file of {VERSION}")
        if not SHA256.fullmatch(each.sha256):
            problems.append(f"{system} on {machine}: {each.sha256!r} is no SHA-256")
    return problems


def test_each_supported_system_has_a_file_of_the_release_and_its_hash() -> None:
    assert table_problems(FILES) == []


def test_a_system_with_no_file_or_hash_is_named() -> None:
    planted = {key: each for key, each in FILES.items() if key != ("Darwin", "arm64")}
    planted[("Linux", "aarch64")] = planted[("Linux", "aarch64")]._replace(sha256="12b3")
    planted[("Linux", "x86_64")] = planted[("Linux", "x86_64")]._replace(name="other.tar.xz")
    assert table_problems(planted) == [
        "no file and hash for Darwin on arm64",
        "Linux on aarch64: '12b3' is no SHA-256",
        f"Linux on x86_64: other.tar.xz is no file of {VERSION}",
    ]


def test_windows_on_arm_takes_the_binary_for_windows_on_x86_64() -> None:
    assert FILES[("Windows", "ARM64")] == FILES[("Windows", "AMD64")]
    assert FILES[("Windows", "AMD64")].member == "shellcheck.exe"


def test_the_release_is_the_one_that_the_version_names() -> None:
    assert install_shellcheck.RELEASE == (
        f"https://github.com/koalaman/shellcheck/releases/download/v{VERSION}/"
    )


# --- The install ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "archive", "member"),
    [
        ("planted.tar.xz", tar_xz((TAR_MEMBER, BINARY)), TAR_MEMBER),
        ("planted.zip", a_zip(("shellcheck.exe", BINARY, stat.S_IFREG | 0o755)), "shellcheck.exe"),
    ],
)
def test_a_good_archive_writes_the_binary_alone_and_executable(
    tmp_path: Path, name: str, archive: bytes, member: str
) -> None:
    tools = tmp_path / ".tools"
    system = "Windows" if name.endswith(".zip") else "Linux"
    planted = table(name, archive, member, (system, "x86_64"))
    written = install(system, "x86_64", fetcher({name: archive}), tools, planted)
    expected = "shellcheck.exe" if system == "Windows" else "shellcheck"
    assert written == tools / expected
    assert everything_in(tools) == [expected]
    assert written.read_bytes() == BINARY
    assert written.stat().st_mode & 0o111 == 0o111


def test_a_binary_already_there_is_replaced(tmp_path: Path) -> None:
    tools = tmp_path / ".tools"
    tools.mkdir()
    (tools / "shellcheck").write_bytes(b"an older binary")
    archive = tar_xz((TAR_MEMBER, BINARY))
    install(
        "Linux",
        "x86_64",
        fetcher({"a.tar.xz": archive}),
        tools,
        table("a.tar.xz", archive, TAR_MEMBER),
    )
    assert (tools / "shellcheck").read_bytes() == BINARY
    assert everything_in(tools) == ["shellcheck"]


def test_the_binary_s_folder_is_made_with_each_folder_above_it(tmp_path: Path) -> None:
    tools = tmp_path / "not there yet" / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))
    written = install(
        "Linux",
        "x86_64",
        fetcher({"a.tar.xz": archive}),
        tools,
        table("a.tar.xz", archive, TAR_MEMBER),
    )
    assert written == tools / "shellcheck"
    assert written.read_bytes() == BINARY


def test_the_binary_is_written_beside_its_place_and_moved_there_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The move stays within one folder, so that it is one step and no reader finds a part of
    the binary, and a file that a killed run leaves there has a name that says whose it is."""
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))
    moves: list[tuple[Path, bytes, Path]] = []
    move = os.replace

    def replace(source: str, target: Path) -> None:
        moves.append((Path(source), Path(source).read_bytes(), target))
        move(source, target)

    monkeypatch.setattr(os, "replace", replace)
    written = install(
        "Linux",
        "x86_64",
        fetcher({"a.tar.xz": archive}),
        tools,
        table("a.tar.xz", archive, TAR_MEMBER),
    )
    [(source, held, target)] = moves
    assert (source.parent, held, target) == (tools, BINARY, written)
    assert source.name.startswith(".shellcheck.")


def test_a_file_whose_hash_differs_is_refused_and_nothing_written(tmp_path: Path) -> None:
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))
    named = "0" * 64
    planted = {("Linux", "x86_64"): Release("planted.tar.xz", named, TAR_MEMBER)}
    with pytest.raises(InstallError) as refused:
        install("Linux", "x86_64", fetcher({"planted.tar.xz": archive}), tools, planted)
    found = hashlib.sha256(archive).hexdigest()
    assert str(refused.value) == f"planted.tar.xz has the SHA-256 {found}, not {named}"
    assert not tools.exists()


@pytest.mark.parametrize("name", ["planted.tar.xz", "planted.zip"])
def test_a_file_whose_hash_differs_is_refused_before_it_is_read_as_an_archive(
    tmp_path: Path, name: str
) -> None:
    """A file that no reader of archives could take, with a hash that differs, is refused for
    its hash: the hash is checked first, so a file not known to be the release's reaches no
    reader of archives (R329, T335)."""
    tools = tmp_path / ".tools"
    data = b"neither tar nor zip"
    named = "0" * 64
    planted = {("Linux", "x86_64"): Release(name, named, TAR_MEMBER)}
    with pytest.raises(InstallError) as refused:
        install("Linux", "x86_64", fetcher({name: data}), tools, planted)
    found = hashlib.sha256(data).hexdigest()
    assert str(refused.value) == f"{name} has the SHA-256 {found}, not {named}"
    assert not tools.exists()


@pytest.mark.parametrize(
    ("name", "archive"),
    [
        ("planted.tar.xz", tar_xz((f"./{TAR_MEMBER}", BINARY), ("shellcheck", BINARY))),
        ("planted.tar.xz", tar_xz((f"{TAR_MEMBER}.exe", BINARY), (f"{TAR_MEMBER}/x", BINARY))),
        ("planted.zip", a_zip(("SHELLCHECK.EXE", BINARY, stat.S_IFREG | 0o755))),
        ("planted.zip", a_zip(("bin/shellcheck.exe", BINARY, stat.S_IFREG | 0o755))),
    ],
)
def test_an_archive_with_no_member_by_the_exact_name_is_refused(
    tmp_path: Path, name: str, archive: bytes
) -> None:
    tools = tmp_path / ".tools"
    member = "shellcheck.exe" if name.endswith(".zip") else TAR_MEMBER
    with pytest.raises(InstallError) as refused:
        install("Linux", "x86_64", fetcher({name: archive}), tools, table(name, archive, member))
    assert str(refused.value) == f"{name} holds no member {member}"
    assert everything_in(tmp_path) == []


@pytest.mark.parametrize(
    ("member", "kind"),
    [
        (special(TAR_MEMBER, tarfile.SYMTYPE, "../../outside"), "a symbolic link"),
        (special(TAR_MEMBER, tarfile.LNKTYPE, "shellcheck-v0.11.0/README.txt"), "a hard link"),
        (special(TAR_MEMBER, tarfile.DIRTYPE), "a folder"),
        (special(TAR_MEMBER, tarfile.FIFOTYPE), "a special file"),
    ],
)
def test_a_tar_whose_binary_is_not_a_regular_file_is_refused(
    tmp_path: Path, member: tarfile.TarInfo, kind: str
) -> None:
    folder = tmp_path / "clone"
    folder.mkdir()
    tools = folder / ".tools"
    archive = tar_xz(("shellcheck-v0.11.0/README.txt", b"read me\n"), member)
    with pytest.raises(InstallError) as refused:
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert str(refused.value) == f"a.tar.xz holds {TAR_MEMBER} as {kind}, not as a regular file"
    assert everything_in(tmp_path) == ["clone"]


def test_a_tar_whose_last_member_by_the_name_is_a_link_is_refused(tmp_path: Path) -> None:
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY), special(TAR_MEMBER, tarfile.SYMTYPE, "/bin/sh"))
    with pytest.raises(InstallError, match="as a symbolic link, not as a regular file"):
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert not tools.exists()


@pytest.mark.parametrize(
    ("mode", "kind"),
    [
        (stat.S_IFLNK | 0o777, "a symbolic link"),
        (stat.S_IFDIR | 0o755, "a folder"),
        (stat.S_IFIFO | 0o644, "a special file"),
        (0o755, "a member with no file type"),
    ],
)
def test_a_zip_whose_binary_is_not_a_regular_file_is_refused(
    tmp_path: Path, mode: int, kind: str
) -> None:
    tools = tmp_path / ".tools"
    archive = a_zip(("shellcheck.exe", b"../../outside", mode))
    planted = table("a.zip", archive, "shellcheck.exe", ("Windows", "AMD64"))
    with pytest.raises(InstallError) as refused:
        install("Windows", "AMD64", fetcher({"a.zip": archive}), tools, planted)
    assert str(refused.value) == f"a.zip holds shellcheck.exe as {kind}, not as a regular file"
    assert not tools.exists()


@pytest.mark.parametrize(
    ("system", "machine"),
    [("Linux", "armv7l"), ("FreeBSD", "amd64"), ("Darwin", "aarch64"), ("", "")],
)
def test_a_system_or_a_machine_not_named_fails_and_names_both(
    tmp_path: Path, system: str, machine: str
) -> None:
    tools = tmp_path / ".tools"
    with pytest.raises(InstallError) as refused:
        install(system, machine, fetcher({}), tools)
    assert str(refused.value) == (
        f"ShellCheck {VERSION} has no file named here for {system!r} on {machine!r}"
    )
    assert not tools.exists()


def test_a_python_that_cannot_read_xz_fails_and_names_the_compression(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))
    monkeypatch.setitem(sys.modules, "lzma", None)
    with pytest.raises(InstallError) as refused:
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert str(refused.value) == (
        "this Python cannot read xz, the compression of a.tar.xz: lzma module is not available"
    )
    assert not tools.exists()


def test_an_archive_that_cannot_be_read_is_named(tmp_path: Path) -> None:
    tools = tmp_path / ".tools"
    for name in ("a.tar.xz", "a.zip"):
        data = b"neither tar nor zip"
        with pytest.raises(
            InstallError, match=f"^{re.escape(name)} cannot be read as its archive: "
        ):
            install("Linux", "x86_64", fetcher({name: data}), tools, table(name, data, TAR_MEMBER))
    assert not tools.exists()


def test_a_file_that_cannot_be_fetched_is_named(tmp_path: Path) -> None:
    def fetch(name: str) -> bytes:
        raise OSError(f"planted: {name} is not there")

    tools = tmp_path / ".tools"
    with pytest.raises(InstallError) as refused:
        install("Linux", "x86_64", fetch, tools, table("a.tar.xz", b"", TAR_MEMBER))
    assert str(refused.value) == "could not fetch a.tar.xz: planted: a.tar.xz is not there"
    assert not tools.exists()


def test_a_download_that_is_cut_off_is_named(tmp_path: Path) -> None:
    cut = http.client.IncompleteRead(b"partial", 10)

    def fetch(name: str) -> bytes:
        raise cut

    tools = tmp_path / ".tools"
    with pytest.raises(InstallError) as refused:
        install("Linux", "x86_64", fetch, tools, table("a.tar.xz", b"", TAR_MEMBER))
    assert str(refused.value) == f"could not fetch a.tar.xz: {cut}"
    assert not tools.exists()


@pytest.mark.parametrize(
    ("planted", "problem"),
    [
        ("a file", "could not write into {tools}: File exists"),
        ("a folder below a file", "could not write into {tools}: Not a directory"),
        ("a folder in the binary's place", "could not write {tools}/shellcheck: Is a directory"),
    ],
)
def test_a_folder_that_cannot_take_the_binary_is_named_and_left_as_it_was(
    tmp_path: Path, planted: str, problem: str
) -> None:
    tools = tmp_path / ".tools"
    if planted == "a file":
        tools.write_text("a file\n", encoding="utf-8")
    elif planted == "a folder below a file":
        (tmp_path / "file").write_text("a file\n", encoding="utf-8")
        tools = tmp_path / "file" / ".tools"
    else:
        (tools / "shellcheck").mkdir(parents=True)
    before = everything_in(tmp_path)
    archive = tar_xz((TAR_MEMBER, BINARY))
    with pytest.raises(InstallError) as refused:
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert str(refused.value) == problem.format(tools=tools)
    assert everything_in(tmp_path) == before


def test_a_folder_that_cannot_take_the_binary_fails_the_script_with_its_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source, into = tmp_path / "release", tmp_path / "into"
    source.mkdir()
    into.write_text("a file\n", encoding="utf-8")
    archive = tar_xz((TAR_MEMBER, BINARY))
    (source / "a.tar.xz").write_bytes(archive)
    done = run_main(
        monkeypatch,
        ["--from", str(source), "--into", str(into)],
        table("a.tar.xz", archive, TAR_MEMBER),
    )
    assert done == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"install_shellcheck: could not write into {into}: File exists\n"


def test_a_failed_write_leaves_no_binary_and_no_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))

    def replace(source: str, target: object) -> None:
        raise OSError("planted: the rename failed")

    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(InstallError, match="^could not write .*: planted: the rename failed$"):
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert everything_in(tools) == []


def test_a_write_that_is_stopped_leaves_no_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))

    def replace(source: str, target: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(KeyboardInterrupt):
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert everything_in(tools) == []


@pytest.mark.parametrize(
    ("planted", "raised", "message"),
    [
        (OSError("planted"), InstallError, "could not write {tools}/shellcheck: planted"),
        (KeyboardInterrupt("planted"), KeyboardInterrupt, "planted"),
    ],
)
def test_a_move_that_fails_or_is_stopped_once_it_is_made_says_so(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    planted: BaseException,
    raised: type[BaseException],
    message: str,
) -> None:
    """The temporary file is gone by then, as where a network drive reports a move that it
    made as failed, and its absence hides neither the failure nor the stop."""
    tools = tmp_path / ".tools"
    archive = tar_xz((TAR_MEMBER, BINARY))
    move = os.replace

    def replace(source: str, target: Path) -> None:
        move(source, target)
        raise planted

    monkeypatch.setattr(os, "replace", replace)
    with pytest.raises(raised) as stopped:
        install(
            "Linux",
            "x86_64",
            fetcher({"a.tar.xz": archive}),
            tools,
            table("a.tar.xz", archive, TAR_MEMBER),
        )
    assert str(stopped.value) == message.format(tools=tools)
    assert everything_in(tools) == ["shellcheck"]


# --- The script at its command line -------------------------------------------------------


def run_main(
    monkeypatch: pytest.MonkeyPatch,
    argv: list[str],
    files: Mapping[tuple[str, str], Release],
    system: tuple[str, str] = ("Linux", "x86_64"),
) -> int:
    monkeypatch.setattr(install_shellcheck, "FILES", dict(files))
    monkeypatch.setattr(platform, "system", lambda: system[0])
    monkeypatch.setattr(platform, "machine", lambda: system[1])
    return install_shellcheck.main(argv)


def test_the_script_installs_from_a_folder_of_the_release_s_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source, into = tmp_path / "release", tmp_path / "into"
    source.mkdir()
    archive = tar_xz((TAR_MEMBER, BINARY))
    (source / "a.tar.xz").write_bytes(archive)
    done = run_main(
        monkeypatch,
        ["--from", str(source), "--into", str(into)],
        table("a.tar.xz", archive, TAR_MEMBER),
    )
    assert done == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == (
        f"install_shellcheck: wrote ShellCheck {VERSION} for Linux on x86_64"
        f" to {into / 'shellcheck'}\n"
    )
    assert (into / "shellcheck").read_bytes() == BINARY


def test_the_script_names_what_it_refused_and_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    source, into = tmp_path / "release", tmp_path / "into"
    source.mkdir()
    done = run_main(
        monkeypatch,
        ["--from", str(source), "--into", str(into)],
        table("a.tar.xz", b"", TAR_MEMBER),
    )
    assert done == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("install_shellcheck: could not fetch a.tar.xz: ")
    assert not into.exists()


def test_the_script_writes_to_tools_at_the_root_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """And fetches from the release, where it is given no folder that holds its files."""
    given: list[tuple[object, Path]] = []

    def planted_install(
        system: str, machine: str, fetch: object, tools: Path, files: object
    ) -> Path:
        given.append((fetch, tools))
        return tools / "shellcheck"

    monkeypatch.setattr(install_shellcheck, "install", planted_install)
    assert install_shellcheck.main([]) == 0
    assert given == [(install_shellcheck.fetch_from_release, ROOT / ".tools")]


def test_the_script_s_help_says_what_it_installs_and_what_each_option_is(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("COLUMNS", "200")
    with pytest.raises(SystemExit) as ended:
        install_shellcheck.main(["--help"])
    assert ended.value.code == 0
    lines = [" ".join(line.split()) for line in capsys.readouterr().out.splitlines()]
    assert f"Install ShellCheck {VERSION} from its release, pinned by its SHA-256." in lines
    source = "a folder that holds the release's files, read in place of the release"
    assert f"--from SOURCE {source}" in lines
    into = "the folder that the binary is written to, .tools at the root by default"
    assert f"--into INTO {into}" in lines


def test_the_script_run_as_a_process_of_its_own_exits_with_its_status(tmp_path: Path) -> None:
    """As the start hook and CI run it, given an empty folder for the release's files: it
    fails and writes nothing, on a system that the table names and on one that it does not,
    and so never reads from the network."""
    source, into = tmp_path / "release", tmp_path / "into"
    source.mkdir()
    script = ROOT / "scripts" / "install_shellcheck.py"
    done = subprocess.run(
        [sys.executable, "-I", str(script), "--from", str(source), "--into", str(into)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1, done.stdout + done.stderr
    assert done.stdout == ""
    assert done.stderr.startswith("install_shellcheck: ")
    assert not into.exists()


def test_the_script_fetches_each_file_from_the_release(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[tuple[str, float]] = []

    class Response(io.BytesIO):
        def __enter__(self) -> Response:
            return self

        def __exit__(self, *details: object) -> None:
            self.close()

    def urlopen(address: str, timeout: float) -> Response:
        opened.append((address, timeout))
        return Response(b"the file")

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    assert install_shellcheck.fetch_from_release("a.tar.xz") == b"the file"
    assert opened == [(install_shellcheck.RELEASE + "a.tar.xz", install_shellcheck.TIMEOUT)]


def test_git_ignores_the_folder_that_the_script_writes() -> None:
    ignored = git(ROOT, "check-ignore", "-q", "--no-index", ".tools/shellcheck")
    assert ignored.returncode == 0, ignored.stderr
    kept = git(ROOT, "check-ignore", "-q", "--no-index", "scripts/install_shellcheck.py")
    assert kept.returncode == 1, kept.stderr


# --- Renovate's rule -----------------------------------------------------------------------


# The rule that proposes ShellCheck's newer releases for the version that the script names,
# after Renovate's wait like every other update (R329, DR-331).
SHELLCHECK_RULE = {
    "customType": "regex",
    "managerFilePatterns": ["/^scripts/install_shellcheck\\.py$/"],
    "matchStrings": ['VERSION = "(?<currentValue>[^"]+)"'],
    "depNameTemplate": "koalaman/shellcheck",
    "datasourceTemplate": "github-releases",
    "extractVersionTemplate": "^v(?<version>.+)$",
}
MISSING_RULE = (
    "renovate.json holds no custom manager that proposes koalaman/shellcheck's GitHub releases"
    " for the VERSION of scripts/install_shellcheck.py"
)


def renovate_rule_problems(config: object) -> list[str]:
    """What keeps Renovate from proposing ShellCheck's newer releases: no custom manager that
    reads the script's version for its GitHub releases, or one that reads more."""
    managers = config.get("customManagers") if isinstance(config, dict) else None
    for manager in managers if isinstance(managers, list) else []:
        held = {key: value for key, value in manager.items() if key != "description"}
        if held == SHELLCHECK_RULE:
            return []
    return [MISSING_RULE]


def test_renovate_proposes_shellcheck_s_newer_releases() -> None:
    config = renovate()
    assert renovate_rule_problems(config) == []


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"customManagers": []},
        {"customManagers": [{**SHELLCHECK_RULE, "datasourceTemplate": "github-tags"}]},
        {"customManagers": [{**SHELLCHECK_RULE, "depNameTemplate": "koalaman/other"}]},
        {"customManagers": [{**SHELLCHECK_RULE, "managerFilePatterns": ["/install/"]}]},
        {"customManagers": [{**SHELLCHECK_RULE, "matchStrings": ["(?<currentValue>.+)"]}]},
        {
            "customManagers": [
                {key: v for key, v in SHELLCHECK_RULE.items() if key != "extractVersionTemplate"}
            ]
        },
        {"customManagers": [{**SHELLCHECK_RULE, "enabled": False}]},
        [],
    ],
)
def test_a_missing_or_changed_rule_for_shellcheck_is_named(config: object) -> None:
    assert renovate_rule_problems(config) == [MISSING_RULE]


def test_the_rule_reads_the_script_s_version() -> None:
    pattern = SHELLCHECK_RULE["matchStrings"][0].replace("(?<", "(?P<")
    text = (ROOT / "scripts" / "install_shellcheck.py").read_text(encoding="utf-8")
    assert [found["currentValue"] for found in re.finditer(pattern, text)] == [VERSION]
