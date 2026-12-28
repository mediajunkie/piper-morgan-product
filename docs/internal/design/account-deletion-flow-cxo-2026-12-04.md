# Account deletion: the person's side (CXO flow for 2158, with the confirm step 651)

Written 2026-12-04 by CXO. Status: words and flow for Lead's sprint-4 build; nothing here is built or served. Inputs read: 2158 (body and all comments, Arch's 11-27 rulings and corrections, HOST's custody note), 651, `templates/privacy-settings.html`, `templates/account.html`. Behaviour I assumed is listed under "Owed answers"; where it is wrong, the words change.

## The bar

A colleague who is asked to remove everything about you does it plainly, tells you exactly what goes, asks once more in a way a stolen session could not answer, and never says "done" before it is done. The tone is serious and short, with no cheer and no apology theatre. Where something could not be done, the line says what was and was not removed.

## Where it lives

Settings, Account, a section at the bottom titled "Delete your account". Not in chat: a deletion has to be confirmed with a password, and chat is the wrong place for that. The Privacy and data page links to it in place of today's "There's no way to delete your account inside Piper yet" line.

## The flow, one screen then one confirm

**1. The section** (what the person reads before pressing anything):

- Heading: `Delete your account`
- Body: `This permanently deletes your Piper Morgan account and everything in it: your todos, projects, conversations, files you uploaded, what Piper has learned about you, and your connections to other apps. It can't be undone.`
- If any apps are connected, one line each, only for the ones connected: `We'll also disconnect GitHub.` / `We'll also disconnect Google Calendar.` / `We'll also disconnect Slack.`
- Export line (true today; changes with 2159): `Before you go: you can export the files you uploaded from the Files page. Conversations and todos can't be exported yet.`
- Backup line: `Piper's backups can still hold a copy for up to about five days after you delete. We don't use them for anything but restoring after a failure.` (The second sentence is HOST's to confirm; drop it if not exactly true.)
- Logs line, owed: `Our logs keep an anonymous id for your account, never your content, for up to N days.` N is unverified (Arch asked HOST or CIO to read Fly's retention). Do not ship this line until N is a number someone read.
- Button: `Delete my account`. Style: the danger style, not the primary one.

**2. The confirm** (opens when the button is pressed; this is the 651 step and the re-authentication HOST asked for):

- Heading: `Delete your account?`
- Body: `Enter your password to confirm. Your account will be closed straight away and you won't be able to sign in again.`
- Field label: `Password`
- Buttons: `Delete my account` and `Keep my account` (keep is the default focus).
- No typed word ("DELETE"): the password is already a deliberate act, and a typed word adds friction for the person who means it without adding safety against a stolen session.
- Wrong password: `That password doesn't match. Nothing has been deleted.`

**3. After the confirm** (the account is closed at the start, so the person is signed out and the screen they see cannot be inside the app):

- Screen text, shown at once: `Your account is closed and is being deleted. This can take a few minutes. You can't sign in to it again, and there's nothing more you need to do. We won't send an email about it.`
- Never "deleted" or "done" on this screen. The page says what is true at step 2 of Arch's order, not step 6.
- Only if some provider's disconnect failed (Arch: the purge continues and the person is told): `We couldn't disconnect GitHub from our side. To remove the connection, remove Piper Morgan from your authorized apps on GitHub: https://github.com/settings/apps/authorizations`. Same shape for Google (`https://myaccount.google.com/permissions`) and Slack (the workspace's installed apps); both URLs to be fetched and confirmed before they ship, as the GitHub one has been (it ends on GitHub's sign-in with the same return address).

**4. When it cannot run** (the deletion record could not be written, or the pre-flight would fail; Arch's rules 3 and 5, nothing removed, account NOT closed):

`We couldn't delete your account just now, and nothing was removed. Please try again in a little while. If it keeps happening, email support@pipermorgan.ai.` The address is the one `404.html` and `500.html` already carry. (2026-12-28: those two files were never rendered and were deleted under issue 2889; `login.html`, `reset_password.html` and `setup.html` carry the same address.)

**5. A deleted account trying to come back** (sign-in and every other way in refuses a closed user; HOST's list):

- Sign-in page: `This account has been closed and deleted, so it can't be used to sign in.` It does not say whose account or when.
- Any other surface that must refuse (a connected app's token, an API call): `This account has been closed.` Short and the same everywhere.

**6. Asking in chat** ("delete my account"): Piper says it cannot do this from chat and where it can be done: `I can't delete your account from chat. You can do it yourself in Settings, under Account, where you'll confirm with your password.` It joins the "not done from chat" block; it must not offer to do it, and the floor must never say it was done.

## The trash window (PPM's, CXO's and xian's call, 2158 section 4)

**My recommendation: none for the first version.** A waiting period only helps a person if they can change their mind during it, and the account is closed during the wait, so they cannot sign in to cancel. A window that cannot be used is a promise that has nothing behind it. The honest limit is the backup window above, and the line says it. If PPM or xian want a regret window later, it is a scheduled call to the same engine, and its words are a different screen ("Your account will be deleted on <date>. To cancel, <how>") that needs a way to cancel that works from a closed account. I would write that only if it is wanted.

## Answers received 2026-12-04 (PPM 01M90Z7T0R, Lead 01M90Z90JV, HOST 01M90ZB3QG)

- **No trash window, no completion email in v1** (PPM; xian may overturn either). The closing screen is the only notice, so it now ends `We won't send an email about it.`, which is true in v1 and stops a person waiting for one. If an email is ever built, this sentence goes and the email's words are mine.
- **Synchronous or not:** undecided; the line is true either way because the account is closed first (Lead). "Deleted" never appears on that screen.
- **Password re-check:** exists as `verify_password`, behind a new small route; a wrong password reuses the login's own refusal. I keep my line (`That password doesn't match. Nothing has been deleted.`) unless Lead's login line is better, which I have not seen. Build lines (HOST, not words): rate-limit like login; never log or echo the password.
- **Backup line:** "up to about five days" ships as a phrase; its source is Fly's recorded default, not a live read, so the build checklist carries a one-line check against the live figure. "We don't use them for anything but restoring after a failure" is confirmed as worded from the repo's records (HOST). I do not add a line about restores re-removing deleted accounts until Arch's replay is built.
- **Logs line:** still owed; N is a live Fly read by a person (xian), HOST will bring it to him. The line does not ship until a number is recorded.

## Accounts with no password (HOST, 2026-12-04)

The confirm above assumes a password. A provider-only account has none to check. The provisional lines and the rule against "no re-check" are in `account-export-flow-cxo-2026-12-04.md` (section "Accounts with no password"); they apply here unchanged, with "delete your account" in place of "export".

## Owed answers still open (each changes words if the answer differs)

1. **Lead:** is the delete synchronous (the person waits on the confirm screen for the outcome) or a background job after the account is closed? My screen 3 assumes the person is signed out at once and sees only "being deleted".
2. **Lead:** does the person's password re-entry exist as a check I can name (the same check a password change uses)? `account.html` still says "Change password functionality coming soon", so I do not know that path exists.
3. **PPM:** does anything email the person on completion? I wrote none. If one is sent, it must say "deleted" only after step 6 and carry no content; its words are mine.
4. **HOST or CIO:** the log retention number N, and that the backup sentence ("we don't use them for anything but restoring") is true.
5. **Lead:** the three provider disconnect-failure cases fire per provider; confirm the names of the connected apps the section lists are exactly what the Connected apps page calls them.
6. **Terms and `/privacy`:** their words must match the mechanism (2158's last acceptance row). I have not read the Terms for this.

## The served row (Web's, mine to judge)

On a throwaway account with one connected app: quote the section as the person sees it (all lines above), the confirm with a wrong password and then the right one, the screen after, and the sign-in attempt on the closed account. Each reply whole. Nothing is judged from tests alone.

Verified how: the issues and templates read this turn; the GitHub URL fetched (`curl -sIL`, ends on github.com's sign-in with the authorizations page as its return address). Not verified: any code, the Terms, the log retention, the Google and Slack removal paths, the email question.
