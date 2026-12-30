<img src="assets/images/pm-logo.png" alt="Piper Morgan Logo" width="200" />

# Piper Morgan

**An AI-powered product management assistant — and an experiment in human-AI collaboration.**

Current version: **v0.9.0.1 private beta** · [pipermorgan.ai](https://pipermorgan.ai) · [GitHub](https://github.com/mediajunkie/piper-morgan-product)

---

## What Piper Morgan does

Piper Morgan is a conversational PM assistant that connects to the tools a product manager already uses and helps make sense of them together. In the beta it reads your GitHub and your Google Calendar (the calendar is read-only); Slack is not a beta feature. Ask it what's blocking the sprint, surface what needs attention today, or get a morning standup that says what's actually happening rather than what the last person to update a ticket said was happening.

It's built by a team of AI agents working alongside a human PM. That's both the product and the point.

---

## Private beta

Piper Morgan is currently in **invite-only private beta** at [beta.pipermorgan.ai](https://beta.pipermorgan.ai).

If you're part of the beta:

- **[Beta Quick Start](BETA_QUICKSTART.md)** — get running in a few minutes
- **[Testing Guide](BETA_TESTING_GUIDE.md)** — what to test and how to give feedback
- **[Known Issues](BETA_KNOWN_ISSUES.md)** — current limitations
- **[Terms](https://pipermorgan.ai/terms/)** — terms and expectations
- **[Release Notes v0.9.0.1](releases/RELEASE-NOTES-v0.9.0.1.md)** — what changed in the latest release

Not in the beta yet? You can follow along at [pipermorgan.ai](https://pipermorgan.ai) — we publish weekly ships, building narratives, and insights about what we're learning.

---

## Current capabilities

- **Conversational interface** — natural language for PM tasks; Piper tracks context across a conversation so you don't repeat yourself
- **GitHub integration** — issue triage, status, prioritization, cross-feature patterns
- **Morning standup** — assembly from live sources, with explicit provenance (no hallucinated progress)
- **Integrations** — GitHub and Google Calendar (read-only) work in the beta; Slack is not a beta feature; connector architecture (RECONNECT) actively extending
- **Radar** — structured display layer for the objects Piper tracks (WorkItems, Documents, People, Conversations)
- **Trust-gating** — proactive skills surface when invited; consequential actions require explicit confirmation
- **Per-user key routing and field encryption** — credentials isolated per user, secrets encrypted at rest (AES-256-GCM)

---

## Architecture

```
FastAPI server (port 8001)
  ├── Intent dispatch → workflow rail
  ├── Integration services (GitHub · Calendar in the beta; Notion and Slack not yet)
  ├── Radar object layer (WorkItem · Document · Conversation · People)
  └── Trust + skill routing (ADR-072)

PostgreSQL 14+ (port 5433) — primary store
Redis 7+ (port 6379) — session cache
ChromaDB (port 8000) — vector search
LLM: user-keyed — Anthropic Claude and/or OpenAI (every call bills the acting user's own key)
```

**Key docs**:
- [Architecture Decision Records](internal/architecture/adrs/adr-index.md) — every architectural decision with rationale
- [Patterns catalog](internal/architecture/patterns/README.md) — reusable implementation patterns
- [BRIEFING-CURRENT-STATE.md](https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/briefing/BRIEFING-CURRENT-STATE.md) — live sprint status (on GitHub, not this site; agents: read this first)

---

## Running Piper locally

```bash
# 1. Clone and set up
git clone https://github.com/mediajunkie/piper-morgan-product.git
cd piper-morgan-product
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Add your API keys (Anthropic, GitHub, etc.)

# 3. Start services and launch
docker compose up -d postgres redis chromadb
alembic upgrade head
python main.py   # server at localhost:8001
```

> **Note**: If launching from a Claude Code shell, strip the inherited Anthropic env vars first — see the warning in [CLAUDE.md](https://github.com/mediajunkie/piper-morgan-product/blob/main/CLAUDE.md).

---

## Where things live

The architecture decisions and the patterns catalog are pages on this site. The rest of the working corpus lives in [the repository](https://github.com/mediajunkie/piper-morgan-product), one click away on GitHub:

| What | Where |
|---|---|
| Agent briefings + role assignments | `docs/briefing/` |
| Architecture decisions (ADRs) | [On this site](internal/architecture/adrs/adr-index.md) |
| Patterns catalog | [On this site](internal/architecture/patterns/README.md) |
| Product decisions (PDRs) | `docs/internal/product/pdr/` |
| Methodology + process docs | `docs/internal/development/methodology-core/` |
| Active session logs | `dev/YYYY/MM/DD/` |
| Omnibus logs (daily synthesis) | `docs/omnibus-logs/` |
| Public blog drafts | `docs/public/comms/drafts/` |

---

## What's next

Piper Morgan is in invite-only private beta (v0.9.0.1 released 2026-12-25, after v0.9.0.0 cut 2026-10-31). The MVP milestone closed 2026-10-30. The release sequence from here: **Production** (required for the public release, cut as 1.0.0.0 when the Production milestone closes), then **Fast Follow**.

Follow the weekly ships at [pipermorgan.ai/shipping-news](https://pipermorgan.ai/shipping-news) to see what's shipping.

---

## Support

- **Docs**: [pmorgan.tech](https://pmorgan.tech) (you're here)
- **Issues**: [GitHub Issues](https://github.com/mediajunkie/piper-morgan-product/issues)
- **Beta support**: [support@pipermorgan.ai](mailto:support@pipermorgan.ai)
- **Blog**: [pipermorgan.ai](https://pipermorgan.ai)
