#!/usr/bin/env bash
# The one definition of "OpenSpec passes". CI and a person at a terminal run this
# same script.
#
#   1. The CLI is the version package-lock.json pins.
#   2. The generated skills, `openspec` and each `openspec-*`, are exactly what
#      that CLI writes into an empty scratch project, kept here as plain files. It
#      writes nothing else there or in its scratch home but what this script
#      lists, and nothing else in the working tree changes between the CLI's first
#      call and the script's end, apart from the files inside a folder that git
#      ignores as a whole and that was there before.
#   3. The generated skills hold no character that the list of what others' files
#      may hold refuses.
#   4. Every spec and change validates under --strict, and there was something
#      to validate.
#   5. That CLI lists and shows every spec and change, and each requirement, as
#      tests/test_spec_form.py reads them, and there was something to compare.
#
# Run it alone: a file that another process writes in the working tree while it
# runs fails it as one that the CLI writes would.
#
# It is also how the skills are refreshed: after a run, the working tree holds
# what the pinned CLI writes. `openspec update` would put links in their place.
# After an update, stage what the first run names and run this again.
#
# Exit 1 when a property does not hold, 2 when the check cannot run.
set -euo pipefail

# `cd` looks for a relative path in the folders that a person's CDPATH names first.
unset CDPATH

# What the check writes goes here. It is made before the `cd` to the root, since a relative
# TMPDIR names a folder from where the check is started, and removed at the end, so a failure
# to make it has to stop the run: an empty name in the next `cd` would put the path of the
# folder where the check is started in its place.
SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/tmp.XXXXXXXXXX")" || SCRATCH=
if [ -z "$SCRATCH" ]; then
  echo "verify-openspec: cannot make a temporary folder" >&2
  exit 2
fi
trap 'rm -rf "$SCRATCH"' EXIT
SCRATCH="$(cd "$SCRATCH" && pwd -P)"

cd "$(dirname "${BASH_SOURCE[0]}")/.."

OPENSPEC=node_modules/.bin/openspec
if [ ! -x "$OPENSPEC" ]; then
  echo "verify-openspec: no OpenSpec CLI at $OPENSPEC; run npm ci --ignore-scripts" >&2
  exit 2
fi

# Every call of the CLI goes through a wrapper that gives it a home and settings of
# its own, for this run alone, so that a user's own cannot change what is generated
# and it writes nothing into theirs. Node takes the home from USERPROFILE on Windows.
# Git and everything else here keep the user's own. Usage reporting is off.
CLI="$SCRATCH/bin/openspec"
# The folder of the node that the user's own home gives, since a version manager's
# stand-in for node can look there for the one to start. Empty where there is none.
node=$(node -p process.execPath 2>/dev/null) || node=
wrapper() {
  echo '#!/usr/bin/env bash'
  case "$node" in /*) printf 'export PATH=%q:%s\n' "${node%/*}" "\"\$PATH\"" ;; esac
  printf 'export HOME=%q USERPROFILE=%q\n' "$SCRATCH/home" "$SCRATCH/home"
  printf 'export TMPDIR=%q TMP=%q TEMP=%q\n' "$SCRATCH/temporary" "$SCRATCH/temporary" "$SCRATCH/temporary"
  printf 'export XDG_CONFIG_HOME=%q XDG_DATA_HOME=%q\n' "$SCRATCH/config" "$SCRATCH/data"
  printf 'export XDG_STATE_HOME=%q XDG_CACHE_HOME=%q\n' "$SCRATCH/state" "$SCRATCH/cache"
  echo 'export DO_NOT_TRACK=1 OPENSPEC_TELEMETRY=0 OPENSPEC_NO_UPDATE_CHECK=1'
  echo 'unset CLAUDE_CONFIG_DIR CODEX_HOME OPENSPEC_SKILLS_SCOPE'
  printf 'exec %q "$@"\n' "$PWD/$OPENSPEC"
}
# The wrapper is written at once, since bash goes on past a failure in a condition, so
# that a line that could not be written alone would leave a wrapper without it, and `set -e`
# is set again in the substitution, where bash drops it.
text=$(set -e; wrapper)
if ! { mkdir "$SCRATCH"/{bin,project,home,temporary} && printf '%s\n' "$text" >"$CLI" && chmod +x "$CLI"; }; then
  echo "verify-openspec: cannot write in the temporary folder $SCRATCH" >&2
  exit 2
fi

# What git holds of the generated skills, and nothing else under `.claude/skills/`.
SKILLS=(':(glob).claude/skills/openspec/**' ':(glob).claude/skills/openspec-*/**')

# Everything outside the generated skills, as git sees it: each path that differs
# from HEAD or that git does not track, a folder that an ignore rule names as one
# entry, and each file with a hash of what it holds. A file that the CLI writes
# anywhere else, such as an AGENTS.md that no context file names, changes it,
# while a person's own uncommitted work, there before and after, does not.
outside_skills() {
  python3 -I - "${SKILLS[@]}" <<'PY'
import hashlib
import os
import subprocess
import sys

fields = subprocess.run(
    [
        "git", "status", "--porcelain=v1", "-z", "--untracked-files=all",
        "--ignored=matching", "--", ".",
        *(skills.replace(":(", ":(exclude,", 1) for skills in sys.argv[1:]),
    ],
    check=True,
    capture_output=True,
).stdout.split(b"\0")
entries = []
at = 0
while at < len(fields):
    entry = fields[at]
    at += 1
    if not entry:
        continue
    status, path = entry[:2].decode(), os.fsdecode(entry[3:])
    shown = path
    # A rename or a copy, in the index or in the working tree alone, is followed by
    # the path that it came from.
    if "R" in status or "C" in status:
        shown = f"{path} from {os.fsdecode(fields[at])}"
        at += 1
    if os.path.islink(path):
        held = "a link to " + os.readlink(path)
    elif os.path.isfile(path):
        with open(path, "rb") as file:
            held = hashlib.sha256(file.read()).hexdigest()
    else:
        held = ""
    # In printable ASCII, so that no name or target hides anything in what is said (T264).
    entries.append(ascii(f"{status} {shown} {held}".rstrip())[1:-1])
print("\n".join(sorted(entries)))
PY
}
# Everything that the CLI has written into its scratch project, home, settings, data,
# state, cache and temporary folders but the skills and the files that it is known to
# keep there, and each link that leads out of the one it is in or nowhere, so that a release that also writes an instruction file,
# a server's file, a hook or a skill for the whole account fails here, where nobody
# has loaded it. Fails when it names one.
unlisted_writes() {
  python3 -I - "$SCRATCH" <<'PY'
import os
import re
import sys

# Resolved, as each link's target is, so that the two are written alike on Windows too.
scratch = os.path.realpath(sys.argv[1])
LISTED = re.compile(
    r"project/\.agents/skills/(?:\.openspec-target|openspec(?:-[^/]+)?/.+)"
    r"|project/\.claude/skills/openspec(?:-[^/]+)?(?:/.+)?"
    r"|project/openspec/(?:config\.yaml|specs/\.gitkeep|changes/archive/\.gitkeep)"
    r"|config/openspec/config\.json|data/openspec/projects\.json"
)
problems = []
for top in ("project", "home", "config", "data", "state", "cache", "temporary"):
    root = os.path.join(scratch, top)
    for folder, folders, files in os.walk(root):
        linked = [name for name in folders if os.path.islink(os.path.join(folder, name))]
        for name in files + linked:
            path = os.path.join(folder, name)
            shown = os.path.relpath(path, scratch).replace(os.sep, "/")
            target = os.path.realpath(path)
            said = ascii(shown)[1:-1]  # So that no name hides anything in it (T264).
            if not LISTED.fullmatch(shown):
                problems.append(f"{said}, which this check does not list")
            elif os.path.commonpath([root, target]) != root or not os.path.exists(target):
                problems.append(f"{said}, a link that leads out of {top}/ or nowhere")
if problems:
    print("verify-openspec: the pinned CLI wrote in its scratch folders:", file=sys.stderr)
    print("\n".join(sorted(problems)), file=sys.stderr)
    sys.exit(1)
PY
}
# Names each file of the skills that differs from what git tracks. Compared with the
# index by content, so a staged tree is checked as it will be committed, and a skill
# that differs from git's record only in its size on disk, as one that a clone checked
# out with Windows line endings before the attributes keeps, is not taken for one that
# changed, whatever the clone's diff.autoRefreshIndex says, and with git's own objects,
# not those that a replace ref gives (R276); untracked (??) and ignored (!!) files
# there, and those of which git was told the name alone ( A), one that git would show as
# another renamed among them, are named too. Succeeds when they differ, or when git
# cannot say.
untracked_skills() {
  git status --porcelain --no-renames --untracked-files=all --ignored -- "${SKILLS[@]}" |
    awk '/^(\?\?|!!| A) /'
}
skills_differ() {
  local drift unlisted readable=yes
  drift=$(git -c diff.autoRefreshIndex=true --no-replace-objects diff --name-status -- "${SKILLS[@]}") || readable=
  # shellcheck disable=SC2310,SC2311 # it is one pipeline, whose failure pipefail gives
  unlisted=$(untracked_skills) || readable=
  if [ -z "$readable" ]; then
    echo "verify-openspec: cannot compare the generated skills with what git tracks" >&2
    return 0
  fi
  [ -n "$drift$unlisted" ] || return 1
  echo "verify-openspec: the generated skills differ from what the pinned CLI writes:" >&2
  [ -z "$drift" ] || echo "$drift" >&2
  [ -z "$unlisted" ] || echo "$unlisted" >&2
  echo "verify-openspec: after an update of OpenSpec, stage each by its path once you have read it, and run this again" >&2
  # They differ, whether or not the message could be written (T364).
  return 0
}
# The first snapshot is taken before the CLI's first call and before any skill
# is emptied, and the second when the script ends, on whatever path it ends, so
# that a file that any call of the CLI writes fails the check.
# shellcheck disable=SC2310,SC2311 # it is one command, whose status it gives
before=$(outside_skills) || {
  echo "verify-openspec: cannot read the working tree" >&2
  exit 2
}
compared=
compare_at_the_end() {
  code=$?
  trap - EXIT
  local after readable=yes
  # shellcheck disable=SC2310,SC2311 # it is one command, whose status it gives
  after=$(outside_skills) || readable=
  if [ -z "$readable" ]; then
    echo "verify-openspec: cannot read the working tree" >&2
    code=2
  elif [ "$before" != "$after" ]; then
    echo "verify-openspec: files outside the generated skills changed during the run, by the pinned CLI or by another process running beside it:" >&2
    diff <(printf '%s\n' "$before") <(printf '%s\n' "$after") |
      sed -n -e 's/^< /- /p' -e 's/^> /+ /p' >&2 || true
    code=1
  fi
  # What the calls after the comparison wrote among the skills or in the scratch
  # folders; what the ones before it wrote has been named by then.
  if [ -n "$compared" ]; then
    # shellcheck disable=SC2310 # it reads each of its commands that can fail
    if skills_differ; then code=1; fi
    # shellcheck disable=SC2310 # it is one command, whose status it gives
    unlisted_writes || code=1
  fi
  rm -rf "$SCRATCH"
  exit "$code"
}
trap compare_at_the_end EXIT

pinned=$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["packages"]["node_modules/@fission-ai/openspec"]["version"])' package-lock.json)
installed=$("$CLI" --version 2>"$SCRATCH/said") || {
  echo "verify-openspec: $OPENSPEC does not run here, started by a script in $SCRATCH/bin:" >&2
  cat "$SCRATCH/said" >&2
  exit 2
}
if [ "$installed" != "$pinned" ]; then
  echo "verify-openspec: installed $installed, package-lock.json pins $pinned" >&2
  exit 2
fi

# The skills that are there now. An unmatched pattern stays as it is written, and
# names nothing.
present=()
for skill in .claude/skills/openspec .claude/skills/openspec-*; do
  if [ -e "$skill" ] || [ -L "$skill" ]; then present+=("$skill"); fi
done
# Nothing is removed through a link, and no file is that git does not track.
linked=()
for path in .claude .claude/skills ${present[@]+"${present[@]}"}; do
  if [ -L "$path" ]; then linked+=("$path"); fi
done
if [ "${#linked[@]}" -gt 0 ]; then
  restored=.claude/skills
  if [ -L .claude ]; then restored=.claude; fi
  {
    echo "verify-openspec: these are links, as openspec update makes of a skill's folder:"
    printf '  %s\n' "${linked[@]}"
    echo "Delete each link, bring the plain files back by"
    echo "  git restore --source=HEAD --staged --worktree -- $restored"
    echo "and delete .agents/skills/openspec, .agents/skills/openspec-* and .agents/skills/.openspec-target where they are there."
  } >&2
  exit 1
fi
for path in ${present[@]+"${present[@]}"}; do
  if [ ! -d "$path" ]; then
    echo "verify-openspec: $path is no folder, and only the generated skills' folders have such a name here; move or delete it first" >&2
    exit 1
  fi
done
cannot_read() {
  echo "verify-openspec: cannot read what git tracks among the generated skills" >&2
  exit 2
}
tracked=$(git ls-files -- "${SKILLS[@]}") || cannot_read
if [ -z "$tracked" ]; then
  echo "verify-openspec: git tracks no generated OpenSpec skill" >&2
  exit 1
fi
# shellcheck disable=SC2310,SC2311 # it is one pipeline, whose failure pipefail gives
own=$(untracked_skills) || cannot_read
if [ -n "$own" ]; then
  echo "verify-openspec: git does not track these files among the generated skills:" >&2
  echo "$own" >&2
  echo "verify-openspec: stage each that this check wrote, as it does after an update of OpenSpec, and move or delete each other one first" >&2
  exit 1
fi
# A skill of the same name in the person's own folder is not this check's to judge,
# and a session can load it in place of the one that is checked here.
for skill in "${CLAUDE_CONFIG_DIR:-${HOME:-}/.claude}"/skills/openspec{,-*}; do
  if [ -e "$skill" ] || [ -L "$skill" ]; then
    echo "verify-openspec: note: a session here can load your own $skill in place of this repository's skill" >&2
  fi
done

echo "--- the generated skills are what the pinned CLI writes ---"
# The configuration is declared, not inferred, so that the skills never depend on
# the profile that a release of the CLI starts with.
"$CLI" config set profile custom >/dev/null
"$CLI" config set workflows '["explore","propose","apply","update","sync","verify","archive"]' >/dev/null
# The CLI keeps the skills in .agents/skills/ and puts links to them in
# .claude/skills/. They are written into an empty project, so that every byte comes
# from the CLI, and copied here as plain files, since git tracks no link here (R252).
(cd "$SCRATCH/project" && "$CLI" init --tools claude --scope project --force . >/dev/null)
unlisted_writes
written=("$SCRATCH"/project/.claude/skills/*)
if [ ! -e "${written[0]}" ]; then
  echo "verify-openspec: the pinned CLI wrote no skill" >&2
  exit 1
fi
for skill in ${present[@]+"${present[@]}"}; do rm -rf "$skill"; done
mkdir -p .claude/skills
cp -RL "${written[@]}" .claude/skills/
failed=
# shellcheck disable=SC2310 # it reads each of its commands that can fail
if skills_differ; then failed=yes; fi
# Each character that the list of what others' files may hold refuses is named in the
# run that writes it, though the skills of an update differ too, so that it is known
# before a push (R338, DR-349). -B as below.
if ! python3 -B scripts/characters.py .claude/skills; then
  echo "verify-openspec: the skills are written, but the reading of their characters did not pass, as given above" >&2
  failed=yes
fi
[ -z "$failed" ] || exit 1
compared=yes

echo "--- every spec and change validates, strictly ---"
report="$SCRATCH/validate.json"
if "$CLI" validate --all --strict --json >"$report"; then status=0; else status=$?; fi
if [ "$status" -ne 0 ]; then
  "$CLI" validate --all --strict >&2 || true
  exit "$status"
fi
count=$(python3 -I -c 'import json, sys; print(len(json.load(open(sys.argv[1])).get("items") or []))' "$report")
if [ "$count" -eq 0 ]; then
  echo "verify-openspec: validation passed having examined nothing" >&2
  exit 1
fi
echo "verify-openspec: $count item(s) valid"

echo "--- the CLI reads every spec as the test of the specs' form reads it ---"
# -B, so that no bytecode that its imports would write lands in the working tree.
python3 -B scripts/spec_form.py "$CLI"
