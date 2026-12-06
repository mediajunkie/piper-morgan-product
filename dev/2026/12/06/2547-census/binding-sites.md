# Issue 2547: census of the places a person's key is bound or spent

Lead, 2026-12-06. Arch's first commit for 2547 (mail 01M95W583A8Z31TPTW852FKXDW): the binding sites, traced. Tree: main at `83ee75cfb8`.

How it was made: a read-only sweep by a Sonnet subagent over `request_key.py`, `spend_cap.py`, `clients.py`, `web/utils/llm_key.py`, `ingestion.py` and each binder; then I re-read the lines behind every row marked **checked**. Rows marked *sweep only* are the subagent's reading and I did not open them. Nothing was run. Tests, `dev/` and `docs/` were not searched.

## What the mechanism has to know

1. **The binding carries no account today.** `request_api_key` stores only `{provider: key}` in one ContextVar (`_user_api_key`). An account id has to be added beside it. **checked**
2. **`spend_cap` today is one script run's cap:** in memory, bound by a ContextVar, with no account and nothing stored. A served request never binds one, so `reserve_call` returns `None` there. Once a run's cap refuses a call, every later call in that run is refused (`self.refused`). That rule is right for a script and wrong for an account, where the next period or a raised cap must let calls through again. **checked** (`spend_cap.py`, `reserve`)
3. **An unbound model call refuses; it doesn't spend.** `request_spend_key` raises `UnboundLLMKeyError` before `reserve_call`. So a path that forgets to bind bills nobody. *sweep only*

## Binding sites (every non-test `request_api_key(` call)

| Site | What is bound | Account in scope |
|---|---|---|
| `web/api/routes/intent.py`, the chat route | the person's keys from `resolve_user_llm_binding(header, user_id)` | **Yes when signed in** (`current_user.sub`). **No for an anonymous caller who sends a key in the `X-User-Api-Key` header:** `user_id` is `None` and the key still binds. **checked** |
| `web/api/routes/documents.py`, five routes (analyze, question, summarize, compare, reference) | the person's stored keys | Yes (`current_user.sub`, sign-in required). *sweep only* |
| `web/api/routes/documents.py`, search | `{"openai": embed_key}`, the person's stored OpenAI key, for embeddings | Yes. *sweep only* |
| `services/integrations/slack/response_handler.py` | the Slack sender's stored keys, only when the sender maps to a Piper account | Yes whenever it binds (`piper_user_id`). *sweep only* |
| `cli/commands/documents.py`, five commands | `None` | No. **And `request_api_key(None)` raises, so all five commands fail today.** Filed as issue 2564. **checked** |
| `scripts/dev_key_binding.py`, two sites | a seat's key (or `{}` for a dry run) | No account; this is the seat cap and stays as it is (HOST's condition 3). **checked** |

Arch counted six non-test files by grep; the trace finds five files that bind (the sixth grep hit, `llm_config_service.py`, only reads the binding).

## Paid calls that a count at the binding would miss

1. **Checking a key is a paid call, outside any binding.** `LLMConfigService._validate_anthropic` posts a one-token message to Anthropic with the person's key (`max_tokens: 1`), and `_validate_perplexity` does the same. They use `httpx` directly: no binding, no `reserve_call`. Reached when a key is stored, rotated or tested (`user_api_key_service.py`, `web/api/routes/api_keys.py`, `main.py keys add`, `scripts/status_checker.py`). An account is in scope at the web routes. Each call is a fraction of a cent. **checked** (the two posts and the callers' names; not each caller's body)
2. **Embeddings.** `ingestion.py` takes the person's OpenAI key from the binding and calls `text-embedding-ada-002` with no reserve or settle; it refuses only under a script cap. The model has no price row and isn't in `config.py`. (Arch's item 7.) **checked**
3. **`scripts/router_batch.py`** builds its own Anthropic client. A seat's script with its own cap; not a person's key. *sweep only*

## Places an account id must not leak

- **Shadow tasks** (`inversion_shadow.py`, `preclaim_shadow.py`) run under `shadow_task_context()` with the operator's measurement key. A new account ContextVar is copied into child tasks by asyncio, so that context must clear it, or a seat's measurement call is counted against a person. *sweep only; the leak is inferred*

## Not a spend path today

- `services/integrations/slack/socket_mode_runner.py` calls `process_intent` with no binding (no `request_api_key` in the file, **checked**), so a model turn there refuses.
- The Gemini leg never sends. `services/mcp/` makes no model call. No scheduler or background job makes one. *sweep only*

## Prices

All five app model ids in `spend_cap.py`'s `_USD_PER_MTOK` are the ones `config.py` can choose for Anthropic and OpenAI (**checked** for the table; the `config.py` side is *sweep only*). Unpriced: the two Gemini ids (never sent), `text-embedding-ada-002`. Not verified: whether `resolve_model_alias` can produce an id the table lacks.

## Questions this raises for Arch (mechanism) and HOST (custody)

1. An anonymous caller with a header key has no account. Under the cap: refuse, or leave uncounted?
2. Key checks: count them (they have an account at the web routes), or name them as outside the count in CXO's Settings words?
3. The cap object: a new account-scoped class beside `SpendCap`, since the run cap's refuse-forever rule can't be shared.
4. The CLI document commands (issue 2564): they have no account to count against.
