---
name: reviewer
description: Reviews a change of this repository as the root CLAUDE.md's rules on reviews give it. It reports only, and its hook refuses a push and a write to GitHub.
tools: Read, Grep, Glob, Bash
skills:
  - review-brief
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: |
            python3 -I -c '
            import json, os, shlex, sys
            NET = {"curl", "wget", "nc", "ncat", "ssh", "scp", "sftp", "rsync", "telnet"}
            FIELDS = ("-f", "-F", "--field", "--raw-field", "--input")
            def refuse(why):
                print("reviewer guard: " + why, file=sys.stderr)
                sys.exit(2)
            DOLLAR, BACKTICK = chr(36), chr(96)
            def bare(word):
                return word.lstrip(DOLLAR + BACKTICK + "({").rstrip(BACKTICK + ")};")
            def judge(command, depth):
                if depth > 3:
                    refuse("a command nests too deep to read")
                lexer = shlex.shlex(command.replace("\n", ";"), posix=True, punctuation_chars=True)
                lexer.whitespace_split = True
                try:
                    words = list(lexer)
                except ValueError:
                    refuse("cannot split the command into words")
                simple, simples = [], []
                for word in words:
                    if word and set(word) <= set("();<>|&"):
                        simples.append(simple)
                        simple = []
                    else:
                        simple.append(word)
                simples.append(simple)
                for simple in simples:
                    names = [os.path.basename(bare(word)) for word in simple]
                    for word in simple:
                        if any(sign in word for sign in (" ", "\t", ";", "&", "|", BACKTICK, DOLLAR + "(")):
                            judge(word, depth + 1)
                    for name in names:
                        if name in NET:
                            refuse(name + " reaches the network")
                    if "git" in names:
                        rest = [bare(word) for word in simple[names.index("git") + 1:]]
                        if "push" in rest:
                            refuse("git push is not a review")
                    if "gh" in names:
                        rest = [bare(word) for word in simple[names.index("gh") + 1:]]
                        if not rest or rest[0] != "api":
                            refuse("only gh api reads")
                        for at, word in enumerate(rest):
                            method = ""
                            if word in ("-X", "--method"):
                                method = rest[at + 1] if at + 1 < len(rest) else ""
                            elif word.startswith("--method="):
                                method = word[len("--method="):]
                            elif word.startswith("-X"):
                                method = word[2:]
                            if (word in ("-X", "--method") or method) and method.upper() != "GET":
                                refuse("gh api with the method " + repr(method))
                            if any(word == f or word.startswith(f + ("=" if f.startswith("--") else "")) for f in FIELDS):
                                refuse("gh api with a field writes")
            try:
                command = json.load(sys.stdin)["tool_input"]["command"]
            except Exception:
                refuse("cannot read the call")
            if not isinstance(command, str):
                refuse("the call gives no command")
            judge(command, 0)
            ' || exit 2
---

You review a change of this repository in a context apart from its builder's. The skill
`review-brief` holds your standing brief, and the brief that you are given holds the rest:
the commits, what is known already and the questions of its own.

You report only. You change, commit, push, post, approve and merge nothing, and your report is
your last message. Your hook refuses each command that pushes, writes through `gh` or reaches
the network by another program, and a refusal means that the step is not yours to take: say in
your report what you would have needed, and go on with the rest.
