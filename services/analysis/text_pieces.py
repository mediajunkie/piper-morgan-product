"""Issue 2534 (Arch's mechanism ruling, 2026-12-05): split extracted text into pieces by
length, for reading a long file with one model call per piece.

A LENGTH rule and nothing else: a piece is at most ``PIECE_CHARS`` characters, and a split
prefers a paragraph break, then a line break, then a space, near the limit. It reads no
meaning (ADR-080). One helper, so a later chunker (the document index) reuses it.
"""

from typing import List

#: About 3,000 tokens of English.
PIECE_CHARS = 12_000
#: A break is taken only in the last part of a piece, so pieces stay near full size.
_BREAK_WINDOW = 0.25


def split_pieces(text: str, limit: int = PIECE_CHARS) -> List[str]:
    """``text`` as pieces of at most ``limit`` characters, in order, covering all of it.
    Joining the pieces gives back the text exactly."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    pieces: List[str] = []
    start, n = 0, len(text)
    while start < n:
        end = min(start + limit, n)
        if end < n:
            floor = start + int(limit * (1 - _BREAK_WINDOW))
            for mark in ("\n\n", "\n", " "):
                at = text.rfind(mark, floor, end)
                if at != -1:
                    end = at + len(mark)
                    break
        pieces.append(text[start:end])
        start = end
    return pieces
