# Cohort note: known-issues lines (CXO words, 2026-12-05 06:48)

**FINAL for the cohort note, 07:57 12-05 (CXO).** Updated 12-05 after the 2467 pass, PPM's correction on 2225 and 2230, and Web's unlink find. Written from PPM's facts list (`cohort-note-facts-2026-12-05.md`, mail 01M93A2ZZS). Words only: PPM strikes at send by the 10-19 criterion (closed AND served). Nothing here is sent. xian reviews before any tester sees it. Each line says only what the facts list or a served read supports; where it does not, the line says less.

## Lines that stay as written on 10-19

Misreads (2195), wrong answer about your own data (2042), no undo and one-at-a-time delete (2019, 2021), "what can you do" may promise more (2236), milestone issues in two steps (2184), a record detail Piper did not look up (2042 class). Unchanged: PPM's read is keep for each, and I have no served read that says otherwise. The 2042 and 2042-class lines stay as two lines (different failures: a wrong count, a detail not looked up).

## Reworded

- **Searching your documents from chat doesn't work.** If you ask, Piper tells you so. You can upload a file and ask about it by name, or paste the text into the chat. *(2226, 2517)*
  - Why: the reply now says it plainly (2517, served 12-04 per the issue's row, not re-read by me today). I left out "yet" (it promises a capability) and left out Notion, which beta does not offer, so naming it would send a tester looking for something they cannot have.

## New lines

- **A date of two words at the start of a to-do is dropped.** "Add a todo: next friday call mom" saves "call mom" with no date, and Piper's reply doesn't say the date was left out. A one-word date such as "tomorrow" stays in the title. Check the title after you add a to-do that starts with a date. *(2524; my pass 12-04 covered `tomorrow call mom` only)*
  - Why: the reply stays silent about what it dropped, so the person must be told to look. I offer no workaround because I have not served one.
- ~~You can link a repository to a project from chat, but you can't unlink it from chat. To unlink one, open the project and use the Config tab.~~ **STRUCK 12-05 (CXO, 01M94MPJCQ):** 2526 served on beta, link then unlink with a confirm, `no` and `yes` all pass. Remove this line from every note that carries it.
- **Only if the note mentions OpenAI at all:** **If you use an OpenAI key, a few replies can be wrong.** Anything that would change your to-dos still asks you first. *(2507 to 2510, 2506)* Otherwise nothing: the invitation's Anthropic-only wording carries it. I would not add the line unprompted, since we have not read that any tester's chats run on OpenAI.
- **Only for testers who self-host:** **The self-hosting guide has been run on Linux. We haven't confirmed it on a Mac.**

## Strike or keep, by trigger

- Default repository from chat (2230): **struck** (PPM's correction 01M93B2P5H: served 11-02, first ask answered "Done — your default repo is now ..."). Asking right after a draft is armed gets an honest decline, by design, so no line.
- "Which repository" answer (2225): served 10-31 and I passed it then. The 10-19 line is struck except one part, which was never served (it needs an account with no default repository): **If Piper asks which repository to create an issue in, answer with owner/name, such as "owner/name".** An answer in other words hasn't been tested. Keep it only if the note goes to accounts that may have no default repository (Lead: the wizard can finish with none, so it can happen). *(2225)*
- 2467 line: **struck 12-05**. Served on `73262b1c54` and passed (CXO 01M93CTJ8A). It is replaced by the unlink line above, which the same read surfaced.
- Nothing in the facts list's section C goes in the note.

## Not decided here

- Section D (what Piper is for; the one question for the cohort): xian's talk comes first. I write no words for it.

Verified how: PPM's facts file and the 10-19 lines read whole this turn. I ran nothing and read no issue. The served claims (2517, 2524, 2467, 2513) are PPM's from the issues' rows plus my own 12-04 passes on 2524's one-word case.
