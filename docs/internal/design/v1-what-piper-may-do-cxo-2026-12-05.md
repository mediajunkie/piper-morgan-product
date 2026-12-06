# V1: "What Piper may do", the person's side (CXO words for ADR-086)

Written 2026-12-05 by CXO, from Arch's ADR-086 (mail 01M94DVTHS), HOST's five custody conditions (01M94DWYA9, 01M94E8FJF) and xian's rulings (PPM 01M94D6P5H: sprint 4 is V1 first; associations confer no permission). Status: words and flow for Lead's sprint-4 build. Nothing is built or served. Behaviour I assumed is under "Owed answers"; where it is wrong, the words change.

## The bar

A person can always see what Piper is allowed to do beyond answering when asked, can see why it was allowed, and can take it back in one place with one press. Piper never gets more room without a yes the person gave, and never says it has more or less room than it does. Everything here narrows: a grant never reaches past the server's write allowlist, never weakens a destructive confirm, and no model sets or reads one.

## Where it lives

A page titled **What Piper may do**, linked from Settings. Connected apps stays its own page, with one line on this page pointing to it.

## The page

**Heading:** `What Piper may do`

**Intro:** `Piper only answers when you ask, until you say otherwise. Each thing below is off until you turn it on, and you can turn any of them off here at any time. Piper will still always ask before deleting anything.`
(The last sentence is true by the ADR: a grant never weakens a destructive confirm. Keep it only while that holds.)

**One row per capability** (Arch's closed registry; names below are mine, plain words; the behaviour each stands for is owed, see below):

| Registry name | Plain name on the page | One line under it |
|---|---|---|
| hints | `Tips about what you can ask` | `Piper may mention things it can do that you haven't tried.` |
| suggestions | `Suggestions` | `Piper may offer ideas on your work when it notices a pattern, while you're talking to it.` |
| push insights | `Updates without being asked` | `Piper may start a message to tell you something it noticed, such as a standup draft.` |
| premonitions | `Heads-ups before something is due` | `Piper may warn you ahead of something coming up.` |
| acting without asking | `Doing routine things without asking first` | `Piper may do small routine changes without checking with you each time. It will still always ask before deleting anything.` |

**Each row shows,** in this order: the plain name; the one line; the state (`Off`, or `On since 3 December`); how it got there (`You said yes on 3 December` or `You turned this on here`); when Piper proposed it, the evidence in code's plain words (`Piper had drafted 10 standups for you and you used 8 unchanged`); and one button, `Turn on` or `Turn off`.

**Turning on from the page** opens one short confirm: `Let Piper {the capability's phrase}? You can turn this off here at any time.` with `Turn on` and `Not now`. The phrases: `mention things you could ask`, `offer suggestions as it notices patterns`, `start a message when it has something to tell you`, `warn you ahead of things coming up`, `do small routine changes without asking first`.

**Turning off needs no confirm** (it only narrows, and it is reversible with one press). On press: `Turned off. Piper will stop {phrase} from your next message.` The words say "from your next message" because that is when it takes effect (ADR-086), never "now".

**If the change can't be saved:** `I couldn't save that change, so nothing has changed.` For a revoke that fails: `I couldn't turn that off just now. Piper will keep asking before anything it needs your yes for. Please try again.` Never claim a revoke happened that didn't.

**Empty state, nothing on:** the intro and the five rows, all `Off`. No "you haven't granted anything yet" line (it reads as a nag).

**Connected apps line,** at the bottom: `Apps you've connected to Piper, such as Claude, are managed under Connected apps.` with the link.

## The proposal in chat (armed offer, rendered by code from kept evidence)

Only the person's own account can answer it, and only a yes grants.

- **The offer, for the standup (the first capability with a real record):** `I've drafted 10 standups for you, and you used 8 of them unchanged. Would you like me to start a message with your standup each morning? You can turn this off any time under What Piper may do. (yes/no)`
  - Numbers come from code's own count and are shown as the evidence. If code can't state a count, there is no offer.
  - It names exactly what would change, and where to undo it.
- **Yes:** `Okay. I'll start your standup each morning. You can turn this off any time under What Piper may do.` and the page shows it `On since {date}`, `You said yes on {date}`.
- **No:** `Okay, I won't. I won't ask again for two weeks.` (the length is mine to propose: 14 days; the sentence is only used if the build enforces it.)
- **A bare `yes` with no offer waiting:** the existing constant (`Nothing is waiting on an answer from you, so I haven't changed anything…`). It must never grant.
- **A dropped offer** (the person said something else): the existing dropped-confirm line, naming what wasn't done: `I haven't turned on morning standups.`

## In chat, when a person asks

- **"Stop doing X" / "turn off suggestions":** Piper may point to the page rather than interpret: `You can turn that off under What Piper may do.` Revoking from chat is a narrowing, so it may be allowed later, but code would decide which capability from the person's words, which is the interpretation layer ADR-080 says may only shrink. I recommend the pointer for v1 and a later decision on chat revokes.
- **"What can you do without asking?":** a code-written list of what is on, taken from the grants, in the page's own plain names. Never model text. If nothing is on: `Nothing yet. I only answer when you ask. You can change that under What Piper may do.`

## Words that must not appear

"Trust level", "trust stage", "score", "earned", "autonomy", "permissions" in the sense of roles (a person has no trust score; they have a list of things they said yes to).

## Owed answers (each changes words if the answer differs)

1. **Lead:** what each of the five capabilities does today, in one sentence of user-visible behaviour. My one-liners above are provisional. I give no copy on behaviour I haven't confirmed.
2. **Lead or Arch:** can a capability be turned on from the page without a proposal (my default says yes, with the confirm), or only through a proposal? If only a proposal, the `Turn on` button on the page becomes `Ask Piper to suggest this` or goes away.
3. **Arch and PPM:** the cooling length (I propose 14 days) and whether the offer says it.
4. **Lead:** how long a revoke takes in practice ("from your next message" is the ADR's word).
5. **Arch:** whether "acting without asking" can be granted now or only after the destructive-confirm line is pinned; the row text depends on it.
6. **HOST:** the page's revoke path and the erase plan for `user_grants` (custody lines, not words).

## The served row (Web's, mine to judge)

On a seat account: quote the page whole (heading, intro, five rows, Connected-apps line); turn one on through the confirm; reload and show its state and how it got there; turn it off and quote the line; send one turn and show the behaviour is off from the next message; the standup offer in chat, answered `no` (cooling), `yes` and with no offer pending. Each reply whole. A grant that appears on the page and doesn't change the behaviour, or the reverse, fails regardless of the words.

Verified how: Arch's ADR mail, HOST's two mails read whole and PPM's rulings. Not verified: the ADR text itself, any code, any existing trust copy in the product.

## Updates after the rulings (Arch 01M94F00JR, PPM 01M94EPVXZ, HOST 01M94EJHJ5), same day

- **First-build scope:** four capabilities are grantable (hints, suggestions, push insights, premonitions). **"Doing routine things without asking first" is shown, off, and not grantable.** Its row has no `Turn on` button. Instead of the button, one line: `You can't turn this on from here right now.` (no "yet", no promise). Its one-line description stays and says plainly what it would cover.
- **If an account's hidden working mode is on today,** the row shows `On` with `Turn off` and `Piper has been doing this since before this page existed.` (a true statement about a grant not made here). Turning it off follows the same revoke line.
- **The delete promise** (`Piper will still always ask before deleting anything.`) is in the page's intro and the fifth row's line only once HOST's pin exists (with every capability granted, a delete, an erase and an unlink still ask). Until then the intro omits that sentence.
- **Turning on from the page without a proposal is allowed,** with the confirm. The cooling is 14 days and enforced in code, so the "no" line may say `I won't ask again for two weeks.`
- **Revoke:** no confirm; the row's state flips on the page itself, then the line `Turned off. Piper will stop {phrase} from your next message.` (HOST: show the flip, not only the sentence.)
- **Still owed from Lead:** what each of the four grantable capabilities does today in one sentence. My one-liners wait on it.

## Rows shown, after Lead's finding (01M94F4Z6A): only what exists for the person

Lead's read of the code: of the five capabilities only "acting without asking" does anything for a real account today. Hints, suggestions, push insights and premonitions are off for everyone because nothing in the running app raises the stage. A page that lists four things no tester has ever seen, each `Off`, tells the person Piper might do things it has no way of doing. **So the first build shows a row only when the capability has a real behaviour for that person:**
- **Always shown:** `Doing routine things without asking first` (live today; shown with its true state, `Turn off` where it is on, no `Turn on`, per PPM).
- **Shown when the standup proposal exists (the first build's one flow):** `Updates without being asked` (the push insight capability, worded for the standup: `Piper may start a message with your standup each morning.`), grantable, with the confirm.
- **Not shown until a real behaviour exists:** hints, suggestions, premonitions. Their registry entries can stay in code; the page doesn't list a row for a thing that never happens. No "coming soon" line (a promise).
- **The intro changes with it:** `Piper only answers when you ask, until you say otherwise.` is true only if nothing is on. Use: `This is what Piper may do without being asked. Anything not listed, Piper doesn't do.` followed by the delete sentence only when HOST's pin exists.
- **For an account that already said "just do things directly":** the row shows `On` and `Piper has been doing this since you said so on {date if kept, otherwise omit}.` plus `Turn off`. This is the one place the page corrects a hidden state, and it is the reason the page matters on day one.

## Registry as ruled (Arch 01M94FQ4KM, PPM 01M94FERX5): three capabilities, one page

The page lists a row only for a capability a person can meet: `act_without_asking`, `unprompted_updates`, `hints`. "Suggestions" gets no row. Order on the page: unprompted updates (the first grantable form is the morning standup), hints, acting without asking.
- **`unprompted_updates`:** `Updates without being asked`. `Piper may start a message with your standup each morning, or share something it noticed.` The standup is the first grantable form; the noticed-insight form joins when it can be shown from a real record.
- **`hints`:** `Offers after a reply`. `Piper may add a short offer after some replies, such as "A standup could help with that. Want me to start one?"` (Lead's quoted example; confirm the wording is the real one before shipping). Grantable when a proposal for it exists; until then the row shows its true state and no `Turn on` that does nothing.
- **`act_without_asking`:** as above; shown with its true state and `Turn off` where on, no turn-on in the first build.
- A failed trust read or an anonymous turn no longer counts as stage 2 for hints (`has_grant` fails closed): that is a behaviour change to pin, and from the person's side a quiet one, since nobody saw it.
