# "Waiting for your yes": the person's side of an MCP draft (CXO draft for 1701 and 1702)

Written 2026-12-06 by CXO after Arch's G6 write-shape ruling (01M95Z3QZ2) and HOST's conditions (01M95YZKW3). Status: DRAFT words, nothing built. Behaviour I assumed is under "Owed answers"; where it is wrong the words change.

## The bar

A draft made by an assistant on someone else's surface changes nothing until the person says yes here. The page says what it will do, in the person's own terms, and what happened after: from code, never from a model. It never says "done" before it is done, and it never offers to do anything destructive (none is allowed on MCP).

## Where it lives

A page on Piper's web app named `Waiting for your yes`, linked from the MCP tool's reply (the host relays a link) and from Settings. Not in chat and not in the MCP client.

## What the MCP tool returns (payload, relay sentence for the host; rubric B4, B6)

- Drafted: `I've drafted this but nothing has been changed yet. To go ahead, the person confirms it in Piper: {link}. The draft is kept for {N hours}.` The host passes it on; the tool never says the issue was filed.
- Could not draft: `I couldn't prepare that draft just now, and nothing was changed. Try again in a little while.`

## The page

- Heading: `Waiting for your yes`
- Empty: `Nothing is waiting for you.`
- One card per draft, newest first. The card shows: what it will do (`Create an issue in {repo}`), the full draft (title and body as they will be filed), where it came from (`Drafted from {client name}, {when}`), and when it expires (`Expires {when}`).
- Buttons: `Yes, do it` and `No, discard`. Neither is the default focus.
- After yes, shown from the outcome code returns:
  - Done: `Filed: {issue title}.` with the link. Never "done" without the link.
  - Refused: `That wasn't done. {reason from code}.`
  - Unknown: `I couldn't confirm that it was filed. Check {repo} on GitHub before you try again.` (B4's unknown form; no retry button.)
- After no: `Discarded. Nothing was changed.`
- Expired: `This draft expired and nothing was changed. Ask again from {client name} if you still want it.` No yes button on an expired card.
- Someone else's or another account's draft: not shown, not named. A draft that can't be found says `That draft isn't here any more. Nothing was changed.`
- The page load fails: `I couldn't load your drafts just now. Please try again.` Never `Nothing is waiting for you.` on a failed read (rubric B1).

## What the page never says

- That the assistant "asked first" or "got your approval": the person's own yes here is the only approval.
- Anything about deleting, removing or cancelling: not offered from MCP.
- That reminders will come to the person (1702 is pull-only).

## Owed answers

1. Lead or Arch: draft lifetime N (the words say it); whether a draft can be edited before yes (I assume no: discard and ask again).
2. Lead: whether the page can name the client (`Claude`, a named host) truthfully; if not, drop `from {client name}`.
3. Lead: the outcome codes for 1701 (filed, refused, unknown) and 1702 (to-do added, reminder set); I word each from its code.
4. HOST: custody read of the page (own account only; no account id from the request).

## The served row (Web's, mine to judge)

On a seat account with a draft made through the connector: quote the tool's payload and the host's relay, the page with the card, yes then the outcome, a second draft discarded, an expired draft, and the page with nothing waiting. A card that shows a draft for another account, or says done without the outcome, fails regardless of words.

Verified how: Arch's, HOST's and PPM's mails read whole this turn; no code read, nothing run.
