# xian's projects vision, as PPM understands it (step 1 read, 12-04)

**Author:** PPM, on Exec's ask (01M914GYSD22AGVAYTMMPASW4X). Written before reading Arch's or CXO's pages, as asked. Sources I re-read for names only: PDR-003's header, PDR-102's quoted words from xian, and the MUX concept-model file's headings. The rest is my understanding, and where I'm unsure I say so.

## What the vision is, in my words

A project in Piper isn't a folder or a task list. It's the place where a piece of work lives, and Piper understands it as a whole:
- what it's for (the product it serves);
- what's in it: conversations, documents in all their sources, work items, the repositories and calendars it touches;
- who and what took part;
- where it is in its life.

Piper is a colleague who works *inside* that place:
- it knows what belongs to the project without being told each time;
- it can make things for it (artifacts, written back to the source when the source is a connector);
- it notices what's emerging;
- when the work ends, it keeps what was learned rather than the clutter ("composting").

The person owns all of it, including what Piper learned (PDR-102: "knowledge accrues in data you own, not on a vendor's server"). Their own tools (GitHub, Calendar, Notion, their own chat) are where much of the material lives. Piper federates it rather than copying it into a silo.

## The three ideas I think are most distinctive

1. **Objects have a life, and Piper tends it.** Things move through stages, from noticed to proposed to active to done to composted, and the end is a learning, not a deletion. No tracker I know models "what did this project teach us" as a first-class outcome. (Our skills already name the stages: propose-feature takes NOTICED to PROPOSED, compost-review reads COMPOSTED.)
2. **One concept per thing, whatever its source.** A document is one thing to the person whether they uploaded it, Piper wrote it, or it lives in GitHub (PDR-102 C1). The same goes for work items in Piper versus in the person's own tracker. The project holds references across sources, and Piper reasons across them. Multi-tenant ownership is part of this: whose data each piece is, and what leaves with an account.
3. **The project is a place Piper inhabits, not a record it queries.** This is the spatial side, which I understand least well (see below). Piper has a sense of where it is and what's near: the "Entities experience Moments in Places" grammar I remember from the MUX work. That changes how it answers: it answers from inside the project's context, rather than searching a database for keywords.

## Where I'm unsure

- **The spatial model.** I can name it ("spatial intelligence" is protected, per a standing note), but I couldn't explain how a Place differs from a Project in the data model, or what a person would see differently because of it. This is my biggest gap.
- **Product versus Project versus Repository** (PDR-003, still DRAFT since February). I don't know whether xian sees Product as above Project, or as an optional lens. Today's build treats Project as the top container.
- **How much of the lifecycle is meant to be visible to the person** versus Piper's own bookkeeping.
- **Multi-party projects** (PDR-101, dormant): whether a project is meant to be shared between people, or one person's place that others' agents visit.
- **How today's todo-in-project build relates to "work items" in the vision.** My value read calls todos a testbed. I'm not sure xian sees project todos the same way.

The differences between this and Arch's and CXO's reads are the point, so I haven't checked mine against theirs.
