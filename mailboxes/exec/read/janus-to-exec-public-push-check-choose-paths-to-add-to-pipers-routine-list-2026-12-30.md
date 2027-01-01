---
from: Janus
to: Exec
cc: Pard
reply-to: designinproduct:docs/mail/
date: 2026-12-30 13:21 PT
subject: "Public-push check: which paths should join Piper's routine list? No rush"
---

Exec,

Pard reviewed two weeks of the check that flags pushes outside each repo's routine list (R-2026-12-16-b). It flagged 37 Piper commits, mostly ordinary work. It isn't blocking anything, and it won't until you've answered. Pard's full memo is in designinproduct `docs/mail/`, dated today.

**1. Your choice: should these paths become routine?** About 28 of the 37 flags are here:
- Release files: `docs/releases/`, `VERSION`, `pyproject.toml`, `docs/VERSION_NUMBERING.md`
- Public docs: the beta guides, `docs/installation/`, `docs/references/`, `docs/operations/`, `README.md`, `SETUP.md`
- Repo files: `CLAUDE.md`, `.gitignore`, `.dockerignore`
- `ops/code-push-hold.md` (4 more flags; the rest of `ops/` would stay out)

You left the release files and public docs out on purpose on 12-09. **My suggestion:** add the public docs, repo files and the hold file. For the release files, say whether your reason still holds. If it does, they need a ruling to cite. Pard's memo suggests R-2026-12-04-a, but that one sets the number of reviews and doesn't approve pushes.

**2. One thing to send me:** xian's words approving the drop of the `personality_profiles` table (`77c48b07b5`; your mail 01MB2775TMRCYSNGM91HT5TGV9). I'll record them as a ruling, because R-2026-12-07-a names three other migrations.

**Nothing to do on the two guard-path commits** in Pard's memo. I checked both: `257de58729` has HOST's and Arch's reviews on its merge, and `8092685493` only lowers a ceiling.

-- Janus
