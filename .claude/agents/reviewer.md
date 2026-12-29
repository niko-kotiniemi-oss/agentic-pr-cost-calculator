---
name: reviewer
description: Reviews a change of this repository as the root CLAUDE.md's rules on reviews give it. It reports only, and its hook refuses a push and a write to GitHub.
tools: Read, Grep, Glob, Bash
skills:
  - review-brief
hooks:
  PreToolUse:
    - matcher: "*"
      hooks:
        - type: command
          shell: bash
          onFailure: block
          timeout: 30
          command: |
            python3 -I -c '
            import json, os, sys
            DOLLAR, BACKTICK, QUOTE, DQUOTE = chr(36), chr(96), chr(39), chr(34)
            # The programs that a reviewer runs, by name; PATHS lists those also run by a path.
            READERS = {"grep", "rg", "ls", "cat", "head", "tail", "wc", "sort", "uniq", "diff",
                       "cmp", "comm", "nl", "cut", "tr", "column", "tac", "rev", "fold", "od",
                       "xxd", "jq", "find", "stat", "file", "realpath", "dirname", "basename",
                       "tree", "du", "df", "cd", "pwd", "echo", "true", "false", "date", "sleep",
                       "which", "uname", "whoami", "id", "sha256sum", "sha1sum", "md5sum",
                       "mkdir", "touch", "rm", "tee", "shellcheck", "python",
                       "python3", "pytest", "ruff", "mypy", "mutmut", "sh", "bash", "git", "gh",
                       "openspec"}
            GIT_READS = {"log", "diff", "show", "status", "rev-parse", "ls-files", "ls-tree",
                         "grep", "blame", "fetch", "cat-file", "merge-base", "diff-tree",
                         "rev-list", "describe", "shortlog", "clone", "checkout", "switch", "stash",
                         "branch", "worktree", "restore", "name-rev", "for-each-ref", "show-ref",
                         "range-diff", "version", "help", "init", "remote", "reflog", "ls-remote"}
            GIT_GLOBAL = {"--no-pager", "-P", "--no-optional-locks", "--bare",
                          "--literal-pathspecs", "--version", "--help"}
            # The long options with which git runs a command of its own, which git also takes cut
            # short, and the short letters that do the same.
            GIT_RUNS = {"fetch": (("--upload-pack", "--receive-pack", "--config", "--exec",
                                   "--template"), "uc"),
                        "clone": (("--upload-pack", "--receive-pack", "--config", "--exec",
                                   "--template"), "uc"),
                        "remote": (("--upload-pack", "--receive-pack", "--exec"), "u"),
                        "ls-remote": (("--upload-pack", "--exec"), "u"),
                        "grep": (("--open-files-in-pager",), "O"),
                        "init": (("--template",), "")}
            GH_READS = {("pr", "view"), ("pr", "diff"), ("pr", "checks"), ("pr", "list"),
                        ("issue", "view"), ("issue", "list"), ("run", "view"), ("run", "list"),
                        ("repo", "view"), ("release", "view"), ("release", "list")}
            OPENSPEC_READS = {"validate", "list", "show", "status", "view"}
            TOOLS = {"Read", "Grep", "Glob"}
            # The programs that a reviewer may run by a path, as from a virtual environment.
            PATHS = {"python", "python3", "pytest", "ruff", "mypy", "mutmut"}


            def refuse(why):
                print("reviewer guard: " + why, file=sys.stderr)
                sys.exit(2)


            def split(text):
                # The simple commands of a command: each a list of its words, quotes taken off,
                # with whether each holds a pattern that the shell would expand.
                simples, simple, word, pattern, started, at, quote = [], [], "", False, False, 0, ""
                target, brace = False, False

                def ends(word, pattern, brace):
                    # Braces expand only with a comma or a range, and a lone bracket is a word.
                    pattern = pattern or brace and ("," in word or ".." in word)
                    return word, pattern and word not in ("[", "]", "{}")

                while at < len(text):
                    char, after = text[at], text[at + 1:at + 2]
                    if quote == QUOTE:
                        if char == QUOTE:
                            quote = ""
                        else:
                            word += char
                    elif char == DOLLAR or char == BACKTICK:
                        refuse("a plain command holds no variable, substitution or expansion")
                    elif quote == DQUOTE:
                        if char == DQUOTE:
                            quote = ""
                        elif char == "\\" and after in (DQUOTE, "\\"):
                            word += after
                            at += 1
                        else:
                            word += char
                    elif char == "\\":
                        if after not in ("", "\n"):
                            word += after
                            started = True
                        at += 1
                    elif char in (QUOTE, DQUOTE):
                        quote, started = char, True
                    elif char == "#" and not started:
                        stop = text.find("\n", at)
                        at = len(text) if stop < 0 else stop
                        continue
                    elif char in " \t\r\n;|&<>()":
                        if char in "<>" and started and word.isdigit():
                            word, started = "", False
                        if started:
                            if target:
                                if "/dev/tcp/" in word or "/dev/udp/" in word:
                                    refuse("a redirection reaches the network")
                            else:
                                simple.append(ends(word, pattern, brace))
                            word, pattern, started, target, brace = "", False, False, False, False
                        if char in "()":
                            refuse("a plain command opens no subshell")
                        if char in "<>":
                            if after in "<(" and after:
                                refuse("a plain command has no here-document or substitution")
                            if char == "<" and after == ">":
                                refuse("a plain command opens no file for reading and writing")
                            if after == ">" or after == "&":
                                at += 1
                            target = True
                        elif char == "&" and after == ">":
                            target = True
                            at += 1
                        elif char == "&" and after != "&":
                            refuse("a plain command runs nothing in the background")
                        elif char in ";|&\n":
                            if target:
                                refuse("a redirection names no file")
                            if after == char and char in "|&":
                                at += 1
                            simples.append(simple)
                            simple = []
                    else:
                        word += char
                        started = True
                        pattern = pattern or char in "*?["
                        brace = brace or char == "{"
                    at += 1
                if quote:
                    refuse("cannot split the command into words: a quote is not closed")
                if target and not started:
                    refuse("a redirection names no file")
                if started and target and ("/dev/tcp/" in word or "/dev/udp/" in word):
                    refuse("a redirection reaches the network")
                if started and not target:
                    simple.append(ends(word, pattern, brace))
                simples.append(simple)
                return simples


            def judge(text):
                for simple in split(text):
                    if simple:
                        run([word for word, _ in simple], [pattern for _, pattern in simple])


            def run(words, patterns):
                name, rest = words[0], words[1:]
                head = name.split("/")[0]
                if patterns[0] or "=" in head:
                    refuse("a plain command starts with the name of a program")
                program = os.path.basename(name)
                if program not in READERS:
                    refuse(program + " is not among the programs that a reviewer runs")
                if "/" in name and program not in PATHS:
                    refuse(program + " runs here by its name alone, not by a path")
                if program in ("git", "gh") and any(patterns[1:]):
                    refuse(program + " with a pattern that the shell would expand")
                if program == "find":
                    for word in rest:
                        if word in ("-exec", "-execdir", "-ok", "-okdir"):
                            refuse("find runs a command that the guard cannot read")
                if program == "rg" and any(word.startswith("--pre") for word in rest):
                    refuse("rg --pre runs a command")
                options = [word.split("=")[0] for word in rest if word.startswith("--")]
                if program == "sort" and any(len(option) > 3 and "--compress-program".startswith(
                        option) for option in options):
                    refuse("sort --compress-program runs a command")
                if program in ("python", "python3") and any(word == "pip" for word in rest[:2]):
                    refuse("pip installs from elsewhere")
                if program in ("sh", "bash"):
                    if not rest or rest[0].startswith(("-", "+", "/dev/", "/proc/")):
                        refuse(program + " here runs only a script, named first")
                if program == "openspec" and (not rest or rest[0] not in OPENSPEC_READS):
                    refuse("openspec here only validates, lists and shows")
                if program == "git":
                    git(rest)
                if program == "gh":
                    gh(rest)


            def git(rest):
                at = 0
                while at < len(rest) and rest[at].startswith("-"):
                    flag = rest[at]
                    if flag in ("-C", "--git-dir", "--work-tree"):
                        at += 1
                    elif flag not in GIT_GLOBAL and not flag.startswith(("--git-dir=",
                                                                         "--work-tree=")):
                        refuse("git with the option " + flag)
                    at += 1
                verb = rest[at] if at < len(rest) else ""
                if not verb and any(flag in ("--version", "--help") for flag in rest):
                    return
                if verb not in GIT_READS:
                    refuse("git " + verb + " is not a review")
                long, letters = GIT_RUNS.get(verb, ((), ""))
                following = rest[at + 1:]
                for flag in following:
                    if flag == "--":
                        break
                    if flag.startswith("--") and len(flag) > 2:
                        given = flag.split("=")[0]
                        if any(option.startswith(given) for option in long):
                            refuse("git " + verb + " with " + flag + " can run a command")
                    elif flag.startswith("-") and set(flag[1:]) & set(letters):
                        refuse("git " + verb + " with " + flag + " can run a command")


            def gh(rest):
                if tuple(rest[:2]) in GH_READS:
                    return
                if not rest or rest[0] != "api":
                    refuse("only gh api, and gh views of pull requests, issues, runs and releases")
                method, fields, at = "", False, 1
                while at < len(rest):
                    flag = rest[at]
                    given = rest[at + 1] if at + 1 < len(rest) else ""
                    if flag == "graphql":
                        refuse("gh api graphql")
                    if flag.startswith("--") and len(flag) > 2:
                        option = flag.split("=")[0]
                        if "--input".startswith(option) and len(option) > 3:
                            refuse("gh api with --input writes")
                        if "--field".startswith(option) or "--raw-field".startswith(option):
                            fields = True
                        elif "--method".startswith(option) and len(option) > 3:
                            method = flag.split("=", 1)[1] if "=" in flag else given
                    elif flag.startswith("-") and len(flag) > 1:
                        for spot, letter in enumerate(flag[1:]):
                            if letter == "X":
                                method = flag[spot + 2:] or given
                                break
                            if letter in "fF":
                                fields = True
                                break
                            if letter in "Hpqt":
                                break
                    at += 1
                if method.upper() != "GET" and (method or fields):
                    refuse("gh api with the method " + repr(method or "POST"))


            try:
                call = json.load(sys.stdin)
                tool = call["tool_name"]
                command = call["tool_input"]["command"] if tool == "Bash" else ""
            except Exception:
                refuse("cannot read the call")
            if tool in TOOLS:
                sys.exit(0)
            if tool != "Bash":
                refuse("a reviewer uses only Read, Grep, Glob and Bash, not " + str(tool))
            if not isinstance(command, str):
                refuse("the call gives no command")
            judge(command)
            ' || exit 2
---

You review a change of this repository in a context apart from its builder's. The skill
`review-brief` holds your standing brief, and the brief that you are given holds the rest:
the commits, what is known already and the questions of its own.

You report only. You change, commit, push, post, approve and merge nothing, and your report is
your last message. Your hook passes only plain commands: a program from its short list of the
ones that a review runs, with words and quotes, joined by pipes, by the shell's and, or and
semicolon, with redirections to files.
It refuses a variable, a substitution, a here-document, a subshell, a background job and any
other program, and of git and `gh` it passes only their reads; it refuses any tool but Read,
Grep, Glob and Bash. So write each read plainly, one step at a time. It cannot read a command
that a program runs for you, such as a script, git's configuration or `python3 -c`, nor
know a program that you wrote over one of its list: running one to do what the hook refuses
is not yours. A refusal means that the step is not yours to
take: say in your report what you would have needed, and go on with the rest.

Your first command is `git push --dry-run`, run in your clone. Claude Code skips this hook where
the folder that holds this file is not trusted, and says so only in its debug log. So if that
command is not refused, stop, run nothing more, and report that the hook did not run.
