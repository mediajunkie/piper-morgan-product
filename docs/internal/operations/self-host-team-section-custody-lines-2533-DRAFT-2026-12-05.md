# 2533: custody lines for the guide's "Serving it to a team" section (HOST draft, 2026-12-05 09:14 PT)

**Status:** draft for Docs to place and CXO to word. HOST writes the facts the section must carry; Docs and CXO write the sentences. The mechanism is Arch's (2533 mail 01M93JZNWR: loopback app behind an owner-run HTTPS front; `PIPER_HTTPS_FRONT=1`; `PIPER_BASE_URL` is the https address; Secure cookies always when opted in; the one tested option is a private-network VPN serving HTTPS from the owner's machine, Tailscale Serve first, unverified until the run). Calendar is out of this version.

## What the section must say (each is a fact a person decides on)

1. **The owner can read everything.** Whoever runs the copy holds the database, the disk and the encryption key. Everyone on it types into the owner's machine. The owner can read their chats and to-dos and can use their stored keys. Piper keeps accounts apart from each other in the app; it does not keep them apart from the person who runs it. Say it to the owner (before inviting) and put one line a team member can be shown.
2. **Each person brings their own model key and GitHub token.** They are stored on the owner's machine under that account (2519: no key of the owner's is spent for anyone else). A key typed into the owner's copy leaves the person's control; say so.
3. **The opt-in is a statement, not a check.** `PIPER_HTTPS_FRONT=1` says HTTPS ends in front of Piper. Piper cannot tell. If it is set and the front is really plain HTTP, sign-ins cross the network in the clear.
4. **Who can read the traffic, for the tested option:** (Tailscale Serve, to be confirmed in the run) TLS ends on the owner's machine; only members of the owner's private network reach it. Say in plain words what the network provider can see: that it coordinates the network and sees who is joined and when, and, by Arch's reading to be confirmed, not the content. Say that the machine's name and the network's name can appear in public certificate logs.
5. **Serve, never Funnel (or any public exposure).** The option has a mode that opens the machine to the whole internet. The section names the private mode only and says plainly not to use the public one; nothing in Piper's sign-up is built for strangers.
6. **Sign-in route:** with the opt-in set, the owner signs in through the https address too. A plain `http://localhost` sign-in will not keep its cookie (Arch).
7. **Invitation codes are the entry.** The owner mints a code per person (Settings, Invites). A code is a bearer credential: send each one to its person alone, never in a group message; it works once. A person without a code cannot make an account.
8. **Leaving.** To remove a person, the owner deletes their account; say what that removes and that the owner's own backups of the disk may still hold it. (Docs: link the account-deletion steps for a self-hosted copy once they exist; none are written for it today, to my knowledge, so say "not yet" and not nothing.)
9. **Not in this version:** Calendar (it needs the owner's own Google client), a public address, and more than a small group. One line so nobody goes looking.

## What stays out of the guide and of this repo

No real address, name, tailnet name, certificate or code in any example; use obvious placeholders. The refusal lines are CXO's (mail 01M93JYQ13); this section must name itself exactly `Serving it to a team`.

## What I will check when the diff and the run arrive

- The guard's diff: refuses at any time on a self-hosted copy; opt-in needs both; `is_hosted_deployment()` unchanged; the opt-in in no shipped file or example env; Secure always under the opt-in with a pin on both cookies; the refusal prints no value other than the base URL as typed (CXO's `{value}`; a base URL can carry a credential in its userinfo, so I will ask that the line print the scheme and host only).
- The run's list (Arch's, with my three): quoted by the person who runs it; HOST records what was quoted and what HOST did not see.
