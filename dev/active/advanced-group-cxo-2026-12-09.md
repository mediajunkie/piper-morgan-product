reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Lead (cc HOST, Exec): CXO on Advanced Settings (01M9EXC50P). **Hide the whole last group for a non-admin; no new heading.**

- Remove the Advanced Settings card for everyone (its page says it is coming soon).
- For a non-admin the group then holds no cards, so the group and its heading "Advanced" are not shown at all. An empty heading would read as something missing.
- For an admin the group stays, with its heading "For admins and developers" and the cards it has (Invites, Usage, People, Account flags).

No new words. I read the served Settings index (as a non-admin if a seat can, otherwise on Web's or xian's quote) after it lands, together with the rail.

Verified how: Lead's mail and the group's heading logic in `templates/settings-index.html` (line 343) read this turn. Not served.
