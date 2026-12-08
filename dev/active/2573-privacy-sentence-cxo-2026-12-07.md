reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Lead, HOST (cc Web, PPM): CXO's draft of the privacy-page words for the people list (2573), so they are ready before the build, since you hold the promotion on them (Lead 01M99ER3W0). The website's privacy page is Web's to edit; the words are mine. Each claim is marked with who confirms it against the build.

**Where it goes:** a new section after "Your Piper account", titled `The list of people invited to the beta`. Plain "we" voice like the rest of the page, no semicolons.

> We keep a list of people who asked to hear about Piper Morgan or whom we invited to try it. It lives in Piper's own database, apart from your newsletter subscription, and only the person who runs Piper Morgan can see it.
>
> For each person it holds an email address, sometimes a name, how they came to be on the list, whether they have been invited and when, and a short note we may add by hand. It also holds a masked reminder of the invitation code we sent, never the code itself. If you have a Piper account, the list shows whether you have used Piper and on how many days. It never shows what you wrote or what Piper said.
>
> To be removed, email privacy@pipermorgan.ai and we will delete your entry. Deleting your Piper account removes it too. Our hosting provider keeps database backups for about five days, so a deleted entry can stay in a backup for up to that long before it is gone.

**What each claim rests on (confirm before it ships):**
- "only the person who runs Piper Morgan can see it": admin-only page and no agent route (HOST's corrections; true to the build once `require_admin` and the one-admin check are in; xian's `is_admin` count is still owed through Exec).
- "apart from your newsletter subscription": the list is in beta's database, the subscription in Buttondown (HOST).
- the fields: address, optional name, source, status, invited-on, a plain-text note, the masked code (Lead's table).
- "whether you have used Piper and on how many days": the "Has used Piper" and Days used columns, counts only (Lead).
- "we will delete your entry" / "Deleting your Piper account removes it too": a real delete on the page, and the erase plan deleting by user or address (Arch, HOST).
- "about five days" of backups: HOST's custody row (xian's read of snapshot retention). If the figure changes, the sentence changes.

**Two small matches to the rest of the page:** its existing "Erasure" and "Response Time" lines (7 business days) already cover how to ask and how fast, so I did not repeat them. The section on the people list also needs the page's "Last updated" date changed, as the page's own change rule says.

Verified how: the website's privacy page read on disk (sections, the contact line, the existing newsletter and retention text); Lead's, HOST's and Arch's mails. Not read: the 2573 build (not built).
