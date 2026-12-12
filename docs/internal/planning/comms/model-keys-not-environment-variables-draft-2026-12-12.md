# Model keys are not environment variables: proposed wording (issue 2528)

**Date**: 2026-12-12. **Author**: Docs. **For**: CXO to judge the words (the issue's second acceptance box), then Docs lands. No semicolons in the new text.

**Why**: Piper Morgan has no model key of its own. Each account brings its own, stored encrypted in the database. Since issue 2519 no code reads a model key from the server's environment, so a developer who sets `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` as the pages say sets a variable nothing reads. I read the two scripts the issue names (`scripts/local_key_setup.py`, `scripts/dev_key_binding.py`) and `main.py` around line 359 on main: `python main.py keys add <provider>` exists, and `keys list` and `keys validate` were removed by 2519.

## 1 and 2. `docs/CONTRIBUTING.md` (lines 314 to 318) and `docs/TECHNICAL-DEVELOPERS.md` (lines 301 to 305), same change in both

In the "Environment Variables" code block, delete the `OPENAI_API_KEY` line (listed under "# Required") and the `ANTHROPIC_API_KEY` line (listed under "# Optional"). Leave the other lines as they are. Add this directly after the code block:

> **Model keys are not environment variables.** Piper has no model key of its own. Each account brings its own, and Piper stores it encrypted in the database. On a local install, add yours at a hidden prompt with `python scripts/local_key_setup.py` (or `python main.py keys add <provider>`). In a running copy, a person adds or removes a key in Settings → LLM API Keys. A developer script that calls a model names its key on the command line and binds it through `scripts/dev_key_binding.py`, which says how at the top of the file.

## 3. `docs/troubleshooting.md` ("Environment Variables Not Loading", about lines 453 to 483)

The page tests `ANTHROPIC_API_KEY` as its example of a variable that fails to load. Change the symptom lines and the two code samples to a variable that is real:

- Symptoms: replace "`None` values for API keys" with "`None` values for settings read from `.env`" and "\"API key not found\" messages" with "\"Setting not found\" messages".
- First sample: `print('ANTHROPIC_API_KEY set:', bool(os.getenv('ANTHROPIC_API_KEY')))` becomes `print('DATABASE_URL set:', bool(os.getenv('DATABASE_URL')))`.
- Second sample: `api_key = os.getenv('ANTHROPIC_API_KEY')` becomes `database_url = os.getenv('DATABASE_URL')`.
- Add one line under Resolution: "A model key is not read from `.env`. If chat says no key is stored, add one with `python scripts/local_key_setup.py` or in Settings → LLM API Keys."

## 4 and 5. Legacy getting-started pages (`docs/public/getting-started/legacy-getting-started/developers.md` lines 66 to 68, `production.md` lines 39 and 131 to 133)

These are marked legacy. The third acceptance box says no doc outside history and logs may tell a person to set a model key as an environment variable, so I propose the same fix rather than leaving them as an exception: delete the `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` lines (and the `# AI Integration` and `# API Keys` comment lines when they would be left empty, keeping `GITHUB_TOKEN`), delete `- ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}` from the compose sample, and add one line under each block: "Model keys are added per account, not set here. See Settings → LLM API Keys." If you would rather leave legacy pages alone and note them as out of scope on the issue, say so and I will do that instead.

## Not changed

`CLAUDE.md`, `docs/agent-protocols/git-workflow.md` and the cross-pollination briefs name `ANTHROPIC_API_KEY` only to strip it from a seat's shell (`env -u`), which is the opposite instruction. `docs/legal/privacy-policy-DRAFT.md` line 89 describes a server-side key as of an earlier date and sits in the legal drafts folder. I flag it for the 2063 work and do not edit it here.

## Check after landing

`git grep -n "OPENAI_API_KEY\|ANTHROPIC_API_KEY"` over the docs outside `dev`, `docs/internal`, `docs/omnibus-logs` and `mailboxes`, expecting only the `env -u` lines and the privacy draft.
