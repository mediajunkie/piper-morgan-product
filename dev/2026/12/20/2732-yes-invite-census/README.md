# Issue 2732: census of yes-invite statements in served replies

Asked for by Arch (mail 01MAA0MX5C4BSPTAH811ETMYKW) before the seam removes a
yes-invite statement from a reply with nothing armed.

- Script: `census_yes_invite.py` (reads only; run from the repository root).
- Output: `census-yes-invite-output.txt` (logger lines removed).
- File set: the same 462 files as `../2729-offer-seam-census/`.

## Result (2026-12-20)

99,335 sentences. The anchored family (sentence-initial "say yes", "just say
yes", "reply yes", "say the word", "just say the word", optionally after "and"
or "so", ending in "." or "!"): **4 distinct sentences, 27 occurrences.**

| Sentence | Count | Written by | Armed on that turn |
|---|---|---|---|
| "Say yes to confirm, or say 'never mind' and I'll leave it linked." | 24 in 2 files | code (`destructive_confirm.py`, the unlink confirm) | yes: it is the armed confirm's own second sentence, in a handler reply the seam never sees |
| "Say yes and I'll send that through." | 1 | the model (general reply, 11-06) | no: it follows 'Just to confirm — you want to complete "review prs"?' |
| "Just say the word and I'll fetch what's actually there." | 1 | the model (general reply, 11-07) | no: it follows the seam's own rewrite of an unarmed offer |
| "Just say the word and I'll run a fresh check." | 1 | the model (general reply, 11-07) | no: same |

So 3 of 4 distinct matches are unarmed model sentences, each in a reply where
the seam rewrote (or, with 2729's opener, now rewrites) an offer. 1 of 4 is an
armed, code-written confirm.

The phrase elsewhere in a sentence (not in the family): 7 distinct, 7
occurrences, all in 11-28 local floor-prompt runs, all model-written. Five
start "If you just want … , say the word and I'll …"; two end "… just say the
word." These stay outside the anchored family.

Code-written sentences in the family that the census files do not hold, found
by `git grep` over `services/`: `unarmed_offer.ARMED_QUESTION_FORM` ("Want me
to {command}? Say yes, or tell me otherwise."), written only when the seam
arms.
