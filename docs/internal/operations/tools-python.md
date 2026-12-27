# The tools Python: what bare `python3` runs on Amber

Issue: https://github.com/mediajunkie/piper-morgan-product/issues/2833. Owner: CIO (design), Pard (install on Amber).

## Why it exists

At 06:04 on 12-25, a Homebrew upgrade relinked `/opt/homebrew/bin/python3` from 3.14 to 3.15.3. The Ollama upgrade pulled in `mlx`, which depends on `python@3.15`. The new interpreter had no PyYAML, so every seat's `mail4.py`, `main-ci-status.sh` and `promote_precheck.sh` stopped, and Pard's mail-wake job read UNMEASURABLE for every seat.

The cause underneath: the cohort's tools ran on whichever Python Homebrew linked as `python3`, with packages pip-installed into that global interpreter by hand. Nothing tied the two together. Also, `python@3.14` had no installed dependent, so a `brew autoremove` could have deleted it outright.

## How it works

- **`scripts/tools-python-requirements.txt`** pins what bare `python3` must provide. It is python@3.14's site-packages as of 12-25, so the switch restores what `python3` was before 06:04. Its `# python:` line names the base minor version, and each row's `# import:` name is what the check imports.
- **`scripts/ensure-tools-python.sh`** builds and checks a venv from that file, at `~/.cache/piper-morgan/tools-py<minor>-<hash>`, beside the pytest and ruff envs. A stable link, `~/.cache/piper-morgan/tools-python`, points at the current one.
  - With no flag it verifies: it imports every listed module and prints the interpreter, or exits 1 with the fix.
  - `--build` (Pard) builds in a staging folder and moves it into place only when the install, `pip check` and the import check all pass.
  - `--install-shim` (Pard) installs the shim.
- **`scripts/tools-python3-shim.sh`** is installed as `~/.local/bin/python3`. `~/.local/bin` comes first on every seat's PATH and on the PATH of the launchd jobs that need third-party modules, so every `#!/usr/bin/env python3` script there runs the venv. Not every launchd job has it first: Pard's 12-27 survey of the `com.xian` LaunchAgents found three whose PATH starts `/opt/homebrew/bin` (the crossword pair, now fixed in their own script, and `seat-browser-web`) and one pinned to Homebrew's `python3` (`local-chat`). The ones left on Homebrew import only the standard library. A new launchd job that imports a third-party module must put `~/.local/bin` first itself. That is 182 scripts and 194 bare calls as of 12-25, and none of them is edited. If the venv is missing, the shim says so on stderr and falls back to Homebrew's `python3`, so the caller sees the real ImportError beside the fix.
- **`scripts/whats-armed.sh`** has a row for it: NOT ARMED unless the venv verifies and bare `python3` is that venv. Every START runs it.

App scripts that import the app (sqlalchemy, dotenv and the rest) run in the app's own venv, as before. They never relied on bare `python3`.

## Installing it on Amber (Pard)

```
cd <any checkout of piper-morgan-product at or after the landing>
scripts/ensure-tools-python.sh --build
scripts/ensure-tools-python.sh --install-shim
brew tab --installed-on-request python@3.14
scripts/whats-armed.sh
```

The `brew tab` line keeps `brew autoremove` from deleting the base Python. `whats-armed` should then show the tools-python row ARMED.

## Adding a package

Nobody runs `pip install` into the tools venv by hand. A new package is a new pinned row in the requirements file, with its `# import:` name, then `--build`. With the shim in place, `python3 -m pip install x` lands in the venv without anyone seeing it, and the check, which imports only the listed names, would not notice. Hand installs into a global interpreter are how the tools and Homebrew got tangled in the first place (Arch's design read, 01MAQ49JHM).

## Hashes, and who watches the PyPI install (issue 2834)

Every row pins its version and also the sha256 of each file pip may choose for it on Amber: the CPython 3.14 macOS arm64 wheels and the pure-Python wheels. `--build` installs with `--require-hashes`. So a file changed on PyPI under the same version, or a fallback to a source build, fails the build, and nothing is put in place. A test (`test_build_installs_with_require_hashes`) holds the flag in the script.

**Changing a pin** (a version bump, or a new row under "Adding a package"):
1. Read the hashes from PyPI's JSON for the exact version: `curl -s https://pypi.org/pypi/<name>/<version>/json`, then each `urls[]` entry's `digests.sha256` whose `filename` is a `cp314-cp314-macosx…arm64` (or `universal2`) wheel or a `py3-none-any` wheel. Leave out yanked files and the free-threaded `cp314t` wheels.
2. Check that no new dependency came in. In a scratch venv (never the live one), install with `pip install --require-hashes -r scripts/tools-python-requirements.txt`. Pip refuses an unhashed dependency, so a new one shows there. Then run `pip check`, and `pip freeze` must list exactly the file's rows.
3. Send the diff for review. It is an install-set change, so HOST reads it for custody. Then Pard runs `--build`.
4. A changed file means a new venv folder (`tools-py3.14-<sha12>`). The old one stays until Pard removes it.

**Owner of the PyPI install: CIO.** CIO produces and checks the hashes for any pin change (steps 1 and 2), and reads what Pard's `--build` installed before calling a rebuild done. Pard runs the build and sends its output. HOST reads each change for custody.

**Reading the installed venv: run pip through its Python** (issue 2848). `--build` makes the venv in a staging folder and moves it into place only when it is whole, the same shape as the pytest env (Pard's finding, 2026-11-15: a build at the final path looked ready while pip was still installing). A venv writes its own path into the first line of each console script, so after the move `bin/pip`, `bin/f2py`, `bin/normalizer` and `bin/activate` still name the staging folder, and they fail with "bad interpreter". Only `bin/python3` is meant to be run, which is all the shim and the scripts use. So the read after a build is:

```
~/.cache/piper-morgan/tools-python/bin/python3 -m pip freeze
~/.cache/piper-morgan/tools-python/bin/python3 -m pip check
```

The freeze, sorted, must equal the file's rows with the hash and comment cut off. Then `scripts/whats-armed.sh` must read the tools python row ARMED.

## When it breaks again

- **The base Python is removed or upgraded to a new minor:** the check fails, and whats-armed shows NOT ARMED. Install the base, or change the `# python:` line to an installed minor (that is a requirements change, reviewed like any other), then `--build`.
- **A tool needs a new package:** add a pinned row with its `# import:` name. The hash changes, so `--build` makes a new env and moves the link. The old env stays until someone removes it.

## Rollback

Remove `~/.local/bin/python3`. Bare `python3` is Homebrew's again, as on 12-25 after 06:04.
