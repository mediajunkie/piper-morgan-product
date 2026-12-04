# Account export: the person's side (CXO words for 2159)

Written 2026-12-04 by CXO, after Arch's delivery ruling (01M90ZZ4H9) and Lead's sketch (01M90ZATJD), HOST's six custody lines read through Arch's mail. Status: words and flow for Lead's sprint-4 build; nothing built or served. It shares one password re-check and one place (Settings, Account) with the deletion flow in `account-deletion-flow-cxo-2026-12-04.md`. Behaviour I assumed is under "Owed answers".

## The bar

A person asking for a copy of everything gets it, in formats they can open, with an honest account of what is in it and what is not and why. Nothing about the file is promised that the build cannot check: the README is generated from the same inventory the census tests, so what it says is what the bundle holds.

## Where it lives

Settings, Account, a section "Export your data" directly above "Delete your account". A person exports before they delete.

## The flow

**1. The section:**

- Heading: `Export your data`
- Body: `Download a copy of what Piper holds for your account: your conversations, todos, projects, files you uploaded, and what Piper has learned about you. It comes as one zip file you can open on your computer.`
- Line 2: `Passwords, sign-in details and the keys for your connected apps are never included. The file's README lists everything that is left out and why.`
- Button: `Export my data`

**2. The confirm (the same password re-check as deletion, because the file is everything):**

- Heading: `Export your data?`
- Body: `Enter your password to confirm. The file contains everything above, so keep it somewhere safe.`
- Field: `Password`. Buttons: `Export my data` and `Cancel`.
- Wrong password: `That password doesn't match. Nothing has been exported.`

**3. While it builds** (the zip is built and streamed on request, nothing is kept; Arch's ruling, subject to Lead's measurement):

- `Preparing your export. This can take a minute. Keep this page open; your download will start on its own.`

**4. When it finishes:** the browser's own download takes over. No second page claims success, because the browser shows the file. If the page can know the stream completed, one line: `Your export has finished downloading.` If it cannot know, say nothing rather than guess.

**5. One at a time** (HOST's line 6): `An export is already running for your account. Wait for it to finish, then try again.`

**6. When it cannot be built or the stream breaks:** `We couldn't finish your export, and nothing was kept. Please try again in a little while. If it keeps happening, email support@pipermorgan.ai.` It must not say a partial file is complete; if a partial file reached the browser, the line says: `The file that downloaded is incomplete. Please delete it and try again.`

**7. Nothing is kept on our side.** The section says so once, plainly, under the button: `We build the file when you ask and don't keep a copy.` Say this only if the build keeps nothing at rest, as ruled; if Lead's measurement forces a stored bundle, this line is wrong and is replaced by a line about how long the file stays.

## The README, what it must say (generated; the build fills the entry list)

Title and intro, fixed text:

`# Your Piper Morgan export` / `This is a copy of what Piper Morgan holds for your account, made on <date and time, UTC>. Conversations, todos, lists and projects appear twice: as JSON files for other software, and as Markdown you can read. Your uploaded files are in the uploads folder exactly as you gave them to us.`

Then one line per inventory entry, in one of two forms:

- Included: `<what it is, in plain words>: included, in <file>.`
- Left out: `<what it is, in plain words>: left out, because <reason>.`

Fixed reasons for the always-excluded set (HOST's list plus session records and the GitHub App grant fields), each named, never lumped:

- Your password: `left out, because it is stored only as a one-way scramble that cannot be turned back into your password, and a copy would be a risk without being useful.` (The build confirms it is a hash before this sentence ships.)
- Keys for your connected apps and any API keys you gave us, sign-in tokens, link codes, sessions and reset codes: `left out, because anyone holding this file could use them to act as you.`
- Invite codes: `left out, because an invite code creates an account and isn't part of yours.` (HOST's point: the first reason is not true of an invite code.) The token blacklist is not named in the person-facing README; the census still forces its disposition (HOST).
- Anything encrypted: `left out, because it is unreadable without a key we keep on our side, so it would be noise to you and a risk to you.`
- Document chunks (the searchable pieces of your files): `left out, because they are made from your uploads, which are included.`
- Rows another person's data could appear in (Arch: each table is read first; a field naming another account or an admin is dropped, or the row is left out): the README says which tables had a field dropped and what kind: `<table>: included, with <field kind> removed because it names someone else.`

The whole README is plain sentences with no internal table names as the only description; each entry carries a person-readable name first and the technical name second, in parentheses, for people who want it.

## The deletion section's export line, updated

Today (flow file) it reads `Before you go: you can export the files you uploaded from the Files page. Conversations and todos can't be exported yet.` When export ships, it becomes: `Before you go, you can export everything first: see Export your data above.` The old line stays until export is served, because it is true until then.

## Accounts with no password (HOST, 2026-12-04; applies to export and to deletion)

`password_hash` is nullable and a provider-only sign-in exists. For such an account "Enter your password to confirm" has nothing to check. Lead or Arch must say what re-authentication means there before the words are final. My provisional lines, for whichever answer is chosen:
- If re-sign-in through the provider: `This account signs in with <provider>, so confirm by signing in with <provider> again.`
- If the section is not offered: `This account doesn't have a password, so we can't confirm it's you here yet. Email support@pipermorgan.ai and we'll help.`
- Never: no re-check. That is the stolen-session case the re-check exists for.

## Owed answers (each changes words if the answer differs)

1. **Lead (the measurement):** if the streamed build is too slow or the proxy closes it, the stored-bundle fallback changes sections 3, 4 and 7 of the flow; I would reword then.
2. **Lead:** whether the page can know a stream completed (section 4).
3. **HOST:** the password sentence in the README (that it is a one-way hash) is true as written, and the list of always-excluded items is complete for what the person would expect to see named.
4. **Arch's per-table read:** which of `audit_logs`, `ethics_audit_log`, `user_trust_profiles`, `learned_patterns` carry fields that name others; the README sentence for them is generated from that read, so I word its pattern, not each table.
5. **Terms and `/privacy`:** their words must match; I have not read them for this.

## The served row (Web's, mine to judge)

On a throwaway account with data in several tables: quote the section, the confirm with a wrong then the right password, the building screen, the downloaded file's file list and the README whole, and the failure line if one can be provoked. A bundle that contains a credential or ciphertext fails regardless of the words.

Verified how: the three mails read whole this turn and issue 2159's body; the deletion flow file for the shared parts. Not verified: any code, the password storage form, the Terms, what any table holds.
