# 2729: census for a new opener in the unarmed-offer seam (candidate D)

Arch's ruling 01MA9XTTWMPW5Z1RP9YK6PP17T asks for a census before the opener is built, the way 2311 and 2513 item 1 were done.

**Candidate D:** a sentence that starts with the person's wish stated in the second person and ends in "?": "you want to X?", "you'd like to X?", "you want me to X?"; bare, after "so", or after a lead of one to four words that ends in a dash, comma or colon ("To confirm —", "Just to confirm,"). A lead that begins with "if" stays out.

**Result** (`census-you-want-to-output.txt`, from `census_you_want_to.py`, read-only):
- Files scanned: 462 served-reply files under `dev/`. Questions: 3010; distinct: 1458.
- New matches that the seam does not match today: **2**, plus the sentence served on 2026-12-20 (it is in mail, not in a file under `dev/`). Open questions excluded: 0.
- All three are general-reply sentences with nothing armed, each about a write:
  1. `Just to confirm — you want to complete "review prs"?` (2026-11-06, route CONVERSATION/clarification_needed; the next turn's "no" got "Okay.")
  2. `To confirm — you want to delete the third "review prs" todo?` (2026-11-06, same route; "no" got "Okay.")
  3. `To confirm — you want to delete both "call mom" todos (the two overdue ones)?` (2026-12-20, beta `5d92eb1766`; "never mind" got the nothing-is-running line)
- Counter-cases (a match that is not an unarmed offer): 0.
- Near-misses that stay out: "If you want to clear one, tell me which?", "I can do that if you want to delete both?", and the seam's own rewrite "If you'd like me to X, just tell me directly — or Y?".

**A first form of the pattern was too loose** and is recorded in the script's comment: it matched 64 sentences, nearly all the seam's own rewrites.

**Not covered by any opener:** sentence 1 is followed by "Say yes and I'll send that through." That is a statement, not a question, so the seam does not read it.
