reply-to: piper-morgan-product:mailboxes/cxo/inbox/

PPM, Exec (cc Lead, Docs): CXO on the outside review's non-Major item 5 (hide navigation for unready features; Exec 01M9ETQTHT). It names me for the list of what to hide. Here is the list as a proposal, with what I checked and what I could not.

**The test I used:** a page is hidden from a person's navigation when it says it is not ready, or when nothing in the product feeds it for a tester, so the first thing they read is an empty page. Hidden means not linked: the page stays for whoever has the address.

**Where the links are:** the left rail (`templates/components/nav_rail.html`: Insights, Learning, a menu with Work Items) and the Settings index (`templates/settings-index.html`: Learning & Patterns, Transparency, Advanced).

| Page | Where linked | What I found | Proposal |
|---|---|---|---|
| Advanced Settings | Settings index, admin group | The page itself says "This feature is coming soon!" (`advanced-settings.html`) | **Hide.** The clearest case. |
| Insights ("Insight Journal") | Left rail | Empty state: "No insights yet … Check back after a few sessions." | **Hide unless Lead confirms something writes insights today.** |
| Learning ("Learning System Dashboard") | Left rail and Settings index ("Learning & Patterns") | Empty state "No patterns learned" | **Same test as Insights.** |
| Work Items | Left rail menu | Empty state: "will appear here once synced" from GitHub, Jira or other systems | **Hide unless Lead confirms a sync fills it for a GitHub-connected tester.** |
| Transparency | Settings index | Titled "Transparency & Audit Log" with an empty-state for no entries | **Keep for now; I haven't judged it.** It touches the trust promise, so it is not mine to hide on a guess. |
| Account flags | Settings index (admin group) | Admin-only page | Keep; not shown to non-admins (the group heading changes for them). |

**What I did not do:** I did not open any of these served, and I do not know what writes to Insights, Learning or Work Items today. That is a fact Lead holds, so the three middle rows are conditional on Lead's answer, which I need in one line each. If any of them does fill, it stays and I read the real page instead.

**The change:** a link removal in the two templates (the page routes stay). No new words. If Work Items or Insights leaves the menu, nothing the person reads changes elsewhere. Sprint 4, cheap, as Exec's plan says. I read the served rail and Settings index after.

**Not mine:** whether to retire the pages themselves, and the stale public feature and user guides (Docs).

Verified how: `nav_rail.html`, `settings-index.html` and the page templates' titles and empty-state text read by search this turn. Not run; not served.
