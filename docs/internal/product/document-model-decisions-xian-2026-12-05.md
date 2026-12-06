# Documents and projects: xian's answers, 12-05

**Source:** xian, in conversation with PPM, 12-05, after reading the prep: Exec's projects-vision alignment page, Arch's `document-mux-comparison.md` and CXO's `documents-person-side-cxo-2026-11-27.md`. Recorded by PPM, close to his words. **This is the record of his answers.** Where he left something open, it says so. Rulings that are Arch's, CXO's or Lead's to make are marked as theirs.

**His goal for the discussion:** what Production needs, an updated roadmap, and an updated plan for the Production milestone, expressed as epics.

**His read of the prep:** "Doc vision well preserved! … Arch captures it succinctly and well. … Very useful doc. I agree we can greenlight the things that don't even need discussion." "Overall excellent prep." He feels fully briefed and the team aligned. (PPM sent him the projects-vision page first, labelled as document prep. That was PPM's error, and it explains his confusion over which vision he hadn't stated: it was the projects vision.)

## Documents (the map's six questions)

1. **One concept per thing, whatever its source** (uploaded, generated, federated): yes. It's a document principle and probably a universal one, as with todos. Arch's "doesn't wait" list (section 4) is **greenlit**.
2. **Should an upload be indexed? Yes.** He can imagine an advanced exception later. Piper might also offer and wait for confirmation until the person says "do it always, stop asking", but he doesn't want to overdetermine that. **xian, `09:48`: the 1.0 goal is to index by default and say that it did.** Asking until "always" and per-document exceptions are possible future features for the Dot Releases milestone, if wanted (https://github.com/mediajunkie/piper-morgan-product/issues/2535). *Open (Arch, then PPM):* timing, since indexing needs the person's own OpenAI key until 2226's local embeddings, and 2465 must land first.
3. **What does a document belong to?**
   - **Distinguish buckets from tags or associations.** Looser is better.
   - Some documents transcend all projects.
   - **Which chat first ingested or started writing a document matters less than access.** A chat that needs a document's context, or the document verbatim, has access in one of three ways: inherently; inherited through an association (chat to project, document to project); or explicitly, added or selected and approved by the person.
   - **Start with documents (xian, `09:48`, Gall's law):** get associations right for one object type before generalizing. So this is associations, not ownership: Arch's 3.2 B (many to many) or a general association model, not A's single project. Provenance (D) is kept as a fact, not as ownership.
4. **Reading long files in pieces: yes, and it's a Production need** (xian, `09:48`, "yes and yes"). https://github.com/mediajunkie/piper-morgan-product/issues/2534.
5. **`.docx`:** done (2443).
6. **"Search documents" must not mean Notion.** That anchors on the first integration, at the wrong layer of the domain and object model. Search covers the documents Piper holds, whatever their source (uploaded, synthetic, federated). Notion is one source among them, when it's ready.

**The gap analyses** are all useful. They need to be synthesized, chunked and prioritized.

## Projects (step 1 of his projects work)

- **There's no stated projects vision** beyond what a thorough mining of the docs, logs and commits shows. "We can make it concrete now." His sources are his original fat-marker sketches, the MUX documents and the earlier flattening reviews. **He offers to narrate the original sketch, to be filed as his official word.**
- **Who proposes:** Piper proposes, and the person ratifies (his lean).
- **Place:** a metaphor in the spatial model. In some ways it replaces the folder: more a room with things in it, or where discussions happen, than a document binder.
- **Products versus projects:** neither proceeds from the other. Some products have several projects. Some projects have zero, one or more products.
- **Sharing** overlaps with the federated approach to documents and applies to every object Piper holds. It's not the focus yet.
- **Project todos** are an intersection of two Piper concepts, not yet expressed in the UX.
- **Lists are a primitive in the domain model**, and todo lists are a type of list. "Simple lists" aren't exposed in the UX but could be, and possibly should be.
- **One concept per thing** shows up in the alignment table as a project idea. It's a document principle, possibly universal, and its provenance in that table was unclear to him.

## How it connects

- The value-proposition v2 (`value-proposition-v2-2026-12-05.md`) step 5, federation views, is the same principle: Piper presents and participates in the person's existing paradigms rather than duplicating, fighting or siloing them.
- The process from here (xian's four steps):
  1. He reviews the prep: done.
  2. He re-tells the vision: for projects, through the narrated sketch.
  3. The team gives him the assessed gap, both from what's built and from the plan and roadmap.
  4. We plan together.


**xian, `16:48`:** "Agreed that at least for now no permission is automatically granted by adding a doc to a project (a future enterprise / teams feature might enable more complex permissioning but not today)."
