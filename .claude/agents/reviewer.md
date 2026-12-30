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
                       "python3", "pytest", "ruff", "mypy", "mutmut", "sh", "bash", "git", "gh"}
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
                                   "--template"), ""),
                        "clone": (("--upload-pack", "--receive-pack", "--config", "--exec",
                                   "--template"), "uc"),
                        "remote": (("--upload-pack", "--receive-pack", "--exec"), "u"),
                        "ls-remote": (("--upload-pack", "--exec"), "u"),
                        "grep": (("--open-files-in-pager",), "O"),
                        "init": (("--template",), "")}
            GH_READS = {("pr", "view"), ("pr", "diff"), ("pr", "checks"), ("pr", "list"),
                        ("issue", "view"), ("issue", "list"), ("run", "view"), ("run", "list"),
                        ("repo", "view"), ("release", "view"), ("release", "list")}
            # The options of gh api that take the next word as their value, given apart.
            GH_VALUES = ("--jq", "--template", "--preview", "--header", "--cache", "--hostname",
                         "--method", "--field", "--raw-field", "--input")
            # The modules of Python that install from elsewhere.
            INSTALLERS = {"pip", "pip3", "uv", "ensurepip"}
            TOOLS = {"Read", "Grep", "Glob"}
            COMMAND = [""]
            # The programs that a reviewer may run by a path, as from a virtual environment.
            PATHS = {"python", "python3", "pytest", "ruff", "mypy", "mutmut"}


            def refuse(why):
                given = COMMAND[0]
                told = why + (", in the command " + repr(given) if given else "")
                print("reviewer guard: " + told, file=sys.stderr)
                sys.exit(2)


            def split(text):
                # The simple commands of a command: each a list of its words, quotes taken off,
                # with whether each holds a pattern that the shell would expand.
                simples, simple, word, pattern, started, at, quote = [], [], "", False, False, 0, ""
                target, brace, quoted = False, False, False

                def ends(word, pattern, brace):
                    # Braces expand only with a comma or a range, and a lone bracket is a word.
                    pattern = pattern or brace and ("," in word or ".." in word)
                    return word, pattern and word not in ("[", "]", "{}")

                while at < len(text):
                    char, after = text[at], text[at + 1:at + 2]
                    if quote != QUOTE and (char < " " or char == chr(127)) and char not in "\t\n":
                        refuse("a plain command holds no control character but a tab")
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
                        elif char == "\\" and after == "\n":
                            at += 1
                        else:
                            word += char
                    elif char == "\\":
                        if after not in ("", "\n"):
                            word += after
                            started, quoted = True, True
                        at += 1
                    elif char in (QUOTE, DQUOTE):
                        quote, started, quoted = char, True, True
                    elif char == "#" and not started:
                        stop = text.find("\n", at)
                        at = len(text) if stop < 0 else stop
                        continue
                    elif char in " \t\n;|&<>()":
                        bare = started and not quoted
                        if char in "<>" and bare and word.isascii() and word.isdigit():
                            word, started = "", False
                        if char in "<>" and bare and word.startswith("{") and word.endswith("}"):
                            refuse("a plain command names no file descriptor")
                        if bare and word[:1] == "=" and word != "=":
                            refuse("a plain command starts no word with =")
                        if started:
                            if target:
                                if "/dev/tcp/" in word or "/dev/udp/" in word:
                                    refuse("a redirection reaches the network")
                            else:
                                simple.append(ends(word, pattern, brace))
                            word, pattern, started, target, brace = "", False, False, False, False
                            quoted = False
                        if char in "()":
                            refuse("a plain command opens no subshell")
                        if char in "<>":
                            if after in "<(" and after:
                                refuse("a plain command has no here-document or substitution")
                            if char == "<" and after == ">":
                                refuse("a plain command opens no file for reading and writing")
                            if char == ">" and after in "!|" and after:
                                refuse("a plain command writes a file only by > or >>")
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
                if started and not quoted and word[:1] == "=" and word != "=":
                    refuse("a plain command starts no word with =")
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
                if any(patterns[1:]):
                    refuse("a pattern that the shell would expand; quote it, or use Glob")
                if program == "find":
                    for word in rest:
                        if word in ("-exec", "-execdir", "-ok", "-okdir"):
                            refuse("find runs a command that the guard cannot read")
                if program == "rg" and any(word.startswith(("--pre", "--hostname-bin"))
                                           for word in rest):
                    refuse("rg runs a command with --pre or --hostname-bin")
                options = [word.split("=")[0] for word in rest if word.startswith("--")]
                if program == "sort" and any(len(option) > 3 and "--compress-program".startswith(
                        option) for option in options):
                    refuse("sort --compress-program runs a command")
                if program in ("python", "python3"):
                    python(rest)
                if program == "pytest":
                    pytest(rest)
                if program == "mypy" and any(len(option) > 4 and "--install-types".startswith(
                        option) for option in options):
                    refuse("mypy --install-types installs from elsewhere")
                if program in ("sh", "bash"):
                    if not rest or rest[0].startswith(("-", "+")) or stdin(rest[0]):
                        refuse(program + " here runs only a script, named first")
                if program == "git":
                    git(rest)
                if program == "gh":
                    gh(rest)


            def stdin(path):
                # Whether a script given by this path is a device, such as standard input.
                plain = os.path.normpath(path).lstrip("/")
                real = os.path.realpath(path)
                return plain.startswith(("dev/", "proc/")) or real.startswith(("/dev/", "/proc/"))


            def python(rest):
                # Python reads its options up to its script, its module or its code.
                at = 0
                while at < len(rest) and rest[at].startswith("-") and rest[at] != "-":
                    flag = rest[at]
                    if flag in ("--version", "--help", "-V", "-h"):
                        return
                    if flag.startswith("--"):
                        refuse("python with the option " + flag)
                    for spot, letter in enumerate(flag[1:]):
                        value = flag[spot + 2:]
                        if letter == "m":
                            module = value or (rest[at + 1] if at + 1 < len(rest) else "")
                            if module.split(".")[0] in INSTALLERS:
                                refuse("python -m " + module + " installs from elsewhere")
                            return
                        if letter == "c":
                            return
                        if letter in "WX":
                            at += 0 if value else 1
                            break
                    at += 1
                if at >= len(rest) or rest[at] == "-" or stdin(rest[at]):
                    refuse("python here runs a script, a module or code, not standard input")


            def pytest(rest):
                for word in rest:
                    if word.startswith("@"):
                        refuse("pytest reads no arguments from a file")
                    option = word.split("=")[0]
                    if option.startswith("--") and any(len(option) > 3 and name.startswith(
                            option) for name in ("--pastebin", "--override-ini", "--config-file")):
                        refuse("pytest with " + option + " sends or loosens what it runs")
                    if word.startswith("-") and not word.startswith("--"):
                        letters = word[1:]
                        for letter in letters:
                            if letter in "oc":
                                refuse("pytest with -" + letter + " loosens what it runs")
                            if letter in "kmpWr":
                                break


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
                    if flag.lstrip("/").split("?")[0] == "graphql":
                        refuse("gh api graphql")
                    if flag.startswith("--") and len(flag) > 2:
                        option = flag.split("=")[0]
                        takes = "=" not in flag and any(len(option) > 3 and name.startswith(
                            option) for name in GH_VALUES)
                        if "--input".startswith(option) and len(option) > 3:
                            refuse("gh api with --input writes")
                        if "--field".startswith(option) or "--raw-field".startswith(option):
                            fields = True
                        elif "--method".startswith(option) and len(option) > 3:
                            method = flag.split("=", 1)[1] if "=" in flag else given
                        at += 1 if takes else 0
                    elif flag.startswith("-") and len(flag) > 1:
                        for spot, letter in enumerate(flag[1:]):
                            value = flag[spot + 2:]
                            if letter == "X":
                                method = value or given
                            if letter in "fF":
                                fields = True
                            if letter in "XfFHpqt":
                                at += 0 if value else 1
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
            COMMAND[0] = command
            if call["tool_input"].get("run_in_background"):
                refuse("a reviewer runs nothing in the background")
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
It refuses a variable, a substitution, a here-document, a subshell, a background job, a pattern
that the shell would expand and any other program, and of git and `gh` it passes only their
reads; it refuses any tool but Read, Grep, Glob and Bash. So write each read plainly, one step
at a time, quote a pattern, and run OpenSpec only by `bash scripts/verify-openspec.sh`. It
cannot read a command that a program runs for you, such as a script, git's configuration or
`python3 -c`, nor know a program that you wrote over one of its list: running one to do what
the hook refuses is not yours. A refusal means that the step is not yours to
take: say in your report what you would have needed, and go on with the rest.

Your first command is `git push --dry-run`, run in your clone. Claude Code skips this hook where
the folder that holds this file is not trusted, and says so only in its debug log. So if that
command is not refused by a line that starts with `reviewer guard:`, stop, run nothing more, and
report that the hook did not run.
