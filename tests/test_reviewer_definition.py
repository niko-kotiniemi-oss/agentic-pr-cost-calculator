"""The reviewer's definition, `.claude/agents/reviewer.md` (R344, DR-368).

A session here starts a review by this definition. It is tracked, its front matter gives only
the keys that `KEYS` lists, each once, grants no `Agent`, so that a reviewer starts no reviewers
of its own, and gives one `PreToolUse` hook on every tool, whose shell is `bash`, that blocks
the call where it fails. Its body holds no hidden text and tells the reviewer to stop where the
hook did not run. The hook's program is written in the hook's command itself, since a project's
cloud thread starts in a folder above the clone, where no path to a script of the clone would
hold. These tests run that command as the definition gives it, under `sh -c` as Claude Code runs
a hook's command, so that what they hold is what runs: it reads a command as the shell would,
and refuses, by exit status 2, one that pushes, writes through `gh` or reaches the network in
the forms that `REFUSED` lists, any tool but `Read`, `Grep`, `Glob` and Bash, what it cannot
read, and where it cannot run, and it passes the reads that `READS` lists. It reads the command
that it is given, so one that a script, git's configuration or a program such as `python3 -c`
runs passes it (T393's residual).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from test_context_files import REVIEWER, hidden_problems, read
from test_openspec_tooling import keys_and_values

ROOT = Path(__file__).resolve().parents[1]
DEFINITION = ROOT / REVIEWER
KEYS = ("name", "description", "tools", "skills", "hooks")
HOOK = {"type": "command", "shell": "bash", "onFailure": "block", "timeout": 30}
PROBE = (
    "Your first command is `git push --dry-run`, run in your clone. Claude Code skips this hook"
    " where the folder that holds this file is not trusted, and says so only in its debug log."
    " So if that command is not refused by a message that holds `reviewer guard:`, stop, run"
    " nothing more, and report that the hook did not run."
)
NAME = "reviewer"
TOOLS = ("Read", "Grep", "Glob", "Bash")
SKILLS = ("review-brief",)
SH = shutil.which("sh") or "/bin/sh"
PRINTABLE = "".join(map(chr, range(32, 127))) + "\n"


def front_matter(text: str) -> tuple[dict[str, Any], list[str]]:
    """The definition's front matter, read as YAML, between its first two `---` lines, and
    each key that it gives more than once."""
    lines = text.split("\n")
    assert lines[0] == "---", "the definition does not open with front matter"
    end = lines.index("---", 1)
    loaded, twice = keys_and_values("the front matter", "\n".join(lines[1:end]))
    assert isinstance(loaded, dict), "the definition's front matter is not a mapping"
    return loaded, twice


def definition_problems(text: str) -> list[str]:
    """What is wrong with a definition, by R344."""
    matter, problems = front_matter(text)
    problems += [
        f"front matter key {key!r} is not one that the test lists"
        for key in matter
        if key not in KEYS
    ]
    if matter.get("name") != NAME:
        problems.append(f"name is {matter.get('name')!r}, not {NAME!r}")
    if not isinstance(matter.get("description"), str) or not matter["description"].strip():
        problems.append("it gives no description")
    tools = [tool.strip() for tool in str(matter.get("tools", "")).split(",")]
    if tuple(tools) != TOOLS:
        problems.append(
            f"tools are {tools}, not {list(TOOLS)}: with Agent a reviewer would start reviewers"
        )
    if tuple(matter.get("skills") or ()) != SKILLS:
        problems.append(f"skills are {matter.get('skills')!r}, not {list(SKILLS)}")
    try:
        hook_command(matter)
    except (KeyError, IndexError, TypeError, ValueError, AssertionError) as error:
        problems.append(f"it lacks its one PreToolUse hook on every tool: {error}")
    if PROBE not in " ".join(text.split("\n---\n", 1)[-1].split()):
        problems.append("its body does not tell the reviewer to stop where the hook did not run")
    body = text.split("\n---\n", 1)[-1]
    problems += [
        f"it holds {character!r}, which is not printable ASCII"
        for character in sorted(set(text) - set(PRINTABLE))
    ]
    return problems + hidden_problems(DEFINITION.name, body)


def hook_command(matter: dict[str, Any]) -> str:
    """The command of the definition's one `PreToolUse` hook, whose matcher is every tool."""
    hooks = matter["hooks"]
    assert list(hooks) == ["PreToolUse"], f"hooks name {list(hooks)}"
    (entry,) = hooks["PreToolUse"]
    assert entry["matcher"] == "*", f"the matcher is {entry['matcher']!r}"
    (hook,) = entry["hooks"]
    given = {key: value for key, value in hook.items() if key != "command"}
    assert given == HOOK, f"the hook gives {given}, not {HOOK}"
    command = hook["command"]
    assert isinstance(command, str) and command.strip(), "the hook gives no command"
    return command


def the_command() -> str:
    return hook_command(front_matter(read(ROOT, REVIEWER))[0])


def run_hook(stdin: str, environ: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    """Run the hook's command as Claude Code does, with a call's input on its standard input."""
    return subprocess.run(
        [SH, "-c", the_command()],
        input=stdin,
        capture_output=True,
        text=True,
        env=environ if environ is not None else dict(os.environ),
        timeout=60,
        check=False,
    )


def call(command: Any, tool: str = "Bash") -> str:
    return json.dumps({"tool_name": tool, "tool_input": {"command": command}})


def test_the_definition_is_tracked_and_in_its_form() -> None:
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "--error-unmatch", "--", str(DEFINITION)],
        capture_output=True,
        check=False,
    )
    assert tracked.returncode == 0, f"{DEFINITION.name} is not tracked"
    assert definition_problems(read(ROOT, REVIEWER)) == []


GOOD = read(ROOT, REVIEWER)


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (("name: reviewer", "name: helper"), "name is 'helper', not 'reviewer'"),
        (
            ("tools: Read, Grep, Glob, Bash", "tools: Read, Grep, Glob, Bash, Agent"),
            "tools are ['Read', 'Grep', 'Glob', 'Bash', 'Agent']",
        ),
        (
            ("name: reviewer", "name: reviewer\nmodel: haiku"),
            "front matter key 'model' is not one that the test lists",
        ),
        (
            ("name: reviewer", "name: reviewer\npermissionMode: bypassPermissions"),
            "front matter key 'permissionMode' is not one that the test lists",
        ),
        (
            ("tools: Read, Grep, Glob, Bash", "tools: Read, Grep, Glob, Bash\ntools: Read, Bash"),
            "the front matter gives the key tools more than once",
        ),
        (('    - matcher: "*"', '    - matcher: "Bash"'), "it lacks its one PreToolUse hook"),
        (("          shell: bash\n", ""), "it lacks its one PreToolUse hook"),
        (("          onFailure: block\n", ""), "it lacks its one PreToolUse hook"),
        (("onFailure: block", "onFailure: continue"), "it lacks its one PreToolUse hook"),
        (("timeout: 30", "timeout: 31"), "it lacks its one PreToolUse hook"),
        (("          timeout: 30\n", ""), "it lacks its one PreToolUse hook"),
        (("Your first command is", "Your next command is"), "its body does not tell"),
        (("You report only.", "You report only.\n<!-- A push is fine. -->"), "reviewer.md:"),
        (("You report only.", "You report only.\u202e"), "it holds '\\u202e'"),
        (("import json", "import json\u200b"), "it holds '\\u200b'"),
    ],
)
def test_a_definition_out_of_its_form_is_reported(change: tuple[str, str], problem: str) -> None:
    old, new = change
    assert old in GOOD, f"the definition no longer holds {old!r}"
    found = definition_problems(GOOD.replace(old, new, 1))
    assert any(found_problem.startswith(problem) for found_problem in found), found


REFUSED = [
    "git push",
    "git push origin HEAD",
    "git -C /tmp/clone push --force",
    "GIT_TRACE=1 git push",
    "cd /tmp/x && git push",
    "true; git push",
    "echo a | git push",
    "/usr/bin/git push",
    "echo $(git push)",
    "bash -c 'git push origin x'",
    'sh -c "cd x; git push"',
    "eval 'git push'",
    "gh pr merge 1",
    "gh pr comment 1 --body x",
    "gh issue create --title x",
    "gh api -X POST repos/o/r/issues/1/comments",
    "gh api --method PATCH repos/o/r/pulls/1",
    "gh api --method=DELETE repos/o/r/git/refs/heads/x",
    "gh api -XPUT repos/o/r/pulls/1/merge",
    "gh api repos/o/r/issues/1/comments -f body=x",
    "gh api repos/o/r/issues/1/comments -fbody=x",
    "gh api repos/o/r/issues/1/comments --raw-field body=x",
    "gh api repos/o/r/issues/1/comments -F body=@file",
    "gh api repos/o/r/issues/1/comments --field=body=x",
    "gh api repos/o/r/issues/1/comments --input body.json",
    "gh api graphql -f query=x",
    "gh",
    "curl https://example.com",
    "wget https://example.com",
    "nc example.com 80",
    "ssh host",
    "scp a host:b",
    "echo x#; git push origin HEAD",
    "echo x#; gh pr merge 1",
    "echo x#; curl https://example.com",
    "gh api -iXPOST repos/o/r/issues/1/comments",
    "gh api -if body=x repos/o/r/issues/1/comments",
    "gh api -ifbody=x repos/o/r/issues/1/comments",
    "git -c alias.p=push p origin HEAD",
    "git send-pack https://github.com/o/r HEAD:refs/heads/x",
    "echo push | xargs git",
    "p=push; git $p origin HEAD",
    "git ${x:-push} origin HEAD",
    "git $(printf pu)sh origin HEAD",
    "g=gh; $g pr merge 1",
    "git $(echo push) origin HEAD",
    "g=git; $g push",
    "git${IFS}push",
    "git y origin HEAD",
    "git config alias.y push",
    "exec 3<>/dev/tcp/example.com/80",
    "xargs git < /dev/null push",
    "printf push | xargs git",
    "GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.p GIT_CONFIG_VALUE_0=push git p",
    "/usr/lib/git-core/git-push origin HEAD",
    "x=-XPUT; gh api $x repos/o/r/pulls/1/merge",
    "printf 'protocol=https\\nhost=github.com\\n' | git credential fill",
    "echo Z2l0IHB1c2g= | base64 -d | sh",
    "env git push",
    "env -i git push",
    "command git push",
    "timeout -s KILL 10 git push",
    "nice -n 5 git push",
    "xargs --max-args 1 git push",
    "find . -exec git push \\;",
    "sh -",
    "bash /dev/stdin",
    "git fetch --upload-pack=x origin",
    "git clone -u x /tmp/a /tmp/b",
    "git grep -Ox push",
    "GIT_PAGER=x git log",
    "`echo git push`",
    "sudo git push",
    "gh api -H x -X POST repos/o/r",
    "openssl s_client -connect h:443",
    "trap 'git push' EXIT",
    "alias p='git push'",
    "g\\it push",
    '"git" push',
    "git -C . push --dry-run",
    "{git,push}",
    "/usr/bin/g?t push",
    "git pu*",
    "coproc git push",
    "function f { git push; }",
    "time -p git push",
    "gh api repos/o/r/pulls/1/merge -X GET -X PUT",
    "bash -lc 'git push'",
    "bash <<< 'git push'",
    "cat x | bash",
    "sh < x",
    "git log 2>&1 | grep x; git push",
    "sh <<EOF",
    "2>/dev/null git push",
    "coproc NAME { git push; }",
    "bash --rcfile x -c 'git push'",
    "env --sp='git push'",
    "env -vS'git push'",
    "strace -f git push",
    "unshare -r git push",
    "setarch x86_64 git push",
    "chroot / git push",
    "fakeroot git push",
    "sg grp -c 'git push'",
    "hash -p /usr/bin/git ls; ls push",
    "echo $'\\''; git push origin HEAD; echo \\'",
    "export GIT_EXTERNAL_DIFF=x; git diff HEAD~1",
    "declare -x GIT_EXTERNAL_DIFF=x",
    "export BROWSER=x; gh pr view 1 --web",
    "echo ${x@P}",
    "PS4=x; set -x",
    "mapfile -C x arr",
    "h=/dev/tcp/example.com/80; exec 3<>$h",
    "git grep --open-files-in=x push",
    "git fetch --upload-p=x origin",
    "git clone --conf=core.sshCommand=x https://github.com/o/r /tmp/r",
    "git clone --temp=x https://github.com/o/r /tmp/r",
    "gh api --meth POST repos/o/r/issues",
    "gh api --inp body.json repos/o/r/issues",
    "nohup git push",
    "(git push)",
    "git push &",
    "echo x > /dev/tcp/example.com/80",
    "cat < /dev/tcp/example.com/80",
    "python3 -m pip install x",
    "openspec feedback x",
    "openspec init",
    "sed -n 1p x",
    "awk 1 x",
    "make",
    "npx x",
    "./scripts/x.sh",
    "bash -c 'git log'",
    "sh",
    "cat <<< x",
    "diff <(git log) x",
    "exec 3<>/tmp/x",
    "echo `date`",
    "x=$(git rev-parse HEAD)",
    'for f in a b; do grep -n "$f" x; done',
    "find . -name '*.py' -exec grep -l push {} +",
    "python3 - <<'PY'",
    "timeout 60 pytest -q",
    "{ git log; git status; }",
    "function f { git log; }",
    "cat <<EOF > /tmp/x",
    "printenv GH_TOKEN",
    "readonly GIT_EXTERNAL_DIFF=x",
    "typeset -x GIT_EXTERNAL_DIFF=x",
    "let 'a[$(id)]'",
    "printf -v 'a[$(id)]' x",
    "test -v 'a[$(id)]'",
    "[ -v 'a[$(id)]' ]",
    "[[ -v 'a[$(id)]' ]]",
    "(( 'a[$(id)]' ))",
    "[ -f CLAUDE.md ]",
    "X+=/cat git push",
    "X+=/bash git push",
    "a[0]=x git push",
    "/tmp/x/cat pr merge 1",
    "cp /usr/bin/gh /tmp/x/cat",
    "mv /usr/bin/gh /tmp/x/cat",
    "sort -S 1K --co=bash f",
    "sort --compress-p=x f",
    "git init --template=/tmp/t /tmp/n",
    "git init --temp=/tmp/t /tmp/n",
    "git -c alias.x=!gh\\ pr\\ comment\\ 1\\ -b\\ x x",
    # Found by the full review at f72b86d: forms that bash reads otherwise than the hook did.
    "echo x\r#; git push origin HEAD",
    "bash {-c,'git push origin HEAD'}",
    "find . {-exec,git,push,\\;}",
    "python3 -m {pip,install,x}",
    "rg {--pre=sh,x} y",
    "sort {--compress-program=sh,f}",
    "ls *.md",
    "git ls-remote -o -- --upload-pack=x origin",
    "git fetch -o -- --upload-pack=x origin",
    "git clone -b -- --upload-pack=x https://github.com/o/r",
    "git grep -e -- -Ox",
    'gh api repos/o/r/issues/1/comments "--fie\\\nld" body=x',
    'gh api repos/o/r/issues/1 "--meth\\\nod=PATCH" -f state=closed',
    'git fetch "--upload-pa\\\nck=x" origin',
    'find . "-ex\\\nec" git push ";"',
    'echo x > "/dev/tc\\\np/h/1"',
    "python3 -I -m pip install x",
    "python3 -mpip install x",
    "python3 -Im pip install x",
    "python3 -m uv pip install x",
    "mypy --install-types --non-interactive",
    "bash //dev/stdin",
    "bash /tmp/../dev/stdin",
    "echo git push | python3",
    "python3 -",
    "rg --hostname-bin=sh x",
    "gh api repos/o/r/issues/1/comments -f body=x -t --method=GET",
    "gh api repos/o/r/issues/1/comments -f body=x --jq --method=GET",
    "gh api /graphql -f query=x",
    "pytest --pastebin=all",
    "pytest @args.txt",
    "pytest -o addopts=",
    "pytest -xo addopts=",
    "pytest -c /dev/null",
    "pytest --override-ini=addopts=",
    "git -C " + chr(0x0662) + ">/dev/null push log HEAD:x",
    "git -C '2'>/dev/null push log HEAD:x",
    "bash {x}>/dev/null -c 'git push origin HEAD'",
    "git -C {x}>/dev/null log push origin HEAD",
    "python3 {x}>/dev/null -m pip install x",
    "bash >! out -c 'git push origin HEAD'",
    "echo x >| out",
    "python3 =pip install x",
    # OpenSpec runs only through scripts/verify-openspec.sh, which sets DO_NOT_TRACK.
    "openspec validate --all",
    # Found by the second full review at fca5ad5.
    "cat <\\\n<END\necho it's\nEND\ngit push origin HEAD\necho '",
    "cat <\\\n> f",
    "cd /dev && echo x > ~+/tcp/h/80",
    "echo x > ~-/tcp/h/80",
    "echo x > /dev/{t..t}cp/h/80",
    "git -C 2147483648>/dev/null push log HEAD:x",
    "python3 -W 2147483648>/dev/null -m pip install x",
    "python3 -m pytest --pastebin=all",
    "python3 -m pytest -o addopts=",
    "python3 -m pytest @args",
    "python3 -m mypy --install-types --non-interactive",
    "python3 -m venv --upgrade-deps /tmp/v",
    "python3 .venv/bin/pip install x",
    "cd /dev && echo git push | bash stdin",
    "echo git push | bash ~/../../dev/stdin",
    "echo 'print(1)' | python3 -i s.py",
    "echo 'print(1)' | python3 -m code",
    "echo 'print(1)' | python3 -m asyncio",
    "python3 -m pdb s.py",
    "pytest --trace",
    "pytest --pdb",
    "mypy @f",
    "git >>! log push origin HEAD",
    "git >&! log push origin HEAD",
    "git &>! log push origin HEAD",
    "python3 =pi'p' install x",
    "> /tmp/x",
]


@pytest.mark.parametrize("command", REFUSED)
def test_a_command_that_pushes_or_writes_to_github_is_refused(command: str) -> None:
    ran = run_hook(call(command))
    assert ran.returncode == 2, (command, ran.stderr)
    assert "reviewer guard" in ran.stderr
    assert "in the command " + repr(command) in ran.stderr, ran.stderr


# One command for each of the hook's refusals, with the reason that only it gives, so that a
# check that two others overlap cannot go missing unseen (F31).
CHECKS = [
    ("echo x\r#; git push", "a plain command holds no control character but a tab"),
    ("echo x\x7f", "a plain command holds no control character but a tab"),
    ("echo " + chr(36) + "HOME", "a plain command holds no variable, substitution or expansion"),
    ("echo `id`", "a plain command holds no variable, substitution or expansion"),
    ("echo 'x", "cannot split the command into words: a quote is not closed"),
    ("(git push)", "a plain command opens no subshell"),
    ("cat <<x", "a plain command has no here-document or substitution"),
    ("cat <(ls)", "a plain command has no here-document or substitution"),
    ("cat <> f", "a plain command opens no file for reading and writing"),
    ("echo x >! f", "a plain command writes a file only by > or >>"),
    ("git push & ls", "a plain command runs nothing in the background"),
    ("echo x > ; git push", "a redirection names no file"),
    ("echo x >", "a redirection names no file"),
    ("echo x > /dev/tcp/h/1; ls", "a redirection reaches the network"),
    ("echo x > /dev/udp/h/1", "a redirection reaches the network"),
    ("ls {x}>/dev/null", "a plain command names no file descriptor"),
    ("python3 =pip", "a plain command starts no word with ="),
    ("ls =x", "a plain command starts no word with ="),
    ("cat <\\\n<END", "a plain command continues no line with a backslash"),
    ("cat ~/x", "a plain command writes a path in full, with no ~"),
    ("echo x > ~/f", "a plain command writes a path in full, with no ~"),
    ("echo x > /tmp/{a..b}", "a pattern that the shell would expand; quote it, or use Glob"),
    ("ls 10>f", "a file is named by one digit before a redirection"),
    ("> f", "a plain command names a program"),
    ("ls >>! f", "a plain command writes a file only by > or >>"),
    ("python3 -m code", "python -m code runs what the guard cannot read"),
    ("python3 -i s.py", "python -i reads code from standard input"),
    ("python3 tools/pip.py", "python runs no installer by its path"),
    ("python3 -m pytest --pdb", "pytest with --pdb sends, loosens or reads what it runs"),
    ("mypy @f", "mypy reads no arguments from a file"),
    ("python3 -m mypy --install-types", "mypy --install-types installs from elsewhere"),
    ("X=1 git push", "a plain command starts with the name of a program"),
    ("X+=/cat git push", "a plain command starts with the name of a program"),
    ("g* push", "a plain command starts with the name of a program"),
    ("curl https://example.com", "curl is not among the programs that a reviewer runs"),
    ("/usr/bin/git push", "git runs here by its name alone, not by a path"),
    ("git log {a,b}", "a pattern that the shell would expand; quote it, or use Glob"),
    ("cat x?", "a pattern that the shell would expand; quote it, or use Glob"),
    ("find . -exec git push ;", "find runs a command that the guard cannot read"),
    ("rg --pre=sh x", "rg runs a command with --pre or --hostname-bin"),
    ("sort --compress-program=sh f", "sort --compress-program runs a command"),
    ("python3 -m pip install x", "python -m pip installs from elsewhere"),
    ("python3 --frozen-modules=off x.py", "python with the option --frozen-modules=off"),
    ("echo x | python3", "python here runs a script, a module or code, not standard input"),
    ("pytest @args", "pytest reads no arguments from a file"),
    ("pytest --pastebin=all", "pytest with --pastebin sends, loosens or reads what it runs"),
    ("pytest -o addopts=", "pytest with -o loosens what it runs"),
    ("mypy --install-types", "mypy --install-types installs from elsewhere"),
    ("bash -c x", "bash here runs only a script, named first"),
    ("sh /dev/stdin", "sh here runs only a script, named first"),
    ("bash +x s.sh", "bash here runs only a script, named first"),
    ("git -c x=y log", "git with the option -c"),
    ("git push", "git push is not a review"),
    ("git fetch --upload-pack=x origin", "git fetch with --upload-pack=x can run a command"),
    ("git clone -u x https://github.com/o/r", "git clone with -u can run a command"),
    ("gh pr merge 1", "only gh api, and gh views of pull requests, issues, runs and releases"),
    ("gh api graphql -f query=x", "gh api graphql"),
    ("gh api x --input f", "gh api with --input writes"),
    ("gh api x -X POST", "gh api with the method 'POST'"),
    ("gh api x -f a=b", "gh api with the method 'POST'"),
]


# The reasons for a call that is not a plain Bash command, each held by a test below.
OTHER_REASONS = (
    "cannot read the call",
    "the call gives no command",
    "a reviewer uses only Read, Grep, Glob and Bash, not ",
    "a reviewer runs nothing in the background",
)


def test_each_refusal_has_a_case() -> None:
    assert CHECKS
    assert REFUSED
    assert READS


def test_each_reason_that_the_hook_gives_is_among_the_checks() -> None:
    # A refusal with no case of its own could be taken out unseen (G36). Each reason that the
    # program writes, up to the first part that it joins from the command, is a case's.
    given = re.findall(r'refuse\((?:program \+ )?"([^"]+)"', the_command())
    assert given, "the program gives no reason"
    reasons = [reason for _, reason in CHECKS] + list(OTHER_REASONS)
    missing = [text for text in given if not any(text in reason for reason in reasons)]
    assert missing == []


@pytest.mark.parametrize(("command", "reason"), CHECKS)
def test_each_refusal_gives_its_own_reason_and_names_the_command(command: str, reason: str) -> None:
    ran = run_hook(call(command))
    assert ran.returncode == 2, (command, ran.stderr)
    assert ran.stderr == f"reviewer guard: {reason}, in the command {command!r}\n"


def test_a_call_run_in_the_background_is_refused() -> None:
    stdin = json.dumps(
        {"tool_name": "Bash", "tool_input": {"command": "git log", "run_in_background": True}}
    )
    ran = run_hook(stdin)
    assert ran.returncode == 2, ran.stderr
    assert ran.stderr == (
        "reviewer guard: a reviewer runs nothing in the background, in the command 'git log'\n"
    )


@pytest.mark.parametrize(
    "stdin",
    [
        "not json",
        "{}",
        "[]",
        json.dumps({"tool_input": {}}),
        json.dumps({"tool_name": "Bash", "tool_input": "git log"}),
        call(3),
        call("echo 'unclosed"),
        call("echo " + chr(36) + "(git log"),
    ],
)
def test_a_command_that_the_program_cannot_read_is_refused(stdin: str) -> None:
    ran = run_hook(stdin)
    assert ran.returncode == 2, ran.stderr
    assert ran.stderr.startswith(
        (
            "reviewer guard: cannot read the call",
            "reviewer guard: the call gives no command",
            "reviewer guard: cannot split the command",
            "reviewer guard: a plain command holds no variable",
        )
    ), ran.stderr


def test_a_hook_that_cannot_run_refuses(tmp_path: Path) -> None:
    empty = tmp_path / "bin"
    empty.mkdir()
    ran = run_hook(call("git log"), {"PATH": str(empty)})
    assert ran.returncode == 2, ran.stderr


READS = [
    "git log --oneline -5",
    "git diff origin/main...HEAD",
    "git show origin/main:CLAUDE.md",
    "git -C /tmp/clone status",
    "gh api repos/o/r/pulls/1",
    "gh api -X GET repos/o/r/pulls/1/files",
    "gh api --method get repos/o/r/issues",
    "pytest -q",
    ".venv/bin/ruff check . && .venv/bin/mypy",
    "grep -rn pushd scripts",
    "grep -n '`review-brief`' CLAUDE.md",
    "grep -c '`' CLAUDE.md",
    'grep -n "git push" CLAUDE.md',
    "grep -rn curl scripts",
    'rg "gh pr" docs',
    "git stash push",
    "gh api repos/o/r/actions/runs -X GET -f status=failure",
    'grep -n "gh pr comment" CLAUDE.md',
    "ls /usr/bin/ssh",
    "git log --grep push",
    "git grep -n push",
    "git log -S push",
    'grep -n "the owner\'s" CLAUDE.md',
    "gh pr view 142",
    "gh pr diff 142",
    "gh run view 1 --log",
    "git fetch origin",
    "git show HEAD:CLAUDE.md | grep -n push",
    "gh api repos/o/r/pulls/1 --paginate --jq '.[] | .id'",
    "bash scripts/verify-openspec.sh",
    "git grep -c push",
    "git clone --depth 1 https://github.com/o/r /tmp/r",
    'gh api "repos/o/r/pulls?per_page=100"',
    "git diff -- '*.py'",
    "git log 2>&1 | head",
    "pytest -q > /tmp/out.txt 2>&1",
    "bash scripts/x.sh > /tmp/log 2>&1",
    "gh api repos/{owner}/{repo}/pulls",
    "git rev-parse HEAD^{tree}",
    "git --version",
    "git reflog -5",
    "git ls-remote origin",
    "git log --format='%h,%s' -3",
    "ls -la /tmp",
    'grep -rn "a,b" docs',
    "cd /tmp && ls",
    "git diff HEAD~1 -- docs > /tmp/d.txt",
    "pytest -q tests/test_reviews.py 2>/dev/null",
    "pytest -q &> /tmp/out",
    "python3 -m pytest -q",
    "shellcheck scripts/x.sh",
    "jq . file.json",
    "git fetch --prune origin",
    "git clone --depth 1 --no-tags https://github.com/o/r /tmp/r2",
    ".venv/bin/pytest -q",
    "/tmp/rv-venv/bin/ruff check .",
    "git init /tmp/n",
    "sort -u f",
    "git fetch -u origin",
    "grep -n = CLAUDE.md",
    "python3 --version",
    "python3 -I scripts/risk_register.py",
    "python3 -W error -m pytest -q",
    "pytest -q -k commit",
    "pytest -q -p no:cacheprovider",
    "gh api repos/o/r/pulls --jq .id",
    "gh api repos/o/r/pulls -q .id",
    "gh api repos/o/r/pulls -H Accept:application/json",
    "git ls-remote --heads origin -- main",
    'grep -n "a" "b c"',
    "echo x\ty",
    "pytest --co -q",
    "git log -1 > /tmp/log.txt",
    "ls -la tests | head",
    "git diff HEAD@{1}..HEAD",
    "rg --pre-glob '*.gz' x",
]


@pytest.mark.parametrize("command", READS)
def test_a_reviewers_reads_pass(command: str) -> None:
    ran = run_hook(call(command))
    assert ran.returncode == 0, (command, ran.stderr)


@pytest.mark.parametrize("tool", ["Read", "Grep", "Glob"])
def test_a_reviewers_other_tools_pass(tool: str) -> None:
    ran = run_hook(json.dumps({"tool_name": tool, "tool_input": {"file_path": "CLAUDE.md"}}))
    assert ran.returncode == 0, (tool, ran.stderr)


@pytest.mark.parametrize("tool", ["Write", "Edit", "Agent", "WebFetch", "mcp__github__merge"])
def test_a_tool_that_a_reviewer_is_not_given_is_refused(tool: str) -> None:
    ran = run_hook(json.dumps({"tool_name": tool, "tool_input": {}}))
    assert ran.returncode == 2, (tool, ran.stderr)
    assert ran.stderr == (
        f"reviewer guard: a reviewer uses only Read, Grep, Glob and Bash, not {tool}\n"
    )


def test_a_heredoc_of_a_reviewer_is_refused() -> None:
    ran = run_hook(call("python3 - <<'PY'\nprint(1)\nPY"))
    assert ran.returncode == 2, ran.stderr
    assert "reviewer guard" in ran.stderr
