"""GitHub-flavored markdown → Slack mrkdwn conversion (#1227).

Slack's ``chat.postMessage`` renders the ``text`` field as *mrkdwn*, which
differs from the GitHub-flavored markdown (GFM) the floor emits:

| concept     | GFM                | Slack mrkdwn      |
|-------------|--------------------|-------------------|
| bold        | ``**x**`` / ``__x__`` | ``*x*``          |
| italic      | ``*x*`` / ``_x_``  | ``_x_``           |
| headers     | ``# x`` … ``###### x`` | (none) → bold line |
| bullets     | ``- `` / ``* `` / ``+ `` | ``• ``         |
| links       | ``[label](url)``   | ``<url|label>``   |
| code        | `` `x` `` / ```` ```x``` ```` | same (preserved) |
| escape      | ``\\*`` (a literal star)  | ``*`` written as typed |

Issue 2886: a reply writes a person's own title through
``reminder_copy.markdown_literal``, which puts a backslash before each character
Markdown would read. Slack has no backslash escape, so each escaped character is set
aside before the other steps and written back at the end without its backslash
(``&``, ``<`` and ``>`` as the entities Slack reads them from). The title then reads
as typed on Slack too.

Without this adapter, Slack shows literal ``**`` / ``#`` clutter (PM confirmed
on a live mobile test, #1227). The converter is safe on plain text (no formatting
→ unchanged), and code spans/blocks are protected from every transform.

It is **not idempotent, and is run once per message** (issue 2886, measured): it is
called in the Slack client's two send paths and nowhere else. A second pass over
its own output would change it in two ways. Its own bold (``**x**`` → ``*x*``) and
header lines would be read as italic (``*x*`` → ``_x_``); this was so before issue
2886, though this docstring said "idempotent". And an escaped character, written
back bare by the first pass, would be read as formatting (``\\*urgent\\*`` →
``*urgent*`` → ``_urgent_``). Never run it over its own output.

**Known limit (issue 2886; Arch, CXO, PPM and HOST, 2026-12-28):** Slack has no
escape of its own, so a title wrapped in paired ``*``, ``_``, ``~`` or backticks
arrives as typed and Slack then formats it (bold, italic, strike, code). The other
way is an invisible character inside the person's own text, which was refused.
"""

from __future__ import annotations

import re

_CODE_BLOCK = re.compile(r"```.*?```", re.DOTALL)
# Issue 2886: a backtick with a backslash before it is a literal backtick, not the
# start or end of a code span.
_INLINE_CODE = re.compile(r"(?<!\\)`[^`\n]+(?<!\\)`")

# Sentinel for bold output, so the italic pass (single ``*``) can't re-match the
# ``*x*`` that bold/header passes produce. Restored to ``*`` at the very end.
_BOLD = "\x01"

# Issue 2886: a backslash before one of the characters ``markdown_literal`` escapes.
# Kept in step with it by test (the two character sets are compared).
# Issue 2896: every ASCII punctuation character, which is what Markdown treats as
# escapable. ``markdown_literal`` writes a subset; ``unwired_writes._escape_echo``
# writes nearly all of it. One step undoes both.
_ESCAPED = re.compile(r"\\([!-/:-@\[-`{-~])")
_SLACK_ENTITY = {"&": "&amp;", "<": "&lt;", ">": "&gt;"}


def markdown_to_mrkdwn(text: str) -> str:
    """Convert GitHub-flavored markdown to Slack mrkdwn. Run it once per message:
    it is not idempotent (see the module docstring)."""
    if not text:
        return text

    # 1. Protect code (blocks first, then inline) from all transforms.
    stash: list[str] = []

    def _stash(match: "re.Match[str]") -> str:
        stash.append(match.group(0))
        return f"\x00C{len(stash) - 1}\x00"

    text = _CODE_BLOCK.sub(_stash, text)
    text = _INLINE_CODE.sub(_stash, text)

    # 1b. Issue 2886: set aside each backslash-escaped character, so no step below
    #     reads it as formatting. It comes back as the character itself.
    literal: list[str] = []

    def _keep(match: "re.Match[str]") -> str:
        ch = match.group(1)
        literal.append(_SLACK_ENTITY.get(ch, ch))
        return f"\x00L{len(literal) - 1}\x00"

    text = _ESCAPED.sub(_keep, text)

    # 2. Links: [label](url) → <url|label>
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"<\2|\1>", text)

    # 3. Headers: ATX `#`..`######` line → bold line (mrkdwn has no headers).
    #    Emit the bold sentinel so the italic pass leaves it alone.
    text = re.sub(
        r"(?m)^[ \t]{0,3}#{1,6}[ \t]+(.*?)[ \t]*#*[ \t]*$",
        lambda m: f"{_BOLD}{m.group(1)}{_BOLD}",
        text,
    )

    # 4. Unordered list markers at line start: -, *, + → •  (BEFORE the bold/
    #    italic passes, so a list `*` is never confused with emphasis).
    text = re.sub(r"(?m)^([ \t]*)[-*+][ \t]+", r"\1• ", text)

    # 5. Bold: **x** / __x__ → sentinel-wrapped (restored to *x* at the end).
    text = re.sub(r"\*\*(.+?)\*\*", rf"{_BOLD}\1{_BOLD}", text)
    text = re.sub(r"__(.+?)__", rf"{_BOLD}\1{_BOLD}", text)

    # 6. Italic: remaining *x* → _x_ (no star/newline inside). _x_ already mrkdwn.
    text = re.sub(r"\*([^*\n]+?)\*", r"_\1_", text)

    # 7. Restore bold sentinels → *
    text = text.replace(_BOLD, "*")

    # 8. Restore protected code.
    for i, code in enumerate(stash):
        text = text.replace(f"\x00C{i}\x00", code)

    # 9. Issue 2886: the escaped characters, as typed.
    for i, ch in enumerate(literal):
        text = text.replace(f"\x00L{i}\x00", ch)

    return text
