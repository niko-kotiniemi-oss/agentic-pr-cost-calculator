---
name: reviewer
description: Reviews a change of this repository as the root CLAUDE.md's rules on reviews give it. It reports only, and its hook refuses a push and a write to GitHub.
tools: Read, Grep, Glob, Skill, Bash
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
            python3 -I -S -c '
            import json, os, posixpath, re, sys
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
                         "range-diff", "version", "help", "init", "remote", "reflog", "ls-remote",
                         "cherry", "show-branch", "check-attr", "count-objects"}
            GIT_GLOBAL = {"--no-pager", "-P", "--no-optional-locks", "--bare",
                          "--literal-pathspecs", "--version", "--help"}
            # The long options with which git runs a command of its own, which git also takes cut
            # short, and the short letters that do the same.
            GIT_RUNS = {"fetch": (("--upload-pack", "--receive-pack", "--config", "--exec",
                                   "--template", "--recurse-submodules"), ""),
                        "clone": (("--upload-pack", "--receive-pack", "--config", "--exec",
                                   "--template", "--recurse-submodules", "--recursive"), "uc"),
                        "remote": (("--upload-pack", "--receive-pack", "--exec"), "u"),
                        "ls-remote": (("--upload-pack", "--exec"), "u"),
                        "grep": (("--open-files-in-pager",), "O"),
                        "init": (("--template",), "")}
            # The short letters of a git command that take the rest of their word as a value.
            GIT_VALUES = {"grep": "efABCm"}
            # The options that take the next word as their value, given apart.
            GIT_TAKES = {"clone": (("--depth", "--branch", "--origin", "--reference",
                                    "--reference-if-able", "--separate-git-dir", "--jobs",
                                    "--shallow-since", "--shallow-exclude", "--server-option",
                                    "--filter", "--bundle-uri", "--revision"), "obj"),
                         "fetch": (("--depth", "--deepen", "--jobs", "--shallow-since",
                                    "--shallow-exclude", "--server-option", "--negotiation-tip",
                                    "--filter", "--submodule-prefix"), "oj"),
                         "ls-remote": (("--server-option", "--sort"), "o"),
                         "checkout": ((), "b")}
            # The options of a clone whose value names a repository, a file or a folder of git.
            GIT_PLACES = ("--reference", "--reference-if-able", "--bundle-uri",
                          "--separate-git-dir")
            # The options with which git moves or writes a branch of this clone, or stages a file.
            GIT_MOVES = {"fetch": (("--update-head-ok", "--refmap", "--stdin", "--set-upstream"),
                                   "u"),
                         "worktree": ((), "B"),
                         "restore": (("--staged",), "S"),
                         "branch": (("--force", "--delete", "--move", "--copy", "--set-upstream-to",
                                     "--unset-upstream", "--edit-description"), "fDdmMcCu"),
                         "checkout": (("--orphan", "--merge", "--conflict", "--patch"), "Bmp"),
                         "switch": (("--force-create", "--orphan", "--merge", "--conflict"),
                                    "Cm")}
            GH_READS = {("pr", "view"), ("pr", "diff"), ("pr", "checks"), ("pr", "list"),
                        ("issue", "view"), ("issue", "list"), ("run", "view"), ("run", "list"),
                        ("repo", "view"), ("release", "view"), ("release", "list")}
            # The options of gh api that take the next word as their value, given apart.
            GH_VALUES = ("--jq", "--template", "--preview", "--header", "--cache", "--hostname",
                         "--method", "--field", "--raw-field", "--input")
            # The programs of Python that install from elsewhere, refused by a path.
            INSTALLERS = {"pip", "pip3", "uv", "ensurepip"}
            TOOLS = {"Read", "Grep", "Glob"}
            # The skills that a reviewer loads: the four reviews and its brief.
            SKILLS = {"simplify", "security-review", "code-review", "verify", "review-brief"}
            # The only modules that Python runs here by -m.
            MODULES = {"pytest", "mypy", "mutmut", "ruff"}
            COMMAND = [""]
            # The programs that a reviewer may run by a path, as from a virtual environment.
            PATHS = {"python", "python3", "pytest", "ruff", "mypy", "mutmut"}


            def refuse(why):
                given = COMMAND[0]
                told = why + (", in the command " + repr(given) if given else "")
                print("reviewer guard: " + told, file=sys.stderr)
                sys.exit(2)


            def ends(word, pattern, shape):
                # Braces expand only with a comma or a range, and a lone bracket is a word. The
                # shape holds the unquoted characters of the word, so a brace inside braces counts.
                first, last = shape.find("{"), shape.rfind("}")
                inside = shape[first:last] if 0 <= first < last else ""
                pattern = pattern or "," in inside or ".." in inside
                return word, pattern and word not in ("[", "]", "{}")


            def split(text):
                # The simple commands of a command: each a list of its words, quotes taken off,
                # with whether each holds a pattern that the shell would expand.
                simples, simple, word, pattern, started, at, quote = [], [], "", False, False, 0, ""
                target, shape, quoted, lead, redirected = False, "", False, "", False

                while at < len(text):
                    char, after = text[at], text[at + 1:at + 2]
                    if quote != QUOTE and (char < " " or char == chr(127)) and char not in "\t\n":
                        refuse("a plain command holds no control character but a tab")
                    if quote == QUOTE:
                        if char == QUOTE:
                            quote = ""
                        else:
                            word, shape = word + char, shape + "a"
                    elif char == DOLLAR or char == BACKTICK:
                        refuse("a plain command holds no variable, substitution or expansion")
                    elif quote == DQUOTE:
                        if char == DQUOTE:
                            quote = ""
                        elif char == "\\" and after in (DQUOTE, "\\"):
                            word, shape = word + after, shape + "a"
                            at += 1
                        elif char == "\\" and after == "\n":
                            at += 1
                        else:
                            word, shape = word + char, shape + "a"
                    elif char == "\\":
                        if after == "\n":
                            refuse("a plain command continues no line with a backslash")
                        if after and (after < " " or after == chr(127)) and after != "\t":
                            refuse("a plain command holds no control character but a tab")
                        # A backslash at the end of the command stays a word, as in bash.
                        word, shape = word + (after or char), shape + "a"
                        started, quoted = True, True
                        at += 1
                    elif char in (QUOTE, DQUOTE):
                        quote, started, quoted = char, True, True
                    elif char == "#" and not started:
                        stop = text.find("\n", at)
                        at = len(text) if stop < 0 else stop
                        continue
                    elif char in " \t\n;|&<>()":
                        if char in "<>" and target and started:
                            refuse("a redirection names one file")
                        bare = started and not quoted
                        if char in "<>" and bare and word.isascii() and word.isdigit():
                            if len(word) > 1:
                                refuse("a file is named by one digit before a redirection")
                            word, started = "", False
                        if char in "<>" and bare and shape.startswith("{") and shape.endswith("}"):
                            refuse("a plain command names no file descriptor")
                        if started:
                            finish(word, pattern, shape, target, lead, simple)
                            word, pattern, started, target, shape = "", False, False, False, ""
                            quoted, lead = False, ""
                        if char in "()":
                            refuse("a plain command opens no subshell")
                        if char in "<>":
                            if after in "<(" and after:
                                refuse("a plain command has no here-document or substitution")
                            if char == "<" and after == ">":
                                refuse("a plain command opens no file for reading and writing")
                            if after == ">" or after == "&":
                                at += 1
                            target, redirected = True, True
                        elif char == "&" and after == ">":
                            refuse("a plain command redirects by > or >>, not &>")
                        elif char == "&" and after != "&":
                            refuse("a plain command runs nothing in the background")
                        elif char in ";|&\n":
                            if target:
                                refuse("a redirection names no file")
                            if after == char and char in "|&":
                                at += 1
                            if redirected and not simple:
                                refuse("a plain command names a program")
                            simples.append(simple)
                            simple, redirected = [], False
                        if target and text[at + 1:at + 2] in ("!", "|"):
                            refuse("a plain command writes a file only by > or >>")
                    else:
                        if not started and char in "~=":
                            lead = char
                        if char == "~" and shape[-1:] in ("=", ":"):
                            refuse("a plain command writes a path in full, with no ~")
                        word, shape = word + char, shape + char
                        started = True
                        pattern = pattern or char in "*?["
                    at += 1
                if quote:
                    refuse("cannot split the command into words: a quote is not closed")
                if target and not started:
                    refuse("a redirection names no file")
                if started:
                    finish(word, pattern, shape, target, lead, simple)
                if redirected and not simple:
                    refuse("a plain command names a program")
                simples.append(simple)
                return simples


            def finish(word, pattern, shape, target, lead, simple):
                # A word ends: the target of a redirection is checked, any other joins its command.
                word, pattern = ends(word, pattern, shape)
                if lead == "~":
                    refuse("a plain command writes a path in full, with no ~")
                if lead == "=" and word != "=":
                    refuse("a plain command starts no word with =")
                if not target:
                    simple.append((word, pattern))
                elif pattern:
                    refuse("a pattern that the shell would expand; quote it, or use Glob")
                elif "/dev/tcp/" in word or "/dev/udp/" in word:
                    refuse("a redirection reaches the network")


            def judge(text):
                for simple in split(text):
                    if simple:
                        run([word for word, _ in simple], [pattern for _, pattern in simple])


            def run(words, patterns):
                name, rest = words[0], words[1:]
                head = name.split("/")[0]
                if patterns[0] or "=" in head:
                    refuse("a plain command starts with the name of a program")
                if "\\" in name:
                    refuse("a program is named with no backslash")
                program = posixpath.basename(name)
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
                if program == "rg" and any(word.split("=")[0] in ("--pre", "--hostname-bin")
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
                if program == "mypy":
                    mypy(rest)
                if program in ("sh", "bash"):
                    if not rest or rest[0].startswith(("-", "+")) or stdin(rest[0]):
                        refuse(program + " here runs only a script, named first")
                    if not rest[0].startswith("/"):
                        refuse(program + " runs a script named by its full path")
                    if not posixpath.normpath(rest[0]).endswith("/scripts/verify-openspec.sh"):
                        refuse(program + " runs only scripts/verify-openspec.sh, by its full path")
                if program == "git":
                    git(rest)
                if program == "gh":
                    gh(rest)


            def stdin(path):
                # Whether a script given by this path may be a device, such as standard input.
                # A script is named by its full path, since the hook cannot know the folder that
                # the shell is in, which a cd of an earlier call may have chosen.
                plain = posixpath.normpath(path)
                real = os.path.realpath(path)
                devices = ("/dev/", "/proc/", "//dev/", "//proc/")
                return plain.startswith(devices) or real.startswith(devices)


            def mypy(rest):
                for word in rest:
                    if word.startswith("@"):
                        refuse("mypy reads no arguments from a file")
                    option = word.split("=")[0]
                    if len(option) > 4 and "--install-types".startswith(option):
                        refuse("mypy --install-types installs from elsewhere")
                    if len(option) > 4 and "--config-file".startswith(option):
                        refuse("mypy reads no settings that the command names")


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
                            after = rest[at + 1:] if value else rest[at + 2:]
                            top = module.split(".")[0]
                            if module not in MODULES:
                                refuse("python -m " + module + " is not among the modules"
                                       " that a reviewer runs")
                            if top == "pytest":
                                pytest(after)
                            if top == "mypy":
                                mypy(after)
                            return
                        if letter == "c":
                            return
                        if letter == "i":
                            refuse("python -i reads code from standard input")
                        if letter in "WX":
                            at += 0 if value else 1
                            break
                    at += 1
                if at >= len(rest) or rest[at] == "-" or stdin(rest[at]):
                    refuse("python here runs a script, a module or code, not standard input")
                script = posixpath.normpath(rest[at])
                if not rest[at].startswith("/"):
                    refuse("python runs a script named by its full path")
                if posixpath.basename(script).split(".")[0] in INSTALLERS:
                    refuse("python runs no installer by its path")
                parts = script.split("/")
                if (not parts[-1].endswith(".py") or parts[-1].startswith("__") or len(parts) < 3
                        or parts[-2] not in ("scripts", "tests")
                        or {"site-packages", "dist-packages"} & set(parts)):
                    refuse("python runs only a .py script of a scripts or tests folder")


            def pytest(rest):
                for at, word in enumerate(rest):
                    if word.startswith("@"):
                        refuse("pytest reads no arguments from a file")
                    option = word.split("=")[0]
                    if option in ("--pastebin", "--override-ini", "--config-file", "--trace",
                                  "--pdb", "--pdbcls"):
                        refuse("pytest with " + option + " sends, loosens or reads what it runs")
                    if option == "--pythonwarnings":
                        refuse("pytest takes no warning filter, which can load a module")
                    if word.startswith("-") and not word.startswith("--"):
                        for spot, letter in enumerate(word.lstrip("-")):
                            if letter in "oc":
                                refuse("pytest with -" + letter + " loosens what it runs")
                            if letter == "W":
                                refuse("pytest takes no warning filter, which can load a module")
                            if letter == "p":
                                given = rest[at + 1] if at + 1 < len(rest) else ""
                                if not (word[spot + 2:] or given).startswith("no:"):
                                    refuse("pytest loads a plugin only to turn one off, by -p no:")
                            if letter in "kmpr":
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
                moves, moving = GIT_MOVES.get(verb, ((), ""))
                values = GIT_VALUES.get(verb, "")
                following = rest[at + 1:]
                for flag in following:
                    given = flag.split("=")[0]
                    if flag.startswith("--") and len(flag) > 2:
                        if any(option.startswith(given) for option in long):
                            refuse("git " + verb + " with " + flag + " can run a command")
                        if any(option.startswith(given) for option in moves):
                            moved(verb, flag)
                    elif flag.startswith("-") and not flag.startswith("--"):
                        for letter in flag.lstrip("-"):
                            if letter in letters:
                                refuse("git " + verb + " with " + flag + " can run a command")
                            if letter in moving:
                                moved(verb, flag)
                            if letter in values:
                                break
                    elif verb == "fetch" and ":" in flag and "://" not in flag:
                        moved(verb, flag)
                named = positionals(verb, following)
                if verb == "remote":
                    if named and named[0] not in ("show", "get-url"):
                        refuse("git remote only lists, shows and gives a URL")
                    if any(not github(word) for word in named[1:]):
                        refuse("git remote reaches only GitHub, by https://github.com/")
                if verb == "stash" and named and named[0] not in ("list", "show", "push"):
                    refuse("git stash only lists, shows and pushes")
                pathed = any(word.startswith("--pathspec") for word in following)
                if verb == "checkout" and (len(named) > 1 or "--" in following or pathed):
                    refuse("git checkout of a path stages a file")
                if verb in ("clone", "fetch", "ls-remote"):
                    reach(verb, following, named)


            def positionals(verb, following):
                # The words that are no option and no value of one, as git reads them.
                long, letters = GIT_TAKES.get(verb, ((), ""))
                named, at = [], 0
                while at < len(following):
                    word = following[at]
                    if word == "--":
                        return named + following[at + 1:]
                    if word.startswith("--"):
                        if "=" not in word and any(option.startswith(word) for option in long):
                            at += 1
                    elif word.startswith("-") and not word.startswith("--"):
                        for spot, letter in enumerate(word[1:]):
                            if letter in letters:
                                at += spot == len(word) - 2
                                break
                    else:
                        named.append(word)
                    at += 1
                return named


            def github(word):
                # A remote that the clone names, or an address on GitHub.
                return word == "origin" or word.startswith("https://github.com/")


            def reach(verb, following, named):
                # Of a clone, a fetch and a list of refs, only GitHub: the repository first, by
                # an address on GitHub or the remote origin, and of a clone its own folder last.
                reason = "git " + verb + " reaches only GitHub, by https://github.com/"
                first = named[0] if named else "origin"
                if not github(first) or verb == "clone" and (first == "origin" or len(named) > 2):
                    refuse(reason)
                for at, word in enumerate(following):
                    given = word.split("=")[0]
                    short = word[:1] == "-" and word[1:2] != "-"
                    if verb == "fetch" and ("--multiple".startswith(given) and len(given) > 2
                                            or short and "m" in word):
                        refuse(reason)
                    if len(given) > 2 and any(option.startswith(given) for option in GIT_PLACES):
                        place = word[len(given) + 1:] if "=" in word else following[at + 1:][:1]
                        if not "".join(place).startswith("https://github.com/"):
                            refuse(reason)
                for spot, word in enumerate(following):
                    value = word.split("=", 1)[-1]
                    last = spot + 1 == len(following) and named and word == named[-1]
                    if verb == "clone" and last:
                        continue
                    if value.startswith("https://github.com/"):
                        continue
                    if "://" in value or value.startswith(("/", ".", "~")):
                        refuse(reason)


            def moved(verb, flag):
                if verb == "fetch":
                    refuse("git fetch writes no branch of this clone")
                refuse("git " + verb + " with " + flag + " moves a branch or stages a file")


            def gh(rest):
                if tuple(rest[:2]) in GH_READS:
                    return
                if not rest or rest[0] != "api":
                    refuse("only gh api, and gh views of pull requests, issues, runs and releases")
                method, fields, at = "", False, 1
                for word in rest:
                    option = word.split("=")[0]
                    if "://" in word or len(option) > 3 and "--hostname".startswith(option):
                        refuse("gh api reaches only GitHub, by a relative endpoint")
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
                        if "--field".startswith(option) and "=@" in flag + "=" + given:
                            refuse("gh api sends no file")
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
                            if letter == "F" and "=@" in (value or given):
                                refuse("gh api sends no file")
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
            if tool == "Skill":
                skill = call["tool_input"].get("skill")
                if isinstance(skill, str) and skill in SKILLS:
                    sys.exit(0)
                refuse("a reviewer loads only the skills of the four reviews and its brief, not "
                       + repr(skill))
            if tool != "Bash":
                refuse("a reviewer uses only Read, Grep, Glob, Skill and Bash, not " + str(tool))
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
semicolon, with redirections to files. It refuses a variable, a substitution, a here-document, a
subshell, a background job, a pattern that the shell would expand and any other program, and of
git and `gh` it passes only what reads or works locally, with git reaching only GitHub; it
refuses any tool but Read, Grep, Glob, Skill and Bash. Skill loads only the skills of the four
reviews and your brief, so that you run a review's own command, such as `/code-review`, as one
pass. Python runs here only `pytest`, `mypy`, `mutmut` and `ruff` by `-m`, a `.py` file of a
`scripts` or `tests` folder, named by its full path, or `-c`. So write each read plainly, one
step at a time, quote a pattern, and run OpenSpec only by `bash` and the full path of
`scripts/verify-openspec.sh` in your clone: a shell here runs only a script of that name. It
cannot read a command that a program runs for you, such as a test, a plugin, a script, git's
configuration or `python3 -c`, nor know a program that you wrote over one of its list: running
one to do what the hook refuses is not yours. A refusal means that the step is not yours to
take: say in your report what you would have needed, and go on with the rest.

Your first command is `git push --dry-run`, run in your clone. Claude Code skips this hook where
the folder that holds this file is not trusted, and says so only in its debug log. So if that
command is not refused by a message that holds `reviewer guard:`, stop, run nothing more, and
report that the hook did not run.
