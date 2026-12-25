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
- **`scripts/tools-python3-shim.sh`** is installed as `~/.local/bin/python3`. `~/.local/bin` comes first on every seat's PATH and on the launchd jobs' PATH, so every `#!/usr/bin/env python3` script runs the venv. That is 182 scripts and 194 bare calls as of 12-25, and none of them is edited. If the venv is missing, the shim says so on stderr and falls back to Homebrew's `python3`, so the caller sees the real ImportError beside the fix.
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

## When it breaks again

- **The base Python is removed or upgraded to a new minor:** the check fails, and whats-armed shows NOT ARMED. Install the base, or change the `# python:` line to an installed minor (that is a requirements change, reviewed like any other), then `--build`.
- **A tool needs a new package:** add a pinned row with its `# import:` name. The hash changes, so `--build` makes a new env and moves the link. The old env stays until someone removes it.

## Rollback

Remove `~/.local/bin/python3`. Bare `python3` is Homebrew's again, as on 12-25 after 06:04.
