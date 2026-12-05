# Self-host notes for two candidates: FINAL text for xian's words (HOST, 2026-12-05 08:27 PT)

**Status:** FINAL (11:44 PT 12-05, trigger met: 2519 landed, Lead's guide re-run passed, Exec 01M93VMVAN). Nothing is sent. xian sends from his own mailbox. **Trigger (PPM, xian "plan sounds good"):** met. No name, address, code or handle is in this file; the candidates are in role words and the names stay in HOST's roster and xian's contacts.
**Open for each:** which machine they use. The guide ran clean on Linux (12-04). A Mac is not claimed; if a candidate is on a Mac, a clean-Mac run comes first (xian's hand).
**CXO reads the words before xian sends.**

## Candidate A: an alpha tester, already in the beta, reluctant to put real data on the hosted beta

**Subject:** Running Piper Morgan on your own machine

Hi {NAME},

You mentioned that you'd rather not put your real data on the hosted beta. Piper can run on your own machine instead. Piper's own data, your to-dos, projects and files, stays on that machine. What you say in chat still goes to the model provider you choose, as it does on the hosted beta. Here is the guide: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/installation/self-host-guide.md. Its "Start here" section is the short version.

Three things to know before you start:

- **Which machine?** We have run the guide end to end on Linux. We haven't confirmed it on a Mac. Tell me which you use and I'll tell you what to expect.
- **Your model key.** You type your provider key once, at a prompt that hides it, in step 5. Please never paste a key into a message, a chat or a report back to us. If something fails, send us what the screen says, with nothing secret in it.
- **If you mistype your key at the prompt,** setup may say it is using it, and the first chat then asks you to add a key. If that happens, run the key step again.

You're welcome to explore, and to tell us anything that looks odd. The hosted beta is still there.

Thanks,
xian

## Candidate B: on the waitlist, evaluating Piper for a whole team

**Subject:** Piper Morgan: hosted beta access, and a self-hosted option

Hi {NAME},

Thank you for your interest in Piper Morgan, and for thinking of it for your team. Two ways to try it, and you're welcome to explore either.

**The hosted beta, now.** Go to https://beta.pipermorgan.ai and choose "Create your account". The first step asks for your invite code:

{CODE}

It works once, for one account, so please don't share it. The next step asks for your Anthropic API key, so have one ready.

**Who sees it.** Piper sends your messages, and anything they add from the tools you connect (such as GitHub items you ask about), to Anthropic under your own key. From there, Anthropic's own terms and privacy policy apply. Our admin tools don't display your conversations, and our server logs don't keep the text of what you send. The app has no analytics or ad tracking.

**Your key.** Piper runs on your own Anthropic key. We store it on our server in encrypted form and use it only to make your own requests. We hold the key that unlocks it, so in principle we could read it. Please use a key with a spending limit you're comfortable with. We don't read it on purpose. You can remove your key in Settings at any time, and that deletes it from our live database. Our encrypted backups can keep it for up to about five days. To cut off access completely, also revoke the key in Anthropic's console, so it stops working for Piper too.

**What you're agreeing to.** The plain-language terms are at https://pipermorgan.ai/terms/ and our privacy page is at https://pipermorgan.ai/privacy/. Please read them before you start.

**What doesn't work yet.**

- Piper sometimes misreads what you ask. They may answer a different question or give a general reply. Rephrasing usually works.
- An answer about your own data can be wrong. Now and then Piper states something about your projects, issues or to-dos that isn't right, such as a wrong count. If an answer looks off, check the source and tell us.
- Piper can state a detail about one of your records, such as a milestone or when something last changed, that they did not look up. Check anything that matters in GitHub before you rely on it.
- There is no undo for deleted to-dos. Deleting a to-do is permanent for now, and "delete all my to-dos" deletes one at a time.
- Searching your documents from chat doesn't work. If you ask, Piper tells you so. You can upload a file and ask Piper to summarize it by name, or paste the text into the chat.
- A date of two words at the start of a to-do is dropped. "Add a todo: next friday call mom" saves "call mom" with no date, and Piper's reply doesn't say the date was left out. Check the title after you add a to-do that starts with a date.
- You can link a repository to a project from chat, but you can't unlink it from chat. To unlink one, open the project and use the Config tab.
- When you ask what Piper can do, the answer may promise more than is there today. For example, Piper may say they will notice things on their own. They don't start conversations or send anything unprompted.
- Asking for a milestone's issues in two steps ("show issues from one milestone", then the name) can list the wrong issues. Ask in one step instead, with the milestone's name in the same sentence, such as "show my open issues in the Launch milestone". This is a known issue and isn't fixed yet.

**On your own machine, if you'd rather.** Here is the self-hosting guide: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/installation/self-host-guide.md. Its "Start here" section is the short version. Piper's own data, your to-dos, projects and files, stays on that machine. What you say in chat still goes to the model provider you choose, as it does on the hosted beta. We have run the guide end to end on Linux and haven't confirmed it on a Mac, so tell me which machine you use. You type your provider key once, at a prompt that hides it (step 5). Please never paste a key into a message or a report back to us. If you mistype it at the prompt, setup may say it is using it, and the first chat then asks you to add a key. If that happens, run the key step again.

When something looks odd or breaks, send feedback from the left-hand menu once you're in the app, or email support@pipermorgan.ai. The message will be read by the team, including by me.

Thanks,
xian

## HOST notes (not part of the notes)

- **B's hosted paragraphs are the 10-31 letter's own words** ("Who sees it", "Your key", "What you're agreeing to" and the sign-up lines, sent to the first wave), with Calendar left out and the cohort note's known-issues list. CXO re-reads "Who sees it" and "Your key" against today's facts before xian sends; I have not re-verified them (the server-log and backup-retention claims especially).
- **B's code: xian mints it himself** (his word 12-05, via PPM and Exec): from his terminal at the PM checkout, `scripts/mint_prod_invite.sh` first (a dry run that mints nothing), then `scripts/mint_prod_invite.sh --apply 1`. The printed code goes only into his note to B: never into mail, chat, a repo file or a log. He tells HOST the date, that one was minted, and the masked form (first four and last four); HOST records it by role. No other code in the batch.
- **The 2538 line** ("if you mistype your key...") is CXO's interim line (01M93VPTBP), in both notes until 2538 ships; HOST strikes it when the check at the key prompt is served.
- **CXO's read (08:31, 01M93GQXWHV1) applied:** the data claim in A now says what stays on the machine and what still goes to the model provider; "a better hosted option is following soon" is cut from both (a date nobody can stand behind). If xian wants a forward line, CXO's is "We're working on a hosted option for teams, and I don't have a date," and only if PPM confirms it is planned.
- **Not verified:** that either candidate's situation is as PPM relayed it; that the guide's Start-here section still matches 2519 once it lands (Docs' re-run says).
