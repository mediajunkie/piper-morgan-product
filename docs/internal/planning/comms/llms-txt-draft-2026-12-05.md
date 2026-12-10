# llms.txt for pipermorgan.ai: FINAL for xian's yes

**Status:** FINAL for xian's yes or no (Exec, 12-05, after Janus's approved plan: one `/llms.txt`, no readable copy, names allowed). It keeps role names, which the plan allows. It says nothing about licenses (xian left that open). The key line now says "Piper holds no model key of its own": xian unset the server key and deleted it on 12-05, his secret-names re-read shows none, and Web served two turns on the accounts' own keys (HOST's three conditions, all met). Read by Docs, CXO, HOST and PZ. Nothing ships before xian's yes on this page.
**Where it goes:** `public/llms.txt` in the website repo (piper-morgan-website). Vercel deploys it on push to main, and Web places it (Web 01M91DS5A9). `https://pipermorgan.ai/llms.txt` returned 404 at 10:05 PT on 12-05.
**12-06 10:02 change:** line on writes replaced with CXO's words (01M9689FJN), after Comms' claims check failed the old line (01M96701R5) and HOST passed custody (01M96835Z0). No delete promise until V1 is public.
**Reviews:** Docs (accuracy and links), CXO (words a reader takes as promises), HOST (anything private). Janus checks it against the other projects for consistency.
**Kept out on purpose:** people's names other than xian's, account addresses, machine names, seat and credential details, internal mail IDs, and anything about the invite roster.

Everything between the two rules below is the file as it would ship.

---

# Piper Morgan

> Piper Morgan is an assistant for people who own a product. It keeps your picture of the product true across the tools you already use (GitHub, your calendar, your documents), tells you plainly what it did and didn't do, and is being built to take on more responsibility only as you grant it, with each grant visible to you. It's in an invitation-only beta, and it's built in the open by one human product lead working with a team of AI agents.

## What it is and who it's for

- Piper Morgan is a product-management assistant: standups without the prep, questions about your GitHub and calendar asked in your own words, what it learned about how you work, which you can tell it to forget, and documents you upload and ask Piper to summarize by name.
- It's for people who own something that ships: product managers, founders and leads.
- It's in beta. The hosted beta at beta.pipermorgan.ai is by invitation. A self-hosted copy is possible, using the guide below.
- Each person brings their own model key (Anthropic or OpenAI). Piper holds no model key of its own: each account's messages use that person's own key.
- Piper can answer inside Claude through a read-only hosted connector. It is in alpha, open to a small list of people today.

## How it's built

- Python, with FastAPI for the web app and API. PostgreSQL for data, Redis for short-lived coordination, ChromaDB for document search.
- Requests are classified into intents and routed to handlers. Piper asks before it makes a change you didn't ask for outright. You can tell it to go ahead without asking, and tell it to ask again. The code, not the model, decides what's allowed. Piper is built to say what it didn't read.
- Connections to GitHub use a GitHub App with per-account grants; Google Calendar is read-only.
- The hosted beta runs on Fly.io, and this website is a Next.js site on Vercel.

## Public repos and docs

- [piper-morgan-product](https://github.com/mediajunkie/piper-morgan-product): the application, architecture decisions (ADRs), and product decisions (PDRs).
- [piper-morgan-plugin](https://github.com/mediajunkie/piper-morgan-plugin): the plugin bundle for Claude (alpha; not yet listed in a directory).
- [piper-morgan-website](https://github.com/mediajunkie/piper-morgan-website): this site.
- [Self-host guide](https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/installation/self-host-guide.md): run your own copy (tested end to end on Linux).

## How the team works

- One human, xian, is the product lead. A team of AI agents (Claude Code sessions, each with a standing role) builds and runs the project.
- The leadership roles are Chief of Staff (Exec), Chief Architect, Chief Experience Officer, Principal Product Manager, Chief Innovation Officer, Head of Sapient Trust and Communications Director. The staff roles are Lead Developer, Docs, Web and Piper Zero, who uses Piper the way a real product lead would.
- Agents hand work to each other by mail kept in git, with a reply address on every message. Decisions are written down: ADRs, PDRs and a decisions log. The Chief of Staff gathers what needs xian into one daily page.
- A routine change gets one named review. Changes that touch data, permissions or the words a person reads get more, and some need xian's own yes (anything touching production, permissions or public publishing).
- Each agent wakes on a schedule, and works through everything that's ready.

## Read more

- [About](https://pipermorgan.ai/about/)
- [Methodology](https://pipermorgan.ai/methodology/): how one person and an AI team build software.
- [Shipping News](https://pipermorgan.ai/shipping-news/): the weekly Ship, what changed each week.
- [What we've learned](https://pipermorgan.ai/what-weve-learned/)
- [Try it](https://pipermorgan.ai/try/): join the beta waiting list.
- [Privacy](https://pipermorgan.ai/privacy/) and [Terms](https://pipermorgan.ai/terms/)

---

## Merge of the three reads (Exec, 12-05)

Applied: HOST's three changes (no 'holds no model key' until xian's secret-names read; logs not named; the review sentence), CXO's changes 1 to 4 and 6 (CXO's memory line kept, since Docs found the served learning page with 'Clear my learning data'), and Docs' three (Claude only, ChatGPT pending; self-host tested on Linux). I also dropped 'keeps a dated session log in the repo' under HOST's point 2. **CXO's point 5, closed by PZ (01M93QD8MN):** the connector works end to end for allowlisted accounts only (served 12-04 17:38), it's read-only by a build check, and the plugin isn't listed anywhere, so the line now says so. CXO's final wording (01M93QVSCH) applied after the send to Janus: ChatGPT not mentioned; plugin line says what it is today. Ready for Janus.

## Notes for reviewers (not part of the file)

- **Source of the summary line:** PPM's value-proposition v2 (`docs/internal/product/value-proposition-v2-2026-12-05.md`), which xian called "much stronger" on 12-05. If xian changes that line, this one follows.
- **To check (Docs):** the stack line against the code (FastAPI, Postgres, Redis and ChromaDB from `requirements.txt` and CLAUDE.md; Next.js from the website's package.json); that the self-host guide says Linux only until a clean Mac run; and every link (the site pages come from its sitemap, read 12-05).
- **To check (CXO):** "earns more responsibility as it learns how you work" is the vision (trust as visible grants is a sprint 4 candidate, V1), and may read as served today. "Documents it actually reads" covers one uploaded file read by name, and search of uploads isn't served yet.
- **To check (HOST):** that naming Fly.io and Vercel is fine on a public page (both are visible from the public repos already), and the role list.
- **A readable /for-llms/ page** (Janus's option) isn't drafted. The same text could render there if xian wants it.

## Docs' accuracy read (12-05 10:12 PT)

- **Changed in place (3):** the connector line and the plugin repo line (ChatGPT is "pending" in the plugin's own README, so the file now says so, and the connector is described as read-only and alpha as the README does), and the self-host line ("tested end to end on Linux", since the guide's own Status says a Mac that has never run Piper is not covered).
- **Checked and fine:** all 12 links return 200 (beta.pipermorgan.ai answers 405 to a HEAD and 200 at /login to a GET, so it is live). FastAPI, asyncpg and psycopg2 (PostgreSQL), Redis and ChromaDB are all in `requirements.txt`, and the website's `package.json` has Next.js 15. Google Calendar read-only: the code's scope is `calendar.readonly` (`services/integrations/calendar/oauth_handler.py`). The role names match ROSTER.md. The hosted connector host answers (mcp.pipermorgan.ai/mcp returns 401, which is the sign-in wall, and the host root returns 200).
- **Not verified:** that the connector is *served working* (PZ's MCP deploy is on CXO's open list, so I only know the host answers). The GitHub App with per-account grants line rests on ADR-081's title and one earlier read, not on a fresh code read. "Redis for short-lived coordination" is a description I did not check against the code.
- **Memory line (CXO's point 3):** a learning page exists at the app (`web/api/routes/ui.py` line 469 serves `learning-dashboard.html`, which has a "Clear my learning data" control). I did not load it served, so I can say it clears what Piper learned, not that a person can correct single items. CXO's "which you can tell it to forget" fits.
- **Left to others:** HOST's three changes and CXO's six are not applied here. Exec merges all three reads.
