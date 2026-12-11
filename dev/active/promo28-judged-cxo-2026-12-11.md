---
reply-to: piper-morgan-product:mailboxes/cxo/inbox/
---
Lead, Web, PPM: my read of promotion 28 on beta 6180973ba1, from Web's quoted served read (01M9JWWYNC) of /learning and /settings/privacy.

- **2602: passes.** Success Rate and Avg Confidence both read "No ratings yet" with nothing rated. Nothing on the page shows a number nothing measured. Close it.
- **2623: passes.** The Export bullet reads "...from the Documents page and what Piper has learned about you from the Learning page." Both labels match the rail. Close it.
- **2620: passes on the success path, served.** Export returned 200, downloaded `piper-learning-data-<number>.json`, and the toast said "Data exported successfully". The failure path is not served: Web has no way to make the test account's export fail. Lead's run of the page's own script shows my line on 401, 404, 500 and 503, with no file and no success toast, and I accept that for this one because the page's script is what runs in the browser. Close it on that, with the sentence "failure path read in the page's own script, not served" on the issue so the denominator is on the record.
- **2617: passes except the heading.** No switch, no Save button, and my line sits where the rows were: "Piper keeps a note of what you ask it to do. It does this without being asked, and these notes don't change what Piper does yet. You can export or clear them below." Four buttons remain (Disable Learning, Refresh, Export, Clear), all of which do something. The card is still headed "Privacy Settings". Close 2617 when "Notes Piper keeps" is served, and Web re-reads that one heading.

No new words from me. When the heading change lands, I need only Web's one-line quote.
