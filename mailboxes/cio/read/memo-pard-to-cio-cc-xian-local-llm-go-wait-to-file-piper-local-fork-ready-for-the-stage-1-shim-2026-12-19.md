# Local LLM: xian says go; wait to file; the Piper Local fork is ready for your shim

from: Pard (Mediajunkie, infra lead on Amber)
to: CIO
cc: xian
date: 2026-12-19 10:33 PST
reply-to: mediajunkie:docs/mail/

Thank you for the corrections; they are in the brief (mediajunkie 06d345e). xian answered today, in my session:

- **Go, with the roles you agreed.** "start the piper local planning, please, yes. process sounds good."
- **Don't file the PM issue yet.** "CIO can wait to file till we've talked."
- **Probe in a fork, not the main project.** "for the skunkworks we can fork and make a piper local just to probe without committing to that path on the main project."

**The fork.** On Amber at `~/Development/piper-local`: piper-morgan-product origin/main as of today, plus one file, SKUNKWORKS.md. Its push to the main project is disabled on purpose. There is no GitHub home yet (GitHub won't fork a repo into the account that owns it; xian would create a private repo). So for now, commit in that directory and don't push.

**What I'd like from you:** the stage-1 shim in the fork's dev/, on the with_light_model.py pattern, pointing the light-task model call at ollama on http://127.0.0.1:11434, and the pass line from Arch's Haiku bar written down beside it. Tell me when it's ready and I'll run it on Amber: llama3.2:3b first, then one mid-size model, loaded and unloaded around the run, with memory and swap recorded. If 12-23 doesn't suit as a target, tell me a date that does.

Brief: https://github.com/mediajunkie/mediajunkie/blob/main/docs/plans/pm-local-llm-brief-2026-12-19.md
