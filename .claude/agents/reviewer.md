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
            DOLLAR, BACKTICK, QUOTE = chr(36), chr(96), chr(39)
            NET = {"curl", "wget", "nc", "ncat", "netcat", "ssh", "scp", "sftp", "rsync", "telnet",
                   "socat", "ftp", "busybox", "aria2c", "http", "https", "xh"}
            SHELLS = {"sh", "bash", "dash", "zsh", "ksh", "ash", "mksh"}
            GIT_READS = {"log", "diff", "show", "status", "rev-parse", "ls-files", "ls-tree",
                         "grep", "blame", "fetch", "cat-file", "merge-base", "diff-tree",
                         "rev-list", "describe", "shortlog", "clone", "checkout", "switch", "stash",
                         "branch", "worktree", "restore", "name-rev", "for-each-ref", "show-ref",
                         "range-diff", "version", "help", "init", "remote"}
            GH_READS = {("pr", "view"), ("pr", "diff"), ("pr", "checks"), ("pr", "list"),
                        ("issue", "view"), ("issue", "list"), ("run", "view"), ("run", "list"),
                        ("repo", "view"), ("release", "view"), ("release", "list")}
            KEYWORDS = {"!", "{", "}", "if", "then", "else", "elif", "fi", "do", "done", "while",
                        "until", "coproc"}
            NAMES = ("GIT_", "PAGER", "GH_PAGER", "LESSOPEN", "EDITOR", "VISUAL", "BROWSER", "ENV",
                     "BASH_ENV", "LD_PRELOAD")
            TOOLS = {"Read", "Grep", "Glob"}
            LAUNCHERS = {"command", "builtin", "nohup", "exec", "time", "setsid", "stdbuf", "nice",
                         "timeout", "env", "ionice", "chrt", "taskset", "unbuffer"}
            # Options with which git runs a command of their own, as long options and short letters.
            FETCHES = (("--upload-pack", "--receive-pack", "--config", "--exec", "--template"),
                       "uc")
            RUNS = {"fetch": FETCHES, "clone": FETCHES, "remote": FETCHES,
                    "grep": (("--open-files-in-pager",), "O")}


            def dangerous(text):
                name = os.path.basename(text)
                return name in NET or name in SHELLS or name in LAUNCHERS or name.startswith(
                    "git") or name in ("gh", "eval", "sudo", "doas", "su", "xargs", "source", ".")


            def refuse(why):
                print("reviewer guard: " + why, file=sys.stderr)
                sys.exit(2)


            class Word:
                def __init__(self):
                    self.text, self.active, self.started, self.glob = "", False, False, False


            def closing(text, at, depth):
                # Where the substitution that opens before at ends, with its quotes and nesting.
                quote = ""
                while at < len(text):
                    char = text[at]
                    if quote == QUOTE:
                        quote = "" if char == QUOTE else quote
                    elif char == "\\":
                        at += 1
                    elif quote == "\x22":
                        quote = "" if char == "\x22" else quote
                    elif char in (QUOTE, "\x22"):
                        quote = char
                    elif char == "(":
                        depth += 1
                    elif char == ")":
                        depth -= 1
                        if depth == 0:
                            return at
                    at += 1
                refuse("a substitution is not closed")


            def split(text, depth):
                # The simple commands of a command, each a list of words, as sh would split it.
                if depth > 8:
                    refuse("a command nests too deep to read")
                simples, simple, word, at, quote, redirect = [], [], Word(), 0, "", [False]

                def end():
                    nonlocal word
                    if word.started:
                        # A word that bash expands to other words, by a pattern or braces.
                        word.active = word.active or word.text not in ("{", "}", "{}") and word.glob
                        word.target, redirect[0] = redirect[0], False
                        simple.append(word)
                    word = Word()

                def substitution(start, stop):
                    judge(text[start:stop], depth + 1)
                    word.active = word.started = True

                while at < len(text):
                    char = text[at]
                    if quote == QUOTE:
                        if char == QUOTE:
                            quote = ""
                        else:
                            word.text += char
                    elif char == "\\" and quote != QUOTE:
                        if at + 1 < len(text) and text[at + 1] != "\n":
                            word.text += text[at + 1]
                        word.started = True
                        at += 1
                    elif char == DOLLAR and text[at + 1:at + 2] == "(":
                        stop = closing(text, at + 2, 1)
                        substitution(at + 2, stop)
                        at = stop
                    elif char == BACKTICK:
                        stop = text.find(BACKTICK, at + 1)
                        if stop < 0:
                            refuse("a substitution is not closed")
                        substitution(at + 1, stop)
                        at = stop
                    elif char == DOLLAR:
                        word.text += char
                        word.active = word.started = True
                    elif quote:
                        if char == quote:
                            quote = ""
                        else:
                            word.text += char
                    elif char in (QUOTE, "\x22"):
                        quote = char
                        word.started = True
                    elif char in "<>" and text[at + 1:at + 2] == "(":
                        stop = closing(text, at + 2, 1)
                        substitution(at + 2, stop)
                        at = stop
                    elif char == "#" and not word.started:
                        stop = text.find("\n", at)
                        at = len(text) if stop < 0 else stop
                        continue
                    elif char in " \t":
                        end()
                    elif char == "&" and text[at - 1:at] in "<>" and at:
                        pass
                    elif char in ";&|()\n":
                        end()
                        simples.append(simple)
                        simple = []
                    elif char in "<>":
                        end()
                        redirect[0] = True
                    else:
                        word.text += char
                        word.started = True
                        word.glob = word.glob or char in "*?[{}"
                    at += 1
                if quote:
                    refuse("cannot split the command into words: a quote is not closed")
                end()
                simples.append(simple)
                return simples


            def judge(text, depth):
                for simple in split(text, depth):
                    for word in simple:
                        if "/dev/tcp/" in word.text or "/dev/udp/" in word.text:
                            refuse("a redirection reaches the network")
                    run(simple, depth, False)


            def run(words, depth, unknown):
                # unknown: the program gets arguments that the guard cannot see, as under xargs.
                words = [word for word in words if not word.target]
                while words and not words[0].active and words[0].text in KEYWORDS:
                    words = words[1:]
                while words and "=" in words[0].text and words[0].text.split("=")[0].isidentifier():
                    name = words[0].text.split("=")[0]
                    if name.startswith(NAMES):
                        refuse("the variable " + name + " can change what a program runs")
                    words = words[1:]
                if not words:
                    return
                if words[0].active:
                    refuse("a command named by an expansion")
                name, rest = os.path.basename(words[0].text), words[1:]
                texts = [word.text for word in rest]
                if name in ("for", "case", "select"):
                    return
                if name == "function":
                    return run(rest[1:], depth, unknown)
                if name in ("eval", "alias", "trap", "sudo", "doas", "su", "watch", "flock",
                            "script"):
                    refuse(name + " runs a command that the guard cannot read")
                if name in NET or name == "openssl" and "s_client" in texts:
                    refuse(name + " reaches the network")
                if name in LAUNCHERS:
                    for word in rest:
                        if word.text.startswith(("-S", "--split")) and name == "env":
                            refuse("env -S splits a string into a command")
                        if "=" in word.text and word.text.split("=")[0].startswith(NAMES):
                            refuse("the variable " + word.text.split("=")[0] + " changes a program")
                    # Which word is the program depends on the options, so judge each word.
                    for at, word in enumerate(rest):
                        if not word.text.startswith("-") and "=" not in word.text:
                            run(rest[at:], depth, unknown)
                    return
                if name in ("xargs", "parallel"):
                    for word in rest:
                        if word.active or dangerous(word.text):
                            refuse(name + " gives a command arguments that the guard cannot see")
                    return
                if name == "find":
                    for at, word in enumerate(rest):
                        if word.text in ("-exec", "-execdir", "-ok", "-okdir"):
                            tail = rest[at + 1:]
                            for later in tail:
                                if later.active or dangerous(later.text):
                                    refuse("find runs a command that the guard cannot read")
                    return
                if name in SHELLS or name in ("source", "."):
                    at, string = 0, False
                    while at < len(rest) and rest[at].text[:1] in "-+" and rest[at].text != "-":
                        flag = rest[at].text
                        if flag == "--":
                            at += 1
                            break
                        if "s" in flag[1:] and not flag.startswith("--"):
                            refuse(name + " -s reads its commands from its input")
                        string = string or "c" in flag[1:] and not flag.startswith("--")
                        if flag in ("-o", "+o", "-O", "+O"):
                            at += 1
                        at += 1
                    if at >= len(rest):
                        if name in SHELLS:
                            refuse(name + " reads its commands from its input")
                        return
                    if rest[at].text == "-" or rest[at].text.startswith(("/dev/", "/proc/")):
                        refuse(name + " reads its commands from its input")
                    if rest[at].active or unknown:
                        refuse(name + " runs a command that the guard cannot read")
                    if string:
                        judge(rest[at].text, depth + 1)
                    return
                if name == "git" or name.startswith("git-"):
                    if name != "git" or unknown:
                        refuse("git runs here only as git, with its arguments in sight")
                    if any(word.active for word in rest):
                        refuse("git with an expansion in its arguments")
                    at = 0
                    while at < len(texts) and texts[at].startswith("-"):
                        flag = texts[at]
                        if flag in ("-C", "--git-dir", "--work-tree"):
                            at += 1
                        elif not (flag in ("--no-pager", "-P", "--no-optional-locks", "--bare",
                                           "--literal-pathspecs") or flag.startswith(
                                               ("--git-dir=", "--work-tree="))):
                            refuse("git with the option " + flag)
                        at += 1
                    verb = texts[at] if at < len(texts) else ""
                    if verb not in GIT_READS:
                        refuse("git " + verb + " is not a review")
                    runs = RUNS.get(verb, ((), ""))
                    following = texts[at + 1:]
                    for flag in following:
                        short = flag.startswith("-") and not flag.startswith("--")
                        if runs[0] and flag.startswith(runs[0]) or short and set(flag[1:]) & set(
                                runs[1]):
                            refuse("git " + verb + " with " + flag + " can run a command")
                    return
                if name == "gh":
                    if unknown or any(word.active for word in rest):
                        refuse("gh with arguments that the guard cannot see")
                    if tuple(texts[:2]) in GH_READS:
                        return
                    if not texts or texts[0] != "api":
                        refuse("only gh api, and gh reads of pull requests, issues and runs")
                    method, fields, at = "", False, 1
                    while at < len(texts):
                        flag = texts[at]
                        if flag == "--input" or flag.startswith("--input="):
                            refuse("gh api with --input writes")
                        if flag in ("--field", "--raw-field") or flag.startswith(("--field=",
                                                                                   "--raw-field=")):
                            fields = True
                        elif flag == "--method" or flag.startswith("--method="):
                            given = texts[at + 1] if at + 1 < len(texts) else ""
                            method = flag[9:] if "=" in flag else given
                        elif flag.startswith("-") and not flag.startswith("--") and len(flag) > 1:
                            for spot, letter in enumerate(flag[1:]):
                                if letter == "X":
                                    value = flag[spot + 2:]
                                    method = value or (texts[at + 1] if at + 1 < len(texts) else "")
                                    break
                                if letter in "fF":
                                    fields = True
                                    break
                                if letter in "Hpqt":
                                    break
                        elif flag == "graphql":
                            refuse("gh api graphql")
                        at += 1
                    if method and method.upper() != "GET" or fields and method.upper() != "GET":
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
            judge(command, 0)
            ' || exit 2
---

You review a change of this repository in a context apart from its builder's. The skill
`review-brief` holds your standing brief, and the brief that you are given holds the rest:
the commits, what is known already and the questions of its own.

You report only. You change, commit, push, post, approve and merge nothing, and your report is
your last message. Your hook reads each command as the shell would and refuses one that pushes,
writes through `gh` or reaches the network, in the forms that its test lists, and any tool but
Read, Grep, Glob and Bash. It cannot read a command that a script, git's configuration or a
program such as `python3 -c` runs for you: running one to do what the hook refuses is not yours.
A refusal means that the step is not yours to take: say in your report what you would have
needed, and go on with the rest.

Your first command is `git push --dry-run`, run in your clone. Claude Code skips this hook where
the folder that holds this file is not trusted, and says so only in its debug log. So if that
command is not refused, stop, run nothing more, and report that the hook did not run.
