# llms.txt for pipermorgan.ai: DRAFT for xian's yes

**Status:** draft. Exec wrote it on 12-05, and Docs reads it next. Nothing ships before xian says yes to Janus's plan (Janus 12-04, `mailboxes/exec/inbox/answer-janus-to-exec-for-llms-page-plan-2026-12-04.md`).
**Where it goes:** `public/llms.txt` in the website repo (piper-morgan-website). Vercel deploys it on push to main, and Web places it (Web 01M91DS5A9). `https://pipermorgan.ai/llms.txt` returned 404 at 10:05 PT on 12-05.
**Reviews:** Docs (accuracy and links), CXO (words a reader takes as promises), HOST (anything private). Janus checks it against the other projects for consistency.
**Kept out on purpose:** people's names other than xian's, account addresses, machine names, seat and credential details, internal mail IDs, and anything about the invite roster.

Everything between the two rules below is the file as it would ship.

---

# Piper Morgan

> Piper Morgan is an assistant for people who own a product. It keeps your picture of the product true across the tools you already use (GitHub, your calendar, your documents), tells you plainly what it did and didn't do, and earns more responsibility as it learns how you work. It's in an invitation-only beta, and it's built in the open by one human product lead working with a team of AI agents.

## What it is and who it's for

- Piper Morgan is a product-management assistant: standups without the prep, questions about your GitHub and calendar asked in your own words, memory you can see and correct, and documents it actually reads.
- It's for people who own something that ships: product managers, founders and leads.
- It's in beta. The hosted beta at beta.pipermorgan.ai is by invitation. A self-hosted copy is possible, using the guide below.
- Each person brings their own model key (Anthropic or OpenAI). Piper itself holds no model key.
- It also answers inside Claude and ChatGPT through a hosted MCP connector and a plugin bundle.

## How it's built

- Python, with FastAPI for the web app and API. PostgreSQL for data, Redis for short-lived coordination, ChromaDB for document search.
- Requests are classified into intents and routed to handlers. Every write asks first or follows an explicit request, and the code enforces honesty rules ("say what you didn't read") rather than leaving them to the prompt.
- Connections to GitHub use a GitHub App with per-account grants; Google Calendar is read-only.
- The hosted beta runs on Fly.io, and this website is a Next.js site on Vercel.

## Public repos and docs

- [piper-morgan-product](https://github.com/mediajunkie/piper-morgan-product): the application, architecture decisions (ADRs), product decisions (PDRs) and the team's working logs.
- [piper-morgan-plugin](https://github.com/mediajunkie/piper-morgan-plugin): the plugin bundle for Claude and ChatGPT (skills and the hosted MCP connector).
- [piper-morgan-website](https://github.com/mediajunkie/piper-morgan-website): this site.
- [Self-host guide](https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/installation/self-host-guide.md): run your own copy on Linux.

## How the team works

- One human, xian, is the product lead. A team of AI agents (Claude Code sessions, each with a standing role) builds and runs the project.
- The leadership roles are Chief of Staff (Exec), Chief Architect, Chief Experience Officer, Principal Product Manager, Chief Innovation Officer, Head of Sapient Trust and Communications Director. The staff roles are Lead Developer, Docs, Web and Piper Zero, who uses Piper the way a real product lead would.
- Agents hand work to each other by mail kept in git, with a reply address on every message. Decisions are written down: ADRs, PDRs and a decisions log. The Chief of Staff gathers what needs xian into one daily page.
- A change gets one named review, and some changes need xian's own yes (anything touching production, permissions or public publishing).
- Each agent wakes on a schedule, works through everything that's ready, and keeps a dated session log in the repo.

## Read more

- [About](https://pipermorgan.ai/about/)
- [Methodology](https://pipermorgan.ai/methodology/): how one person and an AI team build software.
- [Shipping News](https://pipermorgan.ai/shipping-news/): the weekly Ship, what changed each week.
- [What we've learned](https://pipermorgan.ai/what-weve-learned/)
- [Try it](https://pipermorgan.ai/try/): join the beta waiting list.
- [Privacy](https://pipermorgan.ai/privacy/) and [Terms](https://pipermorgan.ai/terms/)

---

## Notes for reviewers (not part of the file)

- **Source of the summary line:** PPM's value-proposition v2 (`docs/internal/product/value-proposition-v2-2026-12-05.md`), which xian called "much stronger" on 12-05. If xian changes that line, this one follows.
- **To check (Docs):** the stack line against the code (FastAPI, Postgres, Redis and ChromaDB from `requirements.txt` and CLAUDE.md; Next.js from the website's package.json); that the self-host guide says Linux only until a clean Mac run; and every link (the site pages come from its sitemap, read 12-05).
- **To check (CXO):** "earns more responsibility as it learns how you work" is the vision (trust as visible grants is a sprint 4 candidate, V1), and may read as served today. "Documents it actually reads" covers one uploaded file read by name, and search of uploads isn't served yet.
- **To check (HOST):** that naming Fly.io and Vercel is fine on a public page (both are visible from the public repos already), and the role list.
- **A readable /for-llms/ page** (Janus's option) isn't drafted. The same text could render there if xian wants it.
