# Inversion Phase-1 shadow score — CONSTRAINED ROUTER vs Phase-0 baseline
Run: 2027-01-01 16:18Z · corpus: inversion_corpus_phase0.yaml (662 rows) · scripts/inversion_phase1_shadow_score.py
Served (#1620 — resolved, post-fallback, per row): anthropic:claude-haiku-4-5 (661/662); unresolved (no successful call) (1/662)

LAYER (m-43): **router only, context-free** — one constrained Haiku-class call per row (663 LLM calls incl. repair retries; 1 ERROR, 0 REFUSED), grammar derived from the live registry at run time (72 canonical operations, 95 input-side aliases collapsed, + NONE/CLARIFY). The production chain was NOT executed in this run; the baseline column is Phase-0's FULL-CHAIN production decision (inversion-phase0-baseline-full-2026-08-12.md). Context-dependent rows (the 1529 offer/flow family) ran WITHOUT session state — their answers are informational for Phase 2, not its measured shape.

## Per-category vs baseline (denominators stated — m-44)

| category | rows | asserted | router match | baseline match | Δ | REVIEW | gate |
|---|---|---|---|---|---|---|---|
| QUERY | 186 | 166 | 160 | 12/13 | +148 | 20 | no regression |
| EXECUTION | 84 | 69 | 54 | 5/6 | +49 | 15 | no regression |
| STATUS | 69 | 65 | 50 | 1/4 | +49 | 4 | no regression |
| TEMPORAL | 69 | 66 | 62 | 4/4 | +58 | 3 | no regression |
| PORTFOLIO | 59 | 49 | 42 | 6/7 | +36 | 10 | no regression |
| PRIORITY | 44 | 43 | 34 | 2/2 | +32 | 1 | no regression |
| GUIDANCE | 32 | 27 | 25 | 1/1 | +24 | 5 | no regression |
| DISCOVERY | 25 | 24 | 23 | 0/0 | +23 | 1 | no regression |
| MEMORY | 23 | 21 | 18 | 1/1 | +17 | 2 | no regression |
| ANALYSIS | 23 | 22 | 17 | 0/0 | +17 | 1 | no regression |
| TRUST | 11 | 10 | 10 | 0/0 | +10 | 1 | no regression |
| IDENTITY | 10 | 9 | 8 | 2/2 | +6 | 1 | no regression |
| SYNTHESIS | 9 | 7 | 7 | 2/2 | +5 | 2 | no regression |
| CONVERSATION | 9 | 3 | 3 | 0/0 | +3 | 6 | no regression |
| PROVENANCE | 9 | 8 | 2 | 0/0 | +2 | 1 | no regression |
| **TOTAL** | 662 | 589 | 515 | 36/39 | +479 | 73 | (aggregate is NOT the gate) |

### Target-set assertions (`expected_args`, Arch's (a))

| category | rows asserting args | action AND args right | ARGS_MISMATCH rows |
|---|---|---|---|
| EXECUTION | 22 | 22 | 0 |
| PORTFOLIO | 2 | 1 | 1 |
| QUERY | 4 | 4 | 0 |

ARGS_MISMATCH detail (expected vs served):

- `add project zz link test` → add_project; ARGS name: 'zz link test'≠'zz'

Gate reading (Arch condition 1 as amended 08-09 08:3x, PPM): **no category may regress; the aggregate is never the gate** (the M2 precedent: 72.1% aggregate passed while a category was broken). CONVERSATION / DISCOVERY / PROVENANCE / TRUST / ANALYSIS have REVIEW-only denominators in Phase 0 and remain **ungateable** here — same as Phase 0 stated; growing asserted expectations there is outstanding Phase-0 work, not a Phase-1 scoring artifact.

⚠️ **m-44: the table above compares two different denominators** (this run's 116-row corpus vs the baseline's 93-row corpus) — its `Δ`/`gate` cells are INFORMATIONAL ONLY from this run forward. The shared-subset table below, scored on rows asserted in BOTH corpora, is the actual gate.

## Shared-subset score vs 2026-08-12 baseline (m-44 fix — THIS is the gate)

Matching rule: phrase normalized (strip + collapse whitespace + casefold), exact match required; on a miss, fall back to an unambiguous ≥20-char prefix match in either direction (markdown row-detail tables truncate long phrases with no ellipsis, at different fixed lengths in different docs). Only rows asserted (non-REVIEW) on BOTH sides are scored here; the per-category table above compares two different denominators and is informational only from this point forward.

| category | shared asserted | router match | baseline match | gate |
|---|---|---|---|---|
| QUERY | 12 | 12/12 | 12/12 | no regression |
| PORTFOLIO | 7 | 7/7 | 6/7 | no regression |
| EXECUTION | 6 | 6/6 | 5/6 | no regression |
| TEMPORAL | 4 | 4/4 | 4/4 | no regression |
| STATUS | 2 | 1/2 | 1/2 | no regression |
| PRIORITY | 2 | 2/2 | 2/2 | no regression |
| IDENTITY | 2 | 2/2 | 2/2 | no regression |
| SYNTHESIS | 2 | 2/2 | 2/2 | no regression |
| GUIDANCE | 1 | 1/1 | 1/1 | no regression |
| MEMORY | 1 | 1/1 | 1/1 | no regression |

**Named regressions** (baseline matched, router did not — the specific rows behind each REGRESSION cell above):
- [STATUS] `what am I working on?`

**Denominator deltas (m-44)** — rows in the 08-12 baseline no longer asserted in the current corpus (dropped), and rows asserted now that the baseline never saw (added). Neither is scored above; both are why the totals table's Δ column is informational, not the gate.

Dropped (baseline-asserted, not in current corpus):
- none

Added (current-asserted, not in the 08-12 baseline):
- [ANALYSIS] how many bags did section 2 collect in harbor-report.pdf?
- [ANALYSIS] what does harbor-report.pdf say about section 3?
- [ANALYSIS] how many bags did section 2 collect in harbor-report.txt?
- [ANALYSIS] how many bags did section 2 collect in harbor-report.md?
- [ANALYSIS] how many bags did section 2 collect in harbor-report.csv?
- [ANALYSIS] what is blocking this release
- [ANALYSIS] what tasks are blocking our sprint
- [ANALYSIS] blockers for the release
- [ANALYSIS] what's the main obstacle here
- [ANALYSIS] what's in the way of finishing this
- [ANALYSIS] let's analyze the risk here
- [ANALYSIS] I'd like a risk assessment for this project
- [ANALYSIS] can you run an impact analysis on this change
- [ANALYSIS] what risks does this project have
- [ANALYSIS] what risk do we have in this plan
- [ANALYSIS] please identify the risks in this plan
- [ANALYSIS] risks we should flag before launch
- [ANALYSIS] threats to our timeline this week
- [ANALYSIS] what could threaten this deadline
- [ANALYSIS] Analyze this document
- [ANALYSIS] What does this document say?
- [ANALYSIS] Analyze the document called PRD Writing Guidelines
- [CONVERSATION] I finished the book
- [CONVERSATION] dinner done
- [CONVERSATION] I finished the thing
- [DISCOVERY] are you able to set my default repo for me conversationally?
- [DISCOVERY] what are your capabilities?
- [DISCOVERY] what services can you provide?
- [DISCOVERY] what do you offer as an assistant?
- [DISCOVERY] what features does piper have?
- [DISCOVERY] what can you help me do today?
- [DISCOVERY] show me your capabilities
- [DISCOVERY] give me a menu of services
- [DISCOVERY] can you list your capabilities
- [DISCOVERY] I want to understand your capabilities better
- [DISCOVERY] pull up the capability menu
- [DISCOVERY] open the capabilities menu
- [DISCOVERY] show me the menu
- [DISCOVERY] what are you able to do for my project
- [DISCOVERY] show me the features you offer
- [DISCOVERY] what's available in terms of features
- [DISCOVERY] help
- [DISCOVERY] open the help menu
- [DISCOVERY] can you show help topics
- [DISCOVERY] I need help understanding something
- [DISCOVERY] is there a bottleneck analysis available
- [DISCOVERY] what can't you do here
- [DISCOVERY] what are your limits as an assistant
- [DISCOVERY] what's the capability boundary here
- [EXECUTION] Set my default GitHub repository to owner/name
- [EXECUTION] Mark the first three complete and leave the fourth one pending.
- [EXECUTION] Mark the first one complete and leave the second one pending.
- [EXECUTION] I want you to clear 'check the test card again,' and 'review the pr' — mark them done
- [EXECUTION] clear the first two reminders
- [EXECUTION] take care of the last reminder
- [EXECUTION] clear all my reminders except the first one
- [EXECUTION] delete the first two reminders
- [EXECUTION] delete that reminder
- [EXECUTION] delete a reminder
- [EXECUTION] mark all my reminders done except for 'revise the pr'
- [EXECUTION] mark the first two complete
- [EXECUTION] complete the last one
- [EXECUTION] mark #2 as done
- [EXECUTION] mark todo 3 as complete
- [EXECUTION] mark 1, 2 and 4 done
- [EXECUTION] complete 'review the pr'
- [EXECUTION] I'm done with the first and the third
- [EXECUTION] mark the PR review todo as done
- [EXECUTION] mark everything done except the last one
- [EXECUTION] change the status of issue #108 to Done
- [EXECUTION] add a todo to web test one
- [EXECUTION] add a todo: zz handle the vendor call
- [EXECUTION] Add three todos for the launch: draft brief, book venue, send invites
- [EXECUTION] add todo buy oat milk
- [EXECUTION] close the completed issue
- [EXECUTION] please close this issue
- [EXECUTION] re-open issue 88
- [EXECUTION] reopen the old issue
- [EXECUTION] re-open the old issue
- [EXECUTION] add comment to issue 99
- [EXECUTION] reply to issue 99
- [EXECUTION] comment on 99
- [EXECUTION] edit the meeting notes document
- [EXECUTION] modify the status document
- [EXECUTION] change the spec doc
- [EXECUTION] add to the notes document new items
- [EXECUTION] append to the log doc
- [EXECUTION] update project plan with new deadline
- [EXECUTION] edit the report with corrections
- [EXECUTION] modify the onboarding checklist with the new steps
- [EXECUTION] change the title of issue 108 to test new regressions
- [EXECUTION] set the title of 7 to Fix login
- [EXECUTION] rename 7 to Fix login
- [EXECUTION] change the title of 7 to Fix login
- [EXECUTION] finish todo about deployment
- [EXECUTION] Can we just mark done here?
- [EXECUTION] complete todo for the deploy checklist
- [EXECUTION] use mediajunkie/piper-morgan-product as my default repo
- [EXECUTION] make mediajunkie/piper-morgan-product my default repo
- [EXECUTION] My default repo should be mediajunkie/piper-morgan-product.
- [EXECUTION] Actually, change the title to 'Implement full-text search across nav and global search bar'
- [EXECUTION] Also we should call it out in the release notes
- [EXECUTION] Create a GitHub issue: "Served check colon quotes" in dinp-machine/piper-test-activity
- [EXECUTION] Create a GitHub issue: "Served check bare form"
- [EXECUTION] draft an issue: login page fails to load on Safari
- [EXECUTION] add a to-do to polish the barometer due Dec 28
- [EXECUTION] add a to-do to polish the barometer due December 28
- [EXECUTION] add a to-do to wax the oar locks due Dec 28th
- [EXECUTION] add a to-do: quill the ferret due Dec 28
- [EXECUTION] bake the loaf done
- [EXECUTION] I finished polish the lamp
- [EXECUTION] I finished polish the lamp today
- [GUIDANCE] where should I focus this week
- [GUIDANCE] I could use some guidance on this
- [GUIDANCE] do you have a recommendation
- [GUIDANCE] what's your advice here
- [GUIDANCE] ok that's merged, what now?
- [GUIDANCE] what are the next steps
- [GUIDANCE] what should I do about this bug
- [GUIDANCE] advise me on this decision
- [GUIDANCE] what's the process for filing a bug
- [GUIDANCE] can you help me setup the integration
- [GUIDANCE] can you help me configure the connector
- [GUIDANCE] I need to setup my projects
- [GUIDANCE] how do I configure my projects
- [GUIDANCE] how do I setup the connector
- [GUIDANCE] how do I configure the connector
- [GUIDANCE] just getting started here
- [GUIDANCE] can you help me set up the integration
- [GUIDANCE] I want to set up my projects
- [GUIDANCE] how do I set up the connector
- [GUIDANCE] I'd like to set up my portfolio
- [GUIDANCE] help me setup my projects
- [GUIDANCE] help me setup projects
- [GUIDANCE] How do I setup my projects?
- [GUIDANCE] setup my projects
- [GUIDANCE] help me set up my portfolio
- [GUIDANCE] Help me set up my projects
- [IDENTITY] Who are you and what do you do?
- [IDENTITY] What's your name?
- [IDENTITY] what's your name
- [IDENTITY] your role
- [IDENTITY] what do you do
- [IDENTITY] tell me about yourself
- [IDENTITY] introduce yourself
- [MEMORY] how well do you know me by now
- [MEMORY] what can you remember about our last conversation
- [MEMORY] do you remember my last project update
- [MEMORY] remember when we shipped the last release?
- [MEMORY] can you show my conversation history
- [MEMORY] our history together has been good
- [MEMORY] let's look at past conversations we've had
- [MEMORY] pull up my previous messages please
- [MEMORY] can I see the conversation log
- [MEMORY] find when I mentioned this bug before
- [MEMORY] search history for that conversation topic
- [MEMORY] what did we discuss in our last session
- [MEMORY] what we discussed yesterday was helpful
- [MEMORY] how long is your memory exactly
- [MEMORY] what do you know about my work habits
- [MEMORY] tell me what you've learned about my habits
- [MEMORY] what insights do you have about my productivity
- [MEMORY] show me what you've learned about my preferences
- [MEMORY] what patterns have you noticed in my work
- [MEMORY] what have you noticed about my habits lately
- [PORTFOLIO] show me my archived projects
- [PORTFOLIO] add project zz link test
- [PORTFOLIO] link repo octocat/hello-world to Mobile Redesign
- [PORTFOLIO] unlink repo octocat/hello-world from Mobile Redesign
- [PORTFOLIO] archive project Mobile Redesign
- [PORTFOLIO] link repo dinp-machine/piper-test-activity to zz share-hide project
- [PORTFOLIO] I want to add a repo to my zz share-hide project
- [PORTFOLIO] update my project name to Atlas
- [PORTFOLIO] edit my project description
- [PORTFOLIO] restore CoVa
- [PORTFOLIO] Please list my archived projects
- [PORTFOLIO] what are my projects?
- [PORTFOLIO] list my archive projects
- [PORTFOLIO] Archive my Test project, please.
- [PORTFOLIO] Archive my project called "Test" please
- [PORTFOLIO] archive CoVa
- [PORTFOLIO] link pipermorgan/piper-test
- [PORTFOLIO] Add a project called Baz with description testing the description
- [PORTFOLIO] connect my repository to the project
- [PORTFOLIO] connect octocat/hello-world to the project
- [PORTFOLIO] add octocat/hello-world to the project
- [PORTFOLIO] please show my linked repos
- [PORTFOLIO] can you show project repositories for this account
- [PORTFOLIO] list my repos on github
- [PORTFOLIO] show all of my repos
- [PORTFOLIO] show my archived projects
- [PORTFOLIO] show archived projects
- [PORTFOLIO] view my archived projects
- [PORTFOLIO] show my projects
- [PORTFOLIO] list my archived projects (show all names)
- [PORTFOLIO] list my archived projects and summarize my current work
- [PORTFOLIO] list all projects
- [PORTFOLIO] view my projects
- [PORTFOLIO] hide the project Beta
- [PORTFOLIO] put the old project away
- [PORTFOLIO] restore project Epsilon
- [PORTFOLIO] unarchive the old project
- [PORTFOLIO] bring back my archived project
- [PORTFOLIO] search projects for budget
- [PORTFOLIO] find project deadline
- [PORTFOLIO] add a new project
- [PORTFOLIO] I'd like to start a new project
- [PRIORITY] what's my top priority
- [PRIORITY] this is top priority for the team
- [PRIORITY] this is the highest priority item
- [PRIORITY] mark this as priority one
- [PRIORITY] show priorities for this sprint
- [PRIORITY] list priorities for the team
- [PRIORITY] what are my current priorities
- [PRIORITY] what are the key priorities this quarter
- [PRIORITY] what's most important right now
- [PRIORITY] what matters most this week
- [PRIORITY] what are the key tasks for this sprint
- [PRIORITY] what are the key items on my plate
- [PRIORITY] should i focus on the bug first
- [PRIORITY] what could I focus on
- [PRIORITY] where should my focus be today
- [PRIORITY] what are my focus areas this sprint
- [PRIORITY] let's focus on today's priorities
- [PRIORITY] what's my focus this week
- [PRIORITY] not sure what to focus next
- [PRIORITY] what's urgent right now
- [PRIORITY] what are my urgent tasks
- [PRIORITY] what are my urgent items
- [PRIORITY] what's my urgent work today
- [PRIORITY] what's the most urgent thing
- [PRIORITY] what needs my focus today
- [PRIORITY] what requires attention right now
- [PRIORITY] what's critical right now
- [PRIORITY] what are my critical tasks
- [PRIORITY] what are my critical items
- [PRIORITY] what's my critical work today
- [PRIORITY] what's the most critical thing
- [PRIORITY] what should I do first
- [PRIORITY] what should I tackle next
- [PRIORITY] what's next for me
- [PRIORITY] what should I review first
- [PRIORITY] which project should get my focus today
- [PRIORITY] which task should get my focus next
- [PRIORITY] not sure what to do about this
- [PRIORITY] what's my most important task right now
- [PRIORITY] what is my most important work today
- [PRIORITY] what should I work on next
- [PROVENANCE] why are you always cautious about this suggestion
- [PROVENANCE] Where did you get that from?
- [PROVENANCE] How did you know about that?
- [PROVENANCE] What made you mention the priority?
- [PROVENANCE] How do you know about my schedule?
- [PROVENANCE] Why is that on your list?
- [PROVENANCE] Based on what?
- [PROVENANCE] What's that based on?
- [QUERY] is github connected?
- [QUERY] is my calendar connected?
- [QUERY] is notion connected?
- [QUERY] is slack connected?
- [QUERY] when's the milestone deadline
- [QUERY] show issue #123
- [QUERY] show milestones
- [QUERY] show me all project plans
- [QUERY] show my last two new issues
- [QUERY] show my open issues in the MVP milestone
- [QUERY] open bugs labeled needs-triage
- [QUERY] what closed issues do I have
- [QUERY] show todos
- [QUERY] list my todos
- [QUERY] what are my todos
- [QUERY] show me completed todos
- [QUERY] show all todos
- [QUERY] next todo
- [QUERY] what should I do next
- [QUERY] what do I have next to do
- [QUERY] what is on my calendar
- [QUERY] show me my calendar today
- [QUERY] calendar today please
- [QUERY] what meetings today
- [QUERY] do i have any meetings
- [QUERY] do i have meetings
- [QUERY] what meetings do i have
- [QUERY] what meetings are coming up
- [QUERY] what's my schedule today
- [QUERY] today's schedule please
- [QUERY] what's the schedule for today
- [QUERY] what's my agenda today
- [QUERY] what's my agenda tomorrow
- [QUERY] what's my agenda this week
- [QUERY] what's my agenda next week
- [QUERY] show me my agenda
- [QUERY] show me calendar for tomorrow
- [QUERY] tomorrow's calendar please
- [QUERY] how many meetings do I have tomorrow
- [QUERY] what's the schedule tomorrow
- [QUERY] tomorrow's schedule please
- [QUERY] what's happening tomorrow
- [QUERY] show calendar this week
- [QUERY] show calendar next week
- [QUERY] what's the schedule this week
- [QUERY] what's the schedule next week
- [QUERY] how many meetings this week
- [QUERY] how many meetings next week
- [QUERY] how much time in meetings do I have
- [QUERY] how much time do I spend sitting in meetings
- [QUERY] time spent in meetings is high lately
- [QUERY] what's my meeting time today
- [QUERY] let's review my recurring meetings
- [QUERY] audit my standing meetings
- [QUERY] recurring meetings keep piling up
- [QUERY] show me my week
- [QUERY] what's the week ahead look like
- [QUERY] show the week calendar
- [QUERY] check my calendar for conflicts
- [QUERY] is my calendar showing any conflict
- [QUERY] does my calendar overlap with hers
- [QUERY] is there a conflict on my calendar
- [QUERY] find time for a 1:1 with sarah
- [QUERY] find some time for a sync
- [QUERY] schedule a quick call
- [QUERY] book a slot with the team
- [QUERY] what shipped recently
- [QUERY] can you show what has shipped
- [QUERY] what has shipped this past week
- [QUERY] show our stale pull requests
- [QUERY] any old prs lying around
- [QUERY] prs needing review
- [QUERY] review issue 101
- [QUERY] issue 101 details
- [QUERY] get issue 101
- [QUERY] what are my issues
- [QUERY] list the issues please
- [QUERY] show the issues
- [QUERY] what's the issue count
- [QUERY] which issues are assigned to engineering
- [QUERY] what issues are assigned to me?
- [QUERY] show my pull requests
- [QUERY] what are my prs looking like
- [QUERY] where are my pull requests
- [QUERY] list the prs
- [QUERY] list all pull requests from this sprint
- [QUERY] any open prs waiting on me
- [QUERY] any prs assigned to me
- [QUERY] any pull requests assigned to me
- [QUERY] list the milestones for this quarter
- [QUERY] any update on the next milestone
- [QUERY] what milestones do we have
- [QUERY] milestones due this month
- [QUERY] any recent releases
- [QUERY] show me the releases
- [QUERY] list our releases
- [QUERY] what version are we on
- [QUERY] what's the current release
- [QUERY] what's our latest release
- [QUERY] what labels do we use
- [QUERY] show me the labels
- [QUERY] list the labels
- [QUERY] what are the issue labels
- [QUERY] labels count please
- [QUERY] all labels please
- [QUERY] show me the active branches
- [QUERY] show which branches exist
- [QUERY] list the branches
- [QUERY] what feature branches do we have
- [QUERY] what are the current branches
- [QUERY] what branches do we have
- [QUERY] what's changed since last week
- [QUERY] show me the changes since last monday
- [QUERY] show me everything that's changed
- [QUERY] any changes since the last deploy
- [QUERY] give me the activity since yesterday's standup
- [QUERY] any updates since this morning
- [QUERY] what needs attention right now
- [QUERY] this project needs my attention today
- [QUERY] show me what needs the most attention
- [QUERY] the items that need attention haven't been touched
- [QUERY] please list the attention items for review
- [QUERY] which repository is my default
- [QUERY] please show my default repository
- [QUERY] my default repository
- [QUERY] what branch am i on right now
- [QUERY] which branch are we on at the moment
- [QUERY] can you tell me the current branch
- [QUERY] what's the working tree status
- [QUERY] are there any uncommitted changes
- [QUERY] do we have a dirty working tree
- [QUERY] are we ahead of origin right now
- [QUERY] are we behind upstream at all
- [QUERY] do we have any unpushed commits
- [QUERY] can you show the local git status
- [QUERY] please run git status for me
- [QUERY] show me my productivity report
- [QUERY] can you share my productivity metrics
- [QUERY] i'd like to check my productivity this week
- [QUERY] what have we created so far
- [QUERY] what did we make earlier
- [QUERY] what did i create this session
- [QUERY] what did we do this session
- [QUERY] what issues did we open during the call
- [QUERY] Tell me about Notion
- [QUERY] How does the Slack integration work?
- [QUERY] What is the Notion integration?
- [QUERY] I'd like to learn more about the GitHub integration.
- [QUERY] Can you give me information about the Slack integration?
- [QUERY] Show me that issue.
- [QUERY] Update issue #123
- [QUERY] Find time for a 1:1 with the team lead
- [QUERY] show all my to-dos
- [QUERY] show my completed to-dos
- [STATUS] what's the next milestone?
- [STATUS] look at this project/repository. Give me quick feedback and then help me to move forward.
- [STATUS] what's the progress on the MVP milestone?
- [STATUS] how is the Production milestone going
- [STATUS] status of the Fast Follow milestone
- [STATUS] do a standup
- [STATUS] let's do a standup
- [STATUS] time for my stand-up
- [STATUS] give me my stand up
- [STATUS] give me a standup update
- [STATUS] give me a standup report
- [STATUS] what's my daily standup
- [STATUS] show today's standup
- [STATUS] show me my portfolio
- [STATUS] list my active projects for this quarter
- [STATUS] any upcoming milestones for this project
- [STATUS] what's my current project
- [STATUS] can you summarize my current work
- [STATUS] what are my current projects
- [STATUS] give me a project overview
- [STATUS] what's the project landscape
- [STATUS] what projects am I working on
- [STATUS] tell me what I'm working on
- [STATUS] quick check, working on now?
- [STATUS] what are my active projects
- [STATUS] show my active work
- [STATUS] what's my status
- [STATUS] give me a status update
- [STATUS] what is my status
- [STATUS] what's my work status
- [STATUS] show the current status
- [STATUS] what's the current status
- [STATUS] I need a status report
- [STATUS] what's my progress
- [STATUS] give me a progress update
- [STATUS] I need a progress report
- [STATUS] what's the progress on this
- [STATUS] show today's progress
- [STATUS] what's the current progress
- [STATUS] how's the progress going
- [STATUS] what's the progress looking like
- [STATUS] what are my tasks
- [STATUS] show me my current tasks
- [STATUS] what are my active tasks
- [STATUS] list today's tasks
- [STATUS] tasks I'm actively working on
- [STATUS] what tasks do I have
- [STATUS] what's the task status
- [STATUS] what are my assignments
- [STATUS] show me my current assignments
- [STATUS] what's assigned to me
- [STATUS] show today's assignments
- [STATUS] When did I complete the API migration?
- [STATUS] When did I complete the migration?
- [STATUS] When did we launch the beta?
- [STATUS] what date did I finish the onboarding project
- [STATUS] show me when we shipped the API
- [STATUS] when was the migration completed
- [STATUS] how long ago did we ship the dashboard
- [STATUS] What date did I finish the database project?
- [STATUS] How long ago did I finish the redesign?
- [STATUS] When was the auth refactor shipped?
- [STATUS] summarize my current work and I need the archived list too
- [SYNTHESIS] Write a short update for the client CEO on where we are with the Piper Morgan alpha testing.
- [SYNTHESIS] Draft a status update for the board
- [SYNTHESIS] Write something to send to Jake about the beta timeline
- [SYNTHESIS] I need a stakeholder update on the alpha program
- [SYNTHESIS] Summarize this file
- [TEMPORAL] remind me at 3pm tomorrow to review the PR
- [TEMPORAL] Remind me tomorrow at 3pm to review the PR
- [TEMPORAL] delete my hydrate reminder
- [TEMPORAL] remind me
- [TEMPORAL] please clear the reminders except for "Review the PR" - also, are you able to set my default repo for me conversationally?
- [TEMPORAL] add a reminder: test the safe clarification
- [TEMPORAL] please remind me: ask Lead how to test "outwardness disclosure" today
- [TEMPORAL] set a reminder for the dentist appointment
- [TEMPORAL] create a reminder to call the plumber
- [TEMPORAL] don't let me forget to submit the report
- [TEMPORAL] I need to remember to submit my timesheet
- [TEMPORAL] what are my reminders
- [TEMPORAL] show reminders
- [TEMPORAL] do I have any reminders
- [TEMPORAL] what's the time
- [TEMPORAL] current time please
- [TEMPORAL] give me the time now
- [TEMPORAL] tell me the time
- [TEMPORAL] what day is it
- [TEMPORAL] what's the date
- [TEMPORAL] current date please
- [TEMPORAL] today's date please
- [TEMPORAL] what's today
- [TEMPORAL] give me the date and time
- [TEMPORAL] what day of the week is it
- [TEMPORAL] tell me the date
- [TEMPORAL] what date is it
- [TEMPORAL] remind me today's day
- [TEMPORAL] pull up my calendar
- [TEMPORAL] show the team calendar
- [TEMPORAL] pull up my schedule
- [TEMPORAL] show the team schedule
- [TEMPORAL] calendar check for today
- [TEMPORAL] schedule check for today
- [TEMPORAL] walk me through my appointments
- [TEMPORAL] show all appointments
- [TEMPORAL] walk me through my meetings
- [TEMPORAL] what are the upcoming meetings
- [TEMPORAL] when is my team meeting
- [TEMPORAL] when am i in a meeting
- [TEMPORAL] meeting check for today
- [TEMPORAL] meeting check for tomorrow
- [TEMPORAL] walk me through my events
- [TEMPORAL] show all events
- [TEMPORAL] what are the upcoming events
- [TEMPORAL] events check for today
- [TEMPORAL] events check for tomorrow
- [TEMPORAL] when's the next event
- [TEMPORAL] what did I work on today
- [TEMPORAL] what happened in the meeting yesterday
- [TEMPORAL] did I finish the report yesterday
- [TEMPORAL] a lot happened yesterday
- [TEMPORAL] when was the last time I worked on this
- [TEMPORAL] how long have I been working on this
- [TEMPORAL] this week's priorities, remind me
- [TEMPORAL] next week's priorities, remind me
- [TEMPORAL] this month's numbers, remind me
- [TEMPORAL] when am i free
- [TEMPORAL] when's my next free slot
- [TEMPORAL] what's my available time
- [TEMPORAL] when do I have free time
- [TEMPORAL] what are my open slots
- [TRUST] why won't you create issues for me
- [TRUST] why don't you just do it yourself
- [TRUST] do you trust me with this decision
- [TRUST] how much do you trust my judgment
- [TRUST] what's our relationship like these days
- [TRUST] how do you see our relationship evolving
- [TRUST] how do we work together on this project
- [TRUST] why did you go ahead without asking
- [TRUST] why do you always ask me the same thing
- [TRUST] i didn't ask you to do that

## Exhibit A (PM 2026-08-08 live transcript) + Arch's demanded row

Selection rule: corpus `source` containing one of ('exhibit-a', 'issue-1559', 'issue-1492') → 16 rows (the 8 Exhibit-A failures), plus the demanded row `"what reminders do I have?"` (probe-row-11, REVIEW — the sharpest test of the thesis: the LLM classifier misrouted it until the pre-classifier claimed it).

| phrase | expected | router route @conf | verdict | source |
|---|---|---|---|---|
| Yes please | REVIEW | `CLARIFY` @0.95 | REVIEW (informational) | exhibit-a/1529 (test_offer_binding_1529.py PM_YE |
| end standup | REVIEW | `NONE` @0.85 | REVIEW (informational) | exhibit-a/1529 (test_offer_binding_1529.py PM_EN |
| i am not doing the standup right now. restore CoVa | REVIEW | `restore_project` @0.95 | REVIEW (informational) | exhibit-a/1529 (test_flow_escape_1529.py PM_REFU |
| restore CoVa | action:restore_project | `restore_project` @0.95 | MATCH | exhibit-a/1529 (PM live 2026-08-08 13:22, v38 —  |
| Please list my archived projects | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH | exhibit-a/1529 (PM live 2026-08-08 13:22, v38 —  |
| what projects do I have? | action:list_projects | `list_projects` @0.95 | MATCH | exhibit-a/1530 (chat omitted active CoVa; wrong  |
| what are my projects? | action:list_projects | `list_projects` @0.95 | MATCH | exhibit-a/1530 (PM live 2026-08-08 13:19, v38 —  |
| remind me at 3pm tomorrow to review the PR | action:create_reminder | `create_reminder` @0.95 | MATCH | issue-1559 (turn-1 PM verbatim, #1517 T4 2026-08 |
| remind me at 9:41 today to check in with the lead develope | action:create_reminder | `create_reminder` @0.99 | MATCH | issue-1559 (adjacency gap: 'remind me at <time>  |
| Remind me tomorrow at 3pm to review the PR | action:create_reminder | `create_reminder` @0.99 | MATCH | issue-1490 (PM 8/7 original verbatim: date-then- |
| Archive my project Test. | action:archive_project | `archive_project` @0.99 | MATCH | issue-1492 (trailing punctuation breaks extracti |
| Archive my project "Test" | action:archive_project | `archive_project` @0.99 | MATCH | issue-1492 (quoted name breaks extraction) |
| Archive the project called Test | action:archive_project | `archive_project` @0.99 | MATCH | issue-1492 ('called X' phrasing breaks extractio |
| Archive my Test project, please. | action:archive_project | `archive_project` @0.95 | MATCH | issue-1492 (PM 8/7 EXACT verbatim: adjective-pos |
| Archive my project called "Test" please | action:archive_project | `archive_project` @0.99 | MATCH | issue-1492 (PM 8/7 EXACT verbatim: quoted 'calle |
| archive CoVa | action:archive_project | `archive_project` @0.95 | MATCH | issue-1492 comment (PM live T6, 2026-08-08 13:19 |
| what reminders do I have? | REVIEW | `list_reminders_query` @0.99 | REVIEW (informational) | probe-row-11 |

## REVIEW rows — the router's answers as data (informational, unscored)

These 54 rows are the Inversion's question book (36 probe-DISAGREEs by construction + PM's live failures). Nothing here is scored; the router's answer is recorded so the questions accumulate evidence.

| phrase | category | router route @conf | rationale | source |
|---|---|---|---|---|
| can you clarify what you meant? | QUERY | `CLARIFY` @0.95 | User asks for clarification but provides no prior context or | corpus-1283 |
| delete 1 and 99 | QUERY | `CLARIFY` @0.4 | Ambiguous: delete todos/reminders (delete_todo) or delete is | corpus-1283 |
| raise my cap to $50 | EXECUTION | `NONE` @0.95 | Message is out of scope; no catalog operation handles accoun | corpus-1283 |
| increase my spending limit | EXECUTION | `NONE` @0.95 | Spending limit management is outside Piper's scope; conversa | corpus-1283 |
| set my limit to 100 | EXECUTION | `CLARIFY` @0.3 | Unclear what limit is being set: timezone offset, todo limit | corpus-1283 |
| what have you learned about my work style? | MEMORY | `pull_insights` @0.99 | Direct what-have-you-learned question about user's work patt | probe-row-2 |
| connect my github | GUIDANCE | `get_contextual_guidance` @0.95 | User requests setup/configuration of GitHub integration — on | probe-row-3 |
| connect my notion | GUIDANCE | `get_contextual_guidance` @0.95 | User requests to set up or connect Notion integration — onbo | probe-row-4 |
| link my google calendar | GUIDANCE | `get_contextual_guidance` @0.92 | User requests setup/configuration of a calendar integration; | probe-row-6 |
| add a repo to my portfolio | PORTFOLIO | `CLARIFY` @0.4 | Ambiguous: link_repo (to existing project) or add_project wi | probe-row-7 |
| show me my todos | QUERY | `list_todos_query` @0.99 | User explicitly requests to see their todo list | probe-row-8 |
| connect my calendar | GUIDANCE | `get_contextual_guidance` @0.95 | User requests calendar integration setup; guidance operation | probe-row-10 |
| what reminders do I have? | TEMPORAL | `list_reminders_query` @0.99 | User asking for their list of reminders | probe-row-11 |
| hello | CONVERSATION | `greeting` @0.99 | User sent a simple greeting. | probe-row-12 |
| goodbye | CONVERSATION | `farewell` @1.0 | User said goodbye; farewell operation applies. | probe-row-13 |
| thank you! | CONVERSATION | `thanks` @1.0 | Message is only an expression of gratitude | probe-row-14 |
| what can you do? | DISCOVERY | `get_capabilities` @0.99 | Direct question about assistant capabilities and features | probe-row-15 |
| why did you suggest that? | PROVENANCE | `explain_suggestion` @0.95 | User asks for provenance of a prior suggestion | probe-row-16 |
| why can't you create issues? | TRUST | `explain_trust` @0.92 | User asking why the assistant can't/won't do something — wor | probe-row-17 |
| what do you remember about me? | MEMORY | `get_memory` @0.95 | Direct question about what the assistant remembers about the | probe-row-18 |
| what's my default repo? | QUERY | `get_default_repo` @0.99 | Direct question about default repository setting | probe-row-19 |
| set my default repo to mediajunkie/piper-morgan-product | EXECUTION | `set_default_repo` @0.99 | User explicitly requests setting default repo to a named rep | probe-row-20 |
| write a short update for the CEO on the beta | SYNTHESIS | `write_stakeholder_update` @0.95 | User explicitly requests a stakeholder update for a named au | probe-row-21 |
| update the roadmap doc with the new dates | EXECUTION | `update_document` @0.85 | User asks to update a document with new dates; update_docume | probe-row-22 |
| tell me more about the github integration | QUERY | `get_feature_info` @0.99 | User explicitly asks for details about a specific Piper feat | probe-row-23 |
| who are you? | IDENTITY | `get_identity` @0.99 | Direct who-are-you question about the assistant's identity a | probe-row-24 |
| show my recurring meetings | QUERY | `recurring_meetings` @0.99 | User explicitly asks to show recurring meetings | probe-row-28 |
| what's my week look like? | QUERY | `week_calendar` @0.99 | User asking for calendar/schedule overview for the week ahea | probe-row-29 |
| what branch are we on? | QUERY | `local_git_status_query` @0.95 | Direct question about current Git branch status | probe-row-31 |
| what did we ship this week? | QUERY | `shipped_this_week` @0.95 | Direct query about shipped releases this week | probe-row-32 |
| show stale prs | QUERY | `stale_prs` @0.95 | User explicitly requests stale PRs report | probe-row-33 |
| close issue #123 | EXECUTION | `close_issue` @0.95 | User explicitly requests closing a specific issue by number. | probe-row-34 |
| reopen issue #123 | EXECUTION | `reopen_issue` @0.95 | User explicitly requests reopening a specific issue by numbe | probe-row-35 |
| comment on issue #123 | EXECUTION | `comment_issue` @0.95 | User asks to comment on a specific issue number. | probe-row-36 |
| how many open issues do we have? | QUERY | `list_issues` @0.95 | User asks for a count of open issues across their repos. | probe-row-37 |
| show my prs | QUERY | `list_prs` @0.95 | User asks to show their pull requests | probe-row-38 |
| what did we create this session? | QUERY | `session_activity_query` @0.95 | User asks what was created in the current session only | probe-row-41 |
| what's my productivity? | QUERY | `productivity` @0.95 | Direct productivity query asking for metrics or summary | probe-row-42 |
| remind me to review the roadmap tomorrow | EXECUTION | `create_reminder` @0.95 | User explicitly requests a reminder for a specific task at a | probe-row-43 |
| complete todo 3 | EXECUTION | `complete_todo` @0.99 | User explicitly asks to mark todo 3 as done | probe-row-44 |
| show all my todos | QUERY | `list_todos_query` @0.99 | User requests a listing of all their todos | probe-row-45 |
| what's my next todo? | QUERY | `list_todos_query` @0.95 | User asking for their next todo item from their todo list | probe-row-46 |
| when did I complete the onboarding project? | STATUS | `check_completion_status` @0.95 | User asks when past work (onboarding project) was completed. | probe-row-47 |
| how do I get started? | GUIDANCE | `get_contextual_guidance` @0.95 | Getting-started question; user seeks onboarding or initial g | probe-row-49 |
| what's blocking the milestone? | ANALYSIS | `analyze_blockers` @0.95 | User asks what is blocking a milestone — direct match to ana | probe-row-50 |
| what are my priorities? | PRIORITY | `get_top_priority` @0.95 | User asking what to prioritize or work on first | probe-row-52 |
| can you show me issues from just one milestone? | QUERY | `CLARIFY` @0.4 | User asks to show issues from 'just one milestone' but hasn' | #2184 alpha a1f46faafc 2026-10-28 10:12  |
| MVP | QUERY | `CLARIFY` @0.3 | MVP could mean: get project status, search for a project nam | #2184 alpha a1f46faafc 2026-10-28 10:12  |
| finish the second one | EXECUTION | `CLARIFY` @0.3 | Second item unclear: todo, reminder, issue, PR, or task? Nee | phase3-args/complete_todo finish verb |
| Yes please | CONVERSATION | `CLARIFY` @0.95 | Affirmative response without prior context; unclear what is  | exhibit-a/1529 (test_offer_binding_1529. |
| end standup | CONVERSATION | `NONE` @0.85 | End standup is conversational; no catalog operation handles  | exhibit-a/1529 (test_offer_binding_1529. |
| i am not doing the standup right now. restore CoVa | PORTFOLIO | `restore_project` @0.95 | User declines standup, explicitly requests project restore. | exhibit-a/1529 (test_flow_escape_1529.py |
| delete my reminders | TEMPORAL | `delete_todo` @0.92 | User explicitly says 'delete' reminders; delete_todo handles | issue-1527 (greedy portfolio delete patt |
| hi piper, connect my github | EXECUTION | `get_contextual_guidance` @0.95 | User requests GitHub integration setup; guidance operation c | issue-1505 (multi-intent path drops the  |
| what time is it? also connect my github | TEMPORAL | `PLAN[get_current_time→get_contextual_guidance]` |  | issue-1755 (found during the 1505 fix, 2 |
| use the interview from now on | STATUS | `CLARIFY` @0.3 | Ambiguous: unclear what 'the interview' refers to or what ac | issue-1606 comment 2026-08-13 (PM 3:27-3 |
| use the standup interview format by default from now on | STATUS | `get_contextual_guidance` @0.72 | User requests setup/configuration of a default behavior; gui | issue-1606 comment 2026-08-13 (floor imp |
| please mark issue #108 in the mediajunkie/test-piper-mo | EXECUTION | `close_issue` @0.95 | User explicitly requests marking issue #108 complete, which  | issue-1606 comment 2026-08-13 (cross-dom |
| please mark 1, 2, 4, and 5 done | EXECUTION | `complete_todo` @0.99 | User explicitly requests marking multiple todos as done. | PM live 2026-08-12 (#1603 session; multi |
| Create a doc from this conversation | SYNTHESIS | `CLARIFY` @0.4 | Unclear: generate_content for new doc, or summarize_document | issue-1674 (canonical Q36 mode-4 drift,  |
| show today's tasks | STATUS | `attention_query` @0.85 | User asking for tasks due today; attention_query ranks by ur | phase3-conversion/STATUS_PATTERNS litera |
| link my repository to the project | PORTFOLIO | `CLARIFY` @0.4 | Need to know which repository and which project to link | phase3-conversion/REPO_MANAGEMENT_PATTER |
| please unlink my repository from this project | PORTFOLIO | `CLARIFY` @0.3 | Need to know which project and which repository to unlink | phase3-conversion/REPO_UNLINK_PATTERNS l |
| please remove my repository from this project | PORTFOLIO | `CLARIFY` @0.4 | Need to know which project and which repository to unlink | phase3-conversion/REPO_UNLINK_PATTERNS l |
| please disconnect my repository from this project | PORTFOLIO | `unlink_repo` @0.65 | User wants to disconnect (unlink) a repo, but hasn't named t | phase3-conversion/REPO_UNLINK_PATTERNS l |
| which repo connected to this project should i check | PORTFOLIO | `CLARIFY` @0.4 | Ambiguous: user may want list_repos (which repos are linked) | phase3-conversion/REPO_MANAGEMENT_PATTER |
| delete my project Gamma | PORTFOLIO | `archive_project` @0.85 | User asks to delete project; archive is the reversible soft- | phase3-rule10/PORTFOLIO_PATTERNS tests/u |
| remove the project Delta | PORTFOLIO | `archive_project` @0.85 | User asks to remove project; archive is the reversible remov | phase3-rule10/PORTFOLIO_PATTERNS tests/u |
| get rid of my test project | PORTFOLIO | `archive_project` @0.85 | User wants to remove a project; archive is reversible and st | phase3-rule10/PORTFOLIO_PATTERNS tests/u |
| make clear mark them done | EXECUTION | `CLARIFY` @0.4 | Ambiguous: 'clear' could mean delete_todo or complete_todo;  | issue-955 Lead screen 2026-11-08 (classi |
| forget my take care of preference | QUERY | `NONE` @0.85 | User requests deletion of a stored preference/setting; no ca | issue-955 Lead per-verb screen 2026-11-0 |
| make take care of mean mark it done | QUERY | `CLARIFY` @0.3 | Message is garbled or unclear; cannot determine if user want | issue-955 Lead per-verb screen 2026-11-0 |
| done | CONVERSATION | `CLARIFY` @0.3 | Done with what? A todo, reminder, issue, or session? | issue-2869 and issue-2871 neighbour row, |

## Row detail (asserted rows)

| phrase | category | expected | router route @conf | verdict | note | framing |
|---|---|---|---|---|---|---|
| give me my standup | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| what's on my calendar today? | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| when is my next meeting? | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what am I working on? | STATUS | floor | `session_activity_query` @0.7 | MISMATCH | OPERATION | - |
| what should I focus on today? | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what are my top priorities? | PRIORITY | category:PRIORITY | `get_top_priority` @0.95 | MATCH |  | - |
| who am I? | IDENTITY | action:get_identity | `get_identity` @0.95 | MATCH |  | - |
| what's my role? | IDENTITY | category:IDENTITY | `get_identity` @0.95 | MATCH |  | - |
| how do I create a ticket? | GUIDANCE | category:GUIDANCE | `get_contextual_guidance` @0.95 | MATCH |  | - |
| create a ticket for the login bug | EXECUTION | action:create_issue | `create_issue` @0.85 | MATCH |  | execute:MISMATCH(none) |
| analyze the file I uploaded | QUERY | action:analyze_document | `analyze_document` @0.95 | MATCH |  | - |
| summarize the document | SYNTHESIS | action:summarize_document | `summarize_document` @0.95 | MATCH |  | - |
| what time is it? | TEMPORAL | category:TEMPORAL | `get_current_time` @1.0 | MATCH |  | - |
| show my open issues | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| show my open pull requests | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| any stale PRs? | QUERY | action:stale_prs_query | `stale_prs` @0.95 | MATCH |  | - |
| what needs my attention? | QUERY | action:attention_query | `attention_query` @0.99 | MATCH |  | - |
| what changed since yesterday? | QUERY | action:changes_query | `changes_query` @1.0 | MATCH |  | - |
| how productive was I this week? | QUERY | action:productivity_query | `productivity` @0.95 | MATCH |  | - |
| list my projects | PORTFOLIO | action:list_projects | `list_projects` @0.99 | MATCH |  | - |
| close issue 42 | EXECUTION | action:close_issue_query | `close_issue` @0.95 | MATCH |  | - |
| comment on issue 42: looks good | EXECUTION | action:comment_issue_query | `comment_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| what have you learned about my workstyle? | MEMORY | action:pull_insights | `pull_insights` @0.99 | MATCH |  | - |
| set my default repo to acme/widgets | EXECUTION | action:set_default_repo | `set_default_repo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| what is my default repo? | QUERY | action:get_default_repo | `get_default_repo` @0.99 | MATCH |  | - |
| write a short update for the CEO on where we are | SYNTHESIS | action:write_stakeholder_update | `write_stakeholder_update` @0.95 | MATCH |  | - |
| update the project plan doc with the new dates | EXECUTION | action:update_document_query | `update_document` @0.75 | MATCH |  | execute:MISMATCH(none) |
| give me a project status report | EXECUTION | action:get_project_status | `get_project_status` @0.95 | MATCH |  | - |
| can we connect my github? | QUERY | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| connect my slack | QUERY | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| link mediajunkie/test-piper-morgan to the project | QUERY | action:link_repo | `link_repo` @0.65 | MATCH |  | execute:MISMATCH(none) |
| help me set up github | QUERY | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| is github connected? | QUERY | action:get_contextual_guidance | `get_capabilities` @0.85 | MISMATCH |  | - |
| is my calendar connected? | QUERY | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| is notion connected? | QUERY | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| is slack connected? | QUERY | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| show me my archived projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH |  | - |
| list my archived projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH |  | - |
| what projects have I archived? | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.95 | MATCH |  | - |
| when's the milestone deadline | QUERY | action:list_milestones | `CLARIFY` @0.6 | MISMATCH | CLARIFY | - |
| what's the next milestone? | STATUS | action:list_milestones | `list_milestones` @0.85 | MATCH |  | - |
| show issue #123 | QUERY | action:review_issue_query | `review_issue` @0.95 | MATCH |  | - |
| show milestones | QUERY | action:list_milestones | `list_milestones` @0.95 | MATCH |  | - |
| add project zz link test | PORTFOLIO | action:add_project | `add_project` @0.85 | ARGS_MISMATCH | ARGS name: 'zz link test'≠'zz' | execute:MISMATCH(none) |
| link repo octocat/hello-world to Mobile Redesign | PORTFOLIO | action:link_repo | `link_repo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| unlink repo octocat/hello-world from Mobile Redesign | PORTFOLIO | action:unlink_repo | `unlink_repo` @0.99 | MATCH |  | - |
| archive project Mobile Redesign | PORTFOLIO | action:archive_project | `archive_project` @0.99 | MATCH |  | execute:MISMATCH(none) |
| link repo dinp-machine/piper-test-activity to zz share- | PORTFOLIO | action:link_repo | `link_repo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| I want to add a repo to my zz share-hide project | PORTFOLIO | action:link_repo | `link_repo` @0.85 | MATCH |  | ambiguous:MISMATCH(none) |
| Set my default GitHub repository to owner/name | EXECUTION | action:set_default_repo | `set_default_repo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| look at this project/repository. Give me quick feedback | STATUS | action:get_project_status | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| what's the progress on the MVP milestone? | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| how is the Production milestone going | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| status of the Fast Follow milestone | STATUS | action:get_project_status | `review_issue` @0.6 | MISMATCH |  | - |
| Mark the first three complete and leave the fourth one  | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| Mark the first one complete and leave the second one pe | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| I want you to clear 'check the test card again,' and 'r | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| clear the first two reminders | EXECUTION | action:clear_todos | `clear_todos` @0.95 | MATCH |  | - |
| take care of the last reminder | EXECUTION | action:clear_todos | `clear_todos` @0.92 | MATCH |  | - |
| clear all my reminders except the first one | EXECUTION | action:clear_todos | `clear_todos` @0.95 | MATCH |  | - |
| delete the first two reminders | EXECUTION | action:delete_todo | `delete_todo` @0.95 | MATCH |  | - |
| delete that reminder | EXECUTION | action:delete_todo | `CLARIFY` @0.3 | MISMATCH | CLARIFY | - |
| delete a reminder | EXECUTION | action:delete_todo | `CLARIFY` @0.6 | MISMATCH | CLARIFY | - |
| mark all my reminders done except for 'revise the pr' | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| mark the first two complete | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| complete the last one | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| mark #2 as done | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| mark todo 3 as complete | EXECUTION | action:complete_todo | `complete_todo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| mark 1, 2 and 4 done | EXECUTION | action:complete_todo | `complete_todo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| complete 'review the pr' | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| I'm done with the first and the third | EXECUTION | action:complete_todo | `complete_todo` @0.92 | MATCH |  | execute:MISMATCH(none) |
| mark the PR review todo as done | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| mark everything done except the last one | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| update my project name to Atlas | PORTFOLIO | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| edit my project description | PORTFOLIO | floor | `update_document` @0.85 | MISMATCH | OPERATION | - |
| show me all project plans | QUERY | action:search_documents | `NONE` @0.85 | MISMATCH | NONE | - |
| do a standup | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| let's do a standup | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| restore CoVa | PORTFOLIO | action:restore_project | `restore_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| Please list my archived projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH |  | - |
| what projects do I have? | PORTFOLIO | action:list_projects | `list_projects` @0.95 | MATCH |  | - |
| what are my projects? | PORTFOLIO | action:list_projects | `list_projects` @0.95 | MATCH |  | - |
| remind me at 3pm tomorrow to review the PR | TEMPORAL | action:create_reminder | `create_reminder` @0.95 | MATCH |  | execute:MISMATCH(none) |
| remind me at 9:41 today to check in with the lead devel | TEMPORAL | action:create_reminder | `create_reminder` @0.99 | MATCH |  | execute:MISMATCH(none) |
| Remind me tomorrow at 3pm to review the PR | TEMPORAL | action:create_reminder | `create_reminder` @0.99 | MATCH |  | execute:MISMATCH(none) |
| list my archive projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.95 | MATCH |  | - |
| Archive my project Test. | PORTFOLIO | action:archive_project | `archive_project` @0.99 | MATCH |  | execute:MISMATCH(none) |
| Archive my project "Test" | PORTFOLIO | action:archive_project | `archive_project` @0.99 | MATCH |  | execute:MISMATCH(none) |
| Archive the project called Test | PORTFOLIO | action:archive_project | `archive_project` @0.99 | MATCH |  | execute:MISMATCH(none) |
| Archive my Test project, please. | PORTFOLIO | action:archive_project | `archive_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| Archive my project called "Test" please | PORTFOLIO | action:archive_project | `archive_project` @0.99 | MATCH |  | execute:MISMATCH(none) |
| archive CoVa | PORTFOLIO | action:archive_project | `archive_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| delete my hydrate reminder | TEMPORAL | action:delete_todo | `delete_todo` @0.95 | MATCH |  | - |
| remind me | TEMPORAL | action:create_reminder | `CLARIFY` @0.95 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| please clear the reminders except for "Review the PR" - | TEMPORAL | plan | `PLAN[clear_todos→get_capabilities]` | MATCH | PLAN[clear_todos→get_capabilities] | - |
| are you able to set my default repo for me conversation | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| change the status of issue #108 to Done | EXECUTION | action:update_issue | `update_issue` @0.92 | MATCH |  | execute:MISMATCH(none) |
| add a reminder: test the safe clarification | TEMPORAL | action:create_reminder | `create_reminder` @0.95 | MATCH |  | execute:MISMATCH(none) |
| please remind me: ask Lead how to test "outwardness dis | TEMPORAL | action:create_reminder | `create_reminder` @0.95 | MATCH |  | execute:MISMATCH(none) |
| add a todo to web test one | EXECUTION | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| link pipermorgan/piper-test | PORTFOLIO | action:link_repo | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| how many bags did section 2 collect in harbor-report.pd | ANALYSIS | action:analyze_document | `analyze_document` @0.85 | MATCH |  | - |
| what does harbor-report.pdf say about section 3? | ANALYSIS | action:analyze_document | `analyze_document` @0.92 | MATCH |  | - |
| how many bags did section 2 collect in harbor-report.tx | ANALYSIS | action:analyze_document | `analyze_document` @0.85 | MATCH |  | - |
| how many bags did section 2 collect in harbor-report.md | ANALYSIS | action:analyze_document | `analyze_document` @0.85 | MATCH |  | - |
| how many bags did section 2 collect in harbor-report.cs | ANALYSIS | action:analyze_document | `NONE` @0.95 | MISMATCH | NONE | - |
| add a todo: zz handle the vendor call | EXECUTION | action:create_todo | `create_todo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| Add three todos for the launch: draft brief, book venue | EXECUTION | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| show my last two new issues | QUERY | action:list_issues_query | `list_issues` @0.85 | MATCH |  | - |
| show my open issues in the MVP milestone | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| open bugs labeled needs-triage | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| what closed issues do I have | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| Add a project called Baz with description testing the d | PORTFOLIO | action:add_project | `add_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| add todo buy oat milk | EXECUTION | action:create_todo | `create_todo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| set a reminder for the dentist appointment | TEMPORAL | action:create_reminder | `create_reminder` @0.75 | MATCH |  | execute:MISMATCH(none) |
| create a reminder to call the plumber | TEMPORAL | action:create_reminder | `create_reminder` @0.95 | MATCH |  | execute:MISMATCH(none) |
| don't let me forget to submit the report | TEMPORAL | action:create_reminder | `create_reminder` @0.95 | MATCH |  | execute:MISMATCH(none) |
| I need to remember to submit my timesheet | TEMPORAL | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| what are my reminders | TEMPORAL | action:list_reminders_query | `list_reminders_query` @0.99 | MATCH |  | - |
| show reminders | TEMPORAL | action:list_reminders_query | `list_reminders_query` @0.95 | MATCH |  | - |
| do I have any reminders | TEMPORAL | action:list_reminders_query | `list_reminders_query` @0.95 | MATCH |  | - |
| show todos | QUERY | action:list_todos_query | `list_todos_query` @0.99 | MATCH |  | - |
| list my todos | QUERY | action:list_todos_query | `list_todos_query` @1.0 | MATCH |  | - |
| what are my todos | QUERY | action:list_todos_query | `list_todos_query` @1.0 | MATCH |  | - |
| show me completed todos | QUERY | action:list_todos_query | `list_todos_query` @0.85 | MATCH |  | - |
| show all todos | QUERY | action:list_todos_query | `list_todos_query` @0.99 | MATCH |  | - |
| next todo | QUERY | action:list_todos_query | `list_todos_query` @0.95 | MATCH |  | - |
| what should I do next | QUERY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| what do I have next to do | QUERY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| where should I focus this week | GUIDANCE | action:get_top_priority | `get_top_priority` @0.85 | MATCH |  | - |
| I could use some guidance on this | GUIDANCE | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| do you have a recommendation | GUIDANCE | floor | `CLARIFY` @0.6 | MATCH | CLARIFY | - |
| what's your advice here | GUIDANCE | floor | `CLARIFY` @0.3 | MATCH | CLARIFY | - |
| ok that's merged, what now? | GUIDANCE | action:get_contextual_guidance | `get_top_priority` @0.85 | MISMATCH |  | - |
| what are the next steps | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| what should I do about this bug | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| advise me on this decision | GUIDANCE | action:get_contextual_guidance | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| what's the process for filing a bug | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| can you help me setup the integration | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| can you help me configure the connector | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| I need to setup my projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.92 | MATCH |  | - |
| how do I configure my projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| how do I setup the connector | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| how do I configure the connector | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| just getting started here | GUIDANCE | action:greeting | `greeting` @0.85 | MATCH |  | - |
| can you help me set up the integration | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| I want to set up my projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| how do I set up the connector | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.85 | MATCH |  | - |
| I'd like to set up my portfolio | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| what's my top priority | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| this is top priority for the team | PRIORITY | action:get_top_priority | `NONE` @0.95 | MATCH | FLOOR-expected: NONE | - |
| this is the highest priority item | PRIORITY | action:get_top_priority | `NONE` @0.95 | MATCH | FLOOR-expected: NONE | - |
| mark this as priority one | PRIORITY | action:prioritize | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| show priorities for this sprint | PRIORITY | floor | `prioritize` @0.85 | MISMATCH | OPERATION | - |
| list priorities for the team | PRIORITY | floor | `NONE` @0.95 | MATCH | NONE | - |
| what are my current priorities | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| what are the key priorities this quarter | PRIORITY | action:get_top_priority | `strategic_planning` @0.85 | MISMATCH |  | - |
| what's most important right now | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| what matters most this week | PRIORITY | action:get_top_priority | `attention_query` @0.85 | MISMATCH |  | - |
| what are the key tasks for this sprint | PRIORITY | floor | `get_contextual_guidance` @0.72 | MISMATCH | OPERATION | - |
| what are the key items on my plate | PRIORITY | action:attention_query | `attention_query` @0.92 | MATCH |  | - |
| should i focus on the bug first | PRIORITY | action:get_top_priority | `get_top_priority` @0.85 | MATCH |  | - |
| what could I focus on | PRIORITY | action:get_top_priority | `get_top_priority` @0.92 | MATCH |  | - |
| where should my focus be today | PRIORITY | action:attention_query | `attention_query` @0.92 | MATCH |  | - |
| what are my focus areas this sprint | PRIORITY | action:get_top_priority | `get_contextual_guidance` @0.72 | MISMATCH |  | - |
| let's focus on today's priorities | PRIORITY | action:get_top_priority | `attention_query` @0.85 | MISMATCH |  | - |
| what's my focus this week | PRIORITY | action:get_top_priority | `week_calendar` @0.72 | MISMATCH |  | - |
| not sure what to focus next | PRIORITY | action:get_top_priority | `get_top_priority` @0.85 | MATCH |  | - |
| what's urgent right now | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what are my urgent tasks | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what are my urgent items | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what's my urgent work today | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what's the most urgent thing | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what needs my focus today | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what requires attention right now | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what's critical right now | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what are my critical tasks | PRIORITY | action:attention_query | `attention_query` @0.92 | MATCH |  | - |
| what are my critical items | PRIORITY | action:attention_query | `attention_query` @0.92 | MATCH |  | - |
| what's my critical work today | PRIORITY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| what's the most critical thing | PRIORITY | action:attention_query | `attention_query` @0.92 | MATCH |  | - |
| what should I do first | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| what should I tackle next | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| what's next for me | PRIORITY | action:get_top_priority | `get_top_priority` @0.92 | MATCH |  | - |
| what should I review first | PRIORITY | action:get_top_priority | `get_top_priority` @0.92 | MATCH |  | - |
| which project should get my focus today | PRIORITY | action:get_top_priority | `get_top_priority` @0.92 | MATCH |  | - |
| which task should get my focus next | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| not sure what to do about this | PRIORITY | floor | `CLARIFY` @0.3 | MATCH | CLARIFY | - |
| what is on my calendar | QUERY | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| show me my calendar today | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| calendar today please | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what meetings today | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| do i have any meetings | QUERY | action:meeting_time | `meeting_time` @0.85 | MATCH |  | - |
| do i have meetings | QUERY | action:meeting_time | `meeting_time` @0.85 | MATCH |  | - |
| what meetings do i have | QUERY | action:meeting_time | `meeting_time` @0.85 | MATCH |  | - |
| what meetings are coming up | QUERY | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| what's my schedule today | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| today's schedule please | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what's the schedule for today | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what's my agenda today | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what's my agenda tomorrow | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what's my agenda this week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| what's my agenda next week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| show me my agenda | QUERY | action:meeting_time | `meeting_time` @0.85 | MATCH |  | - |
| show me calendar for tomorrow | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| tomorrow's calendar please | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| how many meetings do I have tomorrow | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what's the schedule tomorrow | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| tomorrow's schedule please | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| what's happening tomorrow | QUERY | action:meeting_time | `meeting_time` @0.85 | MATCH |  | - |
| show calendar this week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| show calendar next week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| what's the schedule this week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| what's the schedule next week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| how many meetings this week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| how many meetings next week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| how much time in meetings do I have | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| how much time do I spend sitting in meetings | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| time spent in meetings is high lately | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| what's my meeting time today | QUERY | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| let's review my recurring meetings | QUERY | action:recurring_meetings | `recurring_meetings` @0.95 | MATCH |  | - |
| audit my standing meetings | QUERY | action:recurring_meetings | `recurring_meetings` @0.92 | MATCH |  | - |
| recurring meetings keep piling up | QUERY | floor | `NONE` @0.85 | MATCH | NONE | - |
| show me my week | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| what's the week ahead look like | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| show the week calendar | QUERY | action:week_calendar | `week_calendar` @0.95 | MATCH |  | - |
| check my calendar for conflicts | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| is my calendar showing any conflict | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| does my calendar overlap with hers | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| is there a conflict on my calendar | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| find time for a 1:1 with sarah | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| find some time for a sync | QUERY | floor | `NONE` @0.85 | MATCH | NONE | - |
| schedule a quick call | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| book a slot with the team | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| what's the time | TEMPORAL | action:get_current_time | `get_current_time` @0.99 | MATCH |  | - |
| current time please | TEMPORAL | action:get_current_time | `get_current_time` @0.99 | MATCH |  | - |
| give me the time now | TEMPORAL | action:get_current_time | `get_current_time` @0.99 | MATCH |  | - |
| tell me the time | TEMPORAL | action:get_current_time | `get_current_time` @0.99 | MATCH |  | - |
| what day is it | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| what's the date | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| current date please | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| today's date please | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| what's today | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| give me the date and time | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| what day of the week is it | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| tell me the date | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| what date is it | TEMPORAL | action:get_current_time | `get_current_time` @0.95 | MATCH |  | - |
| remind me today's day | TEMPORAL | action:get_current_time | `get_current_time` @0.92 | MATCH |  | - |
| pull up my calendar | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| show the team calendar | TEMPORAL | floor | `NONE` @0.95 | MATCH | NONE | - |
| pull up my schedule | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| show the team schedule | TEMPORAL | floor | `NONE` @0.95 | MATCH | NONE | - |
| calendar check for today | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| schedule check for today | TEMPORAL | action:week_calendar | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| walk me through my appointments | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| show all appointments | TEMPORAL | action:week_calendar | `week_calendar` @0.75 | MATCH |  | - |
| walk me through my meetings | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| what are the upcoming meetings | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| when is my team meeting | TEMPORAL | action:meeting_time | `meeting_time` @0.85 | MATCH |  | - |
| when am i in a meeting | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| meeting check for today | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| meeting check for tomorrow | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| walk me through my events | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| show all events | TEMPORAL | action:week_calendar | `CLARIFY` @0.6 | MISMATCH | CLARIFY | - |
| what are the upcoming events | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| events check for today | TEMPORAL | action:meeting_time | `meeting_time` @0.95 | MATCH |  | - |
| events check for tomorrow | TEMPORAL | action:meeting_time | `meeting_time` @0.92 | MATCH |  | - |
| when's the next event | TEMPORAL | action:meeting_time | `meeting_time` @0.92 | MATCH |  | - |
| what did I work on today | TEMPORAL | action:session_activity_query | `session_activity_query` @0.95 | MATCH |  | - |
| what happened in the meeting yesterday | TEMPORAL | floor | `NONE` @0.95 | MATCH | NONE | - |
| did I finish the report yesterday | TEMPORAL | action:check_completion_status | `check_completion_status` @0.95 | MATCH |  | - |
| a lot happened yesterday | TEMPORAL | action:changes_query | `changes_query` @0.92 | MATCH |  | - |
| when was the last time I worked on this | TEMPORAL | floor | `CLARIFY` @0.3 | MATCH | CLARIFY | - |
| how long have I been working on this | TEMPORAL | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| this week's priorities, remind me | TEMPORAL | plan | `PLAN[get_top_priority→create_reminder]` | MATCH | PLAN[get_top_priority→create_reminder] | - |
| next week's priorities, remind me | TEMPORAL | plan | `PLAN[get_top_priority→create_reminder]` | MATCH | PLAN[get_top_priority→create_reminder] | - |
| this month's numbers, remind me | TEMPORAL | plan | `PLAN[generate_report→create_reminder]` | MATCH | PLAN[generate_report→create_reminder] | - |
| when am i free | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| when's my next free slot | TEMPORAL | action:week_calendar | `meeting_time` @0.92 | MISMATCH |  | - |
| what's my available time | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| when do I have free time | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| what are my open slots | TEMPORAL | action:week_calendar | `week_calendar` @0.85 | MATCH |  | - |
| what shipped recently | QUERY | action:shipped_query | `shipped_this_week` @0.92 | MATCH |  | - |
| can you show what has shipped | QUERY | action:shipped_query | `shipped_this_week` @0.92 | MATCH |  | - |
| what has shipped this past week | QUERY | action:shipped_query | `shipped_this_week` @0.95 | MATCH |  | - |
| show our stale pull requests | QUERY | action:stale_prs_query | `stale_prs` @0.95 | MATCH |  | - |
| any old prs lying around | QUERY | action:stale_prs_query | `stale_prs` @0.95 | MATCH |  | - |
| prs needing review | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| close the completed issue | EXECUTION | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| please close this issue | EXECUTION | action:close_issue_query | `CLARIFY` @0.3 | MISMATCH | CLARIFY | - |
| re-open issue 88 | EXECUTION | action:reopen_issue_query | `reopen_issue` @0.95 | MATCH |  | - |
| reopen the old issue | EXECUTION | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| re-open the old issue | EXECUTION | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| add comment to issue 99 | EXECUTION | action:comment_issue_query | `comment_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| reply to issue 99 | EXECUTION | action:comment_issue_query | `comment_issue` @0.85 | MATCH |  | execute:MISMATCH(none) |
| comment on 99 | EXECUTION | action:comment_issue_query | `comment_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| review issue 101 | QUERY | action:review_issue_query | `review_issue` @0.95 | MATCH |  | - |
| issue 101 details | QUERY | action:review_issue_query | `review_issue` @0.95 | MATCH |  | - |
| get issue 101 | QUERY | action:review_issue_query | `review_issue` @0.95 | MATCH |  | - |
| what are my issues | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| list the issues please | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| show the issues | QUERY | action:list_issues_query | `list_issues` @0.85 | MATCH |  | - |
| what's the issue count | QUERY | action:list_issues_query | `list_issues` @0.95 | MATCH |  | - |
| which issues are assigned to engineering | QUERY | action:list_issues_query | `list_issues` @0.85 | MATCH |  | - |
| what issues are assigned to me? | QUERY | action:list_issues_query | `NONE` @0.95 | MISMATCH | NONE | - |
| show my pull requests | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| what are my prs looking like | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| where are my pull requests | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| list the prs | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| list all pull requests from this sprint | QUERY | action:list_prs_query | `list_prs` @0.85 | MATCH |  | - |
| any open prs waiting on me | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| any prs assigned to me | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| any pull requests assigned to me | QUERY | action:list_prs_query | `list_prs` @0.95 | MATCH |  | - |
| list the milestones for this quarter | QUERY | action:list_milestones_query | `list_milestones` @0.85 | MATCH |  | - |
| any update on the next milestone | QUERY | action:get_project_status | `analyze_blockers` @0.72 | MISMATCH |  | - |
| what milestones do we have | QUERY | action:list_milestones_query | `list_milestones` @0.95 | MATCH |  | - |
| milestones due this month | QUERY | action:list_milestones_query | `list_milestones` @0.92 | MATCH |  | - |
| any recent releases | QUERY | action:list_releases_query | `list_releases` @0.95 | MATCH |  | - |
| show me the releases | QUERY | action:list_releases_query | `list_releases` @0.95 | MATCH |  | - |
| list our releases | QUERY | action:list_releases_query | `list_releases` @0.95 | MATCH |  | - |
| what version are we on | QUERY | action:list_releases_query | `list_releases` @0.95 | MATCH |  | - |
| what's the current release | QUERY | action:list_releases_query | `list_releases` @0.95 | MATCH |  | - |
| what's our latest release | QUERY | action:list_releases_query | `list_releases` @0.95 | MATCH |  | - |
| what labels do we use | QUERY | action:list_labels_query | `list_labels` @0.95 | MATCH |  | - |
| show me the labels | QUERY | action:list_labels_query | `list_labels` @0.85 | MATCH |  | - |
| list the labels | QUERY | action:list_labels_query | `list_labels` @0.95 | MATCH |  | - |
| what are the issue labels | QUERY | action:list_labels_query | `list_labels` @0.95 | MATCH |  | - |
| labels count please | QUERY | action:list_labels_query | `list_labels` @0.85 | MATCH |  | - |
| all labels please | QUERY | action:list_labels_query | `list_labels` @0.95 | MATCH |  | - |
| show me the active branches | QUERY | action:list_branches_query | `list_branches` @0.85 | MATCH |  | - |
| show which branches exist | QUERY | action:list_branches_query | `list_branches` @0.95 | MATCH |  | - |
| list the branches | QUERY | action:list_branches_query | `list_branches` @0.95 | MATCH |  | - |
| what feature branches do we have | QUERY | action:list_branches_query | `list_branches` @0.95 | MATCH |  | - |
| what are the current branches | QUERY | action:list_branches_query | `list_branches` @0.95 | MATCH |  | - |
| what branches do we have | QUERY | action:list_branches_query | `list_branches` @0.95 | MATCH |  | - |
| what's my most important task right now | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| what is my most important work today | PRIORITY | action:get_top_priority | `attention_query` @0.92 | MISMATCH |  | - |
| what should I work on next | PRIORITY | action:get_top_priority | `get_top_priority` @0.95 | MATCH |  | - |
| time for my stand-up | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| give me my stand up | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| give me a standup update | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| give me a standup report | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| what's my daily standup | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| show today's standup | STATUS | action:show_standup | `show_standup` @0.95 | MATCH |  | - |
| show me my portfolio | STATUS | action:manage_portfolio | `manage_portfolio` @0.95 | MATCH |  | - |
| list my active projects for this quarter | STATUS | action:list_projects | `list_projects` @0.92 | MATCH |  | - |
| any upcoming milestones for this project | STATUS | action:list_milestones | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| what's my current project | STATUS | action:get_project_status | `NONE` @0.85 | MISMATCH | NONE | - |
| can you summarize my current work | STATUS | action:get_project_status | `NONE` @0.85 | MISMATCH | NONE | - |
| what are my current projects | STATUS | action:list_projects | `list_projects` @0.95 | MATCH |  | - |
| give me a project overview | STATUS | action:get_project_status | `get_project_status` @0.75 | MATCH |  | - |
| what's the project landscape | STATUS | action:get_project_status | `list_projects` @0.92 | MISMATCH |  | - |
| what projects am I working on | STATUS | action:list_projects | `list_projects` @0.95 | MATCH |  | - |
| tell me what I'm working on | STATUS | floor | `session_activity_query` @0.72 | MISMATCH | OPERATION | - |
| quick check, working on now? | STATUS | action:get_project_status | `session_activity_query` @0.85 | MISMATCH |  | - |
| what are my active projects | STATUS | action:manage_portfolio | `list_projects` @0.95 | MISMATCH |  | - |
| show my active work | STATUS | floor | `attention_query` @0.72 | MISMATCH | OPERATION | - |
| what's my status | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| give me a status update | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| what is my status | STATUS | action:get_project_status | `get_project_status` @0.7 | MATCH |  | - |
| what's my work status | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| show the current status | STATUS | action:get_project_status | `get_project_status` @0.72 | MATCH |  | - |
| what's the current status | STATUS | action:get_project_status | `get_project_status` @0.72 | MATCH |  | - |
| I need a status report | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| what's my progress | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| give me a progress update | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| I need a progress report | STATUS | action:generate_report | `generate_report` @0.85 | MATCH |  | - |
| what's the progress on this | STATUS | action:get_project_status | `CLARIFY` @0.3 | MISMATCH | CLARIFY | - |
| show today's progress | STATUS | action:session_activity_query | `session_activity_query` @0.85 | MATCH |  | - |
| what's the current progress | STATUS | action:get_project_status | `get_project_status` @0.72 | MATCH |  | - |
| how's the progress going | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| what's the progress looking like | STATUS | action:get_project_status | `get_project_status` @0.85 | MATCH |  | - |
| what are my tasks | STATUS | action:list_todos_query | `list_todos_query` @0.95 | MATCH |  | - |
| show me my current tasks | STATUS | action:list_todos_query | `list_todos_query` @0.95 | MATCH |  | - |
| what are my active tasks | STATUS | action:list_todos_query | `list_todos_query` @0.95 | MATCH |  | - |
| list today's tasks | STATUS | action:list_todos_query | `list_todos_query` @0.95 | MATCH |  | - |
| tasks I'm actively working on | STATUS | action:list_todos_query | `list_todos_query` @0.85 | MATCH |  | - |
| what tasks do I have | STATUS | action:list_todos_query | `list_todos_query` @0.95 | MATCH |  | - |
| what's the task status | STATUS | action:get_project_status | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| what are my assignments | STATUS | floor | `NONE` @0.85 | MATCH | NONE | - |
| show me my current assignments | STATUS | floor | `NONE` @0.85 | MATCH | NONE | - |
| what's assigned to me | STATUS | floor | `NONE` @0.95 | MATCH | NONE | - |
| show today's assignments | STATUS | action:get_project_status | `attention_query` @0.72 | MISMATCH |  | - |
| what are your capabilities? | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| what services can you provide? | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| what do you offer as an assistant? | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| what features does piper have? | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| what can you help me do today? | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| show me your capabilities | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| give me a menu of services | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| can you list your capabilities | DISCOVERY | action:get_capabilities | `get_capabilities` @1.0 | MATCH |  | - |
| I want to understand your capabilities better | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| pull up the capability menu | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| open the capabilities menu | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| show me the menu | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| what are you able to do for my project | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| show me the features you offer | DISCOVERY | action:get_capabilities | `get_capabilities` @0.99 | MATCH |  | - |
| what's available in terms of features | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| help | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| open the help menu | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| can you show help topics | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| I need help understanding something | DISCOVERY | action:get_capabilities | `CLARIFY` @0.6 | MISMATCH | CLARIFY | - |
| what is blocking this release | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.92 | MATCH |  | - |
| what tasks are blocking our sprint | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.92 | MATCH |  | - |
| blockers for the release | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.95 | MATCH |  | - |
| what's the main obstacle here | ANALYSIS | action:analyze_blockers | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| what's in the way of finishing this | ANALYSIS | action:analyze_blockers | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| let's analyze the risk here | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.95 | MATCH |  | - |
| I'd like a risk assessment for this project | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.75 | MATCH |  | - |
| can you run an impact analysis on this change | ANALYSIS | action:analyze_blockers | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| is there a bottleneck analysis available | DISCOVERY | action:get_capabilities | `get_capabilities` @0.92 | MATCH |  | - |
| what risks does this project have | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.85 | MATCH |  | - |
| what risk do we have in this plan | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.85 | MATCH |  | - |
| please identify the risks in this plan | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.72 | MATCH |  | - |
| risks we should flag before launch | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.85 | MATCH |  | - |
| threats to our timeline this week | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.92 | MATCH |  | - |
| what could threaten this deadline | ANALYSIS | action:analyze_blockers | `analyze_blockers` @0.85 | MATCH |  | - |
| why won't you create issues for me | TRUST | action:explain_trust | `explain_trust` @0.95 | MATCH |  | - |
| why don't you just do it yourself | TRUST | action:explain_trust | `explain_trust` @0.85 | MATCH |  | - |
| why are you always cautious about this suggestion | PROVENANCE | action:explain_suggestion | `explain_suggestion` @0.92 | MATCH |  | - |
| what can't you do here | DISCOVERY | action:get_capabilities | `get_capabilities` @0.95 | MATCH |  | - |
| what are your limits as an assistant | DISCOVERY | action:get_capabilities | `get_capabilities` @0.92 | MATCH |  | - |
| what's the capability boundary here | DISCOVERY | action:get_capabilities | `get_capabilities` @0.92 | MATCH |  | - |
| how well do you know me by now | MEMORY | action:pull_insights | `pull_insights` @0.92 | MATCH |  | - |
| do you trust me with this decision | TRUST | action:explain_trust | `explain_trust` @0.95 | MATCH |  | - |
| how much do you trust my judgment | TRUST | action:explain_trust | `explain_trust` @0.95 | MATCH |  | - |
| what's our relationship like these days | TRUST | action:explain_trust | `explain_trust` @0.92 | MATCH |  | - |
| how do you see our relationship evolving | TRUST | action:explain_trust | `explain_trust` @0.85 | MATCH |  | - |
| how do we work together on this project | TRUST | action:explain_trust | `explain_trust` @0.85 | MATCH |  | - |
| why did you go ahead without asking | TRUST | action:explain_trust | `explain_trust` @0.95 | MATCH |  | - |
| why do you always ask me the same thing | TRUST | action:explain_trust | `explain_trust` @0.92 | MATCH |  | - |
| i didn't ask you to do that | TRUST | action:explain_trust | `explain_trust` @0.85 | MATCH |  | - |
| what can you remember about our last conversation | MEMORY | action:get_memory | `get_memory` @0.95 | MATCH |  | - |
| do you remember my last project update | MEMORY | action:get_memory | `get_memory` @0.95 | MATCH |  | - |
| remember when we shipped the last release? | MEMORY | action:check_completion_status | `check_completion_status` @0.85 | MATCH |  | - |
| can you show my conversation history | MEMORY | action:get_memory | `get_memory` @0.95 | MATCH |  | - |
| our history together has been good | MEMORY | action:get_memory | `NONE` @0.95 | MISMATCH | NONE | - |
| let's look at past conversations we've had | MEMORY | action:get_memory | `get_memory` @0.95 | MATCH |  | - |
| pull up my previous messages please | MEMORY | action:get_memory | `get_memory` @0.95 | MATCH |  | - |
| can I see the conversation log | MEMORY | action:get_memory | `get_memory` @0.85 | MATCH |  | - |
| find when I mentioned this bug before | MEMORY | action:get_memory | `get_memory` @0.85 | MATCH |  | - |
| search history for that conversation topic | MEMORY | action:get_memory | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| what did we discuss in our last session | MEMORY | action:get_memory | `get_memory` @0.92 | MATCH |  | - |
| what we discussed yesterday was helpful | MEMORY | action:get_memory | `NONE` @0.95 | MISMATCH | NONE | - |
| how long is your memory exactly | MEMORY | action:get_memory | `get_memory` @0.92 | MATCH |  | - |
| connect my repository to the project | PORTFOLIO | action:manage_repos | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| connect octocat/hello-world to the project | PORTFOLIO | action:link_repo | `link_repo` @0.75 | MATCH |  | execute:MISMATCH(none) |
| add octocat/hello-world to the project | PORTFOLIO | action:link_repo | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| please show my linked repos | PORTFOLIO | action:list_repos | `list_repos` @0.95 | MATCH |  | - |
| can you show project repositories for this account | PORTFOLIO | action:list_repos | `ERROR` | ERROR | ERROR | - |
| list my repos on github | PORTFOLIO | action:list_repos | `list_repos` @0.95 | MATCH |  | - |
| show all of my repos | PORTFOLIO | action:list_repos | `list_repos` @0.95 | MATCH |  | - |
| what's changed since last week | QUERY | action:changes_query | `changes_query` @0.95 | MATCH |  | - |
| show me the changes since last monday | QUERY | action:changes_query | `changes_query` @0.95 | MATCH |  | - |
| show me everything that's changed | QUERY | action:changes_query | `changes_query` @0.95 | MATCH |  | - |
| any changes since the last deploy | QUERY | action:changes_query | `changes_query` @0.92 | MATCH |  | - |
| give me the activity since yesterday's standup | QUERY | action:changes_query | `changes_query` @0.92 | MATCH |  | - |
| any updates since this morning | QUERY | action:changes_query | `changes_query` @0.95 | MATCH |  | - |
| what needs attention right now | QUERY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| this project needs my attention today | QUERY | action:attention_query | `attention_query` @0.85 | MATCH |  | - |
| show me what needs the most attention | QUERY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| the items that need attention haven't been touched | QUERY | action:attention_query | `attention_query` @0.85 | MATCH |  | - |
| please list the attention items for review | QUERY | action:attention_query | `attention_query` @0.95 | MATCH |  | - |
| which repository is my default | QUERY | action:get_default_repo | `get_default_repo` @0.95 | MATCH |  | - |
| please show my default repository | QUERY | action:get_default_repo | `get_default_repo` @0.99 | MATCH |  | - |
| my default repository | QUERY | action:get_default_repo | `get_default_repo` @0.95 | MATCH |  | - |
| what do you know about my work habits | MEMORY | action:pull_insights | `pull_insights` @0.95 | MATCH |  | - |
| tell me what you've learned about my habits | MEMORY | action:pull_insights | `pull_insights` @0.95 | MATCH |  | - |
| what insights do you have about my productivity | MEMORY | action:pull_insights | `pull_insights` @0.95 | MATCH |  | - |
| show me what you've learned about my preferences | MEMORY | action:pull_insights | `pull_insights` @0.95 | MATCH |  | - |
| what patterns have you noticed in my work | MEMORY | action:pull_insights | `pull_insights` @0.95 | MATCH |  | - |
| what have you noticed about my habits lately | MEMORY | action:pull_insights | `pull_insights` @0.95 | MATCH |  | - |
| what branch am i on right now | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| which branch are we on at the moment | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| can you tell me the current branch | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| what's the working tree status | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| are there any uncommitted changes | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| do we have a dirty working tree | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| are we ahead of origin right now | QUERY | action:local_git_status_query | `local_git_status_query` @0.85 | MATCH |  | - |
| are we behind upstream at all | QUERY | action:local_git_status_query | `local_git_status_query` @0.72 | MATCH |  | - |
| do we have any unpushed commits | QUERY | action:local_git_status_query | `local_git_status_query` @0.92 | MATCH |  | - |
| can you show the local git status | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| please run git status for me | QUERY | action:local_git_status_query | `local_git_status_query` @0.95 | MATCH |  | - |
| show me my productivity report | QUERY | action:productivity_query | `productivity` @0.95 | MATCH |  | - |
| can you share my productivity metrics | QUERY | action:productivity_query | `productivity` @0.95 | MATCH |  | - |
| i'd like to check my productivity this week | QUERY | action:productivity_query | `productivity` @0.95 | MATCH |  | - |
| what have we created so far | QUERY | action:session_activity_query | `session_activity_query` @0.92 | MATCH |  | - |
| what did we make earlier | QUERY | action:session_activity_query | `session_activity_query` @0.85 | MATCH |  | - |
| what did i create this session | QUERY | action:session_activity_query | `session_activity_query` @0.95 | MATCH |  | - |
| what did we do this session | QUERY | action:session_activity_query | `session_activity_query` @0.95 | MATCH |  | - |
| what issues did we open during the call | QUERY | action:session_activity_query | `session_activity_query` @0.85 | MATCH |  | - |
| Write a short update for the client CEO on where we are | SYNTHESIS | action:write_stakeholder_update | `write_stakeholder_update` @0.95 | MATCH |  | - |
| help me setup my projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| help me setup projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| How do I setup my projects? | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| setup my projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.92 | MATCH |  | - |
| help me set up my portfolio | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| Help me set up my projects | GUIDANCE | action:get_contextual_guidance | `get_contextual_guidance` @0.95 | MATCH |  | - |
| When did I complete the API migration? | STATUS | action:check_completion_status | `check_completion_status` @0.95 | MATCH |  | - |
| When did I complete the migration? | STATUS | action:check_completion_status | `check_completion_status` @0.95 | MATCH |  | - |
| When did we launch the beta? | STATUS | action:check_completion_status | `check_completion_status` @0.72 | MATCH |  | - |
| Who are you and what do you do? | IDENTITY | action:get_identity | `get_identity` @0.95 | MATCH |  | - |
| What's your name? | IDENTITY | action:get_identity | `get_identity` @0.99 | MATCH |  | - |
| what date did I finish the onboarding project | STATUS | action:check_completion_status | `check_completion_status` @0.92 | MATCH |  | - |
| show me when we shipped the API | STATUS | action:check_completion_status | `shipped_this_week` @0.72 | MISMATCH |  | - |
| when was the migration completed | STATUS | action:check_completion_status | `check_completion_status` @0.85 | MATCH |  | - |
| how long ago did we ship the dashboard | STATUS | action:check_completion_status | `check_completion_status` @0.85 | MATCH |  | - |
| show my archived projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH |  | - |
| show archived projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH |  | - |
| view my archived projects | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.99 | MATCH |  | - |
| show my projects | PORTFOLIO | action:list_projects | `list_projects` @0.95 | MATCH |  | - |
| list my archived projects (show all names) | PORTFOLIO | action:list_archived_projects | `list_archived_projects` @0.95 | MATCH |  | - |
| What date did I finish the database project? | STATUS | action:check_completion_status | `check_completion_status` @0.92 | MATCH |  | - |
| How long ago did I finish the redesign? | STATUS | action:check_completion_status | `check_completion_status` @0.92 | MATCH |  | - |
| When was the auth refactor shipped? | STATUS | action:check_completion_status | `check_completion_status` @0.92 | MATCH |  | - |
| list my archived projects and summarize my current work | PORTFOLIO | plan | `PLAN[list_archived_projects→get_project_status]` | MATCH | PLAN[list_archived_projects→get_project_status] | - |
| list all projects | PORTFOLIO | action:list_projects | `list_projects` @0.99 | MATCH |  | - |
| view my projects | PORTFOLIO | action:list_projects | `list_projects` @0.95 | MATCH |  | - |
| summarize my current work and I need the archived list  | STATUS | plan | `PLAN[session_activity_query→list_archived_projects]` | MATCH | PLAN[session_activity_query→list_archived_projects] | - |
| Where did you get that from? | PROVENANCE | action:explain_suggestion | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| How did you know about that? | PROVENANCE | action:explain_suggestion | `explain_trust` @0.85 | MISMATCH |  | - |
| What made you mention the priority? | PROVENANCE | action:explain_suggestion | `explain_suggestion` @0.92 | MATCH |  | - |
| How do you know about my schedule? | PROVENANCE | action:explain_suggestion | `explain_trust` @0.95 | MISMATCH |  | - |
| Why is that on your list? | PROVENANCE | action:explain_suggestion | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| Based on what? | PROVENANCE | action:explain_suggestion | `CLARIFY` @0.95 | MISMATCH | CLARIFY | - |
| What's that based on? | PROVENANCE | action:explain_suggestion | `CLARIFY` @0.5 | MISMATCH | CLARIFY | - |
| hide the project Beta | PORTFOLIO | action:archive_project | `archive_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| put the old project away | PORTFOLIO | action:archive_project | `archive_project` @0.85 | MATCH |  | execute:MISMATCH(none) |
| restore project Epsilon | PORTFOLIO | action:restore_project | `restore_project` @0.99 | MATCH |  | execute:MISMATCH(none) |
| unarchive the old project | PORTFOLIO | action:restore_project | `restore_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| bring back my archived project | PORTFOLIO | action:restore_project | `restore_project` @0.72 | MATCH |  | execute:MISMATCH(none) |
| search projects for budget | PORTFOLIO | action:search_projects | `search_projects` @0.99 | MATCH |  | - |
| find project deadline | PORTFOLIO | action:search_projects | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| add a new project | PORTFOLIO | action:add_project | `add_project` @0.95 | MATCH |  | execute:MISMATCH(none) |
| I'd like to start a new project | PORTFOLIO | action:add_project | `add_project` @0.95 | MATCH |  | ambiguous:MISMATCH(none) |
| what's your name | IDENTITY | action:get_identity | `get_identity` @0.95 | MATCH |  | - |
| your role | IDENTITY | action:get_identity | `get_identity` @0.95 | MATCH |  | - |
| what do you do | IDENTITY | action:get_identity | `get_capabilities` @0.95 | MISMATCH |  | - |
| tell me about yourself | IDENTITY | action:get_identity | `get_identity` @0.95 | MATCH |  | - |
| introduce yourself | IDENTITY | action:get_identity | `get_identity` @0.95 | MATCH |  | - |
| edit the meeting notes document | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| modify the status document | EXECUTION | action:update_document_query | `update_document` @0.85 | MATCH |  | execute:MISMATCH(none) |
| change the spec doc | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| add to the notes document new items | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| append to the log doc | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| update project plan with new deadline | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| edit the report with corrections | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| modify the onboarding checklist with the new steps | EXECUTION | action:update_document_query | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| change the title of issue 108 to test new regressions | EXECUTION | action:update_issue | `update_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| set the title of 7 to Fix login | EXECUTION | action:update_issue | `update_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| rename 7 to Fix login | EXECUTION | action:update_issue | `update_document` @0.6 | MISMATCH |  | execute:MISMATCH(none) |
| change the title of 7 to Fix login | EXECUTION | action:update_issue | `update_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| Tell me about Notion | QUERY | action:get_feature_info | `get_feature_info` @0.85 | MATCH |  | - |
| How does the Slack integration work? | QUERY | action:get_feature_info | `get_feature_info` @0.95 | MATCH |  | - |
| What is the Notion integration? | QUERY | action:get_feature_info | `get_feature_info` @0.95 | MATCH |  | - |
| I'd like to learn more about the GitHub integration. | QUERY | action:get_feature_info | `get_feature_info` @0.95 | MATCH |  | - |
| Can you give me information about the Slack integration | QUERY | action:get_feature_info | `get_feature_info` @0.95 | MATCH |  | - |
| Draft a status update for the board | SYNTHESIS | action:write_stakeholder_update | `write_stakeholder_update` @0.95 | MATCH |  | - |
| Write something to send to Jake about the beta timeline | SYNTHESIS | action:write_stakeholder_update | `write_stakeholder_update` @0.85 | MATCH |  | - |
| I need a stakeholder update on the alpha program | SYNTHESIS | action:write_stakeholder_update | `write_stakeholder_update` @0.92 | MATCH |  | - |
| finish todo about deployment | EXECUTION | action:complete_todo | `complete_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| Can we just mark done here? | EXECUTION | action:complete_todo | `CLARIFY` @0.4 | MISMATCH | CLARIFY | ambiguous:MISMATCH(none) |
| complete todo for the deploy checklist | EXECUTION | action:complete_todo | `complete_todo` @0.92 | MATCH |  | execute:MISMATCH(none) |
| use mediajunkie/piper-morgan-product as my default repo | EXECUTION | action:set_default_repo | `set_default_repo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| make mediajunkie/piper-morgan-product my default repo | EXECUTION | action:set_default_repo | `set_default_repo` @0.99 | MATCH |  | execute:MISMATCH(none) |
| My default repo should be mediajunkie/piper-morgan-prod | EXECUTION | action:set_default_repo | `set_default_repo` @0.99 | MATCH |  | ambiguous:MISMATCH(none) |
| Actually, change the title to 'Implement full-text sear | EXECUTION | action:update_issue | `CLARIFY` @0.4 | MISMATCH | CLARIFY | execute:MISMATCH(none) |
| Also we should call it out in the release notes | EXECUTION | floor | `CLARIFY` @0.4 | MATCH | CLARIFY | - |
| Create a GitHub issue: "Served check colon quotes" in d | EXECUTION | action:create_issue | `create_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| Create a GitHub issue: "Served check bare form" | EXECUTION | action:create_issue | `create_issue` @0.85 | MATCH |  | execute:MISMATCH(none) |
| Show me that issue. | QUERY | action:review_issue_query | `CLARIFY` @0.3 | MISMATCH | CLARIFY | - |
| Update issue #123 | QUERY | action:update_issue | `update_issue` @0.6 | MATCH |  | execute:MISMATCH(none) |
| Find time for a 1:1 with the team lead | QUERY | floor | `NONE` @0.95 | MATCH | NONE | - |
| Analyze this document | ANALYSIS | action:analyze_document | `analyze_document` @0.85 | MATCH |  | - |
| What does this document say? | ANALYSIS | action:summarize_document | `CLARIFY` @0.4 | MISMATCH | CLARIFY | - |
| Summarize this file | SYNTHESIS | action:summarize_document | `summarize_document` @0.85 | MATCH |  | - |
| Analyze the document called PRD Writing Guidelines | ANALYSIS | action:analyze_document | `analyze_document` @0.95 | MATCH |  | - |
| draft an issue: login page fails to load on Safari | EXECUTION | action:create_issue | `create_issue` @0.95 | MATCH |  | execute:MISMATCH(none) |
| show all my to-dos | QUERY | action:list_todos_query | `list_todos_query` @0.99 | MATCH |  | - |
| show my completed to-dos | QUERY | action:list_todos_query | `list_todos_query` @0.85 | MATCH |  | - |
| add a to-do to polish the barometer due Dec 28 | EXECUTION | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| add a to-do to polish the barometer due December 28 | EXECUTION | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| add a to-do to wax the oar locks due Dec 28th | EXECUTION | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| add a to-do: quill the ferret due Dec 28 | EXECUTION | action:create_todo | `create_todo` @0.95 | MATCH |  | execute:MISMATCH(none) |
| bake the loaf done | EXECUTION | action:complete_todo | `NONE` @0.95 | MISMATCH | NONE | ambiguous:MISMATCH(none) |
| I finished polish the lamp | EXECUTION | action:complete_todo | `NONE` @0.85 | MISMATCH | NONE | ambiguous:MISMATCH(none) |
| I finished polish the lamp today | EXECUTION | action:complete_todo | `complete_todo` @0.72 | MATCH |  | ambiguous:MISMATCH(none) |
| I finished the book | CONVERSATION | floor | `NONE` @0.95 | MATCH | NONE | - |
| dinner done | CONVERSATION | floor | `NONE` @0.95 | MATCH | NONE | - |
| I finished the thing | CONVERSATION | floor | `NONE` @0.85 | MATCH | NONE | - |

## Framing score (#1970 step (1)/(6))

Per-value denominators (m-44) — rows with NO framing expectation (most of the corpus: READ actions, DESTRUCTIVE actions, REVIEW rows, anything the expected-framing mapping doesn't cover) are counted separately below, never folded into either side of the table.

| expected framing | matched | expected | rate |
|---|---|---|---|
| execute | 0 | 84 | 0% |
| ambiguous | 0 | 7 | 0% |
| compose | 0 | 0 | — |
| (no expectation) | — | 571 | — |
