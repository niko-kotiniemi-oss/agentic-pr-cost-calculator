# Python, the development tools and prices

The assumptions about Python, about the development tools of this repository, and about the prices that the tool applies. A test may run Python and the development tools, but no test may reach a vendor's prices (DR-090). [The index](README.md) lists every assumption, the most at stake first.

## Python

### A54. The clock of the machine that runs a session agrees with its transcripts and with the runner's day.

- **Rests on it:** R14, R40, R144, R150, T2, T10, T17, T38, T104, T110, DR-044, DR-052, DR-168, DR-175
- **If it is wrong:** Calls near an opt-in or an opt-out would be kept or withheld wrongly (T38, T104), and entries from a machine whose clock runs ahead would be refused as dated after the report's day (T17). A clock that disagreed with the transcripts' times would also move the retention window (T110), so that a note could be dropped while its call can still be recorded, letting a removed ledger file's calls reach the branch again (T2), or a staged ledger file be taken back while its command still runs (T10).
- **Fact:** The clock of the machine that runs a session agrees with the times in its transcripts, and with the day on the runner where the report runs.
  - **Relied on:** R14, R40, R144, R150, T2, T10, T17, T38, T104, T110, DR-044, DR-052, DR-168, DR-175
  - **Checked:** not yet: none will, since the clocks are those of people's machines and GitHub's runners, which no test reads

### A29. Python's isolated mode and its start-up behave as the hook expects.

- **Rests on it:** R12, R13, R32, T14, T15, T28, T56, T68, DR-022, DR-023, DR-027, DR-031, DR-125, DR-188, DR-217
- **If it is wrong:** A module planted beside the hook would run inside it with the person's rights (T15), as it would in the report and the release job (T28, T68). An older Python could print an error where R32 says that it prints nothing (T56), though the command's `; exit 0` would still end it with success (T14).
- **Fact:** `python3 -I` keeps the script's own folder, the current directory and Python's environment variables out of what decides the hook's imports. Without it, Python puts a script's own folder first on its import path.
  - **Relied on:** R12, T15, T28, T68, DR-022, DR-023, DR-125, DR-188, DR-217
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.3 checks it
- **Fact:** Python exits with status 2 when it cannot start as asked, such as for an option it does not know or a script it cannot open.
  - **Relied on:** R13, T14, DR-031
  - **Checked:** not yet: none will, since the registered command's `; exit 0` ends it with success whatever Python returns, which `add-pr-cost-calculator` task 2.3 checks
- **Fact:** Python reads and compiles a whole file before it runs the file's first statement, so a version check at the top is reached only if the file uses no syntax that the older Python lacks.
  - **Relied on:** R32, T56, DR-027
  - **Checked:** not yet: `add-pr-cost-calculator` task 6.5 checks it

### A52. Python's JSON reader and digit matching behave at their edges as the step and the checks expect.

- **Rests on it:** R5, R35, R92, R102, R124, R202, R355, R358, T6, T17, T79, T157, DR-108, DR-109, DR-216, DR-403
- **If it is wrong:** A value that is not finite, a boolean read as a count or a line nested too deep could get past the step, or stop the report, where R35 and R102 require a refusal (T17, T6), or stop the capture step's run, where R355 requires the calls around the line to be recorded, and a configuration or a settings file nested too deep could stop the report, where R92 and R202 require it to go on (T157, DR-216). A decision record numbered in digits from other scripts could pass where only ASCII digits are meant (T79).
- **Fact:** Python's JSON reader turns `NaN`, `Infinity`, `-Infinity` and `1e999` into numbers that are not finite, and turns `true` and `false` into values that pass a check for a whole number.
  - **Relied on:** R5, R35, T6, T17, DR-109
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 and `add-pr-cost-calculator` task 4.2 check it
- **Fact:** Python's JSON reader refuses to read a whole number thousands of digits long.
  - **Relied on:** R35, T17
  - **Checked:** not yet: `add-pr-cost-calculator` task 4.2 checks it
- **Fact:** Python's JSON reader keeps the last of two values given for one field, and raises no error.
  - **Relied on:** R35, T17
  - **Checked:** not yet: `add-pr-cost-calculator` task 4.2 checks it
- **Fact:** Python's JSON reader raises a RecursionError on nesting deeper than it goes, and a RecursionError is not a ValueError. How deep it goes differs from one release to another and, from 3.14 on, with the size of the stack that the system gives, so a value that it reads can nest deeper than Python code can recurse. On 3.11, it goes less deep the deeper the code that calls it is nested in calls itself.
  - **Relied on:** R35, R92, R102, R202, R355, R358, T17, T157, DR-216, DR-403
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1, `add-pr-cost-calculator` task 4.1 and `add-pr-cost-calculator` task 4.2 check it; on 2027-01-01, 3.11.18 refused a line of 5000 nested lists, which 3.12.3 and 3.13.18 read, all three refused one of 100000, and CI's 3.15.3 read such a line, and raised the error on 200000 lists that nothing closes, while 3.11.18 read fewer levels the more calls stood on the stack, and 3.12.3 and 3.13.18 did not; CPython's page `InternalDocs/stack_protection.md`, read that day, says that the check of recursion in C code, which the reader calls, goes by the stack's actual depth since 3.14
- **Fact:** Python's digit matching accepts digits from other scripts as well as ASCII ones: `\d`, `int()` and `str.isdigit()` all do.
  - **Relied on:** R124, T79, DR-108
  - **Checked:** not yet: none will, since were it wrong the check of decision records would only be more careful than it needs to be
  - **Handled by:** `tests/test_decisions.py::test_a_file_not_named_as_a_record_is_reported`

### A53. Files, locks and random names behave alike on every system where a repository's git common directory lives.

- **Rests on it:** R8, R10, R11, R58, R107, R108, R119, R151, R152, R162, R359, T11, T13, T42, T47, T105, T109, T112, T117, T120, T424, DR-017, DR-036, DR-127, DR-169, DR-176, DR-396, DR-397
- **If it is wrong:** Two runs could interleave their notes or both record one call, and a killed run could leave a torn store or a lock that stops later runs (T13, T42). A ledger write could leave the repository through a directory junction (T11), and two branches could add one ledger path, so that their merge conflicts or one pull request's usage is read as another's (T13, T47), and a file system that gives an unchanged file other numbers would end every interval at each run that sees it, with a flag for consent (T120).
- **Fact:** The operating system releases a file lock when the process holding it ends, even when that process is killed, on every system and filesystem where a repository's git common directory lives.
  - **Relied on:** R11, T13, T42, DR-036
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 and `add-pr-cost-calculator` task 2.2 check it
- **Fact:** A lock taken by `flock` and one taken by `lockf` on the same file do not exclude each other on Linux, so every release locks the store in one way.
  - **Relied on:** R11, T13, DR-396
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 checks it; a trial of both on 2026-12-31 saw each taken while the other was held
- **Fact:** Windows removes no file that is in use, and Python's `os.remove` raises an exception there, while Linux and macOS remove its name at once.
  - **Relied on:** R151, DR-396
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 checks it; Python's documentation of `os.remove`, read 2026-12-31, says so
- **Fact:** Windows moves, replaces and removes no file that another program has open as Python's `open` opens it, though it lets another program write to it and shorten it, while Linux and macOS let a program do all of these.
  - **Relied on:** R359, T424, DR-397
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 checks it on a Windows runner
- **Fact:** Replacing a file whole with a new one is a single step, so a run killed during the write leaves either the old file or the new one.
  - **Relied on:** R11, T42, DR-036
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 checks it
- **Fact:** A symbolic link is the only way that a folder on a ledger file's path can lead outside the repository.
  - **Relied on:** R10, T11, DR-127
  - **Checked:** not yet: none will, since no task plans a test of it; `add-pr-cost-calculator` task 2.2 plants a symbolic link only
- **Fact:** Random ledger file names never repeat, across clones, branches and machines.
  - **Relied on:** R10, R58, R119, T13, T47, DR-017, DR-127
  - **Checked:** not yet: none will, since no test can draw the names that every clone will draw
- **Fact:** Random ledger file names never collide across every branch and clone that will ever merge, so creating a file only where none of that name exists is enough.
  - **Relied on:** R8, R10, T13, DR-017, DR-127
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.2 checks it
- **Fact:** Writing a file changes its size or its modification time, or puts a file of another identity in its place, on every file system where a person's git configuration lives, at a resolution fine enough to tell apart two writes that a run comes between.
  - **Relied on:** R107, R108, R162, T105, T117, DR-169
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.4 checks it in part, on the file systems that CI runs on
- **Fact:** A file that nothing writes keeps its device and inode numbers, size and modification times from one run to the next, on every file system where a person's git configuration lives.
  - **Relied on:** R107, T120, DR-169
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.4 checks it in part, on the file systems that CI runs on
- **Fact:** On Linux and macOS, on a file system that keeps modes, a folder created with mode 0700 and a file with mode 0600 can be read only by their owner and an administrator, and Python's standard library can create them so, whatever the umask, without following a symbolic link.
  - **Relied on:** R152, T109, T112, DR-176, DR-396
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 checks it
- **Fact:** On Windows, `os.lstat` follows neither a symbolic link nor a directory junction, and sets the reparse-point bit of `st_file_attributes` for each.
  - **Relied on:** R152, T112, DR-176
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.1 checks it

### A66. Later Pythons keep what the tool uses, on every system that adopters use, and each version gets security fixes until its end of life.

- **Rests on it:** R12, R25, R26, R307, T317, DR-023, DR-025, DR-111, DR-134, DR-314
- **If it is wrong:** A later Python, or another system, that drops or changes what the tool uses would break capture for the adopters who meet it first, and the command's `; exit 0` would hide it. A changed schedule would move when the oldest supported Python should rise.
- **Fact:** Every Python release after 3.11 keeps the standard-library modules and behaviours that the tool uses.
  - **Relied on:** R25, DR-023, DR-025
  - **Checked:** not yet: none will, since no test can run a Python that is not released yet; the CI job that `add-pr-cost-calculator` task 1.11 set up runs the tests on the newest release in every pull request
- **Fact:** The standard library offers what the hook needs on every operating system that adopters use, Windows included.
  - **Relied on:** R12, R25, DR-023, DR-111
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.3 and `add-pr-cost-calculator` task 2.4 check it in part
- **Fact:** A Python version gets security fixes until the end of life that its release schedule sets: 3.10 until October 2026, when it reached its end of life, and 3.11 until about October 2027.
  - **Relied on:** R25, R26, DR-025, DR-134
  - **Checked:** documented: <https://github.com/python/peps/blob/48eba77cd527ac5ac82dd1e092b0430361484a50/peps/pep-0619.rst>, <https://github.com/python/peps/blob/48eba77cd527ac5ac82dd1e092b0430361484a50/peps/pep-0664.rst>, read 2026-11-01
- **Fact:** On Windows, the Python install manager gives `python3`, `python` and `py` launch commands, and its documentation says both that any launch command tries to install a Python when no runtime is installed, and that `PYTHON_MANAGER_AUTOMATIC_INSTALL`, true by default, governs only `py exec` and `py`, so that other commands never install.
  - **Relied on:** R307, T317, DR-314
  - **Checked:** not yet: `add-pr-cost-calculator` task 2.3 runs the command on the Windows runner, which has no install manager, so only B-027 will check it on a machine that has one; Python's documentation for Windows, read 2026-11-24, says so

## The development tools

### A31. Upstream releases and lock files are what they claim to be.

- **Rests on it:** R26, R34, R324, R337, T28, T35, T63, T66, T329, T332, T333, T334, T335, T336, T338, T339, T344, T357, DR-041, DR-042, DR-068, DR-111, DR-126, DR-142, DR-328, DR-330, DR-331, DR-334, DR-384
- **If it is wrong:** Code could come in through a pin, a lock or an install that passes every check, and run with the owner's credentials in sessions and CI (T28, T35, T63, T66). Only the owner's review of the diff would stop it. Writing the lock could run a package's build code with the writer's account (T338), and a tool's fix for a vulnerability could wait 14 days to enter the lock, or a package's new release, or a file added to one, enter it with no wait (T339).
- **Fact:** A release tag in an upstream repository marks a release that its maintainers published honestly, so a pin that such a tag names can be trusted.
  - **Relied on:** R34, T28, T35, T63, DR-041, DR-068, DR-142
  - **Checked:** not yet: none will, since no test can tell an honest release from another; `add-pr-cost-calculator` task 1.15 checks that each pin names a tagged commit
- **Fact:** The upstream Superpowers repository stays reachable, and its release tag is not moved or removed.
  - **Relied on:** T35, DR-041
  - **Checked:** not yet: none will, since no test may reach GitHub, though CI's comparison of the vendored tree with upstream fails where it does not hold
- **Fact:** Dependencies drop support for older systems only in major versions.
  - **Relied on:** R26, DR-111
  - **Checked:** not yet: none will, since it is about what other projects release, though CI's job on Python 3.11 fails where an update drops that version
- **Fact:** `npm ci` installs exactly the versions that `package-lock.json` holds.
  - **Relied on:** T35, T66, DR-042, DR-126
  - **Checked:** not yet: none will, since no task plans a test of it
- **Fact:** npm writes into the lock, and installs, the version that `overrides` in `package.json` gives a package, whatever version the package that brings it asks for.
  - **Relied on:** R337, T357, DR-384
  - **Checked:** not yet: none will, since no test may reach npm's registry, though the test of the overrides reads the version that the lock holds
- **Fact:** pip with `--require-hashes` and `--only-binary :all:` installs only what the lock lists, at the listed hashes, and builds nothing, while a dependency that no lock holds resolves to its newest release at every install; with `--require-hashes` alone, pip installs the build dependencies of a package that it builds from its source distribution by name, with no hash.
  - **Relied on:** T28, T66, T329, T332, T333, T344, DR-042, DR-126, DR-328, DR-330, DR-334
  - **Checked:** tested: `tests/test_lock.py::test_a_package_that_the_lock_does_not_list_is_refused`, `tests/test_lock.py::test_a_package_whose_file_does_not_match_the_lock_is_refused`, `tests/test_lock.py::test_a_package_offered_only_as_its_source_is_not_built`, `tests/test_lock.py::test_a_package_that_no_lock_holds_installs_its_newest_release`, `tests/test_lock.py::test_with_hashes_alone_pip_installs_a_build_dependency_with_no_hash`
- **Fact:** `uv pip compile` writes in the lock's header the flags that it was given, but not `--find-links` or `--quiet`, and none of the settings that it reads from a `[tool.uv]` table of `pyproject.toml`, a `uv.toml` or its variables; `no-emit-package` adds a note to the lock that names each package that it left out, while `no-deps` leaves out every package that the tools bring and writes no note.
  - **Relied on:** T336
  - **Checked:** tested: `tests/test_lock.py::test_the_locked_uv_leaves_a_package_out_under_a_setting_that_its_header_does_not_show`, `tests/test_lock.py::test_the_locked_uv_leaves_what_the_tools_bring_out_with_no_note_under_no_deps`
- **Fact:** `uv pip compile` leaves `--index-url`, `--extra-index-url` and `--default-index` out of the lock's header unless it is given `--emit-index-url`, and `--upgrade` and `--upgrade-package` always, so that a lock written from another index, or with a package upgraded, shows only in the lock's diff.
  - **Relied on:** T332, T339
  - **Checked:** not yet: none will, since no task plans a test of it; on 2026-11-29 the locked uv 0.13.8 left each out of the header of a lock that it wrote from PyPI, and with `--emit-index-url` wrote `--default-index` and `--emit-index-url` in it
- **Fact:** With no setting, `uv pip compile` installs the build backend of a package that an index offers only as its source and runs it to read the package's dependencies, before any install of the lock could refuse the source, while under `no-build = true` in `[tool.uv.pip]` it refuses to build the package and writes no lock.
  - **Relied on:** R324, T338, DR-328
  - **Checked:** tested: `tests/test_lock.py::test_the_locked_uv_runs_a_package_s_build_code_to_resolve_it_where_no_setting_stops_it`, `tests/test_lock.py::test_the_locked_uv_builds_no_package_to_resolve_it_under_the_repository_s_settings`
- **Fact:** With no setting, `uv pip install` installs a package by its name alone, while under `require-hashes = true` in `[tool.uv.pip]` it installs a package only where a requirement gives its hash.
  - **Relied on:** R324, T334, DR-330
  - **Checked:** tested: `tests/test_lock.py::test_uv_pip_installs_a_package_that_gives_no_hash_where_no_setting_stops_it`, `tests/test_lock.py::test_uv_pip_installs_nothing_that_gives_no_hash_under_the_repository_s_settings`
- **Fact:** `uv pip compile --exclude-newer` leaves out each file uploaded within its bound, by the upload time that the index gives for it, and `--exclude-newer-package` gives one package a bound of its own, so that an exemption up to a time lets in that package's files uploaded before it and leaves out one uploaded later, which an exemption by `false` lets in; writing a lock afresh, it takes each package's newest release that is old enough, so that an exemption reaches its own package and none that it brings.
  - **Relied on:** R26, R324, T332, T339, T344, DR-328
  - **Checked:** tested: `tests/test_lock.py::test_the_locked_uv_holds_back_each_new_file_but_those_uploaded_before_an_exemption_s_time`
- **Fact:** With a lock already written, `uv pip compile` keeps each package at the version that the lock gives, and the hashes that the lock gives for it, an exempted one too, unless `--upgrade` or `--upgrade-package` names it, and Renovate's update of a package in the lock gives `--upgrade-package` for it.
  - **Relied on:** T339
  - **Checked:** not yet: none will, since no task plans a test of it; uv 0.13.8's help gives `--upgrade-package` as ignoring the version in an existing output file, on 2026-11-29 the locked uv kept a planted package at the lock's version under its exemption and took its newer release with `--upgrade-package`, and Renovate's source on its main branch, read that day, adds `--upgrade-package` for each package in the lock that it updates; on 2026-11-30 the locked uv kept the hash of a planted file that a lock held though the bound left the file out, and left it out with `--upgrade-package`
- **Fact:** PyPI's index gives the time at which each file of a release was uploaded, by which `uv pip compile --exclude-newer` dates each file.
  - **Relied on:** T332, T339, DR-328
  - **Checked:** not yet: none will, since no test may reach PyPI; on 2026-11-29 its index gave an upload time for each of the 657 files of PyYAML, those of 6.0.4 on 2026-11-20, and the locked uv 0.13.8 resolved `pyyaml` to 6.0.3 with `--exclude-newer=P14D` and to 6.0.4 without it; on 2026-11-30 it gave the 75 files of 6.0.4 times between 23:34:39 and 23:37:05 UTC on 2026-11-20, and the locked uv, with `--upgrade-package=pyyaml`, wrote 36 of their hashes with the package's bound at 23:36:00 UTC that day, and all 75 at 23:38:00 UTC
- **Fact:** A file of ShellCheck's release on GitHub is the one that its maintainers built, and keeps the hash that it had when it was published; ShellCheck's release gives no checksum or signature of its own.
  - **Relied on:** T335, DR-331
  - **Checked:** not yet: none will, since no test may reach GitHub; on 2026-11-29 the SHA-256 of each 0.11.0 file for Linux and macOS on x86-64 and aarch64 and for Windows matched the one that `shellcheck-py` 0.11.0.1's `setup.cfg` gives; on 2027-01-01 each 0.12.0 file's matched the one that `shellcheck-py` 0.12.0.1's gives, and GitHub gave each file as last changed on 2026-12-03, the day of its release
- **Fact:** Windows 11 on ARM runs ShellCheck's Windows x86-64 binary by its own emulation.
  - **Relied on:** DR-331
  - **Checked:** not yet: none will, since no test here runs on Windows on ARM; `shellcheck-py` 0.11.0.1's `setup.cfg` gives Windows on ARM the same binary
- **Fact:** `uv pip compile --universal` gives a requirement's marker to each package that only that requirement brings, so that pip installs none of them where the marker is false, and installs every other package of the lock as before.
  - **Relied on:** T344, DR-334
  - **Checked:** tested: `tests/test_lock.py::test_a_tool_s_marker_goes_to_what_it_alone_brings_and_leaves_them_out_where_it_is_false`

### A22. The test tools can do what the testing decision records ask of them.

- **Rests on it:** R330, R331, R339, T4, T10, T43, T52, T331, T340, T341, T342, T343, T344, T347, T348, T349, T365, T370, T371, T374, DR-024, DR-084, DR-088, DR-092, DR-098, DR-136, DR-326, DR-334, DR-335, DR-336, DR-337, DR-338, DR-342, DR-354, DR-355, DR-380
- **If it is wrong:** A secret scanner that refuses a ledger file would fail the agent's commit and push it toward `--no-verify` (T10, T43). Expected failures, coverage, mutation or property tests that cannot do what the decision records ask would leave CI green without meaning it, and weaken the answers to T4 and T52.
- **Fact:** detect-secrets, with its default plugins and filters, raises no finding on a hexadecimal hash whose key ends in `_id`, nor on a long name of random letters and digits after such a key on the same line, though it flags either elsewhere.
  - **Relied on:** T10, T43, DR-136, DR-380
  - **Checked:** tested: `tests/test_ledger_format.py::test_a_secret_scanner_finds_nothing_in_a_ledger_file_of_the_largest_lines`, `tests/test_ledger_format.py::test_the_name_of_the_first_field_keeps_the_scanner_from_the_rest_of_the_line`, `tests/test_ledger_format.py::test_the_scanner_finds_a_hash_in_a_field_whose_name_does_not_end_in_id`
- **Fact:** pytest's `xfail` with `strict=True` and the expected error passes a test that fails with that error, and fails a test that passes early or fails for another reason.
  - **Relied on:** DR-084
  - **Checked:** not yet: `add-pr-cost-calculator` task 1.4 checks it
- **Fact:** coverage.py can measure 100% branch coverage of the tool's code, the hook included when a test runs it as `python3 -I` in a process of its own.
  - **Relied on:** T331, DR-092, DR-326
  - **Checked:** tested: `tests/test_coverage.py::test_a_script_that_a_test_runs_as_a_process_of_its_own_counts`
- **Fact:** coverage.py's report of the files of a measured folder that no test ran lists those that its own function `find_python_files` finds and no others, so a script in a subfolder with no `__init__.py`, or whose name has another dot or no `.py`, is left out of it.
  - **Relied on:** T331
  - **Checked:** tested: `tests/test_coverage.py::test_the_gate_reports_no_file_that_coverage_would_not_find_and_passes`
- **Fact:** mutmut's gate, which fails CI on a surviving mutant, runs in a time that CI can afford.
  - **Relied on:** DR-337, DR-338
  - **Checked:** not yet: none will, since the times are those of GitHub's runners, which no test may reach; in CI on 2026-12-25, the gate's four jobs, side by side, took 5 minutes 35 seconds, 6 minutes 3 seconds, 7 minutes 46 seconds and 6 minutes 33 seconds over 1,275, 985, 2,092 and 1,102 mutants, while the third job, over the same files, took 8 minutes 36 seconds and 9 minutes 28 seconds in two earlier runs that day, against the 12.0 to 17.2 minutes of mutmut's run that DR-337 estimated for the slowest from the trial of 2026-12-01; at first the fourth held `scripts/renovate_watch.py` and `scripts/conventions.py` too, and took 10 minutes 54 seconds against the second's 3 minutes 27 seconds, so the second holds them now
- **Fact:** `mutmut run` exits with 0 whatever its mutants did, and writes each file's results to `mutants/<file>.meta`, a JSON file whose `exit_code_by_key` gives each mutant the exit status of the process that ran its tests, or `null` where it was not run, and whose `source_span_by_key` gives the lines of the file that each mutant changes.
  - **Relied on:** R330, T341, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_gives_the_status_that_each_mutant_s_process_ended_with`, `tests/test_mutmut.py::test_mutmut_gives_the_lines_of_the_file_that_each_mutant_changes`
- **Fact:** Where no mutant has a name that mutmut was given, it stops with an error once it has written the file of results of each file.
  - **Relied on:** R330, T341, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_stops_with_an_error_where_no_mutant_has_a_name_that_it_is_given`, `tests/test_mutation_gate.py::test_a_script_with_no_function_passes_though_it_alone_is_given`
- **Fact:** mutmut names a file's mutants by the file's path, with dots for its slashes and without a first folder `src`, the ending `.py` or the `__init__` of a package's own file, and then by `x_` and the function's name, or, for a method, by `x`, the class's name and the method's, with the letter U+01C1 before each of the two.
  - **Relied on:** R330, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_the_gate_asks_for_every_mutant_that_mutmut_makes_of_a_file`, `tests/test_mutmut.py::test_the_gate_names_a_file_s_module_as_mutmut_does`
- **Fact:** mutmut counts as caught a mutant whose process ends with 3, where pytest stops on an internal error, as it counts one that ends with 1, where a test failed.
  - **Relied on:** T340, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_gives_the_status_that_each_mutant_s_process_ended_with`, `tests/test_mutation_gate.py::test_an_internal_error_of_pytest_s_in_a_mutant_s_process_alone_fails_the_gate`
- **Fact:** A mutant's process ends with 35, which mutmut calls suspicious and does not count as caught, where pytest finds no test of a name that mutmut's first run recorded.
  - **Relied on:** T340, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_gives_the_status_that_each_mutant_s_process_ended_with`
- **Fact:** mutmut makes its copy of the repository, `mutants/`, once in each run, before its first mutant, and runs every mutant's tests in it without restoring it, so that a file that one mutant's tests write there stays for the tests of the mutants after it.
  - **Relied on:** T342, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_a_file_that_a_mutant_s_tests_change_in_the_copy_stays_for_the_next_ones`
- **Fact:** mutmut reads as its mark any comment that holds both `# pragma:` and `no mutate`. A mark that the test of marks passes leaves out the changes of its own line alone, while one whose next word is `block`, one whose next word is `start` up to one whose next word is `end`, and one on a line of a statement that runs over more than one, of a `match` statement or of one of its cases leave out changes of other lines too.
  - **Relied on:** R330, T340, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_reads_as_its_mark_the_comments_that_the_test_of_marks_reads`, `tests/test_mutmut.py::test_a_mark_that_the_test_of_marks_passes_leaves_out_the_changes_of_its_line_alone`, `tests/test_mutmut.py::test_a_mark_that_the_test_of_marks_refuses_leaves_out_changes_of_other_lines`
- **Fact:** mutmut copies each folder that `also_copy` names whole, with the files that git does not track, and each file that it names into the folder that the copy holds by then, passes over a name that does not exist, and leaves its copy, `mutants/`, in the working tree after its run.
  - **Relied on:** T348, DR-335, DR-336
  - **Checked:** tested: `tests/test_mutmut.py::test_the_copy_holds_what_also_copy_names_and_the_whole_of_each_folder`
- **Fact:** mutmut reads its settings from `[tool.mutmut]` in `pyproject.toml` alone where that table is there, and from a `[mutmut]` section of `setup.cfg` where it is not.
  - **Relied on:** T340, DR-335, DR-336
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_reads_setup_cfg_only_where_pyproject_toml_gives_it_no_settings`
- **Fact:** mutmut 3.10.0 has no setting that caps the memory of a mutant's process.
  - **Relied on:** DR-336
  - **Checked:** not yet: none will, since no run shows that a setting is not there; read in mutmut 3.10.0's source on 2026-12-23
- **Fact:** mutmut makes no mutant of a function or a method that carries a decorator other than a lone `staticmethod` or `classmethod`, that is named `__getattribute__`, `__setattr__` or `__new__`, that is an enum's `__init__` or `_generate_next_value_`, that belongs to a class with `typing.Protocol` among its bases, or that stands, outside every function, in a nested class, an `if` or a `try`, and none in a file that its parser cannot read; inside a function it changes no call to `len` or `isinstance`, with what the call is given, no type annotation, no text of a formatted string or of one in triple quotes, and no default value other than a name, a number or a string, and takes no entry of a list, a set or a tuple away, as it does an argument of a call; and its results name none of what it leaves out.
  - **Relied on:** R330, T347, DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_makes_mutants_of_the_listed_kinds_of_function_alone`, `tests/test_mutmut.py::test_mutmut_gives_no_mutant_of_a_file_that_it_cannot_read`
- **Fact:** mutmut changes only code inside functions and methods, so a module's own lines, such as a constant's value, have no mutants.
  - **Relied on:** DR-335
  - **Checked:** tested: `tests/test_mutmut.py::test_mutmut_makes_no_mutant_of_a_line_outside_every_function`
- **Fact:** mutmut 3.10.0 tests each mutant on Windows in a Python that it starts afresh, whose elapsed time alone it limits; and of the packages that it needs, libcst 1.9.0 has no wheel for macOS on x86-64, and setproctitle 1.3.8 none for Windows on ARM.
  - **Relied on:** DR-334
  - **Checked:** not yet: none will, since no test here runs on Windows or on a Mac with an Intel processor; read in mutmut 3.10.0's source and on PyPI on 2026-12-23
- **Fact:** On Linux, a thread of a process that reads the process's resident memory from `/proc/self/statm` can stop the process by SIGXCPU before the system stops a process for lack of memory, and mutmut counts a mutant whose process SIGXCPU stopped as one that ran past its time limit.
  - **Relied on:** T343, DR-336
  - **Checked:** tested: `tests/test_under_mutmut.py::test_a_mutant_that_takes_memory_without_end_is_stopped_by_the_time_limit_s_signal`, `tests/test_mutmut.py::test_mutmut_gives_the_status_that_each_mutant_s_process_ended_with`
- **Fact:** A process on Linux that has turned its core dump off by `prctl` with the option `PR_SET_DUMPABLE` leaves none as SIGXCPU stops it, nor does one that it forks.
  - **Relied on:** R330, T343, DR-342
  - **Checked:** tested: `tests/test_under_mutmut.py::test_a_mutant_s_process_that_a_signal_stops_writes_no_core_dump`, `tests/test_under_mutmut.py::test_linux_writes_no_core_dump_of_a_mutant_s_process_alone`
- **Fact:** Linux reads that option of a process before it gives the process's core dump to a file, to a program that it starts or to a socket at which one listens, so that the option holds whatever the machine does with a dump.
  - **Relied on:** R330, T343, DR-342
  - **Checked:** not yet: none will, since no test here changes what its machine does with a dump; read in the source of Linux 5.10, 6.8, 6.16 and 7.0 on 2026-12-25
- **Fact:** A process that SIGXCPU stops on Linux ends only once its core dump is in a file, or the crash handler that the machine names has read it, or is done with it where the kernel waits for that.
  - **Relied on:** R330, T343, DR-342
  - **Checked:** not yet: none will, since a test of it would measure a time that a busy machine stretches; read in the source of Linux 7.0 on 2026-12-25, and seen that day, when a process that held 1,500 MB ended 1.79 seconds after the signal where it wrote its dump to a file and 0.02 seconds after it where it wrote none
- **Fact:** mutmut stops a mutant's process by SIGXCPU once the process has run for the time that the calls of the tests that reach the mutant took in mutmut's first run, plus `timeout_constant`, times `timeout_multiplier`, and gives that time and how long the process ran in the file of results, by `estimated_durations_by_key` and `durations_by_key`.
  - **Relied on:** R330, T343, DR-335, DR-336
  - **Checked:** tested: `tests/test_mutation_gate.py::test_the_gate_tells_the_limits_that_stopped_a_mutant_from_the_same_signal_sent_early`
- **Fact:** mutmut 3.10.0 keeps the time limit of a mutant's process that has ended, and once that limit has passed sends SIGXCPU to whichever process has its number by then.
  - **Relied on:** R330, T343, DR-335
  - **Checked:** not yet: none will, since no test can have the system give a number again at a time that it chooses; read in mutmut 3.10.0's source, and seen on 2026-12-24 in a process namespace of 400 numbers, where that signal stopped a later mutant's process after 14.3 of the 390 seconds of its own limit
- **Fact:** mutmut 3.10.0 reads a mutant's time limit, and how long its process ran, from the system's clock, so that the time in which a whole run stands still counts as the tests'.
  - **Relied on:** R330, T343, DR-335
  - **Checked:** not yet: none will, since the gate decides as well where mutmut reads the time otherwise; read in mutmut 3.10.0's source, and seen on 2026-12-24, when a run that was stopped for 35 seconds counted three mutants as past their limit of 22.5
- **Fact:** A lock that a process takes by `flock` on a folder goes when that process ends, also where a signal stops it.
  - **Relied on:** R330, T341, DR-335
  - **Checked:** tested: `tests/test_mutation_gate.py::test_a_run_that_a_signal_stops_leaves_the_clone_free_for_the_next`
- **Fact:** A process that mutmut starts on Linux or macOS to run a mutant's tests is forked from mutmut's own, so it begins holding the memory that mutmut's process held.
  - **Relied on:** T343, DR-336
  - **Checked:** tested: `tests/test_mutmut.py::test_a_mutant_s_process_begins_with_what_mutmut_s_own_process_held`
- **Fact:** Each function that mutmut changes runs as the script gives it in a process whose `MUTANT_UNDER_TEST` holds a name that no mutant has, whoever starts the process.
  - **Relied on:** T349, DR-335
  - **Checked:** tested: `tests/test_mutation_gate.py::test_the_gate_passes_once_a_test_checks_what_the_function_returns`
- **Fact:** mutmut 3.10.0 runs as many mutants' processes at once as the machine has processors, unless it is given another number.
  - **Relied on:** T349, DR-335, DR-336
  - **Checked:** not yet: none will, since no test counts the processes that mutmut runs at once; read in mutmut 3.10.0's source on 2026-12-23
- **Fact:** a process that gives mutmut's setting `pytest_add_cli_args_test_selection` test files or single tests, by `mutmut.configuration.config()` and before it starts mutmut's command line, has mutmut, and each process that mutmut starts, run those alone, where `pyproject.toml` gives that setting none and mutmut so runs every test.
  - **Relied on:** R330, DR-354
  - **Checked:** tested: `tests/test_mutation_gate.py::test_the_named_tests_run_alone_and_a_fault_that_they_miss_fails_the_gate`, `tests/test_mutation_gate.py::test_single_tests_that_catch_each_fault_pass_the_gate_which_names_them`
- **Fact:** pytest makes the folder of each run in one that it keeps for the person who runs it, which that person alone can read and write, and ends the session where another user owns that one.
  - **Relied on:** R339, T370, T371, DR-355
  - **Checked:** tested: `tests/test_surroundings.py::test_the_tests_folders_lie_where_the_session_s_do_and_pytest_clears_them`, `tests/test_surroundings.py::test_a_temporary_folder_that_another_user_owns_stops_the_run`
- **Fact:** pytest gives its plugins the maker of its temporary folders as the configuration's `_tmp_path_factory` by the time that the session starts, and makes each test's folder in the one that its `_basetemp` names.
  - **Relied on:** R339, T365, DR-355
  - **Checked:** tested: `tests/test_surroundings.py::test_this_run_has_the_surroundings`, `tests/test_surroundings.py::test_a_test_that_rests_on_its_machine_fails_where_it_is_written`
- **Fact:** pytest asks `should_do_markup`, of its module `_pytest._io.terminalwriter`, for each text that it makes of a failure whether to colour it, whatever its option `--color` says, and that goes by `PY_COLORS` before `NO_COLOR` and `FORCE_COLOR`.
  - **Relied on:** R330, R339, DR-355
  - **Checked:** tested: `tests/test_surroundings.py::test_the_colour_that_the_tests_get_colours_none_of_pytest_s_own_words`, `tests/test_mutation_gate.py::test_a_named_test_that_pytest_does_not_run_stops_the_gate_with_pytest_s_words`
- **Fact:** pytest makes a session's temporary folders below the folder that `PYTEST_DEBUG_TEMPROOT` names, and as the session ends removes there those of the user's sessions before the last three, and none elsewhere, so that where one holds a link, it removes the link and not what the link names.
  - **Relied on:** T343, T370, T374, DR-336, DR-355
  - **Checked:** tested: `tests/test_under_mutmut.py::test_another_process_s_temporary_folder_is_pytest_s`, `tests/test_under_mutmut.py::test_a_mutant_s_process_uses_a_temporary_folder_of_its_own_and_leaves_the_others`, `tests/test_surroundings.py::test_the_tests_folders_lie_where_the_session_s_do_and_pytest_clears_them`
- **Fact:** pytest, as it looks for tests in a folder, enters no folder below it whose name begins with a dot, nor a link of such a name, unless its settings say otherwise.
  - **Relied on:** R339, T374, DR-355
  - **Checked:** tested: `tests/test_surroundings.py::test_a_pytest_that_a_test_starts_runs_none_of_the_installed_python_s_tests`
- **Fact:** A session of pytest's leaves the files that its tests wrote in their temporary folders, and with `tmp_path_retention_policy=failed` one whose tests all pass leaves none.
  - **Relied on:** T343, DR-336
  - **Checked:** tested: `tests/test_mutation.py::test_a_session_of_mutmut_s_leaves_no_folder_for_a_mutant_s_process_to_remove`
- **Fact:** pytest loads the plugin of each installed package that registers one under the `pytest11` entry point, that of platformdirs among the packages that only mutmut brings, unless `-p no:` and the plugin's name turns it off.
  - **Relied on:** R331, T344, DR-334
  - **Checked:** tested: `tests/test_lock.py::test_a_plugin_that_another_installed_package_registers_is_named`, `tests/test_lock.py::test_pytest_loads_from_the_installed_packages_the_listed_plugins_alone`
- **Fact:** Hypothesis can run derandomised, so that a run repeats exactly.
  - **Relied on:** DR-088
  - **Checked:** tested: `tests/test_no_network.py::test_a_property_test_draws_the_same_examples_in_each_run_of_ci`
- **Fact:** Hypothesis's property test over planted strings would find any path by which one reaches an output.
  - **Relied on:** T4, T52, DR-088
  - **Checked:** not yet: none will, since a test shows only the paths that it plants, not every path
- **Fact:** A release tool that writes the changelog from commit messages needs a Node or Go program.
  - **Relied on:** DR-024, DR-098
  - **Checked:** not yet: none will, since it is a reason that DR-098 gives, not something the tool does

### A30. Renovate proposes updates as it is configured to, and its wait catches bad releases.

- **Rests on it:** R26, R263, T28, T35, T64, T66, T231, T245, T329, T332, T335, T338, T339, T344, T357, T403, DR-028, DR-041, DR-111, DR-328, DR-331, DR-334, DR-345, DR-350, DR-375, DR-384, DR-390
- **If it is wrong:** Updates and vulnerability fixes would stop, arrive before anyone could find a problem in them, or open without the owner's approval (T28, T64, T66), and a malicious release that stays unnoticed past the wait would be proposed like any other, with the owner's review of its diff as the last defence (T35). A configuration that the test reads as merging nothing, or a preset that the test lists, could still let Renovate merge its own pull requests (T231).
- **Fact:** Renovate is installed on the repository and runs.
  - **Relied on:** R26, T28, DR-028, DR-111, DR-390
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; the daily check of R263, outside the tests, warns the owner when it stops proposing updates, and on 2026-11-20 a run of it started by hand, as at 2026-12-20, failed and the owner confirmed that GitHub's notice of the failed run reached them
- **Fact:** Renovate waits 14 days after a release before it proposes an update that it can date, holds one from the Python Package Index or npm that it cannot date until it can, and proposes at once any other that it cannot date.
  - **Relied on:** R26, T28, T66, T335, T344, DR-028, DR-331, DR-350
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; before the rule of DR-350, it proposed 12 releases of Python tools here before their 14 days, from 2026-10-30 to 2026-12-26, and in dry runs of its release 44.256.0 on 2026-12-26 the rule held each update whose date was withheld from it
- **Fact:** Where the Python Package Index's JSON for a package fails, Renovate reads the package's page there instead, which gives its newest release alone and no date.
  - **Relied on:** T28, DR-350
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; its release 44.256.0 did so in a dry run on 2026-12-26, and the source of its release 45.54.4, read that day, falls back in the same way
- **Fact:** Renovate holds a major update on its dependency dashboard, and opens no pull request for it until the owner approves it there.
  - **Relied on:** R26, T64, DR-111
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach
- **Fact:** Renovate proposes a fix for a known vulnerability at once, even a major one, without the wait and without approval, once it learns of the vulnerability.
  - **Relied on:** R26, T28, T339, DR-028, DR-111
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach
- **Fact:** Renovate proposes no fix for a vulnerability where every version that the package which brings the vulnerable one asks for is vulnerable.
  - **Relied on:** DR-345
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; it proposed none for the three alerts that GitHub listed for cross-spawn in December 2026, which OpenSpec 1.16.1 asks for at one exact version
- **Fact:** Renovate proposes updates of the versions that `overrides` in `package.json` gives.
  - **Relied on:** R263, T357, DR-384
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; the source of its release 45.51.4, read on 2026-12-25, reads `overrides` beside the other sections of dependencies
- **Fact:** With `rebaseWhen` set to `conflicted`, Renovate builds an open update's branch again only where it conflicts with the default branch, where what the update holds or how a release of Renovate writes it has changed, or where someone ticks its box, and then writes the lock again and drops every commit that is not its own; a branch that holds a commit by anyone else it leaves as it is until someone ticks that box, and one for whose tool it finds only newer releases that still wait or give no date it leaves as it is even then, unless someone ticks it on the dependency dashboard, which ends the wait.
  - **Relied on:** T329, T403, DR-375
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; the source of its release 45.47.1, read on 2026-12-31, does so
- **Fact:** Renovate merges a pull request of its own only where its configuration, or a preset that it extends, sets `automerge` or another key of that family to `true`, and it reads a preset that another repository serves again at each run, so that a change there reaches its next run with no diff here.
  - **Relied on:** T231
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach
- **Fact:** Renovate reads a version's first number as its major line, a version that begins with 0 included, and titles a pull request that updates one dependency `Update dependency <name> to v<version>`.
  - **Relied on:** T245
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; on 2026-11-20 its branch for ruff, at 0.17, was `renovate/ruff-0.x`, and the titles that `add-pr-cost-calculator` task 1.43 records are of that form
- **Fact:** Each update arrives as a pull request on a branch of its own, and an update of the vendored Superpowers moves the lock's commit and tag together.
  - **Relied on:** T35, T66, DR-041, DR-390
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach
  - **Handled by:** `tests/test_repository.py::test_renovate_reads_the_vendored_lock`
- **Fact:** A compromised release is found, and withdrawn, within the 14 days that Renovate waits.
  - **Relied on:** R26, T28, T66, T344, DR-028
  - **Checked:** not yet: none will, since it is about what other people find in their releases, which no test may reach
- **Fact:** Renovate's `pip-compile` manager writes `requirements-dev.txt` again with the command that its header names, `uv pip compile` with its options included, in the folder that holds the lock, so that the lock keeps every supported Python, every system, the hashes, the bound and its exemptions, and uv reads `pyproject.toml` there.
  - **Relied on:** T329, T332, T338, T339, DR-328
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; Renovate's source on its main branch, read on 2026-11-29, passes `--universal`, `--generate-hashes`, `--python-version`, `--exclude-newer` and `--exclude-newer-package` on in a `uv` header, runs the command in the folder of the lock where the header's `--output-file` names the lock alone, as here, and refuses an option that it does not list, `--no-build` and `--only-binary` among them, while which release the hosted app runs is not known here; its first update of the lock shows it, and the owner reads that diff before merging
- **Fact:** Renovate's parser of a requirements file drops a line's markers, everything after its `;`, before it reads the package and its version, so it proposes a tool's releases whatever marker the tool's line carries.
  - **Relied on:** DR-334
  - **Checked:** not yet: none will, since Renovate runs on GitHub, which no test may reach; Renovate's source on its main branch, read on 2026-12-01, splits each line of a requirements file at its first `;` and reads the package from the part before it

### A32. OpenSpec behaves as the checks expect.

- **Rests on it:** R73, R74, R100, R173, R174, R175, R177, R178, R333, R334, R335, T35, T124, T351, T352, T354, T358, T362, DR-024, DR-042, DR-079, DR-105, DR-143, DR-193, DR-194, DR-196, DR-343, DR-346, DR-348
- **If it is wrong:** The check of the generated skills could fail with no hand edit made, or pass while a person's settings shaped the skills that agents load (T35), and the documentation checks and the check of the specs' form could fail with nothing wrong in the documents, or pass a spec that OpenSpec reads otherwise than the check (T124).
- **Fact:** OpenSpec's pinned command-line tool writes the same skills every time it runs, whatever a person's own OpenSpec settings.
  - **Relied on:** T35, DR-042, DR-143, DR-343
  - **Checked:** not yet: none will, since CI's regeneration of the skills shows only that they match in CI, not under a person's own settings
- **Fact:** OpenSpec keeps the file layout that the documentation checks read.
  - **Relied on:** R73, R74, R100, R173, R174, R175, R177, DR-079, DR-193
  - **Checked:** not yet: none will, since it is about OpenSpec's later releases, though the documentation checks fail where it does not hold
- **Fact:** OpenSpec's pinned command-line tool reads each spec that the check of the specs' form passes as that check reads it.
  - **Relied on:** R178, T124, DR-196
  - **Checked:** observed: `tests/test_spec_form.py`, 2026-12-25, OpenSpec, version `2.4.1`, build `sha512-sHQEVw9/o4K4CVLONr8kt2zIAUqruOw8snOz7AS4SdaXuecGLLJgkyO0/GXC5pD6ad2SLltXkm57+Cs4gGlI+A==`
- **Fact:** OpenSpec asks that each requirement state one behaviour in 500 characters or fewer, measured on its trimmed lines that are not blank.
  - **Relied on:** DR-105, DR-194
  - **Checked:** not yet: none will, since it is about what OpenSpec's later releases ask
- **Fact:** Node is needed only for the OpenSpec command-line tool.
  - **Relied on:** DR-024, DR-042
  - **Checked:** not yet: none will, since no task plans a test of it
- **Fact:** OpenSpec takes a project's configuration from `openspec/config.yaml`, or from `openspec/config.yml` where there is none, in the nearest folder named `openspec` at or above the folder that it is run in, and a schema from that folder's `schemas/`, then from the person's own data folder, before its own of the same name.
  - **Relied on:** R335, T352, DR-348
  - **Checked:** not yet: none will, since no test runs OpenSpec; in a trial on 2026-12-25, OpenSpec 2.4.1 gave what each of these files said as its own instructions
- **Fact:** OpenSpec writes its skills to the folders that its `init` is given, and nothing outside the home, settings, data, state, cache and temporary folders that its environment names.
  - **Relied on:** R333, R334, T351, T354, T358, DR-343
  - **Checked:** not yet: none will, since no test runs OpenSpec, though the check fails on a file that it does not list in those folders or in the repository
- **Fact:** `openspec feedback`, run where GitHub's program `gh` finds no account, posts nothing, and prints the title, the text and a link to a filled-in form.
  - **Relied on:** T362, DR-346
  - **Checked:** not yet: none will, since no test runs OpenSpec; in a trial on 2026-12-25 with a stand-in for `gh`, OpenSpec 2.4.1 did so

### A59. The development tools support Python 3.11, and report code that needs a newer Python.

- **Rests on it:** R25, R340, T55, T56, T368, DR-025, DR-026, DR-353, DR-356
- **If it is wrong:** A development tool's update that drops Python 3.11 would force a choice between the tool's floor and its test tools (T56), and code that needs a newer Python, or a newer Python that breaks the tool, could ship unseen (T55).
- **Fact:** The development tools keep supporting Python 3.11.
  - **Relied on:** R25, T56, DR-025
  - **Checked:** not yet: none will, since installing the tools needs the network, which no test uses; the CI job that `add-pr-cost-calculator` task 1.11 set up installs them on Python 3.11 in every pull request
- **Fact:** `actions/setup-python` reads the matrix entry `3.x` as the newest Python release.
  - **Relied on:** R25, T55, DR-026
  - **Checked:** not yet: none will, since it holds on GitHub's runners, which no test may reach
- **Fact:** ruff and mypy, set to Python 3.11, report any code that needs a newer Python.
  - **Relied on:** R25, DR-025
  - **Checked:** not yet: none will, since no task plans a test of it; `add-pr-cost-calculator` task 1.5's branch coverage narrows what it leaves
- **Fact:** mypy, given `--platform win32`, reports each use of a name that its list of types does not give on Windows, but one that a test of `sys.platform` keeps from it, and passes an import of a module that Windows lacks, or that Python refuses to import there, which ruff's rule `TID253` reports where it stands at the top level of a file, and passes in a function or in any block at the top of a file, such as a test of the system or a `try`.
  - **Relied on:** R340, T368, DR-353, DR-356
  - **Checked:** tested: `tests/test_read_as_on_windows.py::test_a_name_that_python_lacks_on_windows_fails_the_second_reading_and_is_named`, `tests/test_read_as_on_windows.py::test_an_import_at_the_top_of_a_file_of_each_module_that_windows_lacks_fails_ruff`, `tests/test_read_as_on_windows.py::test_the_same_import_elsewhere_passes_ruff`

### A65. Telemetry stays off where its switches say.

- **Rests on it:** T36, DR-071
- **If it is wrong:** Usage statistics, or a sign that a skill was used, would leave sessions and CI despite the switches (T36).
- **Fact:** OpenSpec sends no usage statistics when `DO_NOT_TRACK` is set.
  - **Relied on:** T36, DR-071
  - **Checked:** not yet: none will, since no test may use the network to see what OpenSpec sends
- **Fact:** Superpowers sends nothing about its use when `SUPERPOWERS_DISABLE_TELEMETRY` is set.
  - **Relied on:** T36, DR-071
  - **Checked:** not yet: none will, since no test may use the network to see what Superpowers sends

### A67. The licences allow what is kept here.

- **Rests on it:** R28, DR-242
- **If it is wrong:** A contribution's licence could be disputed, and the repository would hold files that it may not redistribute as they stand.
- **Fact:** A sentence in `CONTRIBUTING.md` is enough to license each contribution under the repository's licence, the Fair Core License with MIT as its future licence.
  - **Relied on:** R28, DR-242
  - **Checked:** not yet: none will, since it is a question of law, which no test can settle
- **Fact:** The licences of the vendored Superpowers and of OpenSpec, whose generated skills are kept here, allow them to be redistributed in this repository.
  - **Relied on:** R28, DR-242
  - **Checked:** not yet: none will, since it is a question of law, which no test can settle

## Prices

### A33. Model names and list prices mean what the report says they mean.

- **Rests on it:** R17, R77, R94, R98, T1, T27, DR-002, DR-054
- **If it is wrong:** Every call whose model's name differs from the table's would be recorded as `unknown`, counted in tokens and never priced (T1), and a reader on a subscription plan could take the figure for money spent (T27).
- **Fact:** Transcripts name models as the price table does, with names that begin with `claude-`; only a private gateway, a custom model or an alias gives another name.
  - **Relied on:** R17, R77, R98, T1, DR-054
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** What the tokens and minutes would cost at list prices is a meaningful figure for readers, whatever an adopter is actually billed.
  - **Relied on:** R94, T27, DR-002
  - **Checked:** not yet: none will, since no test may reach a vendor's prices

### A55. Anthropic prices each token type at its own rate for each model.

- **Rests on it:** R2, R15, R16, R61, T9, DR-002, DR-020, DR-124, DR-155
- **If it is wrong:** A call billed in a way that the price table cannot express would be priced wrongly without notice (T9), and the cost would be off by however far the billed units differ from the recorded ones.
- **Fact:** Anthropic prices input, output, cache-write and cache-read tokens each at a rate of its own for each model.
  - **Relied on:** R15, DR-020
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** Cache writes come in exactly two lifetimes, five minutes and one hour, each with a rate of its own.
  - **Relied on:** R15, DR-155
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** Some models charge higher rates for a long prompt, and a prompt's length for that purpose counts its input, cache-write and cache-read tokens together.
  - **Relied on:** R16, T9, DR-020, DR-124
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** A multiplier for US-only inference applies to every token type, and fast mode and service tiers have rates of their own.
  - **Relied on:** R16, R61, T9, DR-020, DR-124
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** A web search costs a fee per search on top of its tokens, and a web fetch costs nothing beyond its tokens.
  - **Relied on:** R16, T9, DR-124
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** Reasoning tokens are part of the output tokens and are priced the same.
  - **Relied on:** R15
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** The token counts in a transcript's usage are the units that Anthropic's API bills.
  - **Relied on:** R2, R15, DR-002
  - **Checked:** not yet: none will, since no test may reach a vendor's prices

### A56. Only the facts that the ledger records set a call's price, and prices change rarely and from a given day.

- **Rests on it:** R4, R14, R16, R17, R43, R61, R95, T5, T9, T30, T39, DR-020, DR-045, DR-052, DR-124, DR-135
- **If it is wrong:** A price that depends on anything else could not be computed from the ledger (T9), a known field that starts to carry another charge would be priced at its old meaning (T39), and prices that change often, or at another hour than a day's start, would leave the table stale or a day's calls at the wrong rate (T30, T5).
- **Fact:** Nothing besides a call's token counts, model, price attributes and UTC day changes its price.
  - **Relied on:** R4, R16, R61, T9, DR-045, DR-124
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** A new kind of charge arrives as a new field in a call's usage, never as a new meaning of a field that capture already knows.
  - **Relied on:** R43, R95, T9, T39, DR-135
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** A price changes only between UTC days, so a call's UTC day is all that pricing needs to know of its time.
  - **Relied on:** R14, T5, DR-020, DR-052
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** Anthropic publishes no price API that the report could read instead of a table.
  - **Relied on:** R14, DR-020
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
- **Fact:** Anthropic and GitHub publish their price changes with the day each takes effect, and seldom enough that a table kept by hand stays current.
  - **Relied on:** R14, R17, T30, DR-020, DR-124
  - **Checked:** not yet: none will, since no test may reach a vendor's prices
