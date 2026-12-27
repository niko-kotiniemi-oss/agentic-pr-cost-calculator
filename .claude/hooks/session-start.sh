#!/bin/bash
# Install the vendored plugin and the pinned tools before a cloud session starts.
#
# Synchronous on purpose: plugin state binds at session start, so the install
# has to finish first. Local clones are left alone; a developer runs the same
# commands once by hand (see README.md).
set -uo pipefail

if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

# Claude Code gives the agent a start hook's output only where the hook exits 0, so
# this hook always exits 0, its steps write to the error output, and its own output
# holds nothing but the message, as JSON for the agent and the person alike, that
# names what it did not install, so that the agent stops and tells the owner rather
# than install a tool another way (DR-330).
tell() {
  local message="session-start: this hook did not install $1, so stop and tell the owner"
  message+=" rather than install another way"
  printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart",' \
    "$message"
  printf ' "additionalContext": "%s"}}\n' "$message"
}

# The hook's own folder comes from its path by bash alone, since a command that failed
# inside the `cd` would leave it an empty path, and so the folder that the hook started
# in (T364). `cd` looks for a relative path in the folders that CDPATH names first.
unset CDPATH
own=${BASH_SOURCE[0]}
case "$own" in
  */*) own=${own%/*} ;;
  *) own=. ;;
esac
cd "${CLAUDE_PROJECT_DIR:-$own/../..}" || {
  tell "anything, since it could not enter the project's folder"
  exit 0
}

# Claude Code stops the hook at the limit that .claude/settings.json gives it, and
# a hook stopped there prints nothing; so each step runs only within the hook's
# budget, which ends before that limit, and a step that runs out of it is stopped
# and named like one that failed (DR-330). The hook stops it itself, rather than
# trust the system's `timeout` to, since a process of the step left running would
# hold the hook's output open: at the budget's end, the watch stops the step's
# process group, and once the step's first process has ended, the hook stops every
# process left in the step's session. A process that a shell without job control
# starts in the background leads no process group, so setsid gives the step, and
# the watch, a session of its own whose ID is that process's. A step can end before
# its watch has its session, so the hook stops the watch by its process as well as
# by its group. A process that starts a session of its own leaves the step's, and
# the hook does not stop it.
BUDGET=170
within() {
  local left=$((BUDGET - SECONDS)) step watch status
  [ "$left" -gt 0 ] || return 1
  setsid "$@" &
  step=$!
  setsid sh -c "sleep $left && kill -s KILL -- -$step" &
  watch=$!
  wait "$step"
  status=$?
  kill -s KILL -- "$watch" "-$watch" 2>/dev/null
  wait "$watch" 2>/dev/null
  pkill -KILL -s "$step"
  return "$status"
}

# Each step runs whatever the others did, and each that failed is named.
failed=()

{
  within claude plugin marketplace add ./ &&
    within claude plugin install superpowers@vendored
} >&2 || failed+=("the vendored Superpowers plugin")

within npm ci --ignore-scripts --no-audit --no-fund >&2 ||
  failed+=("the npm packages of package-lock.json")

{
  within python3 -m venv .venv &&
    within .venv/bin/pip install -q --require-hashes --only-binary :all: -r requirements-dev.txt
} >&2 || failed+=("the Python development tools of requirements-dev.txt")

# ShellCheck comes from its own release, pinned by its hash, by its script alone
# (DR-331).
within python3 -I scripts/install_shellcheck.py >&2 ||
  failed+=("ShellCheck by scripts/install_shellcheck.py")

if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  # The shell that reads the line gets each folder as it is, whatever signs its name holds.
  printf -v line 'export PATH=%q:%q:%s' "$PWD/.venv/bin" "$PWD/node_modules/.bin" "\"\$PATH\""
  grep -qxF -- "$line" "$CLAUDE_ENV_FILE" 2>/dev/null ||
    printf '%s\n' "$line" >>"$CLAUDE_ENV_FILE" ||
    failed+=("the tools on the session's PATH, since it could not write CLAUDE_ENV_FILE")
fi

if [ "${#failed[@]}" -gt 0 ]; then
  named=${failed[0]}
  for each in "${failed[@]:1}"; do
    named+=", nor $each"
  done
  tell "$named"
fi

exit 0
