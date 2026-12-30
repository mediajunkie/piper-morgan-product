# Quick reference (Piper Morgan)

Moved whole from `CLAUDE.md` on 2026-12-29 (xian's yes, relayed by Exec 01MB26NTDRTWMJ0Y46GG6MJSXK), to make room for rules. These are launch commands, ports and paths. The rules in them stay in `CLAUDE.md`'s Quick reference line, which wins if the two ever disagree.

```bash
PIPER_CREDENTIAL_STORE=db python main.py --no-browser # server, port 8001 (entry point; not web/app.py); --no-browser: a seat never opens a tab in xian's browser
python -m pytest tests/unit/ -v
docker start piper-postgres piper-redis piper-chromadb   # Amber's shared data services (Postgres 5433); never `docker compose up` from a worktree or clone here, and migrations follow recipe 14
./scripts/fix-newlines.sh   # before committing
```

Ports: server 8001, Postgres 5433, Redis 6379, ChromaDB 8000. Domain models `services/domain/models.py`; enums `services/shared_types.py`; config `config/PIPER.md` (`config/PIPER.user.md` is an optional, often absent overlay).

From a Claude Code shell, start the server with the inherited Anthropic vars stripped, or every LLM call fails:

```bash
env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_CUSTOM_HEADERS \
  PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 nohup venv/bin/python main.py --no-browser > /tmp/piper-server.log 2>&1 &
```

The app uses the OS keychain only when `PIPER_CREDENTIAL_STORE=keychain` is set; unset means the database store. xian's rule (2026-11-11): nothing we run reads his login keychain without his permission, so a seat never sets `=keychain`. Provider keys come from the database store, or from a key variable you put on the command line after the `env -u` flags (which strip any inherited `ANTHROPIC_API_KEY`). If a run would need the keychain, stop and ask xian through Exec. The same rule covers a browser: start Chrome or Chromium only through the browser tool or the seat browser (`scripts/seat_browser.py`); a launch by hand must carry `--use-mock-keychain`. A Bash hook refuses one without it (`.claude/hooks/guard-browser-launch.sh`), and every fire runs `scripts/browser_keychain_check.py`.

A local server also needs `JWT_SECRET_KEY` set, or `main.py` refuses to start: `export JWT_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')`.

Deploys come from `origin/main` (`origin/production` is stale; don't cite it); for what is live, check the running host's commit. Store app credentials with `KeychainService`, not the `security` CLI.

Repository: `https://github.com/mediajunkie/piper-morgan-product`.
