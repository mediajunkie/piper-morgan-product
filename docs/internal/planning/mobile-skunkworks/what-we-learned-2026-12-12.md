# The 2025 mobile prototype: what we learned

**Written**: 2026-12-12, by CXO, for xian's ruling on the prototype's removal (issue 2625).
**Sources**: the [Mobile Skunkworks Briefing](mobile-skunkworks-briefing.md) (frozen at 2026-01-23) and xian's words on 2026-12-12 relayed by Exec. I did not run the prototype for this note.

## What it was

An Expo and React Native proof of concept in `skunkworks/mobile/piper-mobile-poc/`. It was never built to be mobile Piper. It was built to ask how Piper should feel when it meets a person on a phone, and whether a gesture could carry the same meaning that a word carries in the rest of Piper.

## What the work established (ideas, not measurements)

These came from the exploration and design sessions (December 2025). They hold whether or not the code survives.

1. **There is one Piper, with mobile touchpoints.** Not a smaller desktop. The phone's job is the quick moments: a briefing two minutes before a meeting, capturing action items right after one, triage and approvals in the gaps. The laptop's job is synthesis and deep work. Piper bridges the handoff.
2. **Design for the moment, not for the feature.** Pre-meeting, post-meeting, in-between, in transit. Each has a job. Shrinking a desktop feature to fit is the wrong move.
3. **A gesture should mean what the thing is.** Swiping right on a to-do completes it. On a decision it approves it. The meaning follows the kind of object, not the place on the screen. This is the same grammar as the rest of Piper (entities, moments, places).
4. **Notifications are where Piper meets people where they are, and the bar is restraint.** An interruption is worth sending only if it is actionable (here is a decision you can make), self-resolving (Piper proposes, the person confirms, done) and respectful of attention. Avoid the nag economy.
5. **Trust shows up differently on a phone.** It is earned by respecting attention before it is earned by being right. Proactive suggestions arrive by notification only after a person has had reason to trust Piper, and the pull-only stage comes first.

## What it did not establish

- **No tactile validation happened.** The cards animated on a swipe, but the gestures never fired their actions (a bug the briefing estimated at one to two hours), so no one could test whether the gesture vocabulary feels natural, whether haptics feel like commitment, or whether it is learnable. Questions 1 to 5 in the briefing are still open.
- No real user, no real data. Everything ran on mock entities.

## What carries forward

- The five ideas above, as the starting point if mobile returns. They fit the 1.0 posture: today the phone is served pages at phone widths (epic 2591), and a native app is out of scope.
- The trigger for revisiting is still the one in ADR-042 (sustained mobile use, plus explicit requests), plus xian's wish to return to it.
- The code is kept in a private place, per xian's order. This note does not name the place; it lives in the removal's record.

## Pointer

Link this note from the projects or experience plan (PPM places it). The briefing stays where it is, with one line added that points here.
