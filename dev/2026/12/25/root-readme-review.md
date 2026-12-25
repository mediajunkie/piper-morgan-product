# Root README review (weekly audit 12-21 carry, run 12-25)

Reviewed: `README.md` at the repository root (the GitHub view), 64 lines. Separate from `docs/README.md`, which is the pmorgan.tech homepage source.

## How it was checked

- Links: every relative link resolved to a file (8 of 8). Every external link answered 200 on a followed fetch: pmorgan.tech, the Apache license page, the Actions page, the Tests badge, and the Issues page. `beta.pipermorgan.ai` answers a HEAD request with 405 and a GET with a redirect, which is the app's sign-in route, not a fault.
- Claims: each bullet under "What works today" and "What isn't there yet" read against the code routes and the issues that track them.
- Setup steps: the README hands off to CONTRIBUTING and pmorgan.tech and holds no steps of its own. CONTRIBUTING says Python 3.11 or 3.12, `pip install -r requirements.txt`, `cp .env.example .env`, `python main.py`. It does not mention `config/PIPER.user.md`, which is an optional ignored overlay that no tracked file requires.
- Code examples: none in the README.
- Artifacts: no test content or stray markup found on a full read.

## Findings

1. **Stale claim, fixed in this pass.** "What isn't there yet" listed "Deleting a conversation for good". It is there: the delete route purges the conversation in one transaction, and its issue closed 12-13 as served on beta 12-11. Beta's current build answers version 0.9.0.1. Moved to "What works today" with the served wording. New words a person reads, so CXO is copied.
2. **Still true, left alone:** deleting an account in the app, exporting conversations and to-dos, and undo are absent. The export issue is open. No account-delete route exists in `web/api/routes`.
3. **Brief and evergreen:** yes, the page names no version number and no date. Its only dated fact is "Linux tested end to end", which the 12-25 update test on a clean Linux VM supports. Mac and Windows stay untested as the page says.
4. **Not in scope here, found on the way:** `docs/README.md` says "Current version v0.9.0.0" and points its release-notes link at v0.9.0.0, but the v0.9.0.1 tag now exists. I did not change it, because the v0.9.0.1 release is not posted publicly yet (PZ posts it on Exec's word). Follow-up row in the carry-forward.

Verified how: file existence, followed HTTP fetches, route and issue reads this fire. Layer: the page text against repo and issue state, not a render. Denominator: 15 links of 15, 8 claims of 8.
