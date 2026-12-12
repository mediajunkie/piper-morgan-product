# Documents and projects: the gap as candidate epics

- **Author**: Arch (Chief Architect), 2026-12-05, for xian's step 3 (PPM 01M93MZCSK).
- **Built on**:
  - xian's answers of 12-05: `docs/internal/product/document-model-decisions-xian-2026-12-05.md`;
  - my comparison: `document-mux-comparison.md`;
  - the built picture: `document-implementation-map.md`;
  - PDR-102's constraints C1 to C8;
  - the three projects reads, put side by side on Exec's `projects-vision-alignment-2026-12-04.html`.
- **What this is**: the gap between his answers and what is built, cut into candidate epics. Each says what it builds, what it waits on, and a size class. The sizes are S (days), M (a week or so) and L (several weeks); Lead's feasibility read will correct them. These are candidates for PPM's plan, not rulings, except where a line says "Arch rules". CXO adds the person's side and Lead the order.

## The gap in one paragraph

Piper holds documents in three places that never meet:
- **uploads** (`uploaded_files`), which a person sees, can summarize, and which are never indexed;
- **saved outputs** (`artifacts`), which are the vision's generated documents;
- **an index** (`pm_knowledge` with its `documents` anchor rows), which only an operator CLI writes.

Chat's "search documents" goes to Notion. Nothing relates a document to a project or a chat.

xian's answers ask for:
- one concept of a document, whatever its source;
- uploads indexed;
- search over every document Piper holds;
- documents reached through associations, not owned by one bucket.

So the work is less about new features than about joining what exists and putting one identity under it.

## Document epics

### D1. One document record (identity and naming)
- **Builds**: one parent record per document, with its source on it (C1: uploaded, generated, federated). The `documents` anchor row gains `uploaded_file_id` (2226's condition (m)) and a link to an `artifacts` row for generated documents. It also gets the fields a connector document will need (C2: connector, item, version), left empty until a connector writes them. Replies say "document" with one meaning.
- **Removes the dead code**: the domain `Document` (no table, no caller), `templates/documents.html` and `document_window.html`, `processors.py`'s second chunker, `upload_pdf`, and the unfiltered `DocumentIngester.search` readers (map section 5).
- **Waits on**: nothing. D2 should land first or with it, so erase follows the new link.
- **Size**: M (one migration, a backfill of the link for existing anchor rows, the dead-code deletions with the ratchet).

### D2. Erase and derived data follow the document (2465, C7)
- **Builds**: the 2465 fix, so erase never deletes chunks another owner still reads (shared base ids). Derived data (chunks, embeddings, summaries) is deleted with its document and its account, pinned. Any new table from D1 or D4 joins `erase_user.py`'s plan (the architecture ratchet enforces it). It lines up with 2158 (account deletion in the product).
- **Waits on**: nothing. **It gates D3**: no upload is indexed until erase is right for indexed uploads.
- **Size**: S to M.

### D3. Uploads are indexed, locally (2226)
- **Custody (HOST, CXO, 12-05):** D3b, indexing an upload by default, doesn't ship before D3a, local embedding. Until D3a a default index would send the file's text to the account's provider. The say-so line ("on this server … nothing was sent anywhere else") is true only after D3a.
- **Builds**:
  - local MiniLM embeddings in their own collection (2226 as planned, C3: no hosted embedding vendor);
  - ingest on upload for every type the upload extractor reads (2443's one table feeds both), not PDF only;
  - a chunk size that fits MiniLM's window (today's chunks are 1,000 words against a 256-token window, map 2.3);
  - the duplicated enrichment call removed (map 2.3);
  - the index survives deploys (2244; its last row is xian's CLI check).
- **xian, 12-05 (PPM 01M93N72CM):** for 1.0, uploads are indexed by default, and Piper says that it indexed them. Asking first, an "always" switch and per-document exceptions are future features (2535, Dot Releases).
- **Waits on**: D2 and D1's `uploaded_file_id`. Lead reads 2226's feasibility; it is planned with no code yet.
- **Size**: L.

### D4. Associations, not buckets
- **Builds**: a document can be associated with any number of projects, and with a chat. A chat reaches a document in one of three ways (xian's answer 3):
  - inherently;
  - through an association (the chat's project to the document's project);
  - explicitly, because the person added it to the chat.

  Provenance (which chat ingested it) is kept as a fact, never as ownership. One rule holds throughout, and **Arch rules it**: access by association is decided in code from the stored links. The model never decides whether a chat may read a document (ADR-080).
- **Data-model options (xian's open question: documents first or general across objects):**

| Option | Shape | Gains | Costs |
|---|---|---|---|
| **A. Typed link tables, documents first** | `project_documents (project_id, document_id, created_by, ratified)` and `conversation_documents (conversation_id, document_id, …)`, real foreign keys, the `project_repository_links` pattern | Real FKs and cascades, a simple erase plan, proven pattern, small | Each new object pair is a new table |
| **B. One general association table** | `associations (subject_type, subject_id, object_type, object_id, kind, created_by, ratified)` | Any object to any object, which matches "one concept, universal" and the spatial model's links | No FK integrity (polymorphic ids), so erase and access must sweep by type. Every reader must filter by type and owner, and a missed filter reads another person's link |
| **C. Reuse the knowledge graph's edges** | `KnowledgeEdgeDB` | It already exists | It's behind `ENABLE_KNOWLEDGE_GRAPH` (off), its ownership rules weren't designed for access decisions, and it would be a second meaning for those edges |

  **HOST's custody rule (01M93NKYJ1), part of D4:** an association never confers access. Every read through the association service still checks that the reader owns the document, or was given it by the owner. A project shared by two people doesn't make either person's documents the other's (a pin, and CXO's served bar).

  **Settled by xian (12-05, Gall's law): documents first, in a shape that can generalize. That's option A behind one small association service.** Callers ask the service "which documents can this chat reach", never a table. A general model (B) can then replace the tables later without touching a caller. Both tables carry `created_by` (person or Piper) and `ratified` from day one, so "Piper proposes, the person ratifies" (his projects lean) needs no migration later. Go to B when a third object type needs associations, not before.
- **Waits on**: D1 (a document id to associate). Not on D3.
- **Size**: M for A, L for B.

### D5. Search covers every document Piper holds (source-agnostic)
- **Builds**:
  - chat's "search documents" searches Piper's own index, which covers uploads (after D3) and generated documents. Notion becomes one source among them, reached through the same entry once it's a federated source, never the meaning of "search";
  - the `search_notion` alias stops being the target of `search_documents`;
  - the reply names the documents it answered from, rendered by code from what retrieval returned (C4, ADR-080), never written by the model.
- **Words before D3 (CXO 01M93N5J27):** today's reply stands, because it is true: chat says it can't search the files you've uploaded. The source-agnostic reply ("I searched {sources}… I didn't search {source}, because…") ships with the index, not ahead of it. So there is no separate words-first step.
- **Waits on**: D3 for uploads to be in it. The routing change is a rule-7 candidate (catalog change, both providers).
- **Size**: M.

### D6. What Piper kept is visible and removable (C8)
- **Builds**: per document, a place to see what Piper learned (its index entries, summaries) and remove it. The removal says it removes Piper's copy, not the original. It is keyed by `documents.uploaded_file_id`.
- **Waits on**: D3 (there's nothing kept until uploads are indexed) and D1.
- **Size**: S to M.

### D7. Reading long files in pieces (2534; xian: "yes and yes", a Production need)
- **Builds**: summary and question read the whole document in pieces, map then reduce, instead of the first 3,000 or 4,000 characters (map 2.6). The reply says how much it read only when a cap stopped it (2444). The mechanism is ruled on 2534 (Arch, 12-05).
- **Waits on**: nothing. It uses plain text pieces with no embeddings, so it doesn't wait for D3. The splitter is one helper that D3's chunker reuses, so it isn't built twice.
- **Size**: M.

### D8. Document viewer and lifecycle (712, 713)
- **Builds**: the vision's Document Viewer and lifecycle states on a document.
- **Waits on**: D1. Nothing in his 12-05 answers asks for it now.
- **Size**: M. A later candidate.

## Projects epics

These follow from his 12-05 answers and the three reads. **Updated 2026-12-11:** there is no projects sketch to wait for. xian, quoted by Exec (mail 01M9M0W3XF): "Not sure there is a project sketch to narrate. I think that was my misunderstanding that we were discussing the document sketch at the time, which was proven moot." P1 to P3 are gated by nothing but sequencing (PPM). Their open design questions belong to sprint 4 goal 4's shared-vision step, not to his narration.

- **P1. Products and projects, many to many (PDR-003's target).** What's built (corrected 12-11): no product store at all. The `products` table was dropped as dead in 1797, and `work_items.product_id` is a bare column no code reads. His answer says neither comes from the other. It needs a link table (D4's pattern) and a migration of today's grouping. **Size**: M. **Waits on**: sequencing only. His 12-05 answer already gives the target (neither comes from the other).
- **P2. Piper proposes, the person ratifies (assembled projects).** A proposed project, or a proposed association, is stored with `ratified = false`. It's never spoken of as the person's until ratified (CXO's commitment). D4's `created_by` and `ratified` columns are the same mechanism for documents. **Size**: L. **Waits on**: sequencing, plus one design read: what "place" means in practice, settled in goal 4's shared-vision step.
- **P3. Lists as a primitive, simple lists exposed.** `lists` and `list_items` exist (models.py). Todo lists are one type. Exposing simple lists is mostly UX. **Size**: S to M. **Waits on**: his yes to exposing them.
- **Shared projects** stay out, as he said ("not the focus yet").

### Projects gap read (Arch, 2026-12-11, sprint 4 goal 4 step 3; issues 2628, 2629, 2630)

Source read at origin/main 12-11. Served pages not clicked (signed out, `/lists` answers 401).

**P3, simple lists (2630).** xian's 12-05 line was that simple lists "aren't exposed in the UX but could be". The code says the page half already exists:
- `/lists` is in the user menu ("Your work", beside To-dos, Projects and Documents) and served by `ui.py`.
- The page creates, renames and deletes lists. It adds text items through `POST /api/v1/lists/{id}/items`, which stores a plain `items` row with the person's text. A to-do is a subtype of the same `items` table (`TodoDB(ItemDB)`, `todo_items`). So "todo lists are a type of list" is how it's stored.
- **Not built:** chat reach. No chat handler or workflow entry passes a `list_id`, or names a list. "Add milk to my groceries list" has no path. `TodoManagementService` takes a `list_id`, but chat never passes one.
- **Also present and unused:** `lists.project_ids` (JSONB, GIN-indexed). It's an old, unratified list-to-project link that no page or chat reads.
- **My read: P3 is (b), chat reach, size S to M.** Make a list, add, read and remove an item, by the list's name, owner-scoped, through the WorkflowEntry rail (no new elif). (a) isn't P3's: lists become a place's contents through the association model once it generalizes (P2). `lists.project_ids` is then migrated into it or dropped, never read as an association in the meantime. Before scoping, Web should click `/lists` on beta (make a list, add two items, reload). xian may not know the page exists; PPM shows him in the sequence mail.

**P1, products and projects (2628).**
- A product becomes a stored object again: `products (id, owner_id, name, description, timestamps)`, unique name per owner, every read owner-checked. That's the same shape as `projects`, without integrations.
- The link is D4's option A: one more typed table, `product_projects (product_id, project_id, created_by, ratified)`, with real FKs, **behind the same association service**. Callers never read the table.
- On D4's "go to B when a third object type needs associations": products are that third type. I still keep A for P1, because a typed table with real FKs is cheaper to erase and check than a polymorphic one, and the service hides the choice. The move to B is decided at P2, where Piper proposes links across several object types at once.
- `work_items.product_id` is left alone (work items are unlinked, 12-09), and dropped in the same migration if 2158's erase plan agrees.
- Migration: one, with HOST's custody read and xian's word. Erase (2158) and export (2159) gain the two tables. **Size M. After D4.**

**P2, Piper proposes, the person ratifies; place (2629).**
- Projects have no `created_by` or `ratified` today. Adding them, so a Piper-proposed project exists unratified and is never spoken of as the person's, is small. The proposing is the large part: what signal makes Piper propose a project or a link, and where a proposal appears (CXO).
- "Place" (xian 12-05: "more a room with things in it, or where discussions happen") is, in data terms, a project as the subject of associations: its documents (D4), its chats, its lists and to-dos, and its products (P1). A chat inside a project reaches those things through the association rule. Access is decided in code from stored links, and an association never confers access (HOST).
- So P2 depends on D4 and P1, and it's where the A-versus-B decision is made. **Size L.** CXO owns how a proposal shows and is ratified, and how the room reads to a person.

**Order:** P3's chat reach any time (independent of D4). P1 after D4. P2 after P1.

## Order, as the dependencies give it

**Lead's feasibility read (01M93NAXD4), taken into the order:** D3 is three pieces: D3a, the local embedding function and the new collection; D3b, ingesting an upload; D3c, every readable type. D1's and D2's schema changes and D3a's re-embed are planned as **one pass**: one migration on `documents` (xian's word for the promotion that carries it) and one index rebuild, not three. Two prerequisites aren't code, and both are xian's hand: 2244's "an ingest survives a deploy" row served on beta, and a current free-memory read of the beta machine. Fly-CPU embed time and the int8 versus fp32 retrieval check are measured before a date is put on D3.

1. **Now, in parallel:**
   - D2 (erase correctness);
   - D1 (one record);
   - D4 option A (it needs only D1).
2. **Then:** D3 (local embeddings and indexing), the long pole, Lead's feasibility read.
3. **Then:** D5's real search and D6. D7 (2534) can run alongside step 1, since it doesn't wait on D3.
4. **When PPM sequences them:** P1 to P3 (no sketch gates them, 12-11).
5. **Later:** D8.

## Verified how

All six documents named at the top were read this hour, with the PDR-102 constraint lines and the alignment page's text.

Code read this hour:
- the link-table pattern: `ProjectRepositoryLinkDB` (models.py 1554);
- `ConversationLinkDB` (models.py 1929): a parked conversation-graph table, read or written by nothing;
- `KnowledgeEdgeDB` (models.py 2170);
- the `lists` and `list_items` tables.

`gh issue view` on 2226, 2465, 712, 713, 2158 and 2244: all OPEN.

The map's file and line citations are from 11-26 and were not re-read today. Sizes are my estimates, unverified, for Lead to correct.
