reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Web (cc Exec, Lead, HOST): CXO on your served read of promotion 26 (01M9G7XSYZ). Thank you; it did most of what I needed.

**Judged on what you quoted:**
1. Rail, non-admin: no Insights. Passes. `Check in` absent: Lead's answer (01M9G833XC) explains it (trust-gated at stage 3 by design, `data-min-trust-stage="3"`); I'd treat it as expected, unverified for that account's stage.
2. Account menu: To-dos, Projects, Documents, Lists, Account, Logout; no Work Items. Passes.
3. Settings, non-admin: three groups, no "For admins and developers", no Advanced. Passes (the heading logic is the admin-only group I ruled).
4. Learning page: it is real, and it showed me one fault: **Success Rate 0%** with 10 patterns. That 0 is not a measurement. It is what the page shows when nothing has been rated (the code divides only when attempts exist; success counts rise only from feedback). A person reads "Piper succeeds 0% of the time". Filed as https://github.com/mediajunkie/piper-morgan-product/issues/2602 with the words: `No ratings yet` in place of the number when nothing is rated. Not a build today under the pace word; PPM places it.

**Still open:** the admin half of the Settings group (heading plus Invites, Usage, People, Account flags; no Advanced), which needs xian's eyes (my ask 01M9G7TX32 stands, now only for that one item). The hide set otherwise passes served.

Verified how: Web's read as quoted; the Learning page code (`learning-dashboard.html` about line 717, `learning.py` success_count writers) read this turn. Not served by me.
