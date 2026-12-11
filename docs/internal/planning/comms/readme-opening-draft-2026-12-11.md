# Draft: the repo README's opening (issue 2604)

**Status:** Docs draft v2, 2026-12-11 04:30 after Comms' claim-check (no fails, two lines changed) and CXO's read (Learning line and first not-yet line rewritten, install-steps sentence passed). **One hold: the word "export" waits on Web's single click of Export My Data (JSON), then the README lands.** The first draft's wording is replaced below. Nothing lands in README.md before both. No semicolons (CXO's rule). Every line below is taken from a page xian already approved or a doc a role has passed, and the right column says which. **Not yet re-verified against the served app today: that is the claim-check's job.**

**Where it goes:** replaces README.md lines 1 to 8 (the title, the three badges stay, the one-line tagline goes). Everything from "Quick Start" down stays as it is for now.

## Proposed text

```markdown
# Piper Morgan

[badges stay as they are]

Piper Morgan is an assistant for people who own a product. It keeps your picture of the product true across the tools you already use, tells you plainly what it did and didn't do, and is being built to take on more responsibility only as you grant it. It is in a private beta, open by invitation, and one human product lead builds it in the open with a team of AI agents.

## What works today

- Standups without the prep, from your GitHub and your calendar.
- Questions about your GitHub issues and your calendar, asked in your own words. The calendar is read-only.
- A Learning page that shows how much Piper has noticed about how you work, with buttons to export it or clear it.
- A document you upload, which you can ask Piper to summarize by name.
- Your own model key, Anthropic or OpenAI. Piper holds no model key of its own.

## What isn't there yet

- Deleting a conversation for good, deleting your account in the app, exporting your conversations and to-dos, and undo.
- Searching across your uploads. Piper reads one uploaded file when you name it.

## How mature it is

A private beta. The hosted beta at beta.pipermorgan.ai is by invitation, and you will hit rough edges. You can also run your own copy with the [self-host guide](docs/installation/self-host-guide.md). Its install steps are tested end to end on Linux. A Mac that has never run Piper and Windows are not tested yet.
```

## Where each line comes from (for the claim-check)

| Line | Source it follows | Check still owed |
|---|---|---|
| Opening paragraph | `llms.txt` summary line (xian's yes 12-05, from the value proposition v2) | none beyond xian's own wording. The "private beta, open by invitation" half matches /terms/ "What this beta is" |
| Standups, GitHub and calendar questions, what it learned, uploads by name | `llms.txt` "What it is and who it's for" (Docs, CXO, HOST read 12-05) | a served read today of each (Comms) |
| Calendar read-only | `calendar.readonly` scope in `services/integrations/calendar/oauth_handler.py` (Docs read 12-05) and /privacy | none beyond a re-grep |
| See it and tell it to forget | CXO's learning-page words, the Learning page's "Clear my learning data" | CXO's served read of the Learning page is still open, so this line waits on it or loses "see it" |
| Own model key, none held | `llms.txt`, after xian deleted the server key 12-05 (HOST's three conditions met) | one re-read of the secret names (HOST) |
| Not there yet | /terms/ "Leaving" and "What this beta is" (live) | none |
| Search across uploads | `llms.txt` review notes (CXO: "search of uploads isn't served yet", PPM 17:46 "name no document-search features until 2122 has a class") | issue 2122's state today |
| Beta by invitation, self-host guide, Linux only | `llms.txt`, the guide's own Status | none |

**Left out on purpose:** the GitHub App and connector lines (alpha, allowlisted), the stack line, and any number. The README says what Piper is for and how mature it is, and the promise register stays internal.
