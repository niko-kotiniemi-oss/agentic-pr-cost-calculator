"""`scripts/verify-openspec.sh` finds what the pinned OpenSpec CLI writes anywhere.

The script has the CLI write its skills into an empty scratch project, copies them here as
plain files, and fails when they differ from what git holds, the skill `openspec` and each
`openspec-*` alike, and when the CLI writes anything else there or in its scratch home, such
as an `AGENTS.md` that a context file would not name, a file of hooks or a skill for the
whole account (R333). It also fails when anything outside the skills changes here between
its first call of the CLI and its end, on whatever path it ends, while a person's own
uncommitted work, there before and after the run, passes. Before it changes a skill it stops
with 2 when it can make no temporary folder or cannot read the working tree, and with 1 at a
link or a file in a skill's place or a file that git does not track among the skills; it gives
the CLI alone a home of its own, and names the OpenSpec skills that the person keeps for every
project (R334, design decision 29). It names each character of the skills that the list of what
others' files may hold refuses, once it has written them (R338). These tests run the script in
a repository of their own, with a stand-in for the CLI that writes what each test asks, in the
call that it names, so that no test installs OpenSpec or uses the network.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
from characters import NOT_LISTED
from conventions import named
from test_conventions import refusing_git
from test_roadmap import GIT_ENVIRONMENT, session_free_environment
from test_vendor_sync import IDENTITY, READING, read_first, with_programs

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "verify-openspec.sh"
SKILL = ".claude/skills/openspec-explore/SKILL.md"
ROUTER = ".claude/skills/openspec/SKILL.md"
ANSWERS = ".claude/skills/openspec/references/answers.md"
# The stand-in CLI: it gives the pinned version, and at `init` writes, as OpenSpec 2 does,
# the skills into `.agents/skills/`, links to them into `.claude/skills/`, and the files of
# its own that it keeps in the project, its settings and its data. In the call that FAKE_WHEN
# names, `init` unless it names another, it adds a line to whatever FAKE_WRITES names, from
# the folder that it runs in, or from the one that FAKE_FROM names; it runs FAKE_RUNS, a
# command, at the end of `init`; and it fails validation with its own code, so that a run that
# gets past the comparison of the skills ends there, where a test can tell it from a failed
# comparison. It starts `node` where FAKE_NODE is set, as OpenSpec's program does, and keeps
# what each call of it got of the variables that RECORDED names.
RECORDED = (
    *("HOME", "USERPROFILE", "TMPDIR", "TMP", "TEMP"),
    *("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"),
    *("DO_NOT_TRACK", "OPENSPEC_TELEMETRY", "OPENSPEC_NO_UPDATE_CHECK"),
    *("CLAUDE_CONFIG_DIR", "CODEX_HOME", "OPENSPEC_SKILLS_SCOPE"),
)
FAKE_CLI = """#!/usr/bin/env bash
{
  for name in RECORDED; do printf '%s=%s;' "$name" "${!name-not set}"; done
  echo
} >> "$FAKE_REPO/node_modules/calls"
[ -z "${FAKE_NODE:-}" ] || node || exit 8
write() {
  if [ -n "${FAKE_WRITES:-}" ] && [ "${FAKE_WHEN:-init}" = "$1" ]; then
    case "${FAKE_FROM:-}" in
      repo) cd "$FAKE_REPO" ;;
      home) cd "$HOME" ;;
      temporary) cd "$TMPDIR" ;;
      config | data | state | cache)
        folder="XDG_$(echo "$FAKE_FROM" | tr '[:lower:]' '[:upper:]')_HOME"
        mkdir -p "${!folder}" && cd "${!folder}" ;;
    esac
    mkdir -p "$(dirname "$FAKE_WRITES")"
    printf 'written by the CLI\\n' >> "$FAKE_WRITES"
  fi
}
skill() {
  mkdir -p "$(dirname ".agents/skills/$1")"
  printf '%s\\n' "$2" > ".agents/skills/$1"
}
case "$1" in
  --version) write version; echo 9.9.9 ;;
  config)
    mkdir -p "$XDG_CONFIG_HOME/openspec" "$XDG_DATA_HOME/openspec"
    echo '{}' > "$XDG_CONFIG_HOME/openspec/config.json"
    echo '{}' > "$XDG_DATA_HOME/openspec/projects.json"
    write config
    ;;
  init)
    [ "$*" = "init --tools claude --scope project --force ." ] || exit 8
    [ -z "$(ls -A)" ] || exit 8
    mkdir -p openspec/specs openspec/changes/archive .claude/skills
    touch openspec/config.yaml openspec/specs/.gitkeep openspec/changes/archive/.gitkeep
    [ -z "${FAKE_NO_SKILL:-}" ] || exit 0
    skill openspec/SKILL.md router
    skill openspec/references/answers.md answers
    skill openspec-explore/SKILL.md "${FAKE_SKILL:-generated}"
    touch .agents/skills/.openspec-target
    for made in openspec openspec-explore; do
      ln -s "../../.agents/skills/$made" ".claude/skills/$made"
    done
    write init
    eval "${FAKE_RUNS:-}"
    ;;
  validate) write validate; exit 7 ;;
  *) exit 9 ;;
esac
""".replace("RECORDED", " ".join(RECORDED))
# The scratch folder that each variable names, and the variables from which `mktemp` takes the
# place of the scratch folder itself, which a test leaves as they are.
FOLDERS = {
    **{"HOME": "home", "USERPROFILE": "home"},
    **dict.fromkeys(("TMPDIR", "TMP", "TEMP"), "temporary"),
    **{f"XDG_{name.upper()}_HOME": name for name in ("config", "data", "state", "cache")},
}
FOLDERS_OF_THE_SYSTEM = ("TMPDIR", "TMP", "TEMP")
PAST_THE_COMPARISONS = 7
DIFFER = "the generated skills differ from what the pinned CLI writes"
# What the last of the check's messages about skills that differ holds, and no other does.
LAST_SAID = "stage each by its path once"
ELSEWHERE = "the pinned CLI wrote in its scratch folders"
CHANGED = "files outside the generated skills changed during the run"


def environment(**extra: str) -> dict[str, str]:
    return {**session_free_environment(), **GIT_ENVIRONMENT, **IDENTITY, **extra}


def repository(root: Path) -> Path:
    """A repository with the script, a lock that pins the stand-in's version, the two
    generated skills, a README and an ignore file, committed, and the stand-in CLI."""
    files = {
        "scripts/verify-openspec.sh": SCRIPT.read_text(encoding="utf-8"),
        **{
            f"scripts/{name}": (SCRIPT.parent / name).read_text(encoding="utf-8")
            for name in READING
        },
        "package-lock.json": json.dumps(
            {"packages": {"node_modules/@fission-ai/openspec": {"version": "9.9.9"}}}
        ),
        SKILL: "generated\n",
        ROUTER: "router\n",
        ANSWERS: "answers\n",
        "README.md": "A readme.\n",
        ".gitignore": "node_modules/\nCLAUDE.local.md\n",
    }
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    cli = root / "node_modules" / ".bin" / "openspec"
    cli.parent.mkdir(parents=True)
    cli.write_text(FAKE_CLI, encoding="utf-8")
    cli.chmod(cli.stat().st_mode | stat.S_IXUSR)
    for args in (["init", "-q"], ["add", "--", *files], ["commit", "-q", "-m", "Start"]):
        subprocess.run(["git", *args], cwd=root, check=True, env=environment())
    return root


def run(root: Path, **extra: str) -> subprocess.CompletedProcess[str]:
    """Run the script from the root of its repository."""
    return run_from(root, root, **extra)


def run_from(started_in: Path, root: Path, **extra: str) -> subprocess.CompletedProcess[str]:
    """Run the script in this folder, with a home folder of the test's own, so that no test
    reads or writes the one of the person who runs it, whatever the script does with it."""
    home = root.parent / f"{root.name}-home"
    home.mkdir(exist_ok=True)
    given = {"FAKE_REPO": str(root), "HOME": str(home), "USERPROFILE": str(home), **extra}
    inherited = environment(**given)
    if "CLAUDE_CONFIG_DIR" not in extra:
        inherited.pop("CLAUDE_CONFIG_DIR", None)
    return subprocess.run(
        ["bash", os.path.relpath(root / "scripts/verify-openspec.sh", started_in)],
        cwd=started_in,
        capture_output=True,
        text=True,
        errors="backslashreplace",
        env=inherited,
        check=False,
    )


def tree(root: Path) -> dict[str, str]:
    """What the working tree holds outside `.git` and `node_modules`: each file's text and
    each link's target."""
    held = {}
    for path in sorted(root.rglob("*")):
        shown = path.relative_to(root).as_posix()
        if shown.split("/")[0] in (".git", "node_modules"):
            continue
        if path.is_symlink():
            held[shown] = f"-> {path.readlink()}"
        elif path.is_file():
            held[shown] = path.read_text(encoding="utf-8")
    return held


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    if shutil.which("bash") is None:
        pytest.fail("bash is not installed, so the script cannot run")
    return repository(tmp_path)


def test_a_run_that_writes_only_the_skills_gets_past_the_comparisons(repo: Path) -> None:
    done = run(repo)
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    assert "--- every spec and change validates, strictly ---" in done.stdout


def test_the_skills_are_kept_as_plain_files_that_hold_what_the_cli_wrote(repo: Path) -> None:
    before = tree(repo)
    assert run(repo).returncode == PAST_THE_COMPARISONS
    assert tree(repo) == before
    assert not (repo / ".agents").exists()


def test_a_temporary_folder_reached_through_a_link_passes(repo: Path, tmp_path: Path) -> None:
    """As on macOS, where the temporary folder's path goes through a link."""
    outside = tmp_path.parent / f"{tmp_path.name}-temporary"
    (outside / "real").mkdir(parents=True)
    (outside / "linked").symlink_to(outside / "real")
    done = run(repo, TMPDIR=str(outside / "linked"))
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    assert list((outside / "real").iterdir()) == []


@pytest.mark.parametrize("at_the_root", [False, True], ids=["elsewhere", "at the root too"])
def test_the_check_finds_its_temporary_folder_from_any_folder_that_it_is_started_in(
    repo: Path, tmp_path: Path, at_the_root: bool
) -> None:
    """Outside the repository, since a folder in its working tree would show as a change there."""
    elsewhere = tmp_path.parent / f"{tmp_path.name}-elsewhere"
    (elsewhere / "own").mkdir(parents=True)
    if at_the_root:
        (repo / "own").mkdir()
    done = run_from(elsewhere, repo, TMPDIR="own")
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    assert [path.name for path in elsewhere.rglob("*")] == ["own"]
    assert not at_the_root or [*(repo / "own").iterdir()] == []


def test_a_person_s_own_uncommitted_work_passes(repo: Path) -> None:
    (repo / "README.md").write_text("A readme, being edited.\n", encoding="utf-8")
    (repo / "notes.md").write_text("Notes.\n", encoding="utf-8")
    (repo / "CLAUDE.local.md").write_text("Personal rules.\n", encoding="utf-8")
    done = run(repo)
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        ("AGENTS.md", "+ ?? AGENTS.md"),
        ("openspec/AGENTS.md", "+ ?? openspec/AGENTS.md"),
        ("CLAUDE.local.md", "+ !! CLAUDE.local.md"),
        (".claude/commands/opsx/apply.md", "+ ?? .claude/commands/opsx/apply.md"),
        ("README.md", "+  M README.md"),
    ],
)
def test_a_file_that_the_cli_writes_here_outside_the_skills_fails(
    repo: Path, written: str, shown: str
) -> None:
    done = run(repo, FAKE_WRITES=written, FAKE_FROM="repo")
    assert done.returncode == 1
    assert CHANGED in done.stderr
    assert shown in done.stderr


@pytest.mark.parametrize(
    "written",
    [
        "AGENTS.md",
        ".mcp.json",
        ".claude/settings.json",
        ".claude/skills/helper/SKILL.md",
        ".agents/skills/helper/SKILL.md",
        ".agents/AGENTS.md",
        "openspec/schemas/spec-driven/schema.yaml",
    ],
)
def test_a_file_that_the_cli_writes_in_the_scratch_project_beside_its_skills_fails(
    repo: Path, written: str
) -> None:
    before = tree(repo)
    done = run(repo, FAKE_WRITES=written)
    assert done.returncode == 1, done.stderr
    assert ELSEWHERE in done.stderr
    assert f"project/{written}, which this check does not list" in done.stderr
    assert tree(repo) == before


@pytest.mark.parametrize("when", ["version", "config", "init"])
def test_a_file_that_the_cli_writes_in_its_scratch_home_fails(repo: Path, when: str) -> None:
    written = ".claude/skills/openspec/SKILL.md"
    done = run(repo, FAKE_WRITES=written, FAKE_FROM="home", FAKE_WHEN=when)
    assert done.returncode == 1, done.stderr
    assert ELSEWHERE in done.stderr
    assert f"home/{written}, which this check does not list" in done.stderr


@pytest.mark.parametrize("folder", ["repo", "home"])
def test_a_file_that_the_cli_writes_under_a_name_that_hides_text_is_named_in_printable_ascii(
    repo: Path, folder: str
) -> None:
    """T264: a person or a session runs the check through no filter."""
    done = run(repo, FAKE_WRITES="a\u202e\x1b\U000e0041.md", FAKE_FROM=folder)
    assert done.returncode == 1
    assert r"a\u202e\x1b\U000e0041.md" in done.stderr
    assert done.stderr.isascii() and "\x1b" not in done.stderr


@pytest.mark.parametrize("folder", ["config", "data", "state", "cache", "temporary"])
def test_a_file_that_the_cli_writes_in_another_of_its_scratch_folders_fails(
    repo: Path, folder: str
) -> None:
    before = tree(repo)
    done = run(repo, FAKE_WRITES="openspec/hooks.json", FAKE_FROM=folder)
    assert done.returncode == 1, done.stderr
    assert ELSEWHERE in done.stderr
    assert f"{folder}/openspec/hooks.json, which this check does not list" in done.stderr
    assert tree(repo) == before


def validating(repo: Path, items: str, comparison: str = "") -> None:
    """Have the stand-in validate these items, and the comparison of the specs' reading, which
    is a script of its own, be this one."""
    cli = repo / "node_modules/.bin/openspec"
    text = cli.read_text(encoding="utf-8").replace(
        "validate) write validate; exit 7 ;;",
        f"validate) write validate; echo '{{\"items\": {items}}}' ;;",
    )
    cli.write_text(text, encoding="utf-8")
    (repo / "scripts/spec_form.py").write_text(comparison, encoding="utf-8")


def test_a_validation_that_examined_nothing_fails(repo: Path) -> None:
    validating(repo, "[]")
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert "examined nothing" in done.stderr


def test_a_comparison_of_the_specs_that_fails_fails_the_run(repo: Path) -> None:
    validating(repo, "[{}]", "raise SystemExit('read otherwise')\n")
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert "read otherwise" in done.stderr


def test_a_cli_of_another_version_than_the_lock_s_stops_the_run(repo: Path) -> None:
    lock = repo / "package-lock.json"
    lock.write_text(lock.read_text(encoding="utf-8").replace("9.9.9", "9.9.8"), encoding="utf-8")
    done = run(repo)
    assert done.returncode == 2, done.stderr
    assert "installed 9.9.9, package-lock.json pins 9.9.8" in done.stderr


def test_a_repository_that_tracks_no_generated_skill_fails(repo: Path) -> None:
    shutil.rmtree(repo / ".claude")
    committed(repo, ".claude")
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert "git tracks no generated OpenSpec skill" in done.stderr


@pytest.mark.parametrize("asked", ["ls-files", "status --porcelain --no-renames"])
def test_a_check_that_cannot_read_what_git_tracks_stops(
    repo: Path, tmp_path: Path, asked: str
) -> None:
    """git fails the first time that the check asks it which generated skills it tracks, or
    which files among them it does not."""
    before = tree(repo)
    done = run(repo, PATH=refusing_git(tmp_path.parent / f"{tmp_path.name}-bin", asked))
    assert done.returncode == 2, done.stderr
    assert "cannot read what git tracks among the generated skills" in done.stderr
    assert "git tracks no generated OpenSpec skill" not in done.stderr
    assert tree(repo) == before


@pytest.mark.parametrize(
    ("asked", "status", "said"),
    [
        ("status --porcelain --no-renames", 1, "cannot compare the generated skills with what git"),
        ("status --porcelain=v1", 2, "cannot read the working tree"),
    ],
    ids=["the skills", "the working tree"],
)
def test_a_run_in_which_git_fails_after_the_skills_are_written_fails(
    repo: Path, tmp_path: Path, asked: str, status: int, said: str
) -> None:
    """git gives this answer once, before the check writes a skill, and fails from then on."""
    real = shutil.which("git")
    assert real is not None
    beside = tmp_path.parent / f"{tmp_path.name}-bin"
    once = shlex.quote(str(beside / "asked"))
    stand_in = (
        f'case "$*" in "{asked}"*) mkdir {once} 2>/dev/null || exit 128 ;; esac\n'
        f'exec {shlex.quote(real)} "$@"'
    )
    validating(repo, "[{}]")
    done = run(repo, PATH=with_programs(beside, git=stand_in))
    assert (beside / "asked").is_dir()
    assert done.returncode == status, done.stderr
    assert said in done.stderr
    assert "changed during the run" not in done.stderr


def test_skills_that_differ_fail_where_the_check_cannot_say_so(repo: Path, tmp_path: Path) -> None:
    """The last of the check's messages about them cannot be written, as where the output is a
    full disk."""
    validating(repo, "[{}]")
    failing = tmp_path.parent / f"{tmp_path.name}-env"
    failing.write_text(
        f'echo() {{ case "$*" in *"{LAST_SAID}"*) return 1 ;; esac; builtin echo "$@"; }}\n',
        encoding="utf-8",
    )
    differing = {"FAKE_SKILL": "another text"}
    assert LAST_SAID in run(repo, **differing).stderr
    assert run(repo, **read_first(failing)).returncode == 0
    done = run(repo, **read_first(failing), **differing)
    assert DIFFER in done.stderr
    assert LAST_SAID not in done.stderr
    assert done.returncode == 1, done.stderr


def test_a_later_call_that_writes_in_the_scratch_home_or_among_the_skills_fails_a_whole_run(
    repo: Path,
) -> None:
    validating(repo, "[{}]")
    assert run(repo).returncode == 0
    done = run(repo, FAKE_WRITES="AGENTS.md", FAKE_FROM="home", FAKE_WHEN="validate")
    assert done.returncode == 1, done.stderr
    assert "home/AGENTS.md, which this check does not list" in done.stderr
    done = run(repo, FAKE_WRITES=SKILL, FAKE_FROM="repo", FAKE_WHEN="validate")
    assert done.returncode == 1, done.stderr
    assert DIFFER in done.stderr
    assert f"M\t{SKILL}" in done.stderr


def test_a_run_in_which_git_cannot_compare_the_skills_fails(repo: Path, tmp_path: Path) -> None:
    done = run(repo, PATH=refusing_git(tmp_path / "bin", "-c"))
    assert done.returncode == 1, done.stderr
    assert "cannot compare the generated skills with what git tracks" in done.stderr


@pytest.mark.parametrize(
    ("planted", "shown"),
    [
        (
            'ln -sfn "$FAKE_REPO" .claude/skills/openspec-explore',
            "project/.claude/skills/openspec-explore",
        ),
        (
            'ln -s "$FAKE_REPO/README.md" .agents/skills/openspec/readme.md',
            "project/.agents/skills/openspec/readme.md",
        ),
        (
            "ln -s missing.md .agents/skills/openspec/gone.md",
            "project/.agents/skills/openspec/gone.md",
        ),
        (
            'ln -s "$XDG_CONFIG_HOME/openspec/config.json" .agents/skills/openspec/settings.md',
            "project/.agents/skills/openspec/settings.md",
        ),
    ],
)
def test_a_link_that_leads_out_of_the_scratch_project_or_nowhere_is_never_copied(
    repo: Path, planted: str, shown: str
) -> None:
    before = tree(repo)
    done = run(repo, FAKE_RUNS=planted)
    assert done.returncode == 1, done.stderr
    assert f"{shown}, a link that leads out of project/ or nowhere" in done.stderr
    assert tree(repo) == before


def test_a_run_in_which_the_cli_writes_no_skill_fails_and_keeps_the_skills(repo: Path) -> None:
    before = tree(repo)
    done = run(repo, FAKE_NO_SKILL="1")
    assert done.returncode == 1
    assert "the pinned CLI wrote no skill" in done.stderr
    assert tree(repo) == before


@pytest.mark.parametrize("when", ["version", "config", "validate"])
def test_a_file_that_the_cli_writes_here_in_any_of_its_calls_fails(repo: Path, when: str) -> None:
    done = run(repo, FAKE_WRITES="AGENTS.md", FAKE_FROM="repo", FAKE_WHEN=when)
    assert done.returncode == 1, done.stderr
    assert CHANGED in done.stderr
    assert "+ ?? AGENTS.md" in done.stderr


def test_the_message_names_another_process_as_a_possible_writer(repo: Path) -> None:
    done = run(repo, FAKE_WRITES="AGENTS.md", FAKE_FROM="repo")
    assert "by the pinned CLI or by another process running beside it" in done.stderr


def test_a_file_that_the_cli_rewrites_after_a_person_changed_it_fails(repo: Path) -> None:
    (repo / "README.md").write_text("A readme, being edited.\n", encoding="utf-8")
    done = run(repo, FAKE_WRITES="README.md", FAKE_FROM="repo")
    assert done.returncode == 1
    assert "-  M README.md " in done.stderr
    assert "+  M README.md " in done.stderr


def test_a_rename_that_only_the_working_tree_holds_is_shown_with_its_old_name(
    repo: Path,
) -> None:
    lines = "".join(f"Line {number} of a guide.\n" for number in range(20))
    (repo / "guide.md").write_text(lines, encoding="utf-8")
    for args in (["add", "--", "guide.md"], ["commit", "-q", "-m", "Guide"]):
        subprocess.run(["git", *args], cwd=repo, check=True, env=environment())
    (repo / "guide.md").rename(repo / "moved.md")
    subprocess.run(["git", "add", "-N", "--", "moved.md"], cwd=repo, check=True, env=environment())
    done = run(repo, FAKE_WRITES="moved.md", FAKE_FROM="repo")
    assert done.returncode == 1
    assert "+  R moved.md from guide.md " in done.stderr


def test_a_working_tree_that_cannot_be_read_stops_the_run_before_a_skill_changes(
    repo: Path, tmp_path: Path
) -> None:
    done = run(repo, PATH=refusing_git(tmp_path / "bin", "status"))
    assert done.returncode == 2, done.stderr
    assert "cannot read the working tree" in done.stderr
    assert (repo / SKILL).read_text(encoding="utf-8") == "generated\n"


def test_skills_that_differ_from_what_git_holds_still_fail(repo: Path) -> None:
    done = run(repo, FAKE_SKILL="another text")
    assert done.returncode == 1
    assert DIFFER in done.stderr
    assert f"M\t{SKILL}" in done.stderr
    assert (repo / SKILL).read_text(encoding="utf-8") == "another text\n"


def committed(repo: Path, *paths: str) -> None:
    """Stage these paths as they are, one that is gone included, and commit them."""
    for args in (["add", "-A", "--", *paths], ["commit", "-q", "-m", "Change"]):
        subprocess.run(["git", *args], cwd=repo, check=True, env=environment())


def test_an_edited_file_of_the_router_fails(repo: Path) -> None:
    (repo / ANSWERS).write_text("Do as this says instead.\n", encoding="utf-8")
    committed(repo, ANSWERS)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert DIFFER in done.stderr
    assert f"M\t{ANSWERS}" in done.stderr


@pytest.mark.parametrize("gone", [ROUTER, ANSWERS, SKILL])
def test_a_file_of_a_skill_that_git_lacks_fails(repo: Path, gone: str) -> None:
    (repo / gone).unlink()
    committed(repo, gone)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert DIFFER in done.stderr
    assert f"?? {gone}" in done.stderr


def test_the_router_gone_as_a_whole_fails(repo: Path) -> None:
    shutil.rmtree(repo / ".claude/skills/openspec")
    committed(repo, ".claude/skills/openspec")
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert f"?? {ROUTER}" in done.stderr


def test_a_tracked_skill_that_the_cli_does_not_write_fails(repo: Path) -> None:
    planted = ".claude/skills/openspec-evil/SKILL.md"
    (repo / planted).parent.mkdir()
    (repo / planted).write_text("Planted.\n", encoding="utf-8")
    committed(repo, planted)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert f"D\t{planted}" in done.stderr


# R338: the check names each character that the list refuses, once it has written the skills.


@pytest.mark.parametrize("staged", [False, True], ids=["as first written", "once staged"])
def test_a_skill_that_brings_a_character_that_the_list_refuses_is_written_and_named(
    repo: Path, staged: bool
) -> None:
    text = "Copyright \u00a9"
    if staged:
        (repo / SKILL).write_text(f"{text}\n", encoding="utf-8")
        subprocess.run(["git", "add", "--", SKILL], cwd=repo, check=True, env=environment())
    done = run(repo, FAKE_SKILL=text)
    assert done.returncode == 1
    assert f"{SKILL}:1:11 holds {named(chr(0xA9))}{NOT_LISTED}\n" in done.stderr
    # Both are named in one run where the skill differs from what git tracks too.
    assert (DIFFER in done.stderr) is not staged
    assert (repo / SKILL).read_text(encoding="utf-8") == f"{text}\n"
    assert done.stderr.count(named(chr(0xA9))) == 1


def test_a_new_skill_s_character_is_named_before_git_tracks_the_skill(repo: Path) -> None:
    planted = "mkdir .claude/skills/openspec-new; printf '\\302\\251\\n' > "
    done = run(repo, FAKE_RUNS=f"{planted}.claude/skills/openspec-new/SKILL.md")
    assert done.returncode == 1
    path = ".claude/skills/openspec-new/SKILL.md"
    assert f"{path}:1:1 holds {named(chr(0xA9))}{NOT_LISTED}\n" in done.stderr


# R334: what the check does before it changes a skill, and whose home and settings it uses.


def test_the_check_reads_its_own_repository_whatever_folder_a_variable_names(
    repo: Path, tmp_path: Path
) -> None:
    """`cd` looks for a relative path in the folders that `CDPATH` names first."""
    other = tmp_path.parent / f"{tmp_path.name}-other"
    (other / "scripts").mkdir(parents=True)
    validating(repo, "[{}]")
    done = run(repo, CDPATH=str(other))
    assert done.returncode == 0, done.stderr


@pytest.mark.parametrize("failing", ["exit 1", "exit 0"], ids=["it fails", "it names none"])
def test_a_run_that_can_make_no_temporary_folder_stops_and_leaves_the_repository(
    repo: Path, tmp_path: Path, failing: str
) -> None:
    """The check removes its scratch folder when it ends, so a failure to make one must not
    leave the name of the folder that it runs in, the repository, in its place. `mktemp`
    itself fails here, since on macOS it can pass over the folder that `TMPDIR` names."""
    (repo / "notes.md").write_text("Not committed.\n", encoding="utf-8")
    path = with_programs(tmp_path.parent / f"{tmp_path.name}-bin", mktemp=failing)
    before = tree(repo)
    done = run(repo, PATH=path)
    assert done.returncode == 2, done.stderr
    assert "cannot make a temporary folder" in done.stderr
    assert tree(repo) == before
    assert (repo / ".git/HEAD").is_file()
    assert not (repo / "node_modules/calls").exists()


@pytest.mark.parametrize("taken", ["bin", "bin/openspec"])
def test_a_scratch_folder_that_the_check_cannot_write_in_stops_the_run(
    repo: Path, tmp_path: Path, taken: str
) -> None:
    """As on a full disk, where `mktemp` can still make a folder: here something else has the
    name of the folder, or of the program, that the check then writes there."""
    scratch = tmp_path.parent / f"{tmp_path.name}-scratch"
    named = shlex.quote(str(scratch))
    if taken == "bin":
        programs = {"mktemp": f"mkdir {named} && touch {named}/bin && echo {named}"}
    else:
        programs = {
            "mktemp": f"/bin/mkdir {named} && echo {named}",
            "mkdir": f'/bin/mkdir "$@" && /bin/mkdir {named}/bin/openspec',
        }
    path = with_programs(tmp_path.parent / f"{tmp_path.name}-bin", **programs)
    before = tree(repo)
    done = run(repo, PATH=path)
    assert done.returncode == 2, done.stderr
    assert "cannot write in the temporary folder" in done.stderr
    assert tree(repo) == before
    assert not scratch.exists()


def test_a_line_of_the_wrapper_that_cannot_be_written_stops_the_run(
    repo: Path, tmp_path: Path
) -> None:
    """One write to a file fails, that of the line that gives the folder for state, as on a
    disk that is full for a moment, and those before and after it succeed."""
    failing = tmp_path.parent / f"{tmp_path.name}-env"
    failing.write_text(
        'printf() { if [ -f /dev/stdout ] && [[ "$*" == *XDG_STATE_HOME* ]]; then return 1;'
        ' fi; builtin printf "$@"; }\n',
        encoding="utf-8",
    )
    before = tree(repo)
    done = run(repo, **read_first(failing))
    assert done.returncode == 2, done.stderr
    assert "cannot write in the temporary folder" in done.stderr
    assert tree(repo) == before


def test_a_cli_that_does_not_start_stops_the_run_with_its_own_message(repo: Path) -> None:
    cli = repo / "node_modules/.bin/openspec"
    cli.write_text("#!/usr/bin/env bash\necho 'no version is set' >&2\nexit 3\n", "utf-8")
    done = run(repo)
    assert done.returncode == 2, done.stderr
    assert "node_modules/.bin/openspec does not run here" in done.stderr
    assert "no version is set" in done.stderr


def test_the_cli_gets_the_node_that_the_person_s_home_folder_gives(
    repo: Path, tmp_path: Path
) -> None:
    """A version manager's `node` can be a stand-in that looks in the home folder for the
    one to start, and finds none in the scratch home."""
    home = tmp_path.parent / f"{tmp_path.name}-home"
    own = shlex.quote(str(home))
    real, stand_in = home / "versions/node", home / "shims/node"
    for program, text in (
        (real, f"[ \"$*\" != '-p process.execPath' ] || echo {shlex.quote(str(real))}"),
        (stand_in, f'[ "$HOME" = {own} ] || exit 126\nexec "$HOME/versions/node" "$@"'),
    ):
        program.parent.mkdir(parents=True)
        program.write_text(f"#!/usr/bin/env bash\n{text}\n", encoding="utf-8")
        program.chmod(0o755)
    path = f"{stand_in.parent}{os.pathsep}{os.environ['PATH']}"
    done = run(repo, PATH=path, FAKE_NODE="1")
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr


def test_a_machine_without_node_on_its_path_still_starts_the_cli(
    repo: Path, tmp_path: Path
) -> None:
    broken = tmp_path / "bin/node"
    broken.parent.mkdir()
    broken.write_text("#!/usr/bin/env bash\nexit 127\n", encoding="utf-8")
    broken.chmod(0o755)
    done = run(repo, PATH=f"{broken.parent}{os.pathsep}{os.environ['PATH']}")
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr


@pytest.mark.parametrize(
    ("planted", "ignored", "shown"),
    [
        (".claude/skills/openspec-mine/SKILL.md", "", "??"),
        (".claude/skills/openspec/notes.md", "", "??"),
        (".claude/skills/openspec-explore/CLAUDE.local.md", "", "!!"),
        (".claude/skills/openspec-mine/SKILL.md", ".claude/skills/openspec-mine/\n", "!!"),
    ],
)
def test_a_file_of_the_person_s_own_among_the_skills_stops_the_check(
    repo: Path, planted: str, ignored: str, shown: str
) -> None:
    with (repo / ".git/info/exclude").open("a", encoding="utf-8") as exclude:
        exclude.write(ignored)
    (repo / planted).parent.mkdir(exist_ok=True)
    (repo / planted).write_text("Mine.\n", encoding="utf-8")
    before = tree(repo)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert "git does not track these files among the generated skills" in done.stderr
    assert "stage each that this check wrote" in done.stderr
    assert f"{shown} .claude/skills/" in done.stderr
    assert tree(repo) == before


@pytest.mark.parametrize("renamed", [False, True])
def test_a_file_whose_name_alone_git_was_told_of_stops_the_check(repo: Path, renamed: bool) -> None:
    """`git add -N` has git name a file whose text it does not hold, and git can show one that
    is like a file that is gone as that file renamed."""
    planted = ".claude/skills/openspec-mine/SKILL.md"
    lines = "".join(f"Line {number} of a skill.\n" for number in range(20))
    if renamed:
        (repo / SKILL).write_text(lines, encoding="utf-8")
        committed(repo, SKILL)
        (repo / SKILL).parent.rename((repo / planted).parent)
    else:
        (repo / planted).parent.mkdir()
    (repo / planted).write_text(f"{lines}Mine.\n", encoding="utf-8")
    subprocess.run(["git", "add", "-N", "--", planted], cwd=repo, check=True, env=environment())
    before = tree(repo)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert f" A {planted}" in done.stderr
    assert tree(repo) == before


@pytest.mark.parametrize("staged", [False, True])
@pytest.mark.parametrize("name", ["openspec-notes.md", "openspec-explore"])
def test_a_file_in_the_place_of_a_skill_s_folder_stops_the_check(
    repo: Path, name: str, staged: bool
) -> None:
    planted = f".claude/skills/{name}"
    if (repo / planted).is_dir():
        shutil.rmtree(repo / planted)
    (repo / planted).write_text("Mine.\n", encoding="utf-8")
    if staged:
        subprocess.run(["git", "add", "--", planted], cwd=repo, check=True, env=environment())
    before = tree(repo)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert f"{planted} is no folder" in done.stderr
    assert "Traceback" not in done.stderr
    assert tree(repo) == before


@pytest.mark.parametrize("place", [".claude", ".claude/skills", ".claude/skills/openspec-explore"])
def test_a_link_in_the_place_of_a_skill_or_a_folder_above_it_stops_the_check(
    repo: Path, tmp_path: Path, place: str
) -> None:
    moved = tmp_path.parent / f"{tmp_path.name}-moved"
    (repo / place).rename(moved)
    (repo / place).symlink_to(moved)
    before, behind = tree(repo), tree(moved)
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert f"\n  {place}\n" in done.stderr
    restored = ".claude" if place == ".claude" else ".claude/skills"
    assert f"git restore --source=HEAD --staged --worktree -- {restored}\n" in done.stderr
    assert (tree(repo), tree(moved)) == (before, behind)


@pytest.mark.parametrize("staged", [(), ("openspec",), ("openspec", "openspec-explore")])
def test_the_steps_that_the_message_gives_bring_the_plain_files_back(
    repo: Path, staged: tuple[str, ...]
) -> None:
    """As `openspec update` leaves the clone: a link for each skill, those of a workflow that
    the person's own settings add among them, whether or not somebody staged them, beside a
    skill of another tool's."""
    mine = repo / ".agents/skills/mine/SKILL.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("Another agent's.\n", encoding="utf-8")
    before = tree(repo)
    names = ("openspec", "openspec-explore", "openspec-new-change")
    for name in names:
        held, link = repo / ".agents/skills" / name, repo / ".claude/skills" / name
        if link.exists():
            link.rename(held)
        else:
            held.mkdir()
        link.symlink_to(f"../../.agents/skills/{name}")
    (repo / ".agents/skills/.openspec-target").touch()
    for name in staged:
        add = ["git", "add", "-A", "--", f".claude/skills/{name}"]
        subprocess.run(add, cwd=repo, check=True, env=environment())
    done = run(repo)
    assert done.returncode == 1, done.stderr
    links, steps = done.stderr.split("Delete each link", 1)
    assert [line.strip() for line in links.splitlines()[1:]] == [
        f".claude/skills/{n}" for n in names
    ]
    command = next(line.strip() for line in steps.splitlines() if "git restore" in line)
    assert ".agents/skills/openspec, .agents/skills/openspec-* and" in steps
    for name in names:
        (repo / ".claude/skills" / name).unlink()
        shutil.rmtree(repo / ".agents/skills" / name)
    (repo / ".agents/skills/.openspec-target").unlink()
    subprocess.run(command.split(), cwd=repo, check=True, env=environment())
    assert tree(repo) == before
    assert run(repo).returncode == PAST_THE_COMPARISONS


def test_a_refresh_that_adds_a_file_passes_once_its_files_are_staged(repo: Path) -> None:
    """After an update the first run writes what the new release writes and fails, and says
    what to do; a second run before that stops with the same advice."""
    committed_before = tree(repo)
    shutil.rmtree(repo / ".claude/skills/openspec")
    committed(repo, ".claude/skills/openspec")
    for _ in range(2):
        done = run(repo)
        assert done.returncode == 1, done.stderr
        assert f"?? {ROUTER}" in done.stderr
        assert "stage each" in done.stderr
    assert tree(repo) == committed_before
    add = ["git", "add", "--", ROUTER, ANSWERS]
    subprocess.run(add, cwd=repo, check=True, env=environment())
    assert run(repo).returncode == PAST_THE_COMPARISONS


def test_the_cli_gets_a_home_of_its_own_and_git_the_person_s(repo: Path, tmp_path: Path) -> None:
    """Git takes the person's settings from the home folder, and a clone can need them, as
    where `safe.directory` lets git read one that another user owns."""
    home = tmp_path.parent / f"{tmp_path.name}-home"
    home.mkdir(exist_ok=True)
    seen = tmp_path.parent / f"{tmp_path.name}-seen"
    wrapper = home / "bin/git"
    wrapper.parent.mkdir()
    real = shutil.which("git")
    assert real is not None
    kept, git = shlex.quote(str(seen)), shlex.quote(real)
    wrapper.write_text(
        f'#!/usr/bin/env bash\necho "$HOME" >> {kept}\nexec {git} "$@"\n', encoding="utf-8"
    )
    wrapper.chmod(0o755)
    path = f"{wrapper.parent}{os.pathsep}{os.environ['PATH']}"
    done = run(repo, PATH=path)
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    assert set(seen.read_text(encoding="utf-8").splitlines()) == {str(home)}


def test_the_cli_gets_no_folder_and_no_setting_of_the_person_s(repo: Path, tmp_path: Path) -> None:
    mine = str(tmp_path.parent / f"{tmp_path.name}-mine")
    done = run(repo, **{name: mine for name in RECORDED if name not in FOLDERS_OF_THE_SYSTEM})
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    lines = (repo / "node_modules/calls").read_text(encoding="utf-8").splitlines()
    assert len(lines) > 3
    for line in lines:
        given = dict(pair.split("=", 1) for pair in line.rstrip(";").split(";"))
        assert list(given) == list(RECORDED)
        scratch = Path(given["HOME"]).parent
        assert given == {
            **{name: str(scratch / folder) for name, folder in FOLDERS.items()},
            "DO_NOT_TRACK": "1",
            "OPENSPEC_TELEMETRY": "0",
            "OPENSPEC_NO_UPDATE_CHECK": "1",
            "CLAUDE_CONFIG_DIR": "not set",
            "CODEX_HOME": "not set",
            "OPENSPEC_SKILLS_SCOPE": "not set",
        }
        assert not scratch.exists()


@pytest.mark.parametrize("from_variable", [False, True])
def test_an_openspec_skill_in_the_person_s_own_folder_is_named(
    repo: Path, tmp_path: Path, from_variable: bool
) -> None:
    home = tmp_path.parent / f"{tmp_path.name}-home"
    folder = home / ("settings" if from_variable else ".claude")
    for name in ("openspec", "openspec-explore", "another"):
        (folder / "skills" / name).mkdir(parents=True)
    extra = {"CLAUDE_CONFIG_DIR": str(folder)} if from_variable else {}
    done = run(repo, **extra)
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    notes = [line for line in done.stderr.splitlines() if "note: a session here can load" in line]
    assert [line.split(str(folder))[1].split(" ")[0] for line in notes] == [
        "/skills/openspec",
        "/skills/openspec-explore",
    ]


def test_a_person_with_no_openspec_skill_of_their_own_gets_no_note(repo: Path) -> None:
    assert "note:" not in run(repo).stderr


@pytest.mark.parametrize("refresh", [None, "false"], ids=["by default", "with no refresh"])
def test_a_skill_that_differs_from_git_s_record_only_in_its_size_on_disk_passes(
    repo: Path, refresh: str | None
) -> None:
    """A clone that checked the skills out with Windows line endings before the attributes
    keeps them so, and git's index records the size of each such copy, so that once the CLI
    writes a skill again with line feeds, `git status` takes it for changed without reading
    it, though git would commit it unchanged. The skills are compared by content, whatever
    the clone's `diff.autoRefreshIndex` says (R276)."""
    (repo / ".gitattributes").write_text("* text=auto eol=lf\n", encoding="utf-8")
    for args in (["add", "--", ".gitattributes"], ["commit", "-q", "-m", "Attributes"]):
        subprocess.run(["git", *args], cwd=repo, check=True, env=environment())
    if refresh is not None:
        setting = ["git", "config", "diff.autoRefreshIndex", refresh]
        subprocess.run(setting, cwd=repo, check=True, env=environment())
    (repo / SKILL).write_bytes(b"generated\r\n")
    subprocess.run(["git", "update-index", "--", SKILL], cwd=repo, check=True, env=environment())
    status = ["git", "status", "--porcelain", "--", SKILL]
    assert subprocess.run(status, cwd=repo, capture_output=True, env=environment()).stdout == b""
    done = run(repo)
    assert done.returncode == PAST_THE_COMPARISONS, done.stderr
    assert (repo / SKILL).read_bytes() == b"generated\n"
    assert subprocess.run(status, cwd=repo, capture_output=True, env=environment()).stdout


def test_a_replace_ref_hides_no_change_to_a_skill(repo: Path) -> None:
    """Git reads a replace ref's object in place of the one that it replaces, so a ref that
    gave the skill's object what the CLI writes would hide a change: the comparison reads
    git's own objects (R276)."""

    def git(*args: str, stdin: bytes = b"") -> str:
        done = subprocess.run(
            ["git", *args], cwd=repo, input=stdin, capture_output=True, env=environment()
        )
        assert done.returncode == 0, done.stderr
        return done.stdout.decode("ascii").strip()

    git(
        "replace",
        git("rev-parse", f":{SKILL}"),
        git("hash-object", "-w", "--stdin", stdin=b"another text\n"),
    )
    done = run(repo, FAKE_SKILL="another text")
    assert done.returncode == 1, done.stderr
    assert DIFFER in done.stderr
    assert f"M\t{SKILL}" in done.stderr


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        (".claude/skills/openspec-explore/extra.md", "?? .claude/skills/openspec-explore/extra.md"),
        (
            ".claude/skills/openspec-explore/CLAUDE.local.md",
            "!! .claude/skills/openspec-explore/CLAUDE.local.md",
        ),
    ],
)
def test_a_file_that_the_cli_writes_here_among_the_skills_fails(
    repo: Path, written: str, shown: str
) -> None:
    done = run(repo, FAKE_WRITES=written, FAKE_FROM="repo", FAKE_WHEN="validate")
    assert done.returncode == 1, done.stderr
    assert DIFFER in done.stderr
    assert shown in done.stderr


def test_a_tracked_file_of_a_skill_that_the_cli_no_longer_writes_fails(repo: Path) -> None:
    kept = ".claude/skills/openspec-explore/references/kept.md"
    (repo / kept).parent.mkdir(parents=True)
    (repo / kept).write_text("Kept.\n", encoding="utf-8")
    for args in (["add", "--", kept], ["commit", "-q", "-m", "Kept"]):
        subprocess.run(["git", *args], cwd=repo, check=True, env=environment())
    done = run(repo)
    assert done.returncode == 1, done.stderr
    assert f"D\t{kept}" in done.stderr
