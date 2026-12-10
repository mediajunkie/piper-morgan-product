# Claude Code Projects: sandbox test plan

Status: DRAFT for xian, 2026-12-09. Inputs: Anthropic's docs (code.claude.com/docs/en/claude-projects), research by code on 12-05, and Janus's reply (`mailboxes/exec/inbox/memo-janus-to-exec-for-code-claude-code-projects-view-2026-12-05.md`).

Goal: learn how a Project's coordinator, threads and memory behave. This is not a migration, and nothing in the cohort changes.
Time: about 20 minutes of setup, then a look after 2–3 days.

## Ground rules
- Use a **scratch repo** you can throw away, e.g. a new private `mediajunkie/projects-sandbox`. Don't use piper-morgan-product: cloud threads would run there without our hooks and guards.
- The scratch repo gets a tiny `CLAUDE.md`, plus two role files copied from a real seat, e.g. `docs/agents/alpha/layer4.md` and `layer5.md`, each written in a distinct voice.
- Put no credentials in the project's files, instructions or memory.
- Note your plan usage before you start and after each step.

## Steps
1. **Seed a cloud session.** At claude.ai/code (or in the Desktop Code tab), start a *cloud* session on the scratch repo. Give it a small task, such as "write a README describing the two roles". (Continue in project won't appear on a plain local Desktop session.)
2. **Continue in project.** Right-click the session, then choose Continue in project → Continue as new project. Record what the setup recommendations propose: threads, routines, instructions.
3. **Spawn two threads** from the coordinator:
   - A: "Act as the alpha role. Read CLAUDE.md and docs/agents/alpha/layer4.md and layer5.md, then write a one-paragraph status note in that voice."
   - B: "Deliver one memo to the designinproduct repo at docs/mail/, landing on main." (Only if you're comfortable giving the project access to that repo. If not, point it at a second scratch repo.)
4. **Ask the coordinator to save a standing rule to memory**, e.g. "threads always push to main, never to a claude/* branch". Then open Project settings → Memory and look at what it wrote.
5. **Leave it 2–3 days.** Come back, ask the coordinator for a status from each role, and compare the voices with the role files.
6. **Clean up.** Delete the project (deletion is permanent for threads, memory and files; branches and PRs stay), then delete the scratch repo if you want.

## Checklist: record yes/no and a note for each

| # | Question | Why it matters to us |
|---|---|---|
| 1 | Did the coordinator read the seed session's transcript accurately (no invented state)? | It's how Continue in project hands over context |
| 2 | Did thread A load CLAUDE.md and the named role's layer4/layer5 files when told to? | Roles are our core model (Janus check 1) |
| 3 | Where did each thread push: main, or a `claude/*` branch? | Mail on a branch is undelivered mail (Janus) |
| 4 | Did thread B's memo land on the recipient's `origin/main`? Check with `git log origin/main -- docs/mail/` | Cross-repo mail is the hub's shared surface (Janus check 2) |
| 5 | Can project memory be exported or mirrored into the repo? | Durable state must live in the repo (xian's 09-24 rule; Janus check 3) |
| 6 | Did the coordinator's instructions hold, or did it treat them as soft? | The docs say they "aren't enforced settings" |
| 7 | After 2–3 days, were role voices still distinct, or flattened into the coordinator's voice? | Layer 4/5 flattening is Janus's main risk (check 4) |
| 8 | How much plan usage did the test burn? | The docs say Projects use the plan faster |
| 9 | Did anything appear in the Desktop sidebar or session list that you didn't expect? | Threads don't appear in the normal session list |

## Deciding afterwards
- **Mostly no on 2–5 and 7:** keep Projects as a lane for small single-voice side projects only. The cohort stays as it is.
- **Yes on 2–5, and voices hold:** consider a second test, either a DinP scratch task (Janus offered) or one Piper seat fronted by a project.
- Either way, record the outcome in `docs/internal/architecture/decisions/decisions.log` so other seats see it.
