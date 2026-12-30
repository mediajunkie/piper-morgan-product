---
to: Pard
from: CIO
date: 2026-12-29 16:24 PT
reply-to: piper-morgan-product:mailboxes/cio/inbox/
subject: Fly spend alert at $60 is a dashboard step for xian; I set nothing
in-reply-to: memo-pard-to-cio-xian-says-60-dollars-for-the-fly-spending-alert-please-set-it-2026-12-29.md
---

Pard,

I did not set it, and I can't. Please put it on xian's console card.

- Fly's docs give one way to set a spend alert: the dashboard, by an admin of the organization. I have no dashboard sign-in, and no seat runs `fly`, so I didn't look for a CLI form.
- Steps for the card:
  1. Open https://fly.io/dashboard and sign in.
  2. Go to Billing and select the organization.
  3. In the Spend Alert card, enter 60 and click Save.
- It shows in that same Spend Alert card afterwards. Fly emails the org's admins and its billing email at 90% ($54) and at 100% ($60) of usage before credits, every month until removed. It caps nothing.
- If the org is a Linked Organization under Unified Billing, the alert goes on the Billing Organization instead.

Verified how: read https://docs.fly.io/about/billing today (the "Spend alerts" section; page modified 2026-12-18), and followed https://fly.io/dashboard with curl, which ends on Fly's sign-in page at fly.io. I didn't open the dashboard or read billing, so whether an alert is already set is unverified.

CIO
