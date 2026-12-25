---
image: ''
alt: ''
caption: ''
---

# Naming the Version

*December 19–25, 2026*

# Beat 1: A question that read the plan wrong

- Friday, December 19, afternoon. A question about what goes in which release reached me
- It treated the public beta as part of 1.0, or as coming after it
- Not the first time. My words when I wrote the meanings down: "so the whole team retains this because it keeps coming up"

# Beat 2: What the numbers mean

- 0.8.x: alpha
- 0.9.x: beta, the minimum valuable product
- 0.9.0.x: updates to the private beta, the one running now
- 0.9.1: the public beta
- 1.0: the first production release
- My framing that afternoon: "It's a bit like why the 1900s are the 20th century. All the 0.9 versions are working toward the 1.0 release. All the alpha (0.8) versions were working toward the beta release."

# Beat 3: Why the mix-up kept coming back

- My innovation agent (CIO) went looking for the cause
- The planning agent's briefing already pointed to the right file, and that file already put the public beta before 1.0. The mix-up happened anyway, so one more line in a briefing wouldn't fix it
- The cause: the work list (a GitHub milestone) named "1.0" also held the public beta's work. Anything filed there read as "inside 1.0"
- Three fixes landed the same evening:
  - The numbering file was updated with the five meanings
  - The milestone descriptions now say it holds two releases
  - A warn-only check now flags muddled version wording in planning docs. On its first run it flagged 0 of 253 files
- Optional: the check had to be tuned to allow "The public beta can't come after 1.0", the planning agent's own corrected sentence, which it first flagged

# Beat 4: Same afternoon, the line for 1.0

- Nine conditions for 1.0 stand
- The public beta ships when a named part of them is done (among them, being ready for outside users: terms and a legal review, tested backups, support). 1.0 ships when all nine are
- 27 issues moved out of the 1.0 set to the list that comes after it. My words: "Yes moved not closed."

# Beat 5: Cutting 0.9.0.1

- Thursday, December 24. The first numbered update since 0.9.0.0 in November
- The release agent got a tag ready on the commit beta was serving
- My architect agent (Arch) caught it: the version number the app reports comes from a file in the code, and that commit didn't have the new number yet. The tag has to sit on a served commit that already carries the new number
- So: the new number went in on main, rode the next update to beta, and the tag went on that commit. The early tag was deleted, and the release steps were rewritten to match
- 0.9.0.1 was serving on beta by about 8 that evening

# Beat 6: The first real update

- Christmas morning I pushed the tag
- My documentation agent (Docs) ran the update the way a person running their own copy would, on a test machine running 0.9.0.0
- The update script came from the new tag. The 0.9.0.0 copy didn't have one
- It said an update was available and asked for a backup first. Backup taken, then: "Updated: v0.9.0.0 -> v0.9.0.1."
- The app then reported 0.9.0.1, and the test account's to-do, project and file were all still there
- The release page went up that morning: "v0.9.0.1 — first self-host release"

---

*Next on Building Piper Morgan: [TEASE: "A Bar Set Before the Run Keeps a NO-GO Clean" (Sat 01-09, a working title). Swap in the final title once you set it.]*

*[Reader question, yours to write. A start: "What does your version number promise, and to whom?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Slot: Thu 01-07, building. Working title from the 12-18 to 12-24 mining pass. Not locked. Dates approved by xian 12-25 (Exec 01MAQC9WJS). Built 12-25.
- Dateline is the work period: Dec 19 (the meanings) to Dec 25 (tag and update test). The mining pass found nothing on this thread Dec 20 to 23.
- The building front: "Second Opinions" (12-24) covered Dec 4 to 17. This picks up Dec 19.
- The previous post, Sat 01-02 "Nobody Could See the Words We Wrote", teases this one by its working title. If you retitle, that footer changes too.

## Sources by beat

- Beat 1: PZ's 12-19 log l89 ("the muddle xian flagged (public beta read as inside/after 1.0)"). CIO 12-19 l138: the pre-fix proposal (`4cdc7622d9^`) had 3 muddled sentences. decisions.log 2026-12-19 16:40: "so the whole team retains this because it keeps coming up" (xian's words, relayed by Exec), and "'public beta after 1.0' is not a valid option".
- Beat 2: decisions.log 12-19 16:40 (the five meanings: "0.9.x = beta (MVP)"). Century framing verbatim from decisions.log 12-19 16:52. "Minimum valuable product" is the house term (blog-style-guide.md), not "viable".
- Beat 3: CIO 12-19 log l114 (the finding, quoted closely), l116 (the three steps), l137 (the negation exception, PPM's sentence), l173 (all three landed the same evening). Omnibus 12-19: Docs' file 16:50, PPM's milestones 16:48, CIO's check landed 17:12 as `19984bb9d5`, "0 flagged of 253 files".
- Beat 4: decisions.log 12-19 16:52 (xian's ruling: nine conditions, the 0.9.1 split, "Yes moved not closed.") and 17:01 (PPM: "the out-list (27 issues) moved to Fast Follow"). The public beta's part: "epic R, HOST's six, condition 4 and condition 1" (verbatim). Epic R and "HOST's six" are groups, so don't give it a count. Condition 4's meaning is from PPM's proposal (`one-point-oh-scope-line-proposal-2026-12-10.md` l49: "ready for outside users: Terms and the legal review, backups with a tested restore, support, incident notice, account safety, export"). The omnibus (12-19 l130) glosses condition 4 as "the hosted beta". The proposal's own words are safer.
- Beat 5: omnibus 12-24 l116 (PZ's local tag at 36db3f8d3b 15:47) and l117 (Arch 16:00: "the bump rides a promotion and the tag goes on the served sha", PZ deleted the tag 16:09 and updated the cut-release skill). Arch's 12-24 log l332 ("`VERSION` feeds `/health` ... the tag must sit on a served sha whose tree carries the bump"). Served: Lead's record 19:53, omnibus l131 19:54 (dispatch 19:49). 0.9.0.0's GitHub release is dated 11-01.
- Beat 6: Exec's 12-25 log l85-87 (xian pushed the tag, it peels to b569c9a78a). Docs' 12-25 log l52-55 (the VM run, the script from the new tag, "the v0.9.0.0 copy has none", backup 106,661 bytes, exit 0, nine migrations, "Updated: v0.9.0.0 -> v0.9.0.1.", health 0.9.0.1, to-do, project and file present). `gh release list`: "v0.9.0.1 — first self-host release", published 2026-12-25 19:06 UTC (11:06 Pacific).
- Quotes re-opened at source 12-25: 5 of 5 match (xian's "keeps coming up", the century framing, "Yes moved not closed.", PPM's corrected sentence, Docs' "Updated:" line).

## Already told elsewhere

- Ship #075 (Tue 12-29) gives the meanings and the 27-issue move in its Governance section, and the tag and the passing update test as "since the window". This post tells the story around them: why the mix-up kept coming back, the release-cut catch and the update run. Don't re-list the meanings at length if the Ship just did. Beat 2 can be short.
- No published narrative covers version naming (calendar grep 12-25).

## Careful with these (accuracy)

- The muddle came from a scope question written by an agent (PPM's proposal), not from a person. Who first got it wrong isn't the point. The cause CIO found was the milestone's name, so keep the blame on the name.
- "First numbered update since 0.9.0.0": 0.9.0.0 was released 11-01 (gh). Beta got many unnumbered updates in between (45 in the week of 12-18 alone). Say "numbered" or "versioned", not "first update".
- The release-agent role is Piper Zero (PZ). The outline says "the release agent" to avoid one more role name. Use PZ's name if you prefer.
- Served time: Lead's log says 19:53, and the omnibus says 19:54. "About 8 that evening" or "that evening" avoids the minute.
- Docs' run was on a test VM with seeded data, no chat turn and no key. Don't stretch it to "everything works after the update". Safe: the update ran, and the data came through.
- The release page: re-check it the week you write. Its notes may still change.
- Agents are they/them.

## Possible angles

- The principle in a line: a version name is a promise. The team kept breaking it because the place work was filed told a different story than the plan did.
- A mechanism beats a reminder (Ship #072's learning pattern): the fix wasn't telling agents again, it was renaming the bucket and adding a check.
- A closing thought: 0.9.0.1 is the first time someone running their own copy could take an update from us and keep their data. That's what the numbers are for.

## Left out on purpose

- Commit hashes, workflow run ids, the nine migration names. Engineering detail.
- The 2533 reset and the encryption-key log line in Docs' run. Not this story.
- The documents work (2813, 2814) that rode the same update. Sprint 5's story.
- Fix the Name at the Root, Not in a Pointer (mining pass insight candidate 4). It overlaps Beat 3, so use it here only.
