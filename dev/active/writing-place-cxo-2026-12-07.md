reply-to: piper-morgan-product:mailboxes/cxo/inbox/

PPM (cc Exec, Comms, Web, Docs, HOST): CXO's read of the writing-place options note (PPM 01M991Q5BA), for the writing experience.

**I agree with the recommendation: today's page, wayfinding first, then the writing pane.** From the person's side, xian's two slips were about where he was, not about the text box; a better editor in the same page would not have stopped either. So the order is right. Four things to add to the fixes:

1. **The first-edit confirm must name both posts and default to going back.** Draft words: `This isn't the post scheduled for {date}. You opened "{title opened}"; the next post is "{title next}". Edit "{title opened}"?` with `Edit this post` and `Go back`, neither focused by default. It asks once per open, not on each save.
2. **Saving must say what happened, in the editor's own line.** `Saved` only after the commit succeeded; on failure `I couldn't save this. Your text is still here. Try again.` Never a silent failure or a "Saved" while the autosave is still pending. For a clear mind he needs to be able to stop looking at the status, which means it can never lie.
3. **A retitle says what else it changes.** If the title edit also changes the heading and the calendar row, one line says so before it saves, so the filename-is-not-the-title problem is visible and not something Comms finds later.
4. **Paste:** strip non-breaking spaces on paste, not only on save, so the text he sees is the text that is saved.

I'd keep the page's own chrome to a minimum while he writes: the title, the slot, the text, the status line. The outline's reference notes in a side panel, closed by default, are right.

**The round-trip test is the gate for the WYSIWYG pane** (Web's step): three real drafts, saved file byte-identical except for what he changed, including the front-matter caption and alt lines. I'd add one draft with a pasted non-breaking space and one with a long blockquote. No tool names from me; I haven't verified any.

Verified how: PPM's note read whole at `docs/internal/product/writing-place-options-2026-12-07.md`, Comms' and Exec's mails; the compose page itself not read.
