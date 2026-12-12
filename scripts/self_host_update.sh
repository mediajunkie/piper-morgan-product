#!/usr/bin/env bash
# self_host_update.sh — move a self-hosted copy of Piper Morgan to the newest 0.9.x release.
#
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 18, the self-host release
# channel); issue 2532, Arch's ruling of 2026-12-12 (issue comment 7662004701). The guide's
# "Update later" section (docs/installation/self-host-guide.md) is rewritten around it by Docs.
#
# Self-hosters follow release tags (v0.9.N.0), never a branch. In order, this script:
#   1. refuses if the folder has local changes to tracked files;
#   2. fetches tags and finds the newest v0.9.* tag;
#   3. refuses to move backwards: the new tag must be a later version than the release this copy
#      is on, and must contain the commit this copy is on (there are no downgrades);
#   4. if the release changes the database's shape (anything under alembic/), stops and gives
#      the backup command, and goes on only when the person confirms they have a backup;
#   5. checks out the tag, installs requirements, runs the database migrations;
#   6. prints the from and to releases and the release-notes link.
# It never reads or writes .env, and it touches the database only through `alembic upgrade head`.
#
# Usage:  scripts/self_host_update.sh [--i-have-a-backup] [--check]
#   --check             say what would happen and change nothing
#   --i-have-a-backup   answer the backup question in advance (for a run with no terminal)
# Exit: 0 updated, already up to date, or --check found an update; 1 refused; 2 a step failed.
#
# For tests: SELF_HOST_UPDATE_PYTHON names the interpreter (default: venv/bin/python, else
# python3) and SELF_HOST_UPDATE_REMOTE the remote (default: origin).
set -uo pipefail

REPO_URL="https://github.com/mediajunkie/piper-morgan-product"
TAG_GLOB='v0.9.*'
REMOTE="${SELF_HOST_UPDATE_REMOTE:-origin}"
BACKED_UP=0
CHECK_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --i-have-a-backup) BACKED_UP=1 ;;
    --check) CHECK_ONLY=1 ;;
    -h|--help) sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "self_host_update: I don't know the option '$arg'. Nothing was changed." >&2; exit 1 ;;
  esac
done

refuse() { echo "self_host_update: $1 Nothing was changed." >&2; exit 1; }

top="$(git rev-parse --show-toplevel 2>/dev/null)" || refuse "this is not a Piper Morgan folder (no git repository here)."
cd "$top" || refuse "I couldn't open $top."

# 1. Local changes to tracked files. Untracked files (.env, venv, your data) are not changes.
changed="$(git status --porcelain --untracked-files=no 2>/dev/null)"
if [ -n "$changed" ]; then
  echo "self_host_update: this folder has local changes to Piper's own files:" >&2
  printf '%s\n' "$changed" | head -10 >&2
  refuse "Undo them (git checkout -- <file>) or save them somewhere else first."
fi

# 2. The newest release.
git fetch --quiet --tags "$REMOTE" || { echo "self_host_update: I couldn't fetch releases from $REMOTE. Check your connection and try again. Nothing was changed." >&2; exit 2; }
newest="$(git tag --list "$TAG_GLOB" --sort=-v:refname | head -n 1)"
[ -n "$newest" ] || refuse "I found no 0.9.x release to move to."

# 3. Forward only.
current="$(git describe --tags --abbrev=0 --match "$TAG_GLOB" HEAD 2>/dev/null || true)"
here="$(git rev-parse HEAD)"
there="$(git rev-parse "${newest}^{commit}")"
if [ "$here" = "$there" ]; then
  echo "self_host_update: you are already on $newest, the newest release. Nothing to do."
  exit 0
fi
if [ -n "$current" ]; then
  first="$(printf '%s\n%s\n' "$current" "$newest" | sort -V | head -n 1)"
  if [ "$current" != "$newest" ] && [ "$first" = "$newest" ]; then
    refuse "this copy is on $current, which is newer than $newest. Piper only moves forward."
  fi
fi
if ! git merge-base --is-ancestor "$here" "$there"; then
  refuse "this copy is not on a commit that $newest contains (it may be ahead of the newest release, or on another branch). Piper only moves forward to a release."
fi
from="${current:-a copy from before the first 0.9.x release}"

# 4. Does this release change the database's shape?
migrations="$(git diff --name-only "$here" "$there" -- alembic)"
if [ "$CHECK_ONLY" = 1 ]; then
  echo "self_host_update: an update is available: $from -> $newest."
  if [ -n "$migrations" ]; then
    echo "It changes the database, so you will be asked to back up first."
  else
    echo "It does not change the database."
  fi
  echo "Nothing was changed."
  exit 0
fi
if [ -n "$migrations" ]; then
  echo "This release changes the database. Back it up before you go on."
  echo "With Docker running, from this folder:"
  echo
  echo "  docker compose exec -T postgres pg_dump -U piper piper_morgan > piper-backup-before-${newest}.sql"
  echo
  if [ "$BACKED_UP" != 1 ]; then
    if [ ! -t 0 ]; then
      refuse "I can't ask you here (no terminal). Run it again in a terminal, or with --i-have-a-backup once you have one."
    fi
    printf 'Type yes when you have a backup: '
    read -r answer
    [ "$answer" = "yes" ] || refuse "You didn't type yes."
  fi
fi

# 5. Move, install, migrate.
py="${SELF_HOST_UPDATE_PYTHON:-}"
if [ -z "$py" ]; then
  if [ -x venv/bin/python ]; then py="venv/bin/python"; else py="python3"; fi
fi
git checkout --quiet "$newest" || { echo "self_host_update: I couldn't switch to $newest. Nothing else was changed." >&2; exit 2; }
if ! "$py" -m pip install --quiet -r requirements.txt; then
  echo "self_host_update: Piper's files are now on $newest, but installing its requirements failed. Fix that, then run: $py -m pip install -r requirements.txt && $py -m alembic upgrade head" >&2
  exit 2
fi
if ! "$py" -m alembic upgrade head; then
  echo "self_host_update: Piper's files are now on $newest and its requirements are installed, but the database step failed. Is Docker running? Then run: $py -m alembic upgrade head" >&2
  exit 2
fi

# 6. Say what happened.
echo "Updated: $from -> $newest."
echo "Release notes: $REPO_URL/releases/tag/$newest"
echo "Stop Piper with Ctrl-C if it is running, then start it again: python main.py"
echo "Your .env and your database's contents were not touched by this script, apart from the database step above."
