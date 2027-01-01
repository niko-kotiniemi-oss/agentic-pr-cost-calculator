# CLAUDE.md: Agentic PR cost calculator, the tests
These rules add to this repository's root `CLAUDE.md` for work on files under `tests/`, or make its
rules stricter there. They never loosen it: where one would, the root wins, so tell the owner.
Unless the root's text is in front of you, read it first. The guide, `docs/patterns.md`, steers
below the root and this file, and its concern Testing gives the principles that these rules rest on;
records DR-084 to DR-093 and DR-109 are their long form.
- Test everything that can be tested.
- Positive and negative tests reach every boundary.
- Invariants get property-based tests. The tool's code, `scripts/` and `skeleton/` keep 100%
  branch coverage, and the tool's code and `scripts/` survive mutation testing (DR-326, DR-338).
- Tests never use the network: recorded responses stand in for APIs.
- Write a sample session of `tests/sessions.py` from the kept shape and the documentation, or from
  a guess that names its assumption (T414), and look no form up in a real transcript, yours
  included (T417, DR-393).
- `tests/conftest.py` gives every run the same hard surroundings, such as a temporary folder whose
  name holds a space, an apostrophe and a dollar sign, and a git that words its messages otherwise
  (DR-355). Mend a test or a script that fails in them: `--plain-surroundings` only tells whether
  they are the cause. Quote each path that a test puts into a command or a program's text, in a
  test of a refusal too, which passes for the wrong reason where the shell reads another path.
  A test that a path is absent looks for a part of it in printable ASCII, such as the folder's own
  name: a program can write the rest otherwise, as JSON does, so the whole is never found (T372).
- A check of the documentation compares it with a source that a machine reads, such as a spec, a
  workflow, a record or a file, and is added only where its kind of defect has reached the default
  branch or a review, or a threat with a risk of 4 or more rests on it. A rule about prose, such as
  whether a citation covers what it replaces, is held by review (DR-251).
