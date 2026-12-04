#!/usr/bin/env bash
# ensure-test-db-2.sh — make (or check) Amber's second test database, so two full suites
# can run at once and no suite needs the database a person uses.
#
# xian approved a second test database on 2026-12-04 (Exec 01M914GWK4). Arch ruled the
# shape (01M916EADN), HOST the custody (01M917MCMK), CIO the file's name (01M917H6FF).
#
# What it makes, inside the EXISTING local Postgres (container piper-postgres, port 5433):
#   - a role  piper_suite2   NOSUPERUSER NOCREATEDB NOCREATEROLE, LOGIN
#   - a database piper_morgan_suite2 owned by that role, migrated to head
#   - a settings file ~/.piper-shared/test-db-2.env, mode 0600, that a suite sources:
#       POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, REDIS_URL (its own Redis index),
#       PIPER_PORT (its own port for a server a test starts)
# No new container, no new port, nothing forwarded. No Docker or Colima change.
#
# THE PASSWORD IS A FIXTURE, NOT A CREDENTIAL (HOST's ruling). What protects anything is
# the role's limits: it can reach only the test database, on a server reachable only on
# Amber's localhost, holding only test rows. So the file's name carries no denied word and
# a seat sources it in the ordinary way. If the role ever gains reach (another database,
# a privilege), that ruling is void and goes back to HOST. The pins in
# tests/unit/scripts/test_ensure_test_db_2.py hold the name, the role's flags and the
# refused read of piper_morgan.
#
# The password is generated here, never taken as an argument, and reaches psql on
# standard input, so it is never on a command line or in a process list. This script
# prints names and verdicts only, never the password.
#
# Usage:
#   scripts/ensure-test-db-2.sh            make what is missing, migrate, verify
#   scripts/ensure-test-db-2.sh --check    verify only; change nothing; exit 1 if not ready
#   scripts/ensure-test-db-2.sh --recreate drop and recreate the database (the wipe), then as above
# A suite on it:
#   set -a; . ~/.piper-shared/test-db-2.env; set +a; python -m pytest ...
#
# Concept: docs/internal/operations/canonical-ops-recipes.md (section 14)
set -uo pipefail

CONTAINER="${PIPER_PG_CONTAINER:-piper-postgres}"
ADMIN_USER="${PIPER_PG_ADMIN_USER:-piper}"
DB_NAME="piper_morgan_suite2"
DB_ROLE="piper_suite2"
MAIN_DB="piper_morgan"
SETTINGS_DIR="${PIPER_SHARED_DIR:-$HOME/.piper-shared}"
SETTINGS_FILE="$SETTINGS_DIR/test-db-2.env"
REDIS_INDEX_URL="redis://localhost:6379/1"
# The suite's own port for a server a test starts (main.py reads PIPER_PORT, default 8001).
SUITE_PORT="8011"
PORT="${POSTGRES_PORT:-5433}"

mode="ensure"
case "${1:-}" in
  "") ;;
  --check) mode="check" ;;
  --recreate) mode="recreate" ;;
  *) echo "usage: $0 [--check|--recreate]" >&2; exit 2 ;;
esac

top="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "ensure-test-db-2: not in a git worktree" >&2; exit 2; }

admin_sql() {  # admin_sql <database>: SQL on standard input, as the server's admin role
  docker exec -i "$CONTAINER" psql -v ON_ERROR_STOP=1 -q -At -U "$ADMIN_USER" -d "$1"
}
admin_q() {  # admin_q <database> <one fixed query with no secret in it>
  docker exec "$CONTAINER" psql -q -At -U "$ADMIN_USER" -d "$1" -c "$2" 2>/dev/null
}

docker exec "$CONTAINER" true 2>/dev/null || { echo "ensure-test-db-2: container $CONTAINER is not running" >&2; exit 2; }

role_exists="$(admin_q postgres "select 1 from pg_roles where rolname='$DB_ROLE'")"
db_exists="$(admin_q postgres "select 1 from pg_database where datname='$DB_NAME'")"

verify() {  # prints one line per check; returns 0 only when every check holds
  local bad=0 flags owner head want mode_bits refused
  flags="$(admin_q postgres "select rolsuper::int||','||rolcreatedb::int||','||rolcreaterole::int||','||rolcanlogin::int from pg_roles where rolname='$DB_ROLE'")"
  if [ "$flags" = "0,0,0,1" ]; then echo "  ok    role $DB_ROLE: NOSUPERUSER NOCREATEDB NOCREATEROLE LOGIN"
  else echo "  NO    role $DB_ROLE flags read '$flags' (want 0,0,0,1)"; bad=1; fi
  owner="$(admin_q postgres "select pg_get_userbyid(datdba) from pg_database where datname='$DB_NAME'")"
  if [ "$owner" = "$DB_ROLE" ]; then echo "  ok    database $DB_NAME owned by $DB_ROLE"
  else echo "  NO    database $DB_NAME owner reads '$owner'"; bad=1; fi
  if [ -f "$SETTINGS_FILE" ]; then
    mode_bits="$(stat -f '%Lp' "$SETTINGS_FILE" 2>/dev/null || stat -c '%a' "$SETTINGS_FILE" 2>/dev/null)"
    if [ "$mode_bits" = "600" ]; then echo "  ok    $SETTINGS_FILE mode 600"
    else echo "  NO    $SETTINGS_FILE mode reads $mode_bits (want 600)"; bad=1; fi
  else echo "  NO    $SETTINGS_FILE is missing"; bad=1; fi
  if [ -f "$SETTINGS_FILE" ] && [ "$owner" = "$DB_ROLE" ]; then
    # The line between a test role and the database a person uses: a read of its users
    # table as the test role must be refused. The password goes in through the
    # environment of this one child process, from the settings file: `-e PGPASSWORD`
    # with no value takes it from that environment, so it is not on docker's argument
    # list (HOST, 2026-12-04). Inside the container connections from 127.0.0.1 are
    # `trust`, so these two checks test the role's privileges, not its password; from
    # the host a suite connects with the password.
    refused="$(
      set -a; . "$SETTINGS_FILE"; set +a
      export PGPASSWORD="$POSTGRES_PASSWORD"
      docker exec -e PGPASSWORD "$CONTAINER" \
        psql -q -At -h 127.0.0.1 -U "$DB_ROLE" -d "$MAIN_DB" -c "select count(*) from users" 2>&1 | head -1
    )"
    case "$refused" in
      *"permission denied"*) echo "  ok    $DB_ROLE is refused a read of $MAIN_DB.users" ;;
      *) echo "  NO    $DB_ROLE reading $MAIN_DB.users was not refused"; bad=1 ;;
    esac
    head="$(
      set -a; . "$SETTINGS_FILE"; set +a
      export PGPASSWORD="$POSTGRES_PASSWORD"
      docker exec -e PGPASSWORD "$CONTAINER" \
        psql -q -At -h 127.0.0.1 -U "$DB_ROLE" -d "$DB_NAME" -c "select version_num from alembic_version" 2>/dev/null | head -1
    )"
    want="$(admin_q "$MAIN_DB" "select version_num from alembic_version" | head -1)"
    if [ -n "$head" ] && [ "$head" = "$want" ]; then echo "  ok    $DB_NAME is at migration $head (the same as $MAIN_DB)"
    else echo "  NO    $DB_NAME migration reads '$head'; $MAIN_DB reads '$want'"; bad=1; fi
  fi
  return $bad
}

if [ "$mode" = "check" ]; then
  echo "ensure-test-db-2 --check"
  if verify; then echo "READY"; exit 0; else echo "NOT READY (run scripts/ensure-test-db-2.sh)"; exit 1; fi
fi

if [ "$mode" = "recreate" ] && [ -n "$db_exists" ]; then
  printf 'DROP DATABASE IF EXISTS %s WITH (FORCE);\n' "$DB_NAME" | admin_sql postgres || exit 1
  db_exists=""
  echo "ensure-test-db-2: dropped $DB_NAME"
fi

# The settings file and the role's password are made together, or not at all: an
# existing file is kept (and its password with it); a missing one means a new password.
if [ ! -f "$SETTINGS_FILE" ] || [ -z "$role_exists" ]; then
  mkdir -p "$SETTINGS_DIR" || exit 1
  pw="$(python3 -c 'import secrets; print(secrets.token_hex(24))')" || exit 1
  if [ -z "$role_exists" ]; then
    printf "CREATE ROLE %s LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '%s';\n" "$DB_ROLE" "$pw" | admin_sql postgres || exit 1
    echo "ensure-test-db-2: created role $DB_ROLE"
  else
    printf "ALTER ROLE %s LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '%s';\n" "$DB_ROLE" "$pw" | admin_sql postgres || exit 1
    echo "ensure-test-db-2: reset the password of role $DB_ROLE (the settings file was missing)"
  fi
  rm -f "$SETTINGS_FILE"
  (
    umask 077
    set -o noclobber
    printf 'POSTGRES_DB=%s\nPOSTGRES_USER=%s\nPOSTGRES_PASSWORD=%s\nPOSTGRES_PORT=%s\nREDIS_URL=%s\nPIPER_PORT=%s\n' \
      "$DB_NAME" "$DB_ROLE" "$pw" "$PORT" "$REDIS_INDEX_URL" "$SUITE_PORT" > "$SETTINGS_FILE"
  ) || { echo "ensure-test-db-2: could not write $SETTINGS_FILE" >&2; exit 1; }
  chmod 600 "$SETTINGS_FILE"
  unset pw
  echo "ensure-test-db-2: wrote $SETTINGS_FILE (mode 600)"
fi

# A settings file written before a setting existed gains it; nothing else in it changes.
if ! grep -q '^PIPER_PORT=' "$SETTINGS_FILE" 2>/dev/null; then
  printf 'PIPER_PORT=%s\n' "$SUITE_PORT" >> "$SETTINGS_FILE"
  echo "ensure-test-db-2: added PIPER_PORT to $SETTINGS_FILE"
fi

if [ -z "$db_exists" ]; then
  printf 'CREATE DATABASE %s OWNER %s;\n' "$DB_NAME" "$DB_ROLE" | admin_sql postgres || exit 1
  echo "ensure-test-db-2: created database $DB_NAME"
fi

# Migrate as the test role, from this worktree, with the settings file's values in this
# one child process. PIPER_CREDENTIAL_STORE is forced to db: nothing reads the keychain.
py="${PIPER_PYTHON:-$top/venv/bin/python}"
[ -x "$py" ] || { echo "ensure-test-db-2: no Python at $py. Run it from a worktree that has a venv, or set PIPER_PYTHON to one." >&2; exit 2; }
(
  cd "$top" || exit 1
  set -a; . "$SETTINGS_FILE"; set +a
  PIPER_CREDENTIAL_STORE=db "$py" -m alembic upgrade head >/dev/null 2>&1
) || { echo "ensure-test-db-2: alembic upgrade head failed on $DB_NAME" >&2; exit 1; }
echo "ensure-test-db-2: migrated $DB_NAME to head"

if verify; then echo "READY"; else echo "NOT READY"; exit 1; fi
