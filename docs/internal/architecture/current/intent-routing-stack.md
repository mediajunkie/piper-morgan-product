# The Intent Routing Stack — read this BEFORE touching LLM responses or intent handling

**Why this doc exists**: on 2026-07-08 the #1283 behavioral probe produced 12 apparent
routing failures, of which **7 were the investigator not knowing this stack existed** —
the probe measured one layer and mistook the other layers' work for breakage. The
static audit that preceded it modeled three vocabularies and missed a fourth. This doc
is the map that had to be rediscovered; the consult rule (CLAUDE.md Progressive Loading
table) exists so nobody re-derives it a third time.

**Consult rule**: working on ANY of — intent classification, action handlers, chat
response behavior, the dispatch rail, prompt vocabulary, routing tests — read this doc
first. If your change makes it stale, update it in the same commit (agent-who-notices
rule applies).

**Where a handler's body lives (issue 2580, from 2026-12-11).** The chat module is being split by intent family (plan: `docs/internal/architecture/plan-2580-chat-module-extraction-2026-12-09.md`). A handler named below as `IntentService._handle_x` may now be a one-line delegator, with its body in `services/intent_service/handlers/<family>.py` as `handle_x(svc, ...)`. Moved so far: the GitHub issue handlers (create, update, close, reopen, comment, review, list, with `_slotfill_issue_request` and `_router_list_issue_args`), in `handlers/github_issues.py`. Dispatch and registration are unchanged. A test that pins what a handler's code says reads it by name through `tests/utils/chat_path_source.py`. Moved code reads module-level names from the handlers module, so a test that patches one must patch it there.

## The chain (in execution order)

A user message traverses up to FOUR dispatch surfaces (plus a Stage-0 resolver in
front of them, and, on an unarmed turn, the live inversion router in front of that: row L); earlier surfaces win:

| # | Surface | Where | Nature | What it does |
|---|---------|-------|--------|--------------|
| L | **Live inversion router** (ADR-080; runs FIRST on unarmed turns, before Stage 0) | `services/intent/intent_service.py` (~line 2520) → `services/intent_service/inversion_live.py::consult_inversion_live` → `inversion_router.route` | LLM (one constrained call; **stateless**, no history) | On an UNARMED turn whose emission is an operation named live by `PIPER_INVERSION_LIVE_CATEGORIES` (op, `flip_group` or registry category; deployed via fly secrets, invisible to files), at or above threshold, and READ or in `FLIP_WRITE_ALLOWLIST` (`workflow_dispatcher.py`), it returns an Intent that REPLACES the classifier consult and enters the same rail (row 3). Everything else (armed turn, CLARIFY/NONE/REFUSED/error, sub-threshold, off-set, non-allowlisted write) falls through to row 0 unchanged. **#2112 (Arch 10-20): on a live landing the router's NONE stands.** When the consult declined with `router_none` at or above the threshold and the legacy chain then lands on something the router owns (the action is a live op by name, group or registry category; the category token is live; or every registry operation of that category is live, TEMPORAL's shape via `get_current_time` in `read_temporal`), `_should_route_to_floor` returns True before its category and canonical checks (`inversion_live.router_none_stands`, logged `router_none_stands`). A non-live landing, a routed-live turn, a CLARIFY/REFUSED/armed decline, or a sub-threshold NONE are unchanged. It calls `pre_classify` only as telemetry. **Standing condition (Arch 10-14):** a write whose turns depend on Stage 0's referent (e.g. `update_issue`) must not enter `FLIP_WRITE_ALLOWLIST` until the consult stands down on a Stage-0 referent; the stateless router cannot know which issue. |
| 0 | **B3 referent resolution** (Stage 0) | `services/intent_service/classifier.py` (`_resolve_issue_referent`), consulted at the TOP of **both** `classify_multiple` and `classify` — before `detect_multiple_intents`, before the classification cache, before surface 1 | Deterministic (regex detect + owner-scoped `session_activity` ledger read) | ADR-078 D2/OQ-3 (#1394): "change the title" / "add a label to it" after creating an issue THIS session resolves to the ledgered issue and emits `update_issue` directly. **Needs `session_id` as its own kwarg** (2026-07-20 fix: the chat path passes `session_id=` explicitly; it must NEVER ride in `context` — context injects into the LLM prompt and disables the classifier cache). Sits above the cache because referent messages are session-relative (a cross-session cache hit would bypass resolution); sits above `detect_multiple_intents` because that pre-classifier pattern-matches update-verb messages (e.g. "change the title to X" → `update_document_query`) and would otherwise return before B3 runs — the live Scenario-B turn-3 misroute mechanism. (That literal was deleted 2026-12-01, issue 2195; the ordering stays because a referent message is session-relative.) N-guards: no referent / fresh topic → falls through untouched; D4 intact (the LLM classifier never sees history). **Explicit-`#N` extension (#1411, 2026-08-09)**: an update-verb + issue-field message that NAMES its issue ("change the title of issue #108 to …") also resolves here (`_detect_explicit_issue_update`) — number bound from the message, repository bound opportunistically from the ledger iff THIS session created that same issue (else the handler slot-fills — and since 2026-08-13 the slot-fill consults the user's DEFAULT repo via `resolve_repo` (the first_contact/#1590 rail) before asking; **#1567 (2026-08-16)**: the "which repo?" dead-end is now a BINDABLE question — natural repo phrasing ("in the test-Piper-Morgan repository", quoted names, case-insensitive; bare names resolved against the user's actual repos via the #1327 `search_user_repositories` rail, default-name match first) extracts from the ORIGINAL ask (`repo_clarification.extract_natural_repo_name`; a user-NAMED repo that doesn't resolve ASKS, never falls to the default silently), and when no repo resolves at all the update/close handlers ARM the #1190 action-agnostic carrier (kind `issue_repo_question`, `services/intent_service/repo_clarification.py`) instead of refusing: the next turn's answer — bare `owner/name`, bare name, natural phrasing, or a same-operation restatement (restatement title/body slot-fills win) — binds at the pop seam and re-dispatches the ORIGINAL intent via `run_confirm_pending_action_workflow`; bare "yes" on the open form self-re-asks (the confirm re-dispatch lands back in the handler, which re-arms); a failed name lookup with a default repo set asks the closed "say 'yes' to use your default, owner/name" form; unrelated commands abandon via the pop and route normally (#1631 discrimination inherited at the generic seam). `_handle_close_issue_query` gains session threading (`run_close_issue_workflow`) + explicit-repo honoring (a named repo threads `owner/repo_name` through `get_issue`/`update_issue`; unnamed closes keep the router-internal resolution unchanged). The no-session refusal (teaching the routable `set my default repo to owner/name` phrase) remains the fallback. **#1641 (2026-08-18)**: the same carrier now serves the REMAINING call sites — the reopen + comment handlers get the identical shape (explicit/natural repo honoring, carrier armed on the router's no-repo dead-end, `session_id` threaded via `run_reopen_issue_workflow`; comment scans with the extracted comment TEXT scrubbed out so body prose never reads as routing); the three ANALYSIS 'repository not specified' dead-ends (`_handle_analyze_commits`/`_handle_generate_report`/`_handle_analyze_data`, shared consult in `_resolve_analysis_repository`) go explicit → slot-fill → natural phrasing → the #1411 default-repo consult → the carrier (non-issue-anchored form: `issue_number=None` + an `operation` phrase, e.g. "Which repository should I use to analyze commits?"), with the answer re-dispatching into the SAME analysis handler via the rail (`_ANALYSIS_QUERY_COHORT` entries now `pass_session_id=True`); and the create path resolves the natural "in the X repository" phrasing via the same extraction (owner/name slot-fill unchanged; a user-NAMED repo that doesn't resolve asks via the carrier — never silently falls to the default). Same date, clarify-first (PM ruling, decisions.log ~14:1x): a close-shaped unmapped status value ("status → Done") ASKS "By 'Done' do you mean close issue #N?" via the #1190 `pending_action` carrier (kind `unmapped_field_value_clarification`); "yes" dispatches `close_issue` through the same confirm path — no silent synonym mapping). Before this, the no-`#` form ("issue 108") was claimed by surface 1's document pattern (`change … to`) and the `#` form fell to the LLM (reachability = corpus). Guards: update verb + issue-field word required; any document noun (doc/readme/spec/…) declines; bare explicit `#N` withOUT the update-field shape still falls through untouched. |
| 1 | **Pre-classifier** | `services/intent_service/pre_classifier.py` | Deterministic (regex/pattern) | Intercepts known shapes BEFORE any LLM call — identity ("who am I?" → `get_identity`), insights (`pull_insights`), stakeholder updates (`write_stakeholder_update`), portfolio (`manage_portfolio`), status (`get_project_status`), standup, etc. Cheap, deterministic, and the reason "the LLM classified X wrong" is often unobservable in production: the LLM never saw the phrase. **#1527 delete-claim narrowing (2026-08-29)**: the PORTFOLIO delete-family patterns (delete / remove / get rid of) DECLINE via a negative lookahead (`REMINDER_TODO_NOUN_GUARD`) when the delete-target noun phrase carries reminder/todo vocabulary (reminder(s) / todo(s) / to-do(s) / task(s)) — PM live 2026-08-29: 'delete the reminder to hydrate' and the system-taught 'delete my hydrate reminder' were claimed by the greedy `\bdelete\s+…(.+)` capture into "couldn't find a project called '…'", three misroutes in one exchange, and because this surface runs before the Inversion consult the flip never saw them. Narrowing only — a guarded miss falls through BOTH pattern entry surfaces (`pre_classify` AND `detect_multiple_intents`, which consult the same PORTFOLIO_PATTERNS) to the LLM lane, whose delete_todo emission dispatches the #1666 DESTRUCTIVE rail family; no new pre-classifier claim was added (moratorium-clean: this removes deprecated-layer claims). Companion narrowing, exposed by the fix: REMINDER_QUERY_BLOCKERS gains the phrasal destructive verb "get rid of" so the released 'get rid of my reminders' cannot be claimed by the reminder LIST lane. Legitimate project deletes ('delete the alpha project') still claim; archive/hide/restore untouched. Regression: `tests/unit/services/intent_service/test_reminder_delete_misroute_1527.py` (both surface-1 entry points + e2e that the routed destination is the todo family and the #1666 title-bound confirm still arms). **#1738 portfolio-list subsumption (2026-09-12)**: `detect_multiple_intents` no longer emits a phantom STATUS/`get_project_status` sibling beside PORTFOLIO on list phrasings — "list my archived projects" matched both PORTFOLIO's list pattern (now the named `PORTFOLIO_LIST_PATTERN` constant) and STATUS's broad `\blist.*projects\b`, making every list-projects turn multi-intent; when the STATUS sibling failed, the orchestrator stapled "I wasn't able to check on project status…" onto a SUCCESSFUL listing (PM live 2026-09-09 v70; same rider as the #1431 screenshots). New `_apply_subsumption_filter` rule (the #1084 mechanism — no new claim, moratorium-clean) drops only `get_project_status`, only when the message matches the list claim, so a portfolio WRITE beside a genuine status ask keeps both. Regression: `tests/unit/services/intent_service/test_truncated_render_provenance_1738.py`. **#1884 widening (2026-09-24)**: the list-only condition left the same phantom on every OTHER portfolio verb — a bare 'archive project X in my portfolio' / 'add a new project…' / 'restore project X…' / 'link owner/repo to project X…' came out PORTFOLIO + a phantom STATUS (delete alone was already declined by #1756's DESTRUCTIVE_ASK_BLOCKERS on the STATUS lane), which #1763 found because it made a one-topic write a multi-intent turn. The rule is now: drop the `get_project_status` sibling iff (a) any PORTFOLIO intent survived the turn (any verb, `manage_portfolio` or `manage_repos`) AND (b) every STATUS_PATTERNS entry that actually matched the message is one of the nine project-noun overlaps (`my portfolio`, `my projects`, `current/active projects`, `project overview/landscape`, `show/list.*projects`, `projects.*working on`) rather than genuine status vocabulary (`project status`, `status update`, standup*, progress*). Consequently 'archive X and what's my project status?' keeps both — and so does 'list my archived projects and what's my project status', which the old literal-anywhere list check wrongly subsumed. The overlap set is a local inside `_apply_subsumption_filter`, not a `*PATTERNS` list, so `TestExtractionPatternRatchet` is untouched. Regression: `test_subsumption_portfolio_write_family_1884.py`. **#1755 span-aware TEMPORAL-skip on the multi-intent connect path (2026-09-24)**: `detect_multiple_intents` has an INTEGRATION_CONNECT_PATTERNS group (`[]` since the thirty-first deletion, 2026-10-29; #1505, 2026-09-12 — the single path's #1417/#1471 connect claim made reachable on the multi path, guarded by the shared `_integration_connect_match` so the #862 repo-lane and #1471 event-write blockers hold here too) checked BEFORE TEMPORAL_PATTERNS; a connect claim used to suppress the WHOLE TEMPORAL group (#1471's original rationale: 'connect my calendar' also matches the temporal `\bmy calendar\b` pattern on the SAME words, and without a skip the user gets a current-time phantom beside the setup guidance). That skip was GROUP-LEVEL, not span-aware, so a genuinely two-part message lost its temporal half too — 'what time is it? also connect my github' resolved to connect-only (found during the #1505 repro probe). The skip is now span-aware: `PreClassifier._temporal_disjoint_from_connect` retains the connect match's `.span()` (`connect_span`, hoisted above the loop) and checks every `TEMPORAL_PATTERNS` match (`re.finditer`, all patterns, all occurrences — not just the first hit per pattern) for one whose span is DISJOINT from `connect_span`; only a temporal match that OVERLAPS (or is contained in) the connect span stays suppressed, and a disjoint one falls through to the normal match-and-append logic. No new extraction pattern — reuses `TEMPORAL_PATTERNS` as-is; the `re.finditer` call passes a bare loop-variable pattern, never an inline literal, so `TestExtractionPatternRatchet`'s counter is unaffected. Append ORDER is priority-list order, not message-word order: `INTEGRATION_CONNECT_PATTERNS` precedes `TEMPORAL_PATTERNS` in `pattern_groups`, so the connect intent is always appended before a surviving temporal intent regardless of which half comes first in the actual text (same convention as the pre-existing greeting-before-connect order in the #1505 pins). The #1471 calendar-collision parity (temporal words CONTAINED WITHIN the connect span, e.g. 'connect my calendar') is unchanged, byte-for-byte. Regression: `tests/unit/services/intent_service/test_multi_intent_temporal_span_1755.py`; parity: `test_multi_intent_connect_1505.py`, `test_integration_connect_preclassifier_1417.py`. **Extraction-pattern ratchet**: argument-extraction-by-regex — this surface's pattern lists AND the handler-side slot-fills (`_slotfill_issue_request`, `todo_handlers`' todo/reminder extraction, `drafted_issue`'s answer patterns) — is interpretation-layer work: gate-side, corpus-deposit by default, enforced by `TestExtractionPatternRatchet` in `tests/test_architecture_enforcement.py` (added 2026-08-29, PM-ratified after the live round). **Pre-claim shadow probe (2026-09-02)**: this surface now carries an OBSERVATION layer — on a sampled claimed turn (`PIPER_PRECLAIM_SHADOW`, default OFF) the constrained inversion router is consulted post-claim and the agree/disagree line carries the claiming `*PATTERNS` list's NAME, the unit the narrowing schedule deletes at; see the pre-claim probe block below the #1677 entry. **#2271 hide literal deleted (2026-11-06, Arch decisions.log 14:09)**: 'hide … project' no longer claims at this surface; the classifier names `hide_project`, a rail alias of `archive_project`'s entry (exact-name archive, an offered near match, or an armed pick). Ledger: `scripts/inversion_phase3_deleted_patterns.json` (PORTFOLIO, misserved + surface-2 verified); ceiling 89 → 88. |
| 2 | **LLM classifier** | `services/intent_service/classifier.py` (`IntentClassifier.classify`) + `llm_classifier.py` | LLM | Emits an `Intent` (category + action + confidence). Its ACTION VOCABULARY is prompt-suggested, not enforced — it can and does emit paraphrase variants (probe evidence: `list_stale_prs`, `analyze_productivity`). |
| 3 | **Action rail** | `services/intent_service/workflow_entries.py` (`register_default_workflows`) → `workflow_dispatcher.get_action_workflows()`; consumed in `services/intent/intent_service.py::process_intent` | Deterministic dict lookup | If `intent.action` is a registered key (canonical or alias), dispatch pre-floor to that handler. 110 keys ≈ 32 handlers + aliases (census D count 2026-07-16; corrected 2026-08-02 by #1433 — the old "~86" sat stale for weeks, F24; +4 keys 2026-08-08, #1521 reminder-list cohort; +4 keys 2026-08-10, #1570 archived-projects list — `list_archived_projects` + 3 aliases, effect=READ, self-contained entry point; +4 keys 2026-08-16, #1624 uploaded-document summarize — `summarize_document` + 3 aliases, effect=READ, outwardness=PRIVATE: the first SYNTHESIS registry canonical, reached LLM-lane via the Phase-4 verb shim's one mapped SUMMARIZE cell (`(SUMMARIZE, "document")`) or classifier.py's bare-`summarize` normalization; the handler calls the SAME `handle_summarize_document` the REST route uses, resolves "the document" via the un-orphaned `FileResolver` (owner-scoped since #1312), answers deterministically-honestly when no upload resolves, and returns None (rail fall-through to the #1187 SYNTHESIS floor path) for issue/commit-shaped requests. Every OTHER summarize source stays floor-by-#1158; the dormant `_handle_summarize` + IntentEnricher + the never-fired summarize template rows were deleted in the same change — forensics: `docs/internal/operations/summarize-intent-forensics-2026-08-15.md`; +3 keys 2026-08-19, #1666 delete_todo family; +3 keys 2026-08-25, #1685 create_todo family — **live count re-measured 2026-08-25: 123 keys / 43 unique entries**, all `action_triggered`, so read the running "+N" notes as provenance, not as an arithmetic you should trust over `len(get_action_workflows())`). The alias lists are **mode-4 defense** against variant emissions — necessary, provably insufficient alone (4 stale-PR aliases still missed a live 5th variant). **#1190 destructive-confirmation gate (2026-08-10, PM ruling)**: inside this surface's dispatch branch, an entry whose declared effect derives `needs_confirm` (== `EffectClass.DESTRUCTIVE`; currently the close/reopen pair, 4 alias keys — the first live DESTRUCTIVE entries — plus the delete_todo family, 3 alias keys (delete_todo/remove_todo/cancel_todo), added 2026-08-19 by #1666: Arch found delete_todo rail-UNREGISTERED, so it never reached this gate and the legacy elif deleted IMMEDIATELY with no confirm; the elif is now REMOVED (rail is the single dispatch surface, `run_delete_todo_workflow` carries its body incl. the #1605 clear-family seam) and the confirm is built by the ASYNC `build_todo_delete_confirmation` — positional "todo N" target means the honest ask needs the owner-scoped list read, so the gate binds the REAL todo text into the question ('Delete todo N: "text"? (yes/no)', never number-only) AND the resolved row into the intent (`delete_todo_resolved` + the confirmed marker → the yes deletes exactly the row named in the ask, never a positional re-resolve against a shifted list); clear-family shapes pass through so reminder_clear keeps first claim; lookup failure returns an honest no-op turn, never an ungated delete. Regression: `test_delete_todo_confirm_1666.py` + `tests/integration/test_todo_delete_chat_path_1666.py`) does NOT execute on the classified turn — the gate stores the deferred action as a pending offer (the #846 session-scoped store, popped before classification, so #1529 offer-binding ordering holds) and asks one yes/no question. "yes" re-dispatches the ORIGINAL intent via the offer-acceptance seam → `run_confirm_pending_action_workflow` (registered `confirm_pending_action`, action_triggered=False — rail-unreachable); "no"/bare-exit cancels honestly; off-intent abandons (the pop already cancelled). **#1650 crisp-accept (2026-08-18)**: every offer dispatching the confirm carrier (`workflow_type == confirm_pending_action` — destructive confirms, consent checks, reminder-clear delete confirms, drafted-issue file confirms, repo-question default binds) consults the STRICT `detect_confirm_response` (soft_invocation.py) at the pop seam instead of the generic `detect_offer_response`: accept ONLY when the whole message is a crisp anchored affirmative (yes / y / yes please / do it / confirm / go ahead / short combinations). The greedy generic rows ("^please\s" etc.) had claimed PM's one-line ~95-char aside as a YES — under the #1631 prose floor, so the shape override never triggered — and fired an armed delete. Non-crisp non-decline turns fall to each kind's documented off-intent rule; declines unchanged; generic (non-confirm) offers keep #1631 behavior byte-for-byte. Kind-specific accept layers hardened the same way: drafted-issue near-accepts RE-ASK + re-arm (never file, never drop composed work), the repo-question closed-default bind requires a crisp yes, and reminder-clear's correction-window claim is anchored + non-prose (`_CORRECTION_CLAIM_RE` — an aside that merely mentions deleting no longer claims the window). Regression: `test_confirm_crisp_accept_1650.py` + pins in the 1605/1571/1567 suites. Generic deferred-action carrier documented in `services/intent_service/destructive_confirm.py`; **#1571 drafted-issue binding (2026-08-15) is now the carrier's second consumer** (`services/intent_service/drafted_issue.py`): the #1510 collaborate turn in `_handle_create_issue` ARMS a pending action (kind `drafted_issue`) binding the rendered draft, so "file it (as is)" — including the original incident phrase "file it in owner/repo", repo override honored — IS the confirmation: handled kind-specifically at the pop seam BEFORE generic accept/decline (the #1605 precedent), acceptance delegates to `run_confirm_pending_action_workflow` (original Intent re-dispatched through the create rail; the `destructive_confirmed` marker now also tells the collaborate gate consent-was-given, so no double-ask), success copy derives from the actual tool result, and any non-created outcome RE-ARMS the draft (retry never loses it). Off-intent abandons per the carrier's rules. **#1627 mid-compose prose hold (2026-08-15, round 2)**: while the drafted_issue offer is armed, a PROSE turn that answers the open body question ("What should the body say…?") binds to the draft at this same pop seam — appended to the draft body and `intent.context["description"]` (so it is what actually files), offer re-armed, draft echoed back — BEFORE any classification surface can see it. The live thief was surface 1's greedy #1527 portfolio pattern (`\bdelete\s+…(.+)`) claiming PM's long body answer ("I couldn't find a project called '(a destructive action)…'"); the #1623 mid-interview hold could not cover it because the draft flow is floor-composed prose, not a registered gathering process. NOT a turn lock: file/accept phrases still file, declines/bare exits still drop the draft honestly, and anchored-imperative asks (the shared collaborate-gate execute check plus a close/read/destructive verb supplement) still route normally, abandoning the draft; long or multi-line turns read as prose regardless of how they open (`is_body_prose_answer` in `drafted_issue.py` — discrimination limits stated in its docstring; regression: `tests/unit/services/intent_service/test_drafted_issue_body_steal_1627.py`). **#1630 subjectless arm (2026-08-15, round 3 — the unarmed face)**: "help me write a ticket" with NO extractable subject used to arm nothing (no subject = no draft), so the answer to "What's it about?" was a bare prose turn for the same greedy chain — the #1627 theft, one turn earlier. The collaborate turn now arms a minimal SUBJECTLESS `drafted_issue` carrier at the ask; the FIRST bound prose names the draft (`derive_subject_from_prose` → draft title, mirrored into `intent.context["title"]` so the create rail files it — the subjectless original message slot-fills nothing) and seeds the body per the same append semantics. Same discriminator, same seam, same exits; the subjectless ask copy still teaches no file phrase until the draft has content (regression: `test_drafted_issue_subjectless_1630.py`). **#1648 (2026-08-18, round 4 — the fabrication face)**: PM's "file as is thanks" missed the file-command regex (object-less "file **as is**"), read as an anchored EXECUTE imperative, fell through the seam as off-intent, and the FLOOR roleplayed the entire filing ("Filed in test-piper-morgan" — zero writes). Three-part fix: (a) `_FILE_COMMAND_RE` broadened — object optional when an "as is" tail carries the reference, trailing pleasantries/affirmative lead-ins absorbed, still anchored full-message; (b) an honest NEAR-MISS fallback at the seam — a file/submit-headed turn without its own subject that matches neither file-command, prose, accept/decline, nor exit RE-ASKS and RE-ARMS (`is_file_near_miss` + `_reask_near_miss`), never a silent mid-compose abandon into the chain; disjoint from and composed with #1650's near-accept re-ask (that branch needs a loose ACCEPT read, this one needs NO offer-response read); genuinely-new file asks ("file a bug about X") and other command families still abandon and route; (c) the floor prompt's action-claims contract (surface 4). The same silent-abandon audit found and fixed the identical gap in the #1605 clear-verb question (`reminder_clear._reask_verb_question_if_unrecognized`). **Companion carrier, same issue**: `handle_create_reminder`'s honest time-clarify ask ("When should I remind you?") used to arm NOTHING, so the answer turn ("at 3pm") orphaned into the chain and the floor roleplayed "Reminder set" (no row, no 📅). The ask now arms a `reminder_time_question` pending offer (`todo_handlers.build_reminder_time_offer`); the answer binds at the pop seam (`handle_reminder_time_turn`) and performs the REAL save with the real 📅 confirmation; unbindable/absent times re-ask + re-arm; full reminder restatements and unrelated commands abandon via the pop and route normally; `clarify_reminder_time` is the offer-only generic-accept landing (`action_triggered=False`). Regression: `test_action_fabrication_1648.py`. **#1654 (2026-08-22) — the same treatment one question earlier**: `handle_create_reminder`'s OTHER honest ask, the no-task clarify ("I didn't catch what you'd like to be reminded about" — PM hit it twice on 08-18 via the colon-form parse misses, which themselves stay #1606/corpus), also armed nothing. It now arms a `reminder_task_question` pending offer (`todo_handlers.build_reminder_task_offer`, payload carries the ORIGINAL message — strings only) and the answer binds as the TASK at the pop seam (`handle_reminder_task_turn`): the time is then either already known from the original message (rare — e.g. "set a reminder: at 3pm", re-parsed at answer time, only when an explicit `_has_time_signal` — never the parser's tomorrow-morning default, #1490) and the REAL save runs with the shared 📅 copy, or the flow CHAINS into the existing `reminder_time_question` carrier (the full two-question recovery: task answer → time ask → time answer → real save). An answer carrying its own trailing time saves in one turn (time expression shed from the saved text via the shared strip); a pure-time answer re-asks for the task. ⚠️ Off-intent discrimination deviates from the shared `is_command_shaped` DELIBERATELY: the task-answer space is arbitrary imperative phrases and the shape-read's verb heads (check/get/set/…) claim legitimate task answers ("check in with the team" is the ask's own example copy) — the discriminator is the pre-classifier's DETERMINISTIC claim instead (probed 2026-08-22: claims every product command tried, no bare task phrase); declines/bare exits drop via `decline_message`, restatements + claimed commands release-and-route, everything else binds (visible, declinable) rather than orphaning to the LLM lane. `clarify_reminder_task` is the offer-only generic-accept landing (`action_triggered=False`); `reminder_task_question_pending` joins the `_apply_soft_offer` no-clobber flags; the kind is pinned OUTSIDE the #1664 confirm set. Regression: `test_task_clarify_1654.py`. **#1654 consume-half adoption (#1739 epic 3, 2026-09-12)**: BOTH reminder question turn handlers (`handle_reminder_task_turn` / `handle_reminder_time_turn`) now consult `acceptance.evaluate_acceptance` at their registry-declared axes (`clarify_reminder_task` / `clarify_reminder_time`: READ×PRIVATE → LOW_CEREMONY) with the arm-site's stored ask threaded (#1665), replacing the legacy `detect_offer_response` (the todo_handlers ratchet row shrank out). Contract axis (a) is the load-bearing gain, reproduced red-first: a question no deterministic surface claimed BOUND AS THE TASK ("what do you mean?" → "Got it — **what do you mean**"), and a time-bearing state question at the time seam SAVED a reminder ("did I say 3pm?" parsed and wrote a row). A STATE_QUESTION verdict now falls through to the generic seam's adopted READ branch — silent §5a re-arm, normal processing answers, the arm survives (nothing can fire from it; the REAL save runs only off a fresh answer turn). ACCEPT still only re-asks (the crisp CONFIRM superset it adds used to bind as the task text, so the wider accept surface is a strict improvement); DECLINE still falls to the honest decline; question-suffixed time answers ("tomorrow at 9?") now cost a turn, not an action (§5b, pinned deliberately). Regression: `test_reminder_question_acceptance_1654.py`. Instruction-shaped draft refinement ("make the title snappier") remains deliberately not built (an anchored-imperative refinement turn abandons the binding; carrying an evolving floor-composed draft under interpreted edits needs a durable store — Inversion Phase 2 is the durable fix). Companion renderer guard: `strip_placeholder_slots` (conversational_floor.py) makes the `#[issue number]` template-slot class structurally unrenderable (replaced with deterministic no-tool-result honesty) — the literal PM saw live exists nowhere in prompts/copy; the model improvised it, so the kill is renderer-side like `strip_scaffolding_artifacts`. Orthogonal to the #1510 collaborate-gate (execute-mode users still confirm destructive actions). +3 offer-only registry keys (`confirm_pending_action` #1190; `verify_inference` #1510 read-back acceptance; `standup_interview` #1591 invitation acceptance) → NOT in the 110 action-rail count; all `action_triggered=False`, reachable ONLY via the offer-acceptance seam. **#1591 standup preference capture (2026-08-13)** is surface-internal to the standup handler, NOT a routing change: an explicit report token (`\breport\b|\bquick\b`) mirrors the #1511 interview token inside the already-claiming handler; a stored verified `standup_mode` (the #1510 rail's store) redirects the generic ask without re-inference; the post-report invitation / low-confidence read-back binds via the same #846 pending-offer store (popped before classification, so the #1529 ordering holds). **Declaration path added later the same day (PM live PARTIAL verdict)**: a standup-token DECLARATION turn ("use the standup interview format by default from now on", `standup_preferences.detect_standup_mode_declaration` — durativity composed from `collaboration_gate.has_durative_marker` + a `back to` switch-back marker) is checked FIRST inside the handler and stores the mode directly (`source=user_declared`, confidence 1.0 — store + confirmation copy, never a read-back); the taught switch-back phrase `back to my standup report` rides the `_is_standup_query` "my standup" cue so it routes AND re-declares deterministically. ⚠️ Reachability of the bare-'standup' declaration form is still LLM-lane (no deterministic surface claims bare "standup" — #1595 corpus material), and the tokenless "use the interview from now on" is a corpus row, deliberately unclaimed. **#1651 standup offer-referent binding (2026-08-18)**: the standup's closing copy stopped offering actions it couldn't consume — PM live: the report closed with "mark that overdue todo done?", the verbatim acceptance fell to `complete_todo`'s title matching ("I couldn't find a todo matching 'overdue'"). When the user has an OVERDUE todo, the non-empty report's trailing line now offers to complete the single strongest (most overdue) one WITH the todo's id bound into the #846 carrier at offer time (`services/intent_service/standup_todo_offer.py`, kind `standup_todo_offer` — the reminder-clear/drafted-issue idiom); acceptance (crisp "yes" or the verbatim phrase) dispatches the offer-only `standup_complete_todo` entry (WRITE, `action_triggered=False` — the count of offer-only keys grows by one), which completes the BOUND id via `TodoManagementService` — never a re-parse of the user's phrasing; decline drops honestly; off-intent abandons via the pop with #1631 prose discrimination inherited at the generic seam. One-slot discipline: when the bound offer arms, the #1591 mode asks stay quiet that turn; the empty-report branch is untouched (PPM's empty rule — invitation leads, no referent offer). **#1652 (2026-09-12) closed the partial-coverage residue #1651 left**: the two OLDER #1591 arms (the interview invitation — BOTH its after-report and empty-lead sites — and the low-confidence mode read-back) armed the same one-slot #846 store on the rail-dispatched `get_standup` path with NO `*_pending` intent_data flag, so `_apply_soft_offer` could clobber them with a soft workflow offer (#1651's flag covered only its new bound todo offer). Arm half: the three sites now stamp `standup_interview_invitation_pending` / `verify_inference_read_back_pending`, both listed in `_apply_soft_offer`'s no-clobber `_pending_flags`. Consume half (#1739 adoption, epic 3): the `verify_inference` and `standup_interview` kinds consult `acceptance.evaluate_acceptance` at their registry-declared axes (WRITE×PRIVATE → LOW_CEREMONY) with the arm-site's stored ask threaded (#1665); a STATE_QUESTION verdict re-arms SILENTLY (contract §5a LOW-tier survival — normal processing answers) instead of the legacy detector's None → off-intent pop silently costing the user the pending ask. Regression: `tests/unit/services/intent_service/test_standup_offer_flag_1652.py`. |
| 4 | **Category handlers + floor-internal action checks** | category routing in `intent_service.py`; `conversational_floor.py`, `context_assembler.py` | Mixed | Anything not action-railed routes by `intent.category` (TEMPORAL/STATUS/PRIORITY/IDENTITY/…). Several of these check `intent.action` BY NAME internally (e.g. `pull_insights` in `conversational_floor.py`, MEMORY handling in `context_assembler.py`) — this is the **fourth vocabulary**: real dispatch that no rail listing shows. Bottom: the unhandled-LLM floor (improvised response) — the place #1283 exists to keep phrases OUT of. **Since #1570 (2026-08-10) BOTH floor doors gather domain context**: `_handle_floor_with_context` always did; `_handle_unknown_intent` (the generic-QUERY / offer-fallback / ANALYSIS-etc fall-through door) previously floored with `domain_context=None` — a data query landing there ("what todos are pending?" as an unrailed QUERY emission) saw zero user data while the store had rows. It now runs `ContextAssembler.gather_context` (caller-curated context, e.g. #1187 summarize, is preserved and skips the gather). **#1544 (2026-08-16) closed the residual empty-case misframe on this path**: zero pending todos is now a VERIFIED-EMPTY fact, not an absence — `_compute_pending_todos` returns `{"pending_todos": [], "pending_todo_count": 0}` (never `None`) when the owner-scoped read succeeds with zero rows, and `_format_domain_context` renders a distinct `PENDING TODOS: none — checked this turn` line, so the floor can say "your todo list has no pending items" as an account-level fact. The floor prompt's never-fabricate section was the OTHER half of PM's 2026-08-09 transcript ("I don't see any todos in your list right now — nothing's showing up on my end for this conversation"): its empty-data guidance *itself* supplied both example strings ("I don't see any todos in your list right now", "… in this conversation"); the guidance is rewritten — data absence is a visibility claim about THIS TURN, never a conversation-scoped fact, and the empty-list claim is licensed only by the verified-empty context line. The todo data path is owner-scoped end-to-end (`TodoManagementService.list_todos(user_id=…)` → `get_todos_by_owner`); no conversation-scoped todo read exists anywhere — the scoping was prompt-seeded copy. Pins: `test_todo_scope_framing_1544.py` (prompt + renderer), `tests/integration/test_pending_todos_query_1544.py` (real-Postgres gather, both cases). **#1639 (2026-08-18) applied the same verified-empty treatment to the sibling gathers**: `_compute_projects` and `_compute_completed_todos` now return `{"projects": [], "project_count": 0}` / `{"completed_todos": [], "completed_todo_count": 0}` instead of `None` when the owner-scoped read succeeds with zero rows (an errored read still returns `None` — never verified-empty), and `_format_domain_context` renders distinct `PROJECTS: none — checked this turn` / `COMPLETED TODOS: none — checked this turn` lines, so per lane populated / verified-empty / never-gathered are three distinguishable states at the renderer; the never-fabricate guidance's context-line examples name all three lanes (context lines only — no example reply strings, #1544's root cause). Pins: `test_sibling_verified_empty_1639.py`. **#1648 (2026-08-18) — the floor ACTION-CLAIMS CONTRACT**: the never-fabricate guidance constrained DATA claims; nothing constrained the floor from claiming ACTIONS, and in one PM session it roleplayed a full issue-filing ("Filed in test-piper-morgan", no issue existed) and a reminder save ("Reminder set for 3pm today", no row). The #1331 section is rewritten as an explicit contract: the floor composes replies ONLY — actions run solely via dispatched rails whose handlers compose their own confirmations from tool results; no success confirmations, progress narration, action role-play, or offers to "confirm"/"go ahead" with an undispatchable action; implied-but-unperformable actions get an honest can't-do-this-turn plus a pointer at the one-line ask that routes. Per the #1544 root cause, the rewrite REMOVED the section's example reply strings (the old prompt's own "On it — creating that now…" example is the near-verbatim shape of the live "On it — setting a reminder for 3pm today" fabrication) — the guidance states rules, never sample sentences (pins: `test_floor_action_claims_1648.py`). Floor output is also scrubbed renderer-side: `strip_scaffolding_artifacts` (conversational_floor.py) makes the prompt's own bracketed scaffolding headers (`[Available context…]`, `[Context: …]`, `[Reference binding: …]`, `[Redirect context: …]`) structurally unrenderable in user copy — #1393's prompt-side prohibition alone did not hold (PM live 2026-08-10). A new scaffolding block added to the prompt builders must join `_SCAFFOLDING_BLOCK_RE` in the same commit. **#1536 FTUX-COLDSTART (2026-08-10)**: on the FIRST exchange of a conversation (no completed turn yet — per-conversation, judged from the #1122 in-flight-turn semantics) with a configured connector (#1547 `IntegrationStatusService`, binding-first), `gather_context` additionally runs the first-contact rail (`services/intent_service/first_contact.py`, rides outside the category dispatch like the #1566 reminder rail): a small recency-ranked slice of the user's real GitHub data (repo via the #1042/#1327 default-repo rail; no resolvable repo → NO demo and NO "which repo?" question) lands as `first_contact_demo` / `first_contact_source_failed`, which the floor renders as an open-with-their-data demonstration directive (entities confined to the gathered payload). The canonical CONVERSATION pure-greeting path (which never touches the assembler) appends the same payload via the DETERMINISTIC `render_first_contact_block` in `ConversationHandler._respond_to_greeting`. **#1596 (2026-09-12) — post-guided-flow-escape floor amnesia, closed at the two layers still open** (the history half was already fixed by #1394 on 2026-08-08 — verified e2e through a real escape and pinned, not re-fixed): (1) *the floor's read* — the assembler's CONVERSATION special-case (`pass`, "deliberately-minimal context for greetings") is REMOVED; CONVERSATION falls into the #960 else-branch baseline. The rationale was keyed to a caller that no longer exists — pure pleasantries take the canned canonical greeting and never reach the assembler, while the turns that DO arrive as CONVERSATION are the classifier's vague/low-confidence rewrite (`clarification_needed`, classifier.py's `_seems_vague`/`confidence<0.3` seam — exactly where post-escape fragments like PM's verbatim 'none' land), compound greetings (#1416), and chitchat/farewell floor turns; those floored with domain_context ≈ `{current_time}` while the structurally identical UNKNOWN fall-through got the baseline. (2) *the escape's state handoff* — the #899/#1529 fall-through prefix is glued onto the reply AFTER floor composition and the in-flight turn is excluded from history, so the escape-turn floor composed with the flow's open question visible and nothing saying the flow closed (it could re-open the interview the user just escaped). `_check_active_guided_process` now returns the escaped `ProcessType` beside the prefix (3-tuple); the classification seam stamps `intent.context["guided_flow_escape"]` (strings only, per-turn — never sticky); the three floor doors merge it into domain_context; `_format_domain_context` renders a rule-stating GUIDED-FLOW-ENDED directive (#1655-clean). Arms/acceptance untouched — no detector added, `evaluate_acceptance` not involved, §5a/§5b interplay unchanged. Regression: `tests/unit/services/intent_service/test_floor_escape_amnesia_1596.py` (10 red pre-fix / 7 green control pins). **#1772 residual — post-compose SCOPE GUARD (2026-09-26)**: the #1717 source-failed directive (see `SOURCE_FAILED_FLAGS` in `conversational_floor.py`) is a PROMPT instruction — a request the model can decline — and three measurement rounds (`dev/2026/09/15/1772-scope-leak-measurement.md`, `dev/2026/09/24/1772-candidate-measurement-2026-09-24.md`, `dev/2026/09/25/1772-landed-string-measurement-2026-09-25.md`) showed anthropic's floor composing a second sentence naming UNARMED sources as failed/unavailable at 50% → 20% → 10% across three copy revisions of the same single-armed-flag prompt (the dominant template: *"For the rest of your status — I don't have your todos, calendar, or project updates in front of me this turn"* — "calendar" is not even a registered `SOURCE_FAILED_FLAGS` check, so the model was inventing the category, not just over-scoping to adjacent real checks). CXO ruled BUILD, not accept the residual (a measured rate is a promise about phrasing, not a mechanism property); Arch ruled the mechanism sound, with a binding adversarial-pass condition. `services/intent_service/scope_guard.py`'s `apply_scope_guard` runs at the SAME output seam as `strip_scaffolding_artifacts`/`strip_placeholder_slots`/`enforce_armed_offers` (`ConversationalFloor.respond()`, right after the placeholder-slot strip): it drops any sentence that CLAIMS an unarmed source failed/was unchecked this turn (never rewrites), computing the armed set from the identical `SOURCE_FAILED_FLAGS` registry the prompt used, plus a small explicit synonym table (`SOURCE_FAMILIES` — todos/reminders/calendar/projects/github, calendar deliberately unarmable since it has no registered flag). A sentence naming BOTH an armed and an unarmed source under a failure claim is KEPT (the true claim about the armed source would otherwise be lost to filter the false half). If dropping empties the reply or leaves a fragment, a fallback honest sentence is composed from the armed check_names (`build_fallback_sentence`, copy owed to CXO). Zero cost when nothing is armed — a turn with no source-failed flag never scans. `FloorResponse.scope_guard_dropped` carries the per-turn drop count for measurement without re-reading reply prose; `floor_scope_guard_dropped` logs the count and the unarmed source names, never the reply text. This is deterministic POST-COMPOSE OUTPUT FILTERING, not argument extraction — it is NOT scanned by `TestExtractionPatternRatchet` (which only scans named symbols in `pre_classifier.py`/`todo_handlers.py`/`drafted_issue.py`/`intent_service.py`'s slot-fill helper). Regression: `tests/unit/services/intent_service/test_scope_guard_1772.py` (12+ hand-written legitimate-mention over-trigger corpus, all 8 distinct leaking replies from the three measurement docs as the under-trigger corpus, fallback, no-armed-flag no-scan, the armed+unarmed-in-one-sentence keep decision). The unit layer proves the filter is deterministic and narrow; the live leak rate WITH the guard active is a separate measurement the Lead is scheduling, not something this entry or its tests claim. |

**#1510 collaborate-first additions (2026-08-09), two deterministic checks that sit
around the chain rather than in it** (`services/intent_service/collaboration_gate.py`):
(a) a **working-mode declaration surface** at the very top of
`_process_intent_internal` — an explicit standing declaration ("just do things
directly from now on" / "ask me first from now on", durative marker required) is a
meta-instruction, caught before any surface and persisted per-user to the
`users.preferences` JSONB (`working_mode`: collaborate default / execute); and (b) a
**collaborate-first gate at the top of `_handle_create_issue`** — compose-phrased
requests ("help me write a ticket about X", the Jake shape) always draft-and-ask,
explicit imperatives always execute, and AMBIGUOUS framing is decided by the declared
mode (collaborate unless the user established execute). Background: the classifier
prompt has NO compose-side action name for issue writes, so compose and execute
phrasings collapse into `create_ticket`/`create_issue` at surface 2 — the classifier
half is corpus material (routing moratorium); the gate is the action-layer half.

**A topic after the ask's first colon starts the draft (issue 2500, 2026-12-02; Arch's
ruling, mail 01M8W234ET).** `draft an issue: login page fails to load on Safari` was
answered "What's it about?": the turn is not router-served (action `create_ticket`, no
`inversion_args`), and `_slotfill_issue_request` has no unquoted colon form. In the one
branch of the gate that is about to arm the subjectless carrier (no subject, no body),
`drafted_issue.first_answer_in_ask` takes the text after the first colon
(`str.partition(":")`, no pattern) and `start_draft_from_first_answer` binds it with the
code the next turn already uses (`_bind_body_prose`: `derive_subject_from_prose` names
the draft, the text seeds the body). The reply is the one a person gets today on their
second message. It decides no meaning and no routing, sets no repository, and files
nothing. It is the one non-pattern string step in issue extraction, named beside
`TestExtractionPatternRatchet`'s `issue-slot-extraction` entry; a second needs its own
ruling. **Retirement:** when the router serves create turns with a `title` arg (issue
2482's lane), remove it in favour of the arg. Pins:
`test_drafted_issue_subjectless_1630.py::TestATopicAfterTheColonStartsTheDraft2500`.

**#1617 completion-tail release (2026-08-13), at the guided-process seam that
sits ABOVE this whole chain** (`ProcessRegistry.check_active_processes`, run
before classification): a guided flow in a post-delivery tail state
(standup REFINING/FINALIZING) no longer claims off-tail turns. The final
confirmation now COMPLETES the flow directly (no FINALIZING tail turn), and
the #1529 escape module's off_intent tier — tail-only — DELEGATES to the
Stage-0 `_detect_explicit_issue_update` detector, releasing the flow
(terminal COMPLETE, duck-typed `release()` on the adapter) so the turn falls
through to this chain with an honest release prefix. This generalizes the
property that let PM's mode-flip declaration escape the same tail live: the
working-mode declaration surface (below) runs above the process claim.
Related fix, same commit: the #899 off-topic/release prefix used to be
silently dropped by every early handler return — it now rides
`_apply_soft_offer` (the 12-site funnel).

**#2026 (2026-10-15) — the #899/#1529 pause prefix follows the transition**:
a handler's `suspend()` reports what it did (`SuspendOutcome.PAUSED` /
`CLOSED`; None reads as PAUSED). The registry renders the "I've paused it —
you can say 'resume'" prefix only when something paused; the standup adapter
CLOSES an unstarted standup (INITIATED, "ready to start?"), so an off-topic or
off-intent turn there falls through with no prefix and is just answered (CXO
2026-10-15). `_check_active_guided_process` then returns `(None, None,
ProcessType)`: the flow is still named, so the #1596 `guided_flow_escape` stamp
(now keyed on the flow, not the prefix) still tells the floor not to re-open
the invitation. Pins: `tests/unit/services/process/test_invitation_fall_through_prefix_2026.py`.

**#1623 mid-gathering hold (2026-08-15), the same seam's inverse guarantee**:
an ACTIVE gathering flow HOLDS its turns. The thief was never a surface in
this chain — measured, every content-dependent surface at/above the process
claim passes PM's stolen answers — it was `StandupProcessAdapter.check_active`'s
LAZY #888 15-minute timeout: with no background reaper it fires inside the
NEXT turn's processing, which mid-gathering is by construction the answer to
the open question, so >15 min of think-time silently auto-suspended the flow
and dropped the answer to the LLM classifier (files-family denial ate PM's
plans answer; the temporal surface ate the blocker answer). The timeout
auto-suspend is now gated to the completion tail (REFINING/FINALIZING);
mid-gathering the flow holds regardless of think-time, and the deliberate
exits remain the #888/#1529 escape tiers, #899 off-topic, and the #1510
mode-declaration surface (which escapes the turn without touching the flow).
Regression: `tests/unit/services/process/test_midgather_hold_1623.py` (PM's
two verbatim turns e2e, stale-clock, explosive LLM).

**Issue 2476 lever 1, one fixed instruction beside the ask on every non-denial floor turn
(2026-12-01; CXO's words, Arch's mechanism 01M8SXBQ32).** `ConversationalFloor._build_prompt` ends
the user-side context block with `UNCOVERED_ASK_LINE`: if the ask is for something the capability
list does not cover, say plainly that it can't be done from chat and where it is done; don't ask
for its details; don't offer anything that depends on it. The capability block's closing sentence
says the same at the end of the system prompt and did not hold served (0 plain declines of 14 on
the milestone ask); beside the person's words it measured 10 of 10. The line is static: the same
bytes on every non-denial floor turn, never keyed on the ask, because code does not read the ask's
meaning to decide. It is not a `domain_context` key. A denial turn does not carry it. **Known
residual (CXO's bar, changed on the record):** it does not stop an offer to create issues and link
them to the thing once it exists; the direct fix would be a limit clause on `create_issue`'s
description under a router screen, held by Arch until a served read shows the offer acted on, or
the registry descriptions are reopened. **Measurement rule from this issue (Arch,
decisions.log 2026-12-01):** a floor measurement is built from a prompt captured through
`process_intent` for the named account shape, or diffed against one, before its result is quoted;
the 11-29 cell passed because of a context line only project-less accounts get. Pins:
`tests/unit/services/intent_service/test_uncovered_ask_line_2476.py`.

**Issue 2476 lever 2 and issue 2489, a GUIDANCE floor turn states the account's GitHub
connection (2026-12-01, Arch's rulings 01M8SX8Y3W and 01M8SXA8KP).** The GUIDANCE handler
(`_handle_guidance_via_floor` → `_assemble_guidance_context`) gave the floor the time, projects and
priorities only. Its context now also carries `github_connected` and `github_needs_reconnecting`
(or `integrations_source_failed` when the check could not run), from
`ContextAssembler.gather_github_connection`: the one read the STATUS/PRIORITY gather already used,
moved into a method both call. The render (`_format_domain_context`'s GitHub line) and the
not-connected trigger (`github_unavailable_by_context`, issues 2414 and 2417) are unchanged and now
fire on GUIDANCE turns too. Code reads the fact; the floor only states it (ADR-080). For a
verified, working connection the GUIDANCE context also carries the account's default repository
and who designated it (`gather_github_default_repository`, the read the Settings page shows and
`get_user_write_target` uses), rendered under the GitHub line in CXO's words
(`github_repository_floor_line`): issue 2489 row (b), the floor named an owner the account does
not have. A failed read, no default, or a value that is not `owner/name` writes no line. STATUS
turns do not carry it. Only a verified
read writes the fact (#2151). Not a capability turn, so #2236's key exclusion does not apply. Pins:
`tests/unit/services/intent_service/test_guidance_github_connection_2476.py`.

**Issue 2410, the LLM classifier's system prompt is frozen for everyone but xian (2026-12-01,
Arch's rulings 01M8SMQND7, 01M8SPBEEE, 01M8SPZ8Y9).** Surface 2 (`classifier.py`, through
`personalization_service.resolve_system_prompt_standalone`, `for_reply=False`) used to take the
same formatted base as the reply: a person's stored personalization row, the neutral default,
`config/PIPER.md` or the loader's built-in fallback. Any change to that text moves routing (the
2026-11-20 screen). Now every principal except xian's gets `CLASSIFIER_SYSTEM_PROMPT`
(`services/configuration/piper_config_loader.py`): base B's bytes as served on 2026-12-01, stored
as text, sha256 pinned, with no row read. xian's principal and a call with no principal keep
`config/PIPER.md` as the classifier's base, because the rule 7 screen
(`dev/2026/12/01/2410-classifier-screen/`) found a write landing on another object when it is
replaced (arm A: "change the title to …" went from `update_issue` to `update_document_query`, 6 of
6). When `PIPER.md` is missing, does not parse or cannot be formatted, they get the frozen text too.
**What still moves routing:** a byte of `CLASSIFIER_SYSTEM_PROMPT` (rule 7), and any edit to
`config/PIPER.md` (xian's routing; it needs its own arm-A screen). **What no longer does:** the
neutral default, a stored row, and the fallback's reply text. The live inversion router's request
never took a base (row L, 2026-11-20) and is unchanged. Pins:
`tests/unit/services/configuration/test_classifier_prompt_2410.py`.

**Rule 7 and a wrong argument: measure first, guard the consumer before rewording (Arch, 2026-12-04; methodology-60).** When the router fills an argument wrongly (a title, a target, a date), first measure whether main's router already names it right, at six samples and on both providers, before changing anything. If a fix is needed, try a guarded consumer first (code that accepts the router's argument only under a check on strings it already holds, as #1976's word-set guard does) and a description wording only after that. A wording aimed at one argument is a change to the whole catalog: #1976 (two wordings), #2069 (three) and #2512 (one, dropped 2026-12-04) each moved unrelated rows, and the sentinel `add octocat/hello-world to the project` moved in all three, so it is the cheap first check for any wording on `create_todo` or `add_project`. A consumer guard is not always right either: it must not override a correct reading of meaning (#2512's colon guard was refused on `add a todo: tomorrow call mom`, where the router rightly takes the date out of the title).

**2524 a todo's due words are stored as a date or stay in the title (2026-12-18, Arch 01MA4RWCJC, CXO 01MA4RGHWY, PPM 01MA4S0NG7).** No catalog, router or classifier text changed; the router already returns `due`. Four rules. (1) One parser, two policies: `temporal_utils.read_time_expression` is the strict core (a reading or `None`, the patterns once); `parse_reminder_time` is the core plus the reminder's fallback to tomorrow at 09:00, with the same answers as before; `read_due_date` reads a due date through the core and adds no pattern. (2) The due reader takes the router's `due` value, never the message, under the title's word-set guard (`_router_due_phrase`), and only when every word is in the closed list `DUE_DATE_WORDS` or is a number, so a phrase with a time of day is not read as a date. (3) The title guard `_typed_after_colon` goes by the keys consumed on this turn (`consumed_keys_this_turn`): `due` is in that set only when it read as a date, so a `due` that does not read leaves the person's word in the title. The confirm question shows a title and no date, so it passes `consume_due=False` and its yes writes no date. (4) The stored value is the person's calendar date at 00:00 UTC, `due_date` only, never `reminder_date`; the reply says the date in words. Not in this change: weekday names and calendar dates (a separate issue), several titles with one `due`, a time of day.

**2843, a written due date is read (2026-12-25, PPM's scope on the issue, comment 8079711268; CXO 01MAQTE1G15ABNCNHGHM1BRM93).** Served: `due Dec 28` was either asked for again or kept in the title, because `temporal_utils.read_due_date` read relative words only. On Arch's placement (`decisions.log` 2026-12-25 16:11) it now runs its own step, `_read_written_due`, ahead of 2524's relative reading, which is unchanged and takes everything it took before: a month word and a day number in either order (the nearest such date on the person's calendar from 31 days back, see 2855 below; it was "the next such date, never one in the past") or an ISO date (as written, since the person gave the year). The filler words `on`, `by` and `due` are set aside. Closed sets read word by word; no pattern. The day may carry an ordinal ending (`Dec 28th`; a closed set of four endings). Slash forms, a year after a month and day, and anything with a time stay unread. So does a bare weekday ("friday"): PPM took it out of scope (issue comment 8080363367) because 2524 pins it as staying in the title. **Issue 2928 (2026-12-31; Arch 01MB693SZ0HSB478X4G4QMG4XB and 01MB69Y2A6SDR3XNE8AGZDB14E, CXO 01MB69DFYV28HJVCVAQ1VS0C1Y) adds two forms to this step.** (1) A weekday said with a marker: one or more of `on`, `by`, `due`, then exactly one weekday name (`_read_marked_weekday`). It is the first such weekday on or after the person's today, so said on a Friday, "on friday", "by friday" and "due friday" are all today; "next friday" is the week-out form and stays with the relative reading. This is the one form the written step takes from the core's reading: before 2928 a due date's "on friday" said on a Friday was a week out. The reminder reader (`read_time_expression`) is unchanged, so a reminder's "on friday" on a Friday is still a week out (issue 2929). (2) "the" and a day number with its ordinal ending, "the 30th" (`_read_the_nth`): the first date on or after today with that day number, a month without the day skipped, no recent-past window. "the 30" and a bare "30th" stay unread. A bare weekday is still unread. For a create with no title and a bare weekday, `no_title_line` gives the form that does read, `"on friday"`, with the person's own word (CXO 01MAQWKWW4546YNJY5G6PNB6PQ). The reader is shared by the title guard (`consumed_keys_this_turn`), so a form that is read also comes out of the title. One reply changes: when a create has no title and its date words are read by neither `read_due_date` nor the core time reader and are not made only of the due vocabulary, `todo_no_title.no_title_line` says it couldn't read them and names the forms that work, since saying them again would loop. Pins: `tests/unit/services/intent_service/test_written_due_dates_2843.py`.

**2937, a bare day in the router's due slot is read (2026-12-31, CXO's ruling and decision for option 1, Arch's shape; candidate, lands only on CXO's bar).** Measured: the router returns "by friday", "due friday" and "on the 30th" as a bare `friday` or `30th` in its due argument (42 of 42 samples on seven sentences), and a bare weekday was unread everywhere, so the word went back on the title with no date. `temporal_utils.read_router_due_date` is the ONE reading of the router's due phrase, used by the store (`_read_router_due_date`) and the title guard (`consumed_keys_this_turn`): `read_due_date` first, and only when that reads nothing and the phrase is exactly one weekday or one day number with its ordinal ending, the bare word is read on or after today through 2928's two readers. `read_due_date` is unchanged, so a bare weekday in a person's own words, the no-title reply and reminders read as before. No catalog, router or classifier text changed. The measurement is a replay with no model call: `scripts/due_slot_replay_2937.py` feeds recorded router arguments through the create path on main and on the candidate and reports against the bar (`due-slot-bare-day-2937-ruling-and-bar-cxo-2026-12-31.md`).

**Step 0 of sprint 6's goal 1: one module decides a to-do create's due date (2027-01-01, issue 2945; Arch's design note `todo-create-due-decision-design-arch-2027-01-01.md` and its Addendum 1).** `services/todo/create_due.py` holds the one public function, `decide_create_due(CreateDueInputs) -> CreateDue`, and the order is written there once: a value a question bound (stored as bound, date or none, and nothing else read); then the router's due words when they read as a date (`read_router_due_date`, unchanged, with the unzoned reading deciding whether they read and the person's zone deciding which date); then the to-do reader's due words, read by `read_due_date`, only when the router read none (no route asks the reader yet, so `reader_asked` is false everywhere); then nothing. The handler's `_router_due_date`, `_bound_due_date` and `_read_router_due_date` are gone; where the paragraphs above and below name them, read the module. Every chat create route asks through the handler's `_decide_create_due`, which gathers the router's arguments, any bound record and the zone and reads nothing itself: `handle_create_todo`, the create entry's project questions (`workflow_entries`), and the consent question that shows a date (`_dated_create_todo_ask`). The project answers (`todo_project_attach.bound_due`) ask the module directly with the armed record. The decision is made before the title is built and handed down: `resolve_create_titles`, `_router_todo_text` and `consumed_keys_this_turn` take it, and the title guard consumes `due` exactly when the decision's source is `router`, so the guard no longer calls a parser. A caller of the guard with no decision (a test, or the project probe's title check) gets one made from the arguments and message alone. The web page's own create (`web/api/routes/todos.py`) takes an ISO date from a picker and is outside this. Tests: `tests/unit/services/todo/test_create_due_decision.py` (the order, over every combination) and `test_create_due_routes.py` (one decision per turn on each route, and a census ratchet: no parser call and no call to the moved helpers outside the module; at most 2 modules hand a due date to a create).

**Goal 1, the to-do reader's landing A: built, wired through the one decision, and OFF (2027-01-01, issue 2810; Addendum 2 of the create-due design note and Arch's rulings on its breaking tests).** `services/intent_service/todo_detail_read.py` holds the reader: one small model call that copies a to-do's title and due words out of the person's message, and code that checks every piece (`checked`). `SERVED` is False, so no call is reachable on any route and nothing a person sees changes; the switch goes on only with the answer turn (2773) and the create namer, after CXO's bars on a priced run. ONE calling rule, `read_for_create`, with two call sites: the create entry (after the project lookup, before the decision) and the consent question that shows a date. It is never called with no router arguments, on a bound turn, a yes or a project answer, with several router titles, or on the project consent question (left as today). Anthropic accounts only; a timeout, an error, another provider or a reply out of shape means NOT ASKED and today's path. THE READING IS TAKEN WHOLE OR NOT AT ALL: before the decision, by words alone, it is refused when any word of the router's due phrase is in neither the reader's title nor due words that read as a date (`router_due_words_lost`), or, on a turn told no project, when a word of today's title is lost (`router_title_words_lost`). The handler's `_decide_create_due` takes the answer as `reader=`; `_reader_stands` is true only when the reading is usable, the router read no date, and the reader's own due words (if it gave any) are the stored date; then the reader's title is the title and the date is the decision's. A reading whose due words did not read is not used at all, so today's title keeps them. One log line a turn, counts only (`todo_detail_read_outcome`), names the refusal and the decision's source. Tests: `tests/unit/services/todo/test_todo_reader_landing_a_*.py`, written first by a separate agent.

**2939, a to-do saved in no project says so when its title holds a stored project's name (2026-12-31; CXO's words, Arch's gate and conditions; an interim line, not the fix).** Measured: "add a to-do to Launch to order the banner" comes back from the router with no project and the whole phrase as its title (no project argument on 11 of 12 samples with "Launch", against 12 of 12 with "One Job"). After a plain single create is saved, `todo_project_attach.not_in_project_note` reads the person's active projects and, when one stored name stands in the saved title as whole words, the reply gains one sentence saying the to-do is not in a project and how to put it there. Code finds the name; it decides no meaning, makes no model call, arms nothing and stores nothing differently. The read comes after the write (pinned), has a 2-second ceiling, and a failed read adds nothing. No catalog, router or classifier text changed. The lever for the fault itself (a model asked at the create) is a later change.

**2855, a to-do can be recorded as already late (2026-12-26, Arch's ruling on the issue; CXO's words in PPM's comment there).** Served: `add a to-do to review prs due Dec 20`, sent on Dec 26, stored December 20 of the next year, because a month and day with no year was "the next such date, never one in the past". Now `_read_written_due` takes the first such date, starting from last year, that falls on or after the person's today minus `_RECENT_PAST_DAYS` (31). Written on Dec 26, `due Dec 20` is this year's and late, and `due Jan 3` is next year's; written on Jan 5, `due Dec 28` is last year's. Anything more than 31 days back is the next one ahead, as before. An ISO date stays as written. It is one constant and one loop bound; no pattern. The words follow the stored day: `todo_consciousness.due_words` says "due Saturday, December 19" or, when the day is already past on the person's calendar, "overdue, was due Sunday, December 20", the list's own words (2794). The create reply, the attached-to-a-project reply and the dated consent question (2797) all use it, each given the person's today by `TodoIntentHandlers._person_today`. With no clock to go by, a day is never called overdue. The yes to a dated question still stores the bound date and reads nothing again (2797); only the reply's wording goes by the clock at the reply, so a yes given after the shown day has passed says "overdue, was due". `POST /api/v1/todos` never refused a past date and is unchanged; that is pinned. Pins: `tests/unit/services/intent_service/test_recent_past_due_2855.py`.

**2770 a time word inside another command is not the answer to "When should I remind you?" (2026-12-21, Arch 01MADPM2PCF7E1JRC87DW1GKG0, CXO 01MADPJFAHAY1JZBBT2K5MK3GQ and 01MADQBFSQ1126C43HRB9RHC49).** `todo_handlers.handle_reminder_time_turn` used to bind any message that carried a time word, so `show my calendar for tomorrow` saved the pending reminder. Now, only when the message carries a time word AND is command-shaped, `_read_command_shaped_time_answer` asks the shared armed-turn consult (`classify_armed_reply`, answering operation `create_reminder`), shown one code-built line that a reminder is waiting for its time (`pending_offer_summary`; the time question is the second carrier allowed to pass one). **End state, 2026-12-22 (Arch 01MAF8FGDG8N5V6GFTTGMZTYAP, measured the same day):** the reminder is saved only when the consult binds on `create_reminder` at or above the threshold (`set it for 3pm`). Any other operation at or above the threshold, read or write, releases: nothing is saved and the message is routed normally. Every other reading (`none`, `clarify`, any operation under the threshold, a refusal, an error) saves nothing and asks the time question again, re-armed for the same task, in the `_time_reask` frame with CXO's detail (`I wasn't sure that was the time for it.`, mail 01MAF8SACAXHM8QV9GXFR59XBS). Before this, those readings fell through to a save, and `list my meetings at 3pm` and a sub-threshold `create a to-do for tomorrow` saved the reminder. The released turn is marked (`released_question.note_reminder_not_saved`), and `apply_release_line` puts CXO's line before the reply: `I haven't saved that reminder. Nothing has been changed.` when the turn is a known read with nothing armed, and the first sentence alone otherwise (the turn may have written). The turn is marked for the live consult (`note_read_claimed`) only when the operation is a registered READ. A message that is not command-shaped makes no router call. `read_op_claims_turn` and its callers are unchanged. Pins: `tests/unit/services/intent_service/test_reminder_time_overlap_2770.py`.

**2771 one router read where a pending question is dropped (2026-12-22, Arch 01MADPW41B0B3BTST853JJR9C9, 01MAFB47NRY622203PC22RJ40Z; bars 01MAFFJ3D5EEV9VT4MZ9YHSE3E; measured the same day).** When accept and decline have returned and every handler has declined the turn, the pending question is gone and the message routes on. Until this change the live consult stood down on such a turn, so a list asked for there was written by the conversation model. Now `process_intent` calls `released_question.read_at_drop` from one place, the drop (skipped when the question was re-armed for a question about state, or link-repo's forward carries the turn). It makes one reads-only router read (`inversion_live.read_op_claims_turn`, no carrier category) and marks the turn when the message is a registered READ at or above the threshold; the live consult then runs and dispatches through its own gates. Nothing is dispatched from the drop and a write is never marked. When the armed-turn consult (`classify_armed_reply`) already read the message this turn, its reading is reused through `read_op_named_by` and the router is not asked again. A dropped question whose declared effect (`declared_axes_for_workflow`) is WRITE or DESTRUCTIVE also sets the release mark, so the reply opens with the release line; a READ kind gets no line. The reminder's task question says the 2770 not-saved line instead (CXO 01MAFE260G1FAES4ZH898CSY9G). **Cost, named (HOST 01MAFH8G8KY7DRRZCSP1FP8B2D):** a message that drops a question and is no operation (`thanks, that's helpful`) now makes one router call it did not make before, about 1.1 s measured; a list asked for at a drop makes two router calls and no conversation-model call. **One "nothing happened" sentence a reply (CXO 01MAFHND24M29WWASMF5MHTP1M, Arch 01MAFHN7SHDPR7AT8HN14S49X5, 01MAFMQCYZRA45Q7082EF3FKF9):** where the dropped record has its own closing line (`released_question._has_own_closing_line`, which asks `dropped_confirm.dropped_confirm_note`: the two batch kinds and every one-item to-do or reminder write confirm), the release mark is not set and that line stands alone (`I haven't deleted "urgent task".`). Both lines are said only when the turn ends with nothing armed, so no turn loses both. The first measured tip said both on the two batch kinds, 12 of 12. Pins: `tests/unit/services/intent_service/test_dropped_question_read_2771.py`.

**2786, the release line when the conversation model takes the turn (2026-12-22, Arch 01MAG4Y2FD1AS7Z4KYVPCY0X4N; HOST 01MAG4S4C7619JCMMW0MB0YV88; CXO 01MAG4Y583CSP5176WWA56X5SP).** Two additions to 2771's rule. (1) A question entry may declare what its answer leads to: `WorkflowEntry.answer_leads_to`. The release line reads it and falls back to `effect` (`released_question._leads_to_a_write`); nothing else reads it, so acceptance, the generic seam and the principal check see the entry's `effect` as before. It is DESTRUCTIVE on `clarify_reminder_clear_verb` and `reminder_clear_correction`, whose own `effect` is READ. (2) A second mark, separate from the READ mark, for the road where a question that leads to a write is dropped and the conversation model writes the reply (`thanks, that's helpful` on the clear verb question got a model-written promise to clear and no word that the question was off, 6 of 6 in issue 2750's run). `read_at_drop` notes the fact of such a drop (not when the record has its own closing line); the mark is set at one site, `note_floor_takes_turn`, called at the top of `ConversationalFloor.respond`, and only when that fact is there. `apply_release_line` then opens the reply with the release line when the turn's own result is the floor's (`floor_hit`), no write mark is on the turn and nothing is armed. **The gate is the reader's, not the set site's (HOST, mail 01MAG9KTRWSW4J52JPNYQ4251W).** A turn of one ask that dispatches a write never reaches the set site. A turn of several asks can call the floor for one of them, so the mark may be set there; `apply_release_line` never says the floor-road line on such a turn (`_several_asks`: the result's `multi_intent_inversion`, `multi_intent_orchestrated` or `secondary_intents`; Arch's condition, mail 01MAG9JE496HS2XY7H6CN3B649). Traced: the router's several-asks path builds its result's `intent_data` from the part that armed, else its first part, so a floor part that ran first would leave `floor_hit` on a turn where a later part wrote; today that path stands down on a turn that popped a question, and the check does not depend on that. The set site's ratchet is a source pin in the 2786 test file (one set function, one caller, no argument), not an entry in `ratchet_ceilings.json`. Unchanged: a READ taken by a handler's own router read on the verb question says no line (2755: it is not a miss). Not shown by pins: what the model says after the line; CXO's no-promise bar is measured in the 2750 rerun. Pins: `tests/unit/services/intent_service/test_release_line_floor_road_2786.py`.

**2856, a pending question that can write does not survive a turn silently (2026-12-26, Arch 01MAT3X8XV4XTD3HNV6AP9JF7N and 01MATA6GXEG7DQG7P3ZKNTVPRN; CXO 01MATA8S2GFS4Y8AF6C3XJDE4S; PPM 01MATAB019AVS8TQQ5010ERJJC).** Served on beta before this: an overdue-line offer was stored again under a calendar answer with nothing said, and a later "yes" completed the row. Cause: the two generic branches in `process_intent` that log `armed_offer_survives_state_question` stored the record again whenever the message read as a question about state, even after the question's own handler had released it. The rule now, in `released_question.keep_for_state_question`: (1) a registered READ took the turn (`read_claimed_this_turn`): released, not stored again; (2) no read took it and the answer turn can write (`_answer_can_write`): stored again and the reply ends "Still pending: <the ask>"; a record with no stored ask is not kept; (3) the answer turn cannot write: kept quietly, as before. One declaration on `WorkflowEntry`, `answer_writes_on`, says how the answer of a question registered READ writes. `"yes"`: a bare yes writes (the overdue-line offer, the overdue-copy confirm, the add-project confirm). `"choice"`: the answer names a row, a name, a time or an option (the delete or complete pick, the one-or-all question, the project and archive picks, the add-project name, the reminder task and time questions, the clear pick-target). Any other value is refused when the entry is built. The restate rule reads either value. The release line (`I've let that question go. Nothing has been changed.`) reads only `"yes"`, on all three roads: 2771's read at the drop and 2786's floor road through `_leads_to_a_write`, and a read the question's own handler claimed through `_note_yes_question_released` in `read_at_drop`. A question answered by a choice keeps 2755's rule on every road: a stray "yes" cannot land on it, so its drop for a read says nothing. `answer_leads_to` and 2786's two declarations are untouched. The second branch (the two standup asks) passes `say=False`: it releases on a read claim and otherwise stays quiet, CXO's per-tier rule of 2026-09-10. Pins: `test_state_question_release_2856.py`, with a census that fails when the chat module branches on a kind that has no row, and one that checks each declaration against the form of the question as rendered.

**2842, a clear that says anything after the noun is not a bulk ask (2026-12-25).** In the older clear flow, `reminder_clear._is_bulk_shape` decides whether a clear means the whole set. It read only the words between the verb and the noun (issue 2787's closed set), so `clear my to-do mend the glimmer` meant all of them and the clear question was asked about every open to-do (served on beta b08a72ade0). It now also needs the ask to end at the noun: after it, only `list` and the closing phrases `please`, `now`, `for me`, `all of them` are allowed (`_ends_at_the_noun`, a closed set that refuses by default). Anything else gets the "which?" pick (issue 2768's words), where the person answers with the number or the name. No title is captured from the message; resolving a title written after the noun belongs to the router's `targets`. Pins: `tests/unit/services/intent_service/test_clear_named_after_noun_2842.py`.

**2790, a first verb answer over more than one row confirms before it writes (2026-12-23, CXO 01MAGFHRKH3QXMFMSHQ0WGGW49 and 01MAGJS216JGK18Q6WV6WV88MB; Arch 01MAGGQ09PAR5JAZC69QK04N0H and 01MAGJVRY8KH32S8ZPMQR30X8Y; HOST 01MAGJQD8X09S7Q82QT0EZ6RDT).** In the older clear flow (`reminder_clear._handle_verb_answer_turn`) a mark-done answer to the verb question used to store the meaning and mark every bound row done on that turn. Now: (1) when the bound set holds more than one row (`_confirms_before_marking_done`), the answer arms complete's own yes/no (`todo_handlers._batch_confirm_question`) on the `confirm_pending_action` carrier, kind `todo_batch_complete`, and writes and stores nothing; one row keeps the direct write. The same rule holds on the always-ask road (`like usual`). (2) The `yes` dispatches the new offer-only entry `clear_reminders_complete` (WRITE, PRIVATE, `action_triggered=False`), which checks the confirmed marker and the principal itself, stores the meaning the confirm carries (`PENDING_MEANING_KEY` on the bound intent), marks done exactly the ids bound at the question, and says the `Got it` sentence with the summary. A `no` gets complete's decline; a dropped question gets complete's release line (`dropped_confirm`, by the record's kind). (3) The delete answer no longer stores before its confirm: `clear_reminders_delete` stores the carried meaning on the `yes` and, when the store succeeded, says `Got it — 'clear' means delete, and I'll remember that.` before its summary (CXO 01MAHS8RBDXS650PEJAAKEJCZK). On the capped road (more than one row, issue 2019) nothing is stored, because the one-row confirm there follows a pick that does not carry the meaning. (4) Unchanged: the exception-clause store (xian, 2026-08-15) and the router-resolved road (`clear_todos.handle_clear_todos_verb_answer`), which is issue 2791. Pins: `tests/unit/services/intent_service/test_first_answer_confirm_2790.py`.

**2835 and 2841, a write verb with no noun never reaches the conversation model (2026-12-25, Arch `decisions.log` 13:29; CXO 01MAQH49K0HCQXTWZHA63JXVFS, 01MAQH5KZW48RND6WKYE7XHGZA, 01MAQHWRS13PBHW792K9P2S6EZ).** Served: `clear buff the aurora` was answered "cleared" by the conversation model while the row was unchanged. The router answers "clarify" for a write verb followed by a title and no noun, and the classifier's own action name then picks who replies. `services/intent_service/write_verb_guard.py` answers such a turn in code at the two places no handler owns it: the top of `ConversationalFloor.respond`, before anything is read or sent, and the generic unwired decline, in `unwired_writes.get_unwired_write_decline` (a curated per-action decline still wins). All three must hold: the turn's routing record says `router_clarify` (a peek); the first word is in the closed set `WRITE_VERBS` (`clear`, `delete`); no word is in the closed set `DOMAIN_NOUNS`. The reply is CXO's fixed line with the verb substituted from the closed set. No model is called and nothing is written, so "I haven't changed anything" is true by construction. It is not placed on the router's clarify branch, so `delete_item` and `delete_todo` keep their handler replies. `remove` and a reminder example join after a router read of them. The guard stays when the router change lands. Pins: `tests/unit/services/intent_service/test_write_verb_guard_2835.py`.

**2773, the narrow step: a create with no title writes nothing and arms nothing (2026-12-22, Arch 01MAFYHTZPJNTZKT2DBK0B626W).** When the router names `create_todo` and its arguments hold no title (`create a to-do for tomorrow`), `run_create_todo_workflow` returns the statement `todo_no_title.no_title_line` (CXO's words, mail 01MAFYSPCVPAH7V3C60S18WXP0; with the router's date words in parentheses, as given, when they are the person's own, so the date is said again; it never says a date was kept) before any project lookup, and never falls to the regex extractor, which used to store a to-do titled `for tomorrow`. No question is armed: the next message goes the ordinary router road as a create with its own title and date. The check is `todo_no_title.router_gave_no_title`: router arguments present, no bound title from a confirmed question, and none of `text`, `task`, `items`, `titles`, `targets`. The classifier's road (no router arguments) is unchanged. Why nothing is armed: a measured run of an armed title question (mail 01MAFYBACMWMQXG0B6WSXJAFH2) stored `hmm, let me think` as a to-do 6 of 6, because the router's `none` on the answer turn cannot tell a title from a non-answer; the armed question is kept on branch `lead/2773-ask-for-title` and waits on ADR-078's proposed D4a. Pins: `tests/unit/services/intent_service/test_todo_no_title_2773.py`.

**2717 four operations with no usable input hand the turn to the general reply (2026-12-18, Arch 01MA67KCNR).** No catalog, router or classifier text changed. `prioritize`, `learn_pattern`, `generate_content` and `strategic_planning` reach handlers whose first check reads an intent-context key (`prioritization_type`, `pattern_type`, `content_type`, `planning_type`) that nothing writes (the router's arguments sit under `inversion_args`), so every turn used to stop there with a dead-end line. Each first check now calls `services/intent_service/cold_operation_floor.floor`, which logs `cold_operation_routed_to_floor` with the action name only and returns `_handle_unknown_intent(intent, None, session_id, user_id)`, so these operations floor when their handler cannot serve the turn. The four registrations pass `pass_session_id=True, pass_user_id=True` to `_make_query_dispatch_entry_point` so the floor gets the turn's session and principal; the floor's own formality and trust defaults apply, as at the other in-module floor sites. Nothing is written and no floored-action audit call is made. The checks after the first (wrong type, missing goal, items or source) and the code past them are unchanged and go to the delete track. Pins: `tests/unit/services/intent_service/test_cold_operations_floor_2717.py`.

**Router argument keys differ by provider; only five write paths read them (issue 2510's census, 2026-12-05).** The router prompt names no argument keys, so each model picks its own. Measured on main the same morning (OpenAI's router model, six samples of the 635-row corpus; Anthropic's, one): `create_todo` returns a title as `text` or `task` on Anthropic and as `name` on OpenAI, and a list of titles as `items` on Anthropic and `targets` on OpenAI. Only five write paths read the router's args at all: `create_todo` (`text`, `task`, `title`, `items`, `titles`, `targets`, `project`; `title` since issue 2843, Arch 2026-12-26: Anthropic's router named the title `title` in 21 of 24 titled create samples that day, and a create with `title` and a date was counted as having no title), `complete_todo`, `delete_todo` and `clear_todos` (`targets`, `exclude`), `add_project` (`name`, `description`, `repo`) and `update_issue` (`title`, `body` or `description`, `state`, `labels`, `assignees`). Every other write path reads the person's message, so a key it is handed changes nothing. Arch's rulings (12-05): `name` stays unread on `create_todo` (a free offline measure found one title worse, `re: send the contract`, and none better, because the message path already stores those titles whole; revisit on a phrase where the message path stores no title and `name` holds it). `targets` is read as a list of new titles on `create_todo`, only when `items` and `titles` are absent, with the items' word-set guard; one reference token (`all`, `last`, an ordinal, a range, by the resolver's own `_is_positional`) refuses the whole list, since on every other todo op `targets` names stored todos (issue 2525; before it, `Add three todos for the launch: …` on OpenAI stored nothing and said it didn't catch the ask). `status` does not join `state` on `update_issue`: a status is the project board's column, not open or closed. A new key is ruled from a census like this one, with a free measure of every recorded landing before it lands, not one sighting at a time. Records: `dev/2026/12/05/2510-openai-screen/`.

**Issue 2851, a to-do create the router was unsure of asks first (2026-12-26, Arch's ruling, mail
01MASMHWQSDT7CFC54X5HTDWPP).** The live router's answer is used at or above
`live_min_confidence()` (0.8). Below it the turn takes the classifier's road with no router
arguments, and the consult records `reason="sub_threshold"` on the turn's route record
(`inversion_live.LiveRouteProvenance`: per turn, in memory, never stored). On that road a
`create_todo` stored the words after the noun as the title (`create a to-do for 12/28` stored
`for 12/28`, served 12-26), which issues 2524 and 2773 had removed on the router's road only.
`create_todo`'s entry now declares `below_floor_create.create_reached_below_floor` in the
`router_filled_values` slot (the rail's one "ask first on this turn" hook, described next): when
the record says below-floor and the turn carries no router arguments, PROCEED becomes
COLLABORATE and the entry's existing question is asked (`Add "for 12/28" to your to-dos?
(yes/no)`). Nothing is stored without a yes, and the yes stores what the question showed, with
no date. Create only. A plan with a step under the floor (`plan_sub_threshold`: the whole turn
goes to the older road) asks the same way (Arch's review, mail 01MASVYTZHYE5PY3VVGENDTMYG); the
other `plan_*` reasons are not confidence signals and do not. **Not done, by the ruling:** the floor is not lowered, the router's
below-floor arguments are not read, and no code decides that words are a date. **Unchanged:** a
turn at or above the floor; a turn the router was never asked about; a turn whose operation is
not live (another reason on the record). Pins: `test_below_floor_create_2851.py`.

**Issue 2860, a below-floor create with no title gets the no-title statement (2026-12-26, CXO's
rule, mail 01MATHT85K2AP3J7C2VFKWC1CB; Arch's placement, mail 01MATJAGRNS6Q6T1J3NT700HAW).** When
the router names a to-do create under the floor and gives it no title argument, there is nothing to
confirm, so issue 2773's statement answers and 2851's question is not asked. The routing record
carries the router's arguments for a below-floor single route (`LiveRouteProvenance.below_floor_args`,
None on every other reason and on plans). They are read only to choose between two replies that both
store nothing, and to quote the person's own date words back. One function,
`below_floor_create.router_gave_no_title_below_floor`, is read at both points: the ask-first
predicate steps aside, and the create handler's no-title gate says the statement. "No title" is one
test, `todo_no_title.args_hold_no_title`. A titled create under the floor, a record with no
arguments, and a plan under the floor still ask. Pins: `test_no_title_below_floor_2860.py` (each
phrase on the reply and on zero stored rows).

**Issue 2862, the complete entry's ask reads the router's targets first (2026-12-26, Arch's ruling,
mail 01MATQQXT7E6XN6JRB001034WW, part 1).** A complete the consent check wants asked first ("I
finished dust the blinds", "check off dust the blinds") reaches `floor_write_ask.complete_todo_write_ask`.
That function used to find the row from the message's words only, and its extractor starts from
"complete", "finish" and "mark", so these fell to the list-and-question reply though the router had
named the exact title. It now resolves `inversion_args["targets"]` first, with the router road's own
resolver (`resolve_router_targets`, names only, the person's message passed): exactly one row bound
firmly gets the existing confirm, by id. A partial name, a title the person did not type, several
rows, a position, or any unresolved target changes nothing. Two more things in the same function: a
number binds only a line on a list the person was shown (issue 2854's rule; it used to take stored
order), and "I haven't shown you a numbered list yet" opens the list-and-question reply only when
the person gave a number or a position (otherwise `NO_ROW_NAMED_OPENING`). Nothing is written
without a yes. Pins: `test_write_ask_reads_router_targets_2862.py`.

**Issue 2469, router-filled values raise PROCEED to COLLABORATE (2026-12-01, Arch's ruling, mail
01M8SBB58J).** A `WorkflowEntry` may declare `router_filled_values`, a predicate over the turn's
intent that is true when a value this op would write came only from the router's args (not the
person's own words). At the rail, after `evaluate_consent` and in the same chain as #955's
tightening check, a PROCEED or PROCEED_WITH_DISCLOSURE verdict then becomes COLLABORATE, so the
entry's `write_ask` shows the values before anything is written, with no teach line (the person did
ask directly). It only ever adds a check, and the default (None) changes nothing. Declared by
`update_issue` alone (`write_confirm_words.update_issue_router_filled`, which shares the ask's one
read, `resolve_update_issue_values`). Why: on beta, `rename #1 to Fix login again` routed to
`update_issue` with the title in the router's args; the verdict for a direct imperative is
PROCEED, so the ask never ran and the handler's condition 7 backstop said "I'm not sure what you
want changed". **Unchanged, and intended (#1509):** a title the person typed (`set the title of
#1 to X`) on a direct request is written with no question. Pins:
`tests/unit/services/intent_service/test_update_issue_live_path_2469.py` (through
`_dispatch_action_rail`).

**Issue 2195, the `change … to` literal is deleted (2026-12-01; condition 5 of the update_issue
flip, Arch's mails 01M8T14J6P and 01M8T2CRM4).** `PreClassifier.DOCUMENT_QUERY_PATTERNS` loses
`\bchange\s+(?:the\s+)?[\w\s]+\s+to\b` (10 literals to 9; pre-classifier ceiling 88 to 87). It
claimed three title phrasings as `update_document_query`; their ruled destination is `update_issue`,
live on the router. Two rows match on the router at 0.95. The third, "Actually, change the title to
'…'", is ledgered as mis-served at deletion: armed (a draft pending) it is served by the
drafted-issue carrier, whose consult runs before surface 1, and on the served router that consult
clarifies, so the carrier asks for the title (0 of 5 binds; issue 2496, unchanged by this
deletion); cold it falls to the classifier: `update_issue` 10 of 10 on the surface-2 probe for base A
(xian's account and no-principal calls), and `update_document_query` on testers' frozen base (6 of 6,
the 2410 screen), the same NOT_SURE statement as before the deletion, accepted by ruling.
The list's other nine literals are load-bearing survivors (their document rows clarify on the
router). Ledger: `scripts/inversion_phase3_deleted_patterns.json` (PARTIAL).

**update_issue on the live router, the named survivor (condition 6, Arch 2026-11-28, mail
01M8J237E6).** "rename N to X" on the Haiku router is a named survivor of the update_issue flip:
in the flip's screen the router read it as `update_document`, which is not in
`FLIP_WRITE_ALLOWLIST`, so nothing executes on the live path and the turn takes the pre-flip path;
the flip made the row no worse and writes nothing on it. The corpus row stays with its
`expected_args`. No catalog-description change rode the flip; one would be its own unit under
rule 7. (Served on beta `3f68ab011d`, 2026-12-01, `rename #1 to Fix login again` did route to
`update_issue` and asked before writing; the corpus row the survivor names is `rename 7 to Fix login`.)

**update_issue and the repository question (issue 2492; Arch 2026-12-01 and 2026-12-02, mails
01M8SVDN15, 01M8W40WBZ, 01M8W4NEFH).** Two parts.
(1) A repository named in ordinary words ("in the piper-test repo") is read by one function,
`repo_clarification.named_repository_in`, for both the write ask
(`write_confirm_words.update_issue_write_ask`) and `_handle_update_issue`. Resolved to exactly
one: the values question names it, even when the person's default is another. Named and not
resolved: the ask stands aside and the handler asks its repository question about that name. The
router's `repo` arg is never read.
(2) **A request whose target had to be settled shows where and what together before it writes.**
The repository carrier (`issue_repo_question`) used to dispatch a held update as already confirmed
once its repository was answered. With a router-only title that ended at the "not sure" statement
(the handler's condition-7 guard); with a typed title it wrote on the repository answer. Now
`_bind_and_dispatch` calls `_arm_update_values_question` for a held `update_issue`: the repository
is bound into the HELD intent, the update's own write ask runs on it, and the answer turn shows
the values-shown question (`Change the title of issue #1 in owner/repo to "…"? (yes/no)`) on the
rail's own `consent_check` record, with no teach line. Nothing is written before the "yes" to
that question; the held record is the source, and nothing is re-read for meaning on the answer
turn. A statement from the ask is said; a passthrough falls to the handler's own ask. This is one
rule with one condition (was the target in doubt), not a split by where a value came from: a
direct request with a typed value and a known repository still writes with no question (#1509's
PROCEED; `test_a_title_the_person_typed_still_writes_with_no_question`). Every other operation the
carrier holds is unchanged: close and reopen armed by the rail go through `then_confirm` (#2205);
comment, create and the handler-armed close and reopen were changed under issue 2501 (below).

**The same rule for close, reopen and create (issue 2501; Arch 2026-12-02, mails 01M8W73KFT and
01M8W8NQTB; CXO's words, mail 01M8W7AA78).** Every held write whose repository was settled by
the repository question shows where and what together, and writes nothing before the yes to that.
- **Close, reopen:** `_bind_and_dispatch` is confirm-first for every held close or reopen
  (`_is_close_or_reopen`), not only records the rail marked `then_confirm`: the answer arms
  `_arm_confirm_naming_repo` (#2205's words, "Close issue #N in owner/repo? (yes/no)"). Driven
  2026-12-02: a handler-armed close wrote on the answer with no question naming the repository.
  **One confirm, naming where (issue 2502; Arch 2026-12-02, mail 01M8WHCS1Y):** the rail's gate
  (`build_close_reopen_confirmation`) reads a repository named in ordinary words BEFORE the
  confirm, through `named_repository_in`, the reader the close and reopen handlers now share
  with it (and with update, since 2492). Resolved: the first reply is the confirm, naming it.
  Named and not resolved to exactly one: the repository is asked first with the honest
  not-found question (`_named_repository_first_offer`, `then_confirm`), and the confirm follows
  the answer. That ask does NOT keep the answer as the default (`persist_default` stays with
  the no-name #2205 ask): the person named another repository. Before this, the gate said the
  plain "Close issue #N? (yes/no)" for an unresolved name, and the handler asked after the yes.
- **Create:** `_arm_create_question` runs `create_issue_write_ask` on the held intent for its
  checks and binding, binds the held body as well, and says CXO's string (`Create the issue
  "…" in owner/repo? (yes/no)`), on the rail's `consent_check` record with no teach line. This
  holds after "file it as is": the draft showed what, the question shows where. ", with the body
  you wrote" is said only when the held body EQUALS a text the code knows is the person's:
  the one recorded under `DESCRIPTION_FROM_PERSON_KEY` (the key holds the prose itself, set by
  the draft carrier's prose bind) or the body the slot-fill reads from their message. A body
  replaced after the bind gets no clause. The handler writes the bound body.
- Where the update arm returns None (its ask names nothing or passes through), the old
  dispatch runs and writes nothing: the handler's 2469 guard refuses an unshown router value.
  **Create has no such guard**, so when the create arm returns None and the held create has a
  title, nothing is dispatched (`hold_dispatch`): the retry line is said and the repository
  question is re-armed. With no title the old dispatch runs and the handler asks.
- **Comment** (Arch's option (a)): the comment handler reads its text with a model call
  (`extract_slots`). That reading is made once, on the turn the person asked, and recorded on
  the intent (`hold_comment`, `HELD_COMMENT_KEY`) before any repository question can hold it.
  After the answer, `_arm_comment_question` shows CXO's question (`Post this comment on issue
  #N in owner/repo? "text" (yes/no)`; a text past `COMMENT_SHOWN_LIMIT` shows its start and
  says how much more) and binds issue, repository and text; the "yes" posts the bound text
  byte for byte, and the handler makes no extraction when a text is bound. For a comment the
  arm always returns a reply, so a held comment is never dispatched as confirmed from the
  answer: with no text held it asks for the comment; an App refusal is said in its place.
  Comment has no rail write ask of its own; this question exists only on the repository-answer
  path.

**#1509 unified consent gate (2026-08-13)** — `services/intent_service/consent_gate.py`
generalizes #1190 + #1510 into ONE decision (`decide_consent(effect, framing, mode)`;
the named boundary condition lives in that module's docstring, per #1509 AC-1). At the
surface-3 dispatch branch, every `needs_consent` entry (declared `effect >= WRITE`,
the Arch derivation) is evaluated BEFORE dispatch: **DESTRUCTIVE → CONFIRM** in every
cell (the #1190 yes/no gate, behavior unchanged — the verdict just has one home);
**WRITE + compose framing → COLLABORATE**; **WRITE + explicit imperative → PROCEED**
(the imperative IS the consent); **WRITE + ambiguous → the declared working mode
decides**; **READ → PROCEED always**. A held WRITE turn renders one of two copy
surfaces (copy selection, not a second gate): the create family falls through to
`_handle_create_issue`'s #1510 draft-collaboration copy (its `gate_holds` now
DELEGATES to the same `decide_consent`, with effect looked up from the registry — the
swap the old `GATED_WRITE_ACTIONS` comment tracked; the set survives as
`DRAFT_COLLABORATION_ACTIONS`, copy-surface selection only); every other held WRITE
action gets the generic consent check — a #1190-carrier pending offer
(`confirm_pending_action`, "kind": "consent_check") whose "yes" re-dispatches the
ORIGINAL intent, "no"/bare-exit cancels honestly, off-intent abandons via the pop.
The check copy states the action + its declared effect tier
(`capability_legibility.describe_effect`, registry-derived) — the gate's own prompt is
a capability-legibility surface (`capability_legibility.py` holds the full derivation
chain: registry effect → `decide_consent` → behavior lines; `chat_pointers` POINTER
rows → example asks; `capability_catalog()` is the #1462 tool-description seam).
Framing generalized in the same commit: the anchored execute-imperative check runs
FIRST and carries the update/comment/reminder/preference verb families, so every
deterministic-surface phrasing (#1411/B3/#1560/#1327) stays an un-checked imperative.
⚠️ Known boundary: legacy `_handle_execution_intent` chain actions have no declared
effect and are OUTSIDE this gate — their consent rides their rail migration.
**delete_todo migrated 2026-08-19 (#1666)**: DESTRUCTIVE rail entry, elif removed,
#1190-gated (see surface 3). **The delete executor fails closed (issue 2675, Arch 2026-12-13
and 12-14)**: `handle_delete_todo` deletes only with a confirmed, bound row; its
numbered leg hands the number to `handle_delete_todo_targets`, which asks. The gate's
pass-through legs therefore reach a question, never a delete. A shown list keeps one
slot per line (`_ordinal_pool`, and the gate for a list recorded without groups): a
position on a line that is gone is unresolved and gets the list as it stands, never a
neighbouring row, for complete, delete and clear. Pins:
`test_numbered_delete_always_asks_2675.py`. **create_todo migrated 2026-08-25 (#1685)**: WRITE rail
entry (PRIVATE, `action_triggered`), elif removed, `run_create_todo_workflow` carries
its body — Arch found #1666's exact gap on the create side while checking a claim
rather than trusting it. The distinction #1685 turns on: create_todo was not "a WRITE
the matrix waves through", it was UNREGISTERED, so `effect_for_action` returned None
and nothing evaluated it. ⚠️ The registration adds EVALUATION, not ceremony: PRIVATE ×
WRITE × execute framing is PROCEED, and every natural create phrasing is verb-initial
imperative, so a create turn still writes the row in one step (A/B-verified against the
pre-#1685 tree: the no-ceremony assertions pass on BOTH sides, the consent-consulted
assertions pass only after — the m-44 indistinguishability this closes). An
AMBIGUOUS-framed create emission is now held for a consent check exactly as its
already-registered sibling create_reminder is; that is the ratified #1509/#1510
matrix, not a create-todo gate. Alias family enumerated from `ActionMapper`
(create_todo / add_todo / new_todo — it does NOT mirror delete's
delete/remove/cancel). Regression: `test_create_todo_rail_1685.py`.
Still on the chain and outside the gate: complete_todo / list_todos / next_todo (and
create_reminder's backstop elif — its rail entry is the consented surface);
`capability_legibility.catalog_coverage()` states the denominator.

**#1605 reminder-clear verb disambiguation (2026-08-14, CXO/PPM jointly-signed-off
design)** — surface-internal to the EXECUTION lane, NOT a routing change (routing
moratorium honored; no pre-classifier or prompt-pattern additions).
`services/intent_service/reminder_clear.py`: a clear-family verb (clear / handle /
take care of / reset) over the reminder/todo domain, with NO explicit
complete/delete verb, is detected from the ORIGINAL MESSAGE inside the three
already-claiming EXECUTION surfaces — the legacy `complete_todo` elif branch, the
delete_todo dispatch surface (the elif when #1605 shipped; since #1666 the seam
lives unchanged in the rail entry point `run_delete_todo_workflow`, still FIRST —
the #1190 delete-confirm gate passes clear-family shapes through untouched) (the classifier's guess for the ambiguous utterance; candidate effect
WRITE / DESTRUCTIVE respectively) and the #1333 unmapped else-branch (unmapped
sibling emissions like `clear_reminders`, candidate effect DESTRUCTIVE — previously
a FALSE capability denial, the #1605 transcript bug). The mechanism consumed is
`consent_gate.decide_verb_interpretation` (effect-weighted #1510 read-back) + the
#1510 verified-inference store (per-verb keys `reminder_clear_verb:{verb}`) + the
#1190 `pending_action` carrier. Three ratified copy variants (pinned verbatim in
`test_reminder_clear_verb_1605.py`): first-encounter ask (answer binds at the
offer seam — kind `reminder_clear_verb_question`, handled kind-specifically BEFORE
generic accept/decline, the verify_inference precedent); stored complete →
auto-apply + disclosure-after with a ONE-TURN correction window (kind
`reminder_clear_correction`, "I meant delete" → #1190-gated delete of the
just-completed batch, stored default unchanged); stored delete → the REAL #1190
confirm (`confirm_pending_action` → `clear_reminders_delete`) — a stored verb
preference changes the MAPPING, never the consent tier, and a DESTRUCTIVE
candidate reads back even under `trust_inferences` (pinned cell). An exception
clause ("except …") is #1563's set-complement lane: variant-1-style clarification
of the whole ask, nothing bound, nothing touched. Three new offer-only registry
keys (`clarify_reminder_clear_verb` READ, `reminder_clear_correction` READ,
`clear_reminders_delete` DESTRUCTIVE — all `action_triggered=False`, so the
surface-3 destructive rail-scope denominator is unchanged). `_apply_soft_offer`
now refuses to clobber a just-armed pending action (the one-slot #846 store is
shared with soft offers) — guarded TWO ways since #1753 (2026-09-12): the
`*_pending` intent_data flags cover ARM turns (the arming handler composes the
result and stamps its flag), and a read-only STORE PEEK (#1595) covers
STATE_QUESTION survival turns (#1739 §5a), whose result is composed by normal
processing with no flag — any entry present at apply time was armed or
survival-re-armed THIS turn (the store is popped before classification, #1529),
so the soft offer is skipped honestly instead of replacing the arm. Since #1770
(same day) the peek covers BOTH one-slot arm rails: the #846 store and the
#852/#1529 one-turn `last_offer` rail (where the #1769 resume survival
re-arms) — same soundness argument (`last_offer` is always-cleared at turn
start, before every apply-seam call site), one skip log naming the store
(`armed_store`); the canonical `offer_hint` write is first-arm-wins on the same
argument (a live rail entry was armed THIS turn — the hint skip is logged, the
#852 tracking unchanged on free turns). Regression:
`test_soft_offer_survival_clobber_1753.py` (store half),
`test_soft_offer_last_offer_clobber_1770.py` (rail half + no-over-block). **#2035**: a #852 hint may only steer toward a READ; an offer whose "yes" leads to a write arms the #846 store with its own landing (section "Which rail an offer arms", below). **#1569 render half** (same commit): the floor's
`_format_domain_context` renders the two context families as visually distinct
sections with per-origin vocabulary instructions — `due_reminders` (from
`context:reminders:{user_id}`) says "reminder", `pending_todos` (from
`context:pending_todos:{user_id}`) gets a `PENDING TODOS (N)` section header and
says "todo"; mixed-origin turns instruct todo-list-first + a separate
"Also due:" reminder block, an item in both origins appearing in the reminder
block only. No new store, no schema change, no per-item data field.
**#1653 verb-answer anchoring + contract adoption (2026-09-12)**: the verb-question
answer turn shared the unanchored `\bdelete\b` claim #1650 fixed for the correction
window — with the verb question armed, a prose aside mentioning "delete" (PM's live
one-liner, under the #1631 floor) stored a wrong STICKY verb default and armed the
V3 confirm. The reminder_clear kind-specific turns now adopt the #1739 acceptance
contract: the seam consults `acceptance.evaluate_acceptance` at its declared axes
(`clarify_reminder_clear_verb` READ×PRIVATE → LOW_CEREMONY; arm-site's stored ask
threaded per #1665); a STATE_QUESTION verdict ("delete them?") falls through to the
generic seam's adopted READ branch — silent §5a re-arm, normal processing answers —
instead of being claimed as a verb answer. The verb CLAIMS are judged at their
TARGET action's axes: delete → `clear_reminders_delete` (DESTRUCTIVE×PRIVATE →
NAMED_OBJECT) takes the anchored `_CORRECTION_CLAIM_RE` crisp bar (same pattern
reused — no new extraction regex) + prose floor; complete → `complete_todo`
(WRITE×PRIVATE → LOW_CEREMONY) keeps word-level detection behind the prose floor.
The correction window gets the same axis-(a) gate. Echo-answers at the armed delete
confirm ("yes, delete them") remain deliberately non-firing (not crisp full-message
vocabulary; the pop stands — issue #1653 note 2, evidence-gated to change).
Regression: `test_reminder_clear_verb_anchor_1653.py`.
**#1696 explicit bulk delete (2026-09-12)**: the seam's `_EXPLICIT_VERB_RE`
decline (correct — an explicit verb isn't ambiguous) left 'delete my
reminders' with LESS capability than the ambiguous 'clear my reminders': it
dispatched the delete_todo rail, named no single target (every word is
command vocabulary — `_named_delete_target` → ""), and fell to
`handle_delete_todo`'s single-item which-todo ask. A SECOND seam in
`run_delete_todo_workflow`, AFTER the clear-family seam declines
(`reminder_clear.maybe_handle_explicit_bulk_delete`), claims the bulk shape —
plural domain noun (reminders / todos / to-dos / tasks), no todo number, no
named target, no exception clause (#1563's lane) — and arms the clear-family
flow's already-#1190-gated delete leg: targets resolved at OFFER time (the
noun scopes the set, #1569 — 'reminders' = reminder-dated rows, 'todos' = all
active), ids+texts bound, plain confirm copy ("Delete these N reminders?
(yes/no)" — no stored-preference framing; the user SAID delete, and the #1510
verb store is neither read nor written), "yes" dispatches
`clear_reminders_delete`. No verb vocabulary added: the delete_todo emission
is the verb evidence, so remove/erase/'get rid of' phrasings ride the same
seam. Companion: `_DELETE_COMMAND_NOISE` gains the bare quantifier "all"
('delete all my reminders' used to resolve 'all' as a NAMED target and
answer with the matching-"all" miss). Boundaries pinned both ways: #1605
keeps first claim on ambiguous shapes; singular unnamed 'delete my reminder'
keeps the which-todo ask; the #1527 named-target and #1666 numbered legs
unchanged. Regression: `test_bulk_delete_reminders_1696.py` + the updated
bulk pin in `test_reminder_delete_misroute_1527.py`.
**#2169 destructive named bind (2026-10-24; Arch 18:28 rule 1, 18:53 containment)**:
two rules in `build_todo_delete_confirmation`. (1) An ask that names a list or project after
a preposition, outside any quoted title (`_names_a_foreign_container`, a plain string scan,
no regex binder), declines with `FOREIGN_CONTAINER_DECLINE` (CXO's words, which name where
it can be done today) and arms nothing; it never resolves into the to-do family. (2) The
named-target leg binds only when EVERY meaningful named word is in the title
(`_meaningful_words(named) <= _meaningful_words(title)`); a partial overlap answers
`NAMED_DELETE_NOT_FOUND`, which never quotes the stripped message back. Several containing
matches keep the which-one list. The shared 0.3 fuzzy stays completion's best-match policy
(reversible). Web's alpha row: `remove "zz chat delete item" from my list "zz chat delete
list"` armed the prior turn's to-do by overlap and yes deleted it (the row the prompt named,
bound at ask time). Regression: `TestDestructiveNamedBind` in
`test_delete_todo_named_target_1527.py`; #1595's fixture rows carry each segment's exact words.
**Issue 2019 one-item delete cap (2026-10-15, interim until soft delete, issue
2021)**: xian's 10-14 ruling — no irreversible bulk delete — supersedes every
MULTI-item delete arm described in this section. The cap lives in the delete
handlers (Arch's placement), not the router allowlist: when the RESOLVED set has
more than one item, no delete carrier arms, nothing is deleted, and the reply is
CXO's capped copy from ONE builder (`services/intent_service/delete_cap.py`,
`capped_delete_reply`: "I can delete one {reminder|todo} at a time for now. You
asked about these:" + the items quoted and numbered in resolved order + "Tell me
which one to delete first. Nothing has been changed."). It is an instruction,
not an offer: nothing armed, no mark-done offer appended (the capped list is
recorded as `last_numbered_list`, context only, so "delete the first one" binds
to what was shown). Sites: `todo_handlers.handle_delete_todo_targets` (router
targets; the `clear_todos` stored-delete and verb-answer re-entries land here),
`delete_todo_pick.handle_delete_todo_pick_turn` (an answer naming several
candidates, read word by word with the shared ordinal binder, no new regex),
and `reminder_clear`'s five bulk arms (#1696 explicit bulk, variant 3, the
verb-question "delete" answer — the verb default is still stored —, the
ALWAYS_ASK "different this time" branch, the correction window). Belt: both
confirmed sinks (`handle_delete_todo_targets`' `BATCH_DELETE_IDS_KEY` re-entry
and `run_clear_reminders_delete_workflow`) refuse more than one id, so a
carrier armed before the cap deletes nothing. Unchanged: single deletes (the
#1666 gate, the legacy handler, D1, variant 3 / explicit confirm at N=1), and
mark done on any set. Regression: `test_delete_cap_2019.py` plus the updated
pins in the 1696, 1605, 1653, 1753, 1943, router-targets and clear_todos suites.
**Issue 2328 a pronoun is not a title (2026-11-10, CXO 17:36, existing words only)**: a
completion whose only target is a pronoun ("complete them", "make clear mark them
done"; `todo_handlers._is_pronoun_only_target`, a word-set check, no new pattern) used
to answer "I couldn't find a todo matching 'them'". It now asks which one, armed, and
completes nothing: with no numbered list on the session, the #2318 no-list armed pick
(`_no_list_ordinal_pick`, verb complete); with the list still shown and every line
open, the armed question alone ("Which one should I complete? …"), armed over the
shown lines so the numbers are the ones the person saw; a shown list with a closed
line is shown afresh (numbers never shift silently) under
`reminder_copy.LIST_CHANGED_OPENING`, "That list has changed since I showed it, so here
it is as it stands:" (CXO 18:23: the no-list opening is false once a list was shown). Sites: the legacy
`handle_complete_todo` text path, and `handle_complete_todo_targets` when the router
names only pronouns and no exclude (`TodoIntentHandlers._pronoun_target_pick`). "All of
them" is not in the set (a bulk ask is a different question). Regression:
`test_pronoun_target_pick_2328.py`.
**Issue 2854: one binding rule for a complete, both roads (2026-12-26, Arch's ruling, PPM's
product call, CXO's words)**: a lone row completes at once only when it is bound by a line
number on a list the person was shown, or by the exact tier
(`todo_handlers.named_title_exactly`: the meaningful words named equal the title's; the
kind's own noun, "reminder", does not count against it). Any other single match is a guess
and arms the one-item confirm of issue 2506 (`Mark "<title>" as done? (yes/no)`), the same
record on both roads, so nothing is completed before the yes. Before this the classifier's
road (`handle_complete_todo`, no router arguments) completed a row on one loose word match
(a third of the named words was enough). A number with no list shown binds nothing on
either road: the classifier's road now gives the 2046 reply (the list, numbered and bound)
where it used to complete the row at that position in stored order. The router road's exact
test moved from string equality to the same word-set test. Regression:
`test_complete_loose_asks_2854.py`.
**Issue 2046 ordinals need a list, one noun (2026-10-16, CXO's lines)**: an
ordinal/range target with NO numbered list bound on the session
(`last_numbered_list is None`) used to answer "There's no number 1 in your
active to-dos. You have 2: …" (numbers never shown; the tail rendered inside
the last list item). It now answers CXO's line from ONE copy module
(`services/intent_service/reminder_copy.py`, `no_list_reply`): "I haven't shown
you a numbered list yet. Here are your reminders:" + the rows numbered and
quoted (reminder-dated rows soonest first when the noun is "reminder", else
the pool; blank lines around the list) + "I can delete one at a time for now.
Tell me which one." when more than one was asked (the 2019 cap; counted from
the router tokens, a range by its span) or "Tell me which one." for one.
Nothing is armed or changed, and the shown rows are recorded as
`last_numbered_list` (`TodoIntentHandlers._no_list_ordinal_reply`), so the
next "delete reminder 1" binds to them. Sites: `handle_delete_todo_targets`,
`handle_complete_todo_targets` (tail "Tell me which one, and I'll mark it
done."), `clear_todos.run_clear_todos` (tail "Tell me which one.": the verb
is still open). A bound list keeps the out-of-range "There's no number N"
line (those numbers were shown). One noun: every one-item delete confirm
(targets D1, the #1666 number leg, the #1527 named leg, the #1987 referent
leg, the bound pick) is `reminder_copy.delete_confirm_question`, 'Delete the
reminder "X"? (yes/no)', and 'Delete the to-do "X"? (yes/no)' only when the
user said to-do (`copy_noun`, a word-set check; for the referent leg, the
noun used at creation when the turn says none). The noun rides
`delete_todo_resolved["noun"]`, and the #1666 confirmed yes now says the D4
result line ("Deleted 1 reminder:\n• X"), the same as the targets leg. The
earlier 'Delete todo N: "X"?' / 'Delete todo: "X"?' strings described below
are superseded. Regression: `test_ordinals_need_a_list_2046.py` plus the
updated pins in the 1527, 1595, 1605, 1606, 1666, 1696, 1943, 1987, 2019 and
router-targets suites.
**#1987 just-created referent leg (2026-10-12)**: 'delete that reminder' /
'delete it' the turn after "Reminder saved: …" names nothing (that/it/this are
`_STOPWORDS`, "reminder" is `_DELETE_COMMAND_NOISE`) and fell to the which-todo
ask (alpha c613beabf5, Web's served run). The create handlers now record the
row they made on the session (`conversation_context.last_created_todo`, the
`last_numbered_list` idiom); the gate's no-number/no-name branch, when the
message points (`_REFERENT_WORDS`, a word-set check — no new regex, the
ratchet is untouched) and the session holds a created row still in the
owner's list, arms the EXISTING title-bound confirm with that row bound by id
(reminder → CXO's D1 'Delete the reminder "X"? (yes/no)'; todo → the #1527
'Delete todo: "X"?' copy). Guards: no session, no created row, an indefinite
ask ('delete a reminder'), or a numbered list shown AFTER the creation (the
pointer may mean a row on screen) → the unchanged passthrough; a created row
no longer in the list → an honest didn't-find turn, nothing armed. CXO's
10-12 bar on the generic which-todo ask (list the candidates numbered, and —
Arch's condition — the numbered pick must arm via the #846 store) is the
second half of #1987. Regression:
`test_delete_that_reminder_1987.py`.
**#1987 half 2 — the which-todo ask lists the candidates and ARMS the pick
(2026-10-13)**: `handle_delete_todo`'s no-number branch (reached by
'delete a reminder' — indefinite, no name, no pointer — after the gate's
legs pass through) used to answer the unarmed generic prompt. It now calls
`delete_todo_pick.arm_delete_pick`: the user's active rows (reminders only,
due-soonest first, when the ask says "reminder"), at most 5 shown, rendered
numbered with titles IN the question, and the pick armed in the #846 store
(kind `delete_todo_pick_question`, ids + texts + due timestamps bound at
arm time, #1665). The answer turn is handled kind-specifically at the pop
seam (`handle_delete_todo_pick_turn`) with the SHARED #1906 binder
(`reminder_clear._resolve_pick_target`: ordinal / status word / name) — a
bound pick re-reads the row and arms the #1666 title-bound DESTRUCTIVE
confirm with the row bound BY ID (`_armed_todo_delete`; D1 copy for a
reminder, the #1527 copy for a todo), so the confirmed yes deletes exactly
that row through the unchanged path; a row gone since the ask gets the
#1987 didn't-find line. State question → silent survival; decline → the
honest decline_message; bare yes → the registered offer-only landing
`clarify_delete_todo_pick` (READ, action_triggered=False) re-asks + re-arms;
a pre-classifier-claimed or router-read command releases and routes; one
re-ask, then release. **A pure thanks or greeting (the pre-classifier's own
pleasantry-only claim) SURVIVES the armed pick** (Arch's condition 3, 2026-10-13):
the record is re-armed and the reply is CXO's copy (09:50 ruling) — the plain
"You're welcome." / "Hi!" (one string, the canned thanks constant) then the
question WITH its numbered list re-shown — so the next "2" still binds; a FAREWELL releases (CXO: the user is
leaving, not answering; the canned "Goodbye for now." serves unchanged); without it "thanks" read PASS
at the seam, bound nothing, and the release discriminator dropped the pick (the
turn-9 drop on an armed slot). The rail entry point stamps `delete_todo_pick_pending`
(the `_apply_soft_offer` no-clobber list). The handler's unarmable fallback
(no session / no store) is an instruction, not a question — the #2000
census row for `handle_delete_todo` shrank out (Arch's condition). No new
regex (word-set checks only). Regression: `test_delete_todo_pick_1987.py`.
**#2002 / #2003 — the ask's layout and a named miss (2026-10-13, both found by CXO on
Web's served run of alpha b713b91cb5)**: the chat page renders replies as Markdown
(`marked`), and a line following a list item with no blank line is a lazy continuation
of that item — the ask's closing sentence rendered INSIDE the last `<li>`.
`render_pick_question` now puts a blank line before the tail (#2002). The shared #1906
binder (`reminder_clear._name_index`) used to bind a name that matched nothing to the
candidate sharing the most words ('"web check alpha one"', already deleted, offered
"web check alpha two"). Now a QUOTED name binds only by literal containment (either
direction) and is never fuzzy-matched; an unquoted reference binds only when exactly one
candidate's words COVER every significant word of it (frame words like "reminder"/"remove"
dropped from the message side), with a sibling guard — when both sides carry a number
word and share none, 'none'. In the delete pick, a quoted miss answers
`I don't see a reminder called "X".` plus the same numbered list, record unchanged, still
armed (#2003); an unquoted miss takes the ordinary re-ask. Same binder serves the #1906
clear-pick carrier, whose own re-ask copy is unchanged. Regression:
`test_delete_pick_no_match_2003.py`, `test_pick_question_layout_2002.py` (the latter
renders through the vendored `marked` under node when present).
**#2004 — a bare decline with nothing open (2026-10-13, CXO on Web's served run)**: after
the gone-row line, `never mind` reached the floor as a CONVERSATION turn; the floor assembled
context and composed "Got it, leaving it alone." plus an unrequested todo list. At the Action
Gate, before `_handle_floor_with_context`, `IntentService._bare_decline_nothing_open` now
answers a FULL-MESSAGE decline (the shared `FULL_MESSAGE_DECLINE_RE` row of
`soft_invocation.DECLINE_PATTERNS` — "never mind", "no thanks", "skip", "no" …) on a
CONVERSATION/UNKNOWN turn with no `armed_offer_rail` stamp with the one-line
`BARE_DECLINE_NOTHING_OPEN` ("Okay."), deterministically. Compound or prose turns ("never
mind, show my todos"; the unanchored "maybe later" row) still go to the floor; an armed turn's
decline is answered by its seam before classification. No new literal: one decline vocabulary,
armed or not. Regression: `test_bare_decline_nothing_open_2004.py`.
**#2033 — nothing running, a cancel or a standup leave (2026-10-15, folds #2032; Arch's
ruling, CXO's lines)**: on Web's served run (6f2916d10f), with no standup active or
suspended, `cancel` drew "Got it — standup cancelled." plus an overdue-reminder tail, and
`skip the standup` / `no, not now` drew "Got it, standup skipped. Heads up — …". Neither
string is in `services/`: the floor narrated an action code never took (ADR-080). Measured:
`pre_classify` claims none of these turns, so their category is the LLM's, and even on a
CONVERSATION verdict the #2004 gate's `is_bare_decline` let `cancel`, `stop`, `skip the
standup` and `no, not now` through to the floor. The nothing-open seam now has a
pre-classification half, `IntentService._nothing_running_reply`, called in
`_process_intent_internal` right after the #889 resume check and the #1762 list-remainder
check (so every arm that could consume the turn wins first) and before the `/standup`
check and classification. When no flow escaped this turn, no contextual offer bound, no
offer rail is armed (`_armed_offer_signal`) and `check_suspended_processes(user_id)` finds
nothing (user-scoped, so a standup paused in another chat counts), a whole-message turn gets
a fixed line with nothing appended: a registry escape word read through
the registry's own `_escape_word` / `ESCAPE_COMMANDS` (what `_is_escape_command` reads; please-stripped: `cancel`, `stop`, `never mind`, `quit`,
`exit`), a generic #1529 exit (`forget it`, `nevermind`), or an exit naming another process
→ `NOTHING_RUNNING_TO_CANCEL` ("There's nothing running to cancel."); a `detect_flow_exit`
naming only the standup (`skip the standup`, `cancel the standup`, `end standup`) or a
deferral made only of bare declines (`contains_deferral` and every comma-part
`is_bare_decline`: `not now`, `no, not now`) → `standup_copy.STANDUP_NOT_RUNNING_REPLY`
("There's no standup running right now. Say 'do a standup' whenever you want one."). A plain
bare decline (`no thanks`, `skip`, `nope`) still classifies and gets the #2004 "Okay." at the
floor gate; with a standup active (#888 registry) or suspended (#889/#1771 resume seam) the
step never claims. Any lookup failure returns None (the pre-#2033 path), never an unchecked
"nothing running" claim. No new vocabulary or regex. Regression:
`test_nothing_running_2033.py` (through the real `process_intent` over an explosive LLM),
including the cross-chat standup ask (suspended in chat A, `/standup` in chat B offers
continue/restart, no new conversation row).
**#1976 create_todo consumes the router's `text` arg (2026-10-13)**: 'add a
todo to web test one' stored the title 'to web test one' (alpha 4bd1a236e9,
Web) — the regex extractor kept the verb phrase's 'to'. The #1943 family's
fix: `handle_create_todo` consumes the router's `args.text` first. **The rail
description is unchanged** — measured ×3 under main's wording, the served router
already names `text='web test one'` (scorer row, action AND args right 3/3), so
no router-prompt change was needed; two candidate wordings were screened under
rule 7 and DROPPED (wording 1: full run 474/532 but ×6 attribution put
'add octocat/hello-world to the project' link_repo→CLARIFY 6/6 and 'when am i
in a meeting' meeting_time→CLARIFY 4/6 on it; wording 2 restored link_repo but
not the meeting row, which also flips on 3 of the 4 prior candidate trees — a
perturbation-sensitive row; `dev/2026/10/13/controls/1976-*`, report
`inversion-1976-create-todo-text-description-CANDIDATE-DROPPED-full-score-2026-10-13-anthropic.md`).
The handler consumes the arg (`_router_todo_text`: a non-empty string
every word of which occurs in the user's message — the honesty guard, a
word-set check, so an LLM-written arg never adds words the user did not say),
falling back to the unchanged regex extractor otherwise. The scorer's
`args_match` gains a `text` key (normalised, verbatim); corpus row 'add a todo
to web test one' carries `expected_args: {text: 'web test one'}` (a measured
args row, 3/3 on main's wording); census pin 596. Regression: `test_create_todo_router_text_1976.py`.
**#2069 add_project consumes the router's `name` / `description` / `repo` args (2026-10-16, Arch's
ruling, the #1943 shape; landed 2026-10-17)**: 'Add a project called Baz with description testing the
description' stored the name 'Baz with description testing the description' (alpha, Web): the #1856
`extract_add_project_slots` splits off only a repo clause. **The rail description is unchanged** — an
args sentence ("Put the parts in args: name = …; description = …; repo = …") was screened under rule 7
in three wordings (as drafted; "the new project" with the repo scoped to it; the repo arg dropped) and
DROPPED: ×6 against same-minute main 7fe8bfc1ee on 25 phrases, every wording put 'add
octocat/hello-world to the project' link_repo ×6 → CLARIFY ×6 @0.40 (candidate-attributed; the same row
#1976's wording 1 broke), standing member analyze_blockers ×6 on all six runs, 'list my projects' a
main-side wobbler (4/2, 5/1, 1/5), not attributed (`dev/2026/10/17/controls/rule7-*-x6.md`, attribution
table `dev/2026/10/17/controls/rule7-attribution-2051-2069-wordings-2026-10-17.md`; no full run, the
candidate did not land). Measured under main's wording, the served router already names
`name='Baz'`, `description='testing the description'` (scorer row, action AND args right 3/3), so no
router-prompt change ships. `run_add_project_workflow` passes `intent.context["inversion_args"]` to
`_handle_add_project(router_args=)`. **One resolver** (Arch's 10-16 condition: the consent line names the
project from the source the handler writes from): `portfolio_service.resolve_add_project_slots` — the
router's `name` first through the #1976 honesty guard (`router_add_project_args`: every word of `name` /
`description` must occur in the message; `repo` must occur verbatim and look like owner/repo), the #1856
extractor as the fallback, unchanged and NOT widened (no "with description" regex); a description is
stored ONLY from the router's `description` arg. The handler, `display_name_for` →
`consent_gate._summary_for` (the consent line), `question_how_to` and the adopted-category confirm all
call it. `_create_or_report_project` builds the reply from the CREATED ROW (ADR-080: reports are
code's): the stored name, the description only if one was stored, the repo how-to under the stored
name; a router description that was not stored gets CXO's interim line "Added Baz. I can't set a
description yet." The scorer's `args_match` gains `name` / `description` / `repo` keys; corpus row 'Add a
project called Baz with description testing the description' carries `expected_args: {name: Baz,
description: testing the description}` (census 597). Regression: `test_add_project_router_args_2069.py`
(pins the description UNCHANGED from main's text), `test_add_project_consent_name_2069.py`.
**#2327 a floored action name outside every vocabulary is counted (2026-11-14, Arch's ruling, HOST's content bar)**: the four floor fallthrough sites (`canonical_generic_detected_routing_to_floor`, `query_action_routing_to_floor`, `analysis_action_routing_to_floor`, `action_gate_routing_to_floor`) each call `floored_action_audit.note_floored_action` after their own log line. A name in `routing_vocabulary.importable_vocabulary()` (registry, rail, ActionMapper values, the prompt's category-teaching names; computed once) records nothing. Any other name is a handler-gap candidate (the #2270 class) and feeds two things: one `piper.evidence` line, and a row in `floored_action_counts` keyed by (name, site, UTC day) holding a count. The name is recorded only when it matches `^[a-z][a-z0-9_]{0,39}$`; otherwise it is `(withheld)`, never truncated. The message's sha256 rides on the evidence line; no message text and no user id are stored anywhere. A failure in the note never fails the turn. `GET /api/v1/admin/floored-actions` returns the rows with the window asked for. It sits behind its own narrow gate, `require_ops_reader` (an admin, or an account holding `users.ops_reader`; no other route uses that gate), so a seat can read it in a signed-in browser profile without the account being an admin. An admin sets that flag on one named account from Settings, Account flags (`/settings/account-flags`, `services/auth/narrow_flags.py`: a closed list of narrow flags, never `is_admin`; each change writes an evidence line with ids only). Then `scripts/floored_action_tally.py` reads that JSON, drops names the full vocabulary knows (the pre-classifier's, which the served check does not consult), and prints what is left beside its window. The 1283 lint and the runtime check share `services/intent_service/routing_vocabulary.py` (the importable sets and the name check); the lint and the script share `scripts/routing_vocabulary_full.py`, which adds the pre-classifier's names by reading its source text and is never imported by a served process.

**#2294 the no-targets statement leaves a one-turn marker (2026-11-14, CXO's and Arch's rulings)**: when a named reminder-clear target matches nothing and the person has none of that kind, `reminder_clear` now answers with a statement that stops ("…you don't have any right now.", no "which one", no "never mind": nothing was armed to answer either) and records `no_targets_statement_marker` in the one-slot #846 store. At the pop seam, before the kind chain, a short message naming a position (the existing `_ordinal_index` reader) gets the code line `I'm not sure what "2" refers to. You don't have any reminders right now.` and never the floor; any other message drops the marker and routes exactly as if nothing had been recorded (it never reaches the generic accept/decline). Nothing is written on either turn. The delete side needs no marker: the #2321 kind choice owns that next turn. Pins: `test_reminder_clear_pick_target_1906.py` (`TestNoTargetsMarkerTurn`, `test_no_candidates_is_a_statement_with_a_one_turn_marker`).

**#2184 the milestones list ARMS an exact-title milestone pick (2026-10-28, Arch's ruling 12:45, four conditions)**: `_handle_list_milestones_query` arms, after its OWN successful non-empty read and only when no remainder offer was armed (same one-slot #846 store), a `milestone_pick_question` record carrying the rendered titles and the repo the list was read from (`_resolve_default_repo`). At the pop seam, before classification, a message that IS one listed title (whitespace, quotes and trailing punctuation trimmed, casefolded; numbers do not bind, none are rendered) runs `_handle_list_issues_query` with `list_scope_milestone` and `list_scope_repository` bound by CODE into the intent context (the #1976 word-set guard applies to LLM-written `inversion_args`, not to these), so the count matches the listed open count and names its scope. Anything else pops and routes as today; a bare affirmative lands on `clarify_milestone_pick` (READ, action_triggered=False), which re-asks and re-arms. Never armed from a floor-composed list (D2). Module `services/intent_service/milestone_pick.py`; no regex. Corpus: the two served turns as REVIEW rows (router ×3 on main: CLARIFY 0.40 / 0.30). Regression: `test_milestone_pick_2184.py`. PPM's close bar for #2184 is this exchange served. **Landed 2026-10-28:** the pick at `bbcd5f0fd8` (with #2186 Open 1 at `355e04beba` before it), the #1459 one-writer fix at `9ea9081737` (the pick had written `intent.original_message` directly), and Arch's condition 1 gap (no repo, no arm) plus the PR rail's `state: open` as rail-satisfied at `992b47fbc8`. #2185's count-line words ("assigned to you across all your repositories" on the connector's default read; a named or bound repo read names the repo only; `archived:false` on the base query) at `2d99b901b0`. **Two-step served FAIL and the fix (2026-10-29, alpha `49e0904c3c`; Arch's ruling, #2184 comment 6501638087):** turn 1 ("can you show me issues from just one milestone?") routed CLARIFY with no args, so a model composed the which-milestone question, the milestones read never ran and the pick never armed; "MVP" then reached the floor. Ruling: the pick arms ONLY from titles code read and rendered (no floor-side arm, no bare-title answer after a model-written question); turn 1 gets onto the code path through the router (a `list_milestones` description, rule 7). **Built (branch `claude/lead-2184b`):** when `arm_milestone_pick` returns True, `_handle_list_milestones_query` appends `MILESTONE_PICK_ARM_QUESTION` ("Which milestone do you want to see issues from? Say its name.", CXO 2026-10-29 09:01; on a plain "list my milestones" too, CXO accepted); an unarmed list (no repo, a capped list's remainder offer, no session) asks nothing. **The description is NOT landable yet: rule 7 did not pass.** The branch carries wording 1 in `_READ_QUERY_DESCRIPTIONS` with a NO-GO comment, at Lead's direction, so the screens resume on it when the key is back; it must not reach main as is. ×6 against same-minute main on 24 phrases (`dev/2026/10/29/controls/2184-description-x6-*`): wording 1 (the "first step when the user asks for issues from a milestone they have not named yet … once named, list_issues" form) moved turn 1 CLARIFY ×6 → `list_milestones` ×6 but also flipped the standing sentinel 'add octocat/hello-world to the project' `link_repo` ×6 → CLARIFY ×6 (the same perturbation-sensitive row #1976 and #2069 broke) and 'any update on the next milestone' `get_project_status` ×6 → `list_milestones` ×6; wording 2 ("List GitHub milestones, including when the user asks for issues from one milestone without naming it") sent turn 1 to `get_capabilities` ×4 / CLARIFY ×2. A third screen and the full run were blocked by the dev key's workspace usage limit (Anthropic 400 "regain access on 2026-11-01"; OpenAI 429, no credits): wording 2's run and its baseline errored on 87 and 95 of 144 calls, so its turn-1 row (6 of 6 measured) is the only conclusive row.

**#2209 an armed milestone pick whose reply names no listed title (2026-10-29, Arch's shape 20:29, seam 20:42, amended 20:55; CXO's words).** PA's served turn (alpha `48df90eb72`): the pick was armed on ["Beta launch"], "MVP" matched no title, routed `query/get_information` and the floor answered about "Beta launch". Code still never judges whether the message was a name attempt (no word count, shape test or fuzzy match). On no match, `handle_milestone_pick_turn` returns None as before and sets a TURN-LOCAL marker (titles, repo, principal, message) in a per-session dict on the service (`IntentService._milestone_pick_no_match`; `milestone_pick.set_no_match_marker`). It is cleared at the top of `_process_intent_internal` and again in a `finally` around that call in `process_intent`, so it never outlives the turn. The turn routes normally: a dispatched op runs as today and the marker drops. Exactly two floor doors consult it at their head, before context assembly or any model call: `_handle_floor_with_context` (both callers: the main path and the multi-intent per-element floor) and `_handle_unknown_intent` (every fall-through that reaches it: generic QUERY, which was PA's case, plus ANALYSIS, SYNTHESIS, STRATEGY, LEARNING, the generic-canonical fallback and the UNKNOWN fallthrough). The first door that consults it consumes it (`take_no_match_reply`) and answers with CXO's unquoted line from the stored titles: `I don't see a milestone by that name. Your open milestones: <titles, comma-separated in listed order>. Say one of those.` (no titles: `I don't see any open milestones in <repo>.`). It makes no GitHub read and no write, and it re-arms the same titles once. The re-armed record carries `no_match_rearmed`, so a second non-match sets no marker and routes as today. A GUIDANCE-category turn at the `_handle_floor_with_context` head drops the marker (no line, no re-arm) and the floor renders as today: GUIDANCE is a chosen category (Arch 21:25). The ethics denial door and the dead `_handle_guidance_via_floor` (#2211) do not consult it. Principal none or mismatched: today's decline, no marker. Multi-intent rule 2 is unchanged: a floor element that re-arms the pick pauses the turn and later elements are deferred and named. On the turn the pick pops, the live consult skips (`armed_pending_offer_popped`), so the multi-intent inversion path does not run there; the per-element door is covered by construction. A branch in two existing methods, not a dispatch site (`MAX_DISPATCH_SITES` unchanged); no router bytes; not D6 (the floor is never called). Pins: `test_milestone_pick_2209.py`. Landed: 2026-10-30, code dd296fe38d + 8101966896, merged to main by Lead, landing 4 of 6. **Amended 2026-10-30 (Arch 08:57): a dispatched operation drops the marker at dispatch, not at the door.** The two doors are also the HANDLERS of dispatched ops (the nine read_floor/read_floor_2 adapters, the rail's canonical-generic reroute in `_finalize_canonical_rail_result`, synthesis over a fetched source), so as landed above an armed pick followed by "what can you do?" (DISCOVERY/`get_capabilities` at 1.0) answered the no-match line with the floor never called. The marker now drops (`_drop_milestone_pick_marker_at_dispatch`, which logs `milestone_pick_no_match_dropped_at_dispatch` with the seam) at four commit points, before the op's handler: (1) `_dispatch_action_rail`, right after the registered-op check (`intent.action in get_action_workflows()`), before any consent/confirm gate or `dispatch_workflow` (covers the single-intent rail, the #2057 legacy-portfolio rail key and each multi-intent rail sibling, and so the canonical-generic reroute and the three read-floor ops whose category is ANALYSIS/QUERY); (2) the Action Gate's floor call in `_process_intent_internal`, when the verdict's (normalized) action is a registered op: the six read-floor ops under their own category (DISCOVERY, TRUST, MEMORY, STATUS, IDENTITY are Action-Gate floor-routed) reach the floor there and never call `dispatch_workflow`, so a seam in `dispatch_workflow` alone would have missed Arch's own repro; an unregistered action (CONVERSATION/chitchat) keeps the marker; (3) `_handle_synthesis_intent`, only when `_fetch_summary_source_content` returned a source; (4) the main path's canonical-generic fallback to `_handle_unknown_intent` (Arch 09:28), when the (normalized) action is a registered op or the category is GUIDANCE (the 21:25 rule; that door has no GUIDANCE exclusion), so it agrees with the rail's reroute under seam 1. `CanonicalHandlers.can_handle` declines any EXACT rail key, so an exact `get_current_time` goes to the rail (seam 1); the registered-op half of seam 4 is reached only by a near-miss emission `normalize_action` maps onto a rail key (e.g. TEMPORAL/`fetch_get_current_time`), and the GUIDANCE half by a setup request. greeting, get_current_date and manage_portfolio are not registered and keep the line. The door consult is unchanged and now answers only on a turn that dispatched nothing: PA's served "MVP" turn (QUERY/`get_information`: QUERY is not floor-routed, `get_information` is not a registered op so the rail returns before seam 1, then `_handle_query_intent` → `_handle_generic_query` → `_handle_unknown_intent`), the CONVERSATION floor, the ANALYSIS/STRATEGY/LEARNING/SYNTHESIS-without-source fall-throughs, UNKNOWN. Not a seam: a source fetch that was attempted but failed (falls through, gets the line). Still not a dispatch site (`MAX_DISPATCH_SITES` unchanged). Pins: `TestDispatchedOpDropsTheMarker` in the same file (nine ops under their own category and nine under QUERY, the canonical-generic reroute, synthesis fetched and not, the three non-dispatch chains passing no seam, the main-path fallback for a registered near-miss, greeting and GUIDANCE, and exact TEMPORAL/get_current_time on seam 1). Landed: 2026-10-30, code f4fbf15a48 + 1349286710, merged to main by Lead as the promotion condition on 9d0c7709ce

**#2207 a bare repository name in the repo-question answer path resolves only under the TURN's principal (2026-10-29, Arch's rule 13:04, the #2199 change; Landed: 2026-10-30, code 7eaddb6616, merged to main by Lead, landing 3 of 6).** `repo_clarification.py`'s answer path used to fall back to the stored offer's `user_id` when the turn carried none, so a bare `name` could resolve and persist a default under another principal. It now logs `repo_question_no_turn_principal` and returns None when the turn has no principal, and otherwise calls `resolve_repo_name(str(user_id), ref)` with the turn's own id; a stored offer never supplies the principal for a read or a write. Pins: `TestNoTurnPrincipal2207` in the repo-clarification tests (no principal → no resolve, no persist, no dispatch; a principal → the turn's id reaches the resolver).

**#2197 a progress ask about a named milestone is answered about THAT milestone, op-locally (2026-11-01; Arch 10:48 (2), 11:01, 11:14, 11:28; CXO's words 11:17; PPM's placement 11:18/11:19).** Destination (A): no router, description, pre-classifier or prompt change. Two branches, both after a read code ran THIS turn: (1) `_handle_floor_with_context`, for `get_project_status` under STATUS only (both its paths, the `read_floor_2` adapter and the Action Gate, end there; GUIDANCE and every other action skip it), right after the #2209 no-match head and before context assembly, calls `_try_resolved_milestone_status`: `list_milestones_via_mcp(state="all")`; a `GitHubReadFailed` (failed or not performed) or an empty read falls through silently (#2151's assembler handling stands). (2) `_handle_list_milestones_query`, after its own non-empty open read. Each calls `services/intent_service/milestone_resolve.py::resolve_milestone`: one small LLM call (`task_type="milestone_resolution"`, light tier) with the message and the candidates as read; the model replies `{"indices": [...]}`, `{"selector": "next"}`, `{"index": null}` or `{"index": null, "named_absent": true}`. Code keeps only in-range indices: one → picked, two or more → tie (never inferred by code), zero → none / named_absent. `next` is code's: earliest `due_on` among OPEN candidates (`pick_next_index`), an undated or tied earliest → tie. Any key refusal, provider error, timeout or bad JSON → `failed` → the default. Picked / next → `milestone_render.render_one_milestone` (CXO's words, every value from the read dict, `due_on`'s date part as given) and, when open > 0 and a repo resolved, `OPEN_ISSUES_OFFER_QUESTION` with a ONE-title #2184 pick armed (`pick_origin: resolved`, which sets no #2209 marker); the floor is not called and never receives the milestone. Named-absent / tie → the fixed line plus `STATUS_LEAD_IN` before the floor's answer, or plus `LIST_LEAD_IN` before today's list. None / failed / skipped → today's answer unchanged. A one-title pick's bare affirmative (the generic seam's accept landing `clarify_milestone_pick`) runs the bound issues read for that title instead of re-asking. One log line per call, `milestone_resolver_call`, with the provider's own token counts from `served["usage"]`. Not a dispatch site. Pins: `test_milestone_resolve_2197.py`, `test_milestone_render_2197.py`, `test_milestone_resolved_handlers_2197.py`. Cost probe `scripts/probe_milestone_resolver.py`. **#2250 (PPM 2026-11-01 12:35; Arch's allowed shape 12:10):** on the status branch the milestones read and the resolver run concurrently with the floor's context gather (an `asyncio` task started on the router's pick, no wording gate); a resolved milestone discards the gather and the floor is never called; none, failed or skipped let the gathered context reach the floor as before; a gather failure after a pick still answers with the render. The `list_milestones` branch stays serial (the resolver is the point of a milestones ask). Pins: `tests/unit/services/intent_service/test_concurrent_status_branch_2250.py` (a gated resolver that only answers once the gather has started proves the concurrency).

**#2548 the milestone resolver's model, and one changed expectation (2026-12-06).** Anthropic's light tier is `claude-haiku-5-5` (thinking off) for the four sub-step tasks (`document_map`, `document_mode`, `milestone_resolution`, `todo_selection`). The router is not on that tier: `inversion_routing` has its own `routing` tier, still `claude-haiku-4-5`, and a change there is a router change under rule 7 (Arch, mail 01M962KS5M). Measured ×6 on each task's own rows before the move (`dev/2026/12/06/2548-haiku55/`): one row changed. `when's the milestone deadline` names no milestone; Haiku 4.5 returned `next` and code rendered the next milestone due; Haiku 5.5 returns `none` (or `tie`), and the handler renders the list of milestones with their due dates. CXO and PPM chose the list on the rendered replies (it answers "when" for every milestone in one reply and does not guess). `what's the next milestone?` and the other `next` phrasings still return `next`.

**Issue 2660: "include the done ones" is the list selector's fourth outcome (2026-12-14, Arch's ruling of 12-12).** Inside `list_todos_query`, `todo_select_resolve` answers one of `next`, `completed`, `all` or null (the open list). `all` replaced `TodoIntentHandlers._wants_completed_todos`, a fixed list of typed phrases that held only the unhyphenated spelling and so missed "show all my to-dos"; the word list is deleted and nothing in the handler reads the message's words for this. The handler reads the open list concurrently with the selector as before; on `all` or `completed` it reads once more with done rows included. A failed or timed-out selector gives the open list. Measured: the selector x6 on 25 rows, before and after, on both providers, 25 of 25 after (`dev/2026/12/14/2660-selector/`); the router is unchanged and sends both new corpus rows to `list_todos_query` 6 of 6 on both. The router sometimes passes `filter=completed` as an arg on such a turn; the list handler does not read it.

**#2186 list_issues consumes the router's `milestone` / `label` / `state` / `repo` / `count` args
(2026-10-28)**: `_handle_list_issues_query` reads `context["inversion_args"]` through
`_router_list_issue_args` (the #1976 honesty guard, `user_said_every_word`, on every string value; a
value that fails is ignored; `count` or `limit` honoured as a positive int up to 50). A router
`owner/repo` beats `_slotfill_issue_request`, which stays the fallback (#1388); a bare repo name
resolves through the #1944 lookup, extracted as `_bare_repo_hits` (the user's registry, then the default repo, then the connected account's repos; one shared helper so the two paths cannot diverge); exactly one hit applies, else the name is reported as unapplied. `GitHubMCPSpatialAdapter.list_open_issues` builds
`is:closed` / `milestone:"X"` / `label:"Y"` in code, and `_search_via_connector` now sends `sort:
created, order: desc` (so `list_open_prs` sorts too). The count slices the sorted page for display;
`total_count` stays the true total. The count line names an applied milestone/label (and says
"closed"). **#2194 (CXO 2026-10-29 08:51): one composer, `services/intent_service/issue_list_header.py`,
builds the count line's scope from the qualifiers the read applied, in order:** no qualifiers →
"assigned to you across all your repositories"; a named or bound repo (repo-wide, no assignee term)
→ "in <repo>"; a milestone on the assignee read (the query keeps `assignee:@me`) → "assigned to you
in <repo> in milestone "X"", where <repo> is the one repository every returned item carries
(`repository_url` / `html_url`, which github-mcp-server v1.5.0's `search_issues` passes through as
go-github's `IssuesSearchResult`), else the user's default repo only when no item came back, else
left out (items with no repository field, or spanning several, never get a guessed repo; Arch and
CXO 10-29); a label → ` labelled "Y"` after the scope;
singular for 1; "closed" on a closed read. "across all your repositories" appears only when no repo
and no milestone was applied; the empty-result lines follow the same rule (the unscoped #2040 line is
unchanged). The #2184 pick's bound read carries the repo, so it reads "in <repo> in milestone "X"".
Regression: `test_issue_list_header_2194.py`. A qualifier the read can't apply (an other state, a count over 50, any qualifier on the
native-PAT fallback, an unresolved bare repo) appends `LIST_CANT_FILTER_LINE`, never a silent drop.
**The rail description is unchanged**: Lead's ×3 against alpha's router showed the args already
arrive under main's wording (`dev/2026/10/28/controls/2186-args-baseline-x3-main-args-2026-10-28.txt`,
Lead's worktree). `args_match` gains `milestone` / `label` / `state` / `count`; four corpus args rows.
Regression: `test_list_issues_router_args_2186.py`, `test_github_adapter_list_qualifiers_2186.py`.
**#2051 `list_assigned_issues` alias (2026-10-17, same batch)**: the classifier's own action name for
"what issues are assigned to me?" had no rail key and fell to the floor ("Let me pull that up…"); it is
now an alias on the `list_issues` entry, so the read runs and answers 0-assigned with the #2040 scope
line (`test_list_assigned_issues_alias_2051.py`, through `dispatch_workflow`). The alias does not change
the router prompt (the catalog prints canonical names only; dump diff vs main: identical, only the alias
map gains the name). 'what issues are assigned to me?' routes NONE ×6 on main and candidate, so its
corpus row (→ `action:list_issues_query`, census 598) records a router miss; the alias fixes only the
classifier-emitted path.
**meeting_time registry example: the day-less 'when' question (2026-10-13, Arch's
rule-10 licence-row ruling)**: 'when am i in a meeting' (yaml:1350) licenses the
deleted TEMPORAL literal `\bwhen am i.{0,10}meeting\b` and flipped meeting_time →
CLARIFY on 4 of the 5 candidate trees since 10-10 (the router: "Ambiguous: could
mean today's meetings, this week's schedule, or recurring meetings"). Arch ruled it
must be stabilized by its own screened candidate, never excluded from attribution.
Six wordings screened ×6 on main+edit and on three perturbed trees: every
rail-description sentence fixed the row but perturbed other lists' licence rows
('what meetings are coming up', 'what meetings do i have', 'when's the milestone
deadline', the upstream row) or the standing member; an example SWAP lost the
time-in-meetings family on a perturbed tree. The landing is the ADDITIVE example —
`ACTION_EXAMPLES[('QUERY','meeting_time')]` = 'How much time do I spend in meetings
today? / When am I in a meeting?' — description unchanged: the licence row
meeting_time ×6 @0.95 on main+edit and all three perturbed trees, the calendar
family unchanged, full run 476/532 (`inversion-meeting-time-when-row-example-full-
score-2026-10-13-anthropic.md`), standing member 16/18 vs main 18/18 disclosed.
Controls: `dev/2026/10/13/controls/mt-*.md`; the wording-4 full run is kept
CANDIDATE-HELD. Arch's narrow perturbation-sensitive ledger (decisions.log
2026-10-13 07:4x) is defined but has no entries yet.
**#1906 pick-target carrier (2026-09-30) — the ONE unarmed branch in
`reminder_clear.py` now arms.** PM live, test card session: a named-target ask
that matches zero or several candidates (`named_target_unmatched` — "clear the
overdue reminder" against candidates none of whom literally say "overdue")
rendered "tell me which one you mean" WITHOUT `set_pending_offer` — every OTHER
branch in the module arms. PM's pick ("Clear the first one.") had nothing to
bind to, re-classified as a fresh turn, and on alpha fell to the floor, which
improvised an unarmed yes/no ask outside the #1855 opener family; "Yes" found
nothing to execute. The branch now arms a FOURTH offer-only registry key,
`reminder_clear_pick_target` (kind `CLEAR_PICK_TARGET_KIND`, READ×PRIVATE →
LOW_CEREMONY, `action_triggered=False` — the surface-3 rail-scope denominator
stays unchanged), carrying the rendered candidate list (ids + texts, in
render order) plus each candidate's relevant due-ish timestamp (ISO, bound at
OFFER time — no fresh DB read on the answer turn). The answer binds
deterministically to exactly one candidate: an ordinal/positional reference
("the first one", "second", "#2", "1", "last"), a name/substring match against
the rendered texts, or an unambiguous status word ("the overdue one" — resolved
off the bound timestamps; skipped honestly, never guessed, when none or several
qualify — issue 2729: when several qualify, both pick carriers re-arm a FRESH pick
over only the overdue rows, bound by id, flagged `pick_overdue_subset` so the phrase
on that subset takes the ordinary re-ask instead of re-arming it again; overdue
positions come from `reminder_clear.overdue_indices`, the one loop
`_overdue_status` calls). A bound answer re-enters `_act_on_resolved_targets` — extracted
verbatim from `maybe_handle_clear_family`'s post-resolution tail so there is
ONE source of truth for the three-variant decision tree, not a parallel copy —
with the single bound id/text, exactly the flow a matched name would have
reached (variant 1's either/or, variant 2's auto-apply, or variant 3's REAL
#1190 confirm). A bare "yes" (names nothing) falls through to the generic
seam's ACCEPT path, which dispatches the registered
`run_reminder_clear_pick_target_workflow` re-ask + re-arm (the
`clarify_reminder_clear_verb` idiom — never a blind bind); a decline falls
through to the honest `decline_message`; an unrelated command releases via the
SAME #1899 reads-only discriminator the reminder-task carrier uses
(`PreClassifier.pre_classify` surface 1 first, then `read_op_claims_turn`); a
SECOND consecutive unresolved/ambiguous answer re-asks once then releases
rather than looping. Regression: `test_reminder_clear_pick_target_1906.py`.
**#1769 resume-offer seam adoption (2026-09-12, #1739 epic 3)**: the #889
pre-classification resume check (`_check_pending_resume_offer`, the seam the
#1595 flip-1 note calls "resume check") decided accept/decline with FOUR
bespoke inline word-sets — a private acceptance vocabulary invisible to both
#1739 ratchet scans (no legacy detector call, no shared vocabulary name;
found by the #1766 census build). It now consults
`acceptance.evaluate_acceptance` at registry-declared axes
(`standup_interview` WRITE×PRIVATE → LOW_CEREMONY — accepting re-enters the
same flow that entry declares) with the arm-site's rendered ask threaded
(#1665: `LastOffer.offer_text` rides the pipeline into the seam as
`resume_offer_question`). The #1529 explicit-anytime commands became TAUGHT
vocabulary (`_RESUME_TAUGHT_*`, module constants) threaded into the
predicate — `taught_declines` added to `evaluate_acceptance` (full-message,
LOW tier only, symmetric with `taught_accepts`); with no offer pending the
seam consults the predicate DIFFERENTIALLY (taught-vs-bare verdicts) so only
flow-naming commands act unarmed — no local matcher survives, and the
standup-hijack pin holds. Contract axis (a): "yes?" / "resume?" never fire;
the armed STATE_QUESTION survives in the SILENT §5a form by re-arming the
one-turn `last_offer` rail (clobber residue filed on #1769 as #1770 and
discharged same day: the apply-seam guard now peeks this rail too, and the
canonical `offer_hint` write is first-arm-wins). Flow-exit ("end
standup") stays first and deterministic. NOT zero-widening (stated): the
legacy sets were exact-match, so the LOW-tier vocabulary (greedy residue
included) widens both surfaces while armed — pinned deliberately
(recoverable re-entry; inherits the CXO-owned tightening); "n"/"yea"
narrowed out. ARM half (#1766): the reentry offer already armed with its
rendered ask; the other two ask sites (`_start_standup_conversation`
session-exists ask, `_resume_suspended_standup` legacy either/or ask) now
arm via `_arm_resume_offer(question=…)` — both census rows shrank out.
Regression: `test_resume_offer_acceptance_1769.py`.
**#1771 DEFER at the resume seam (2026-10-14 first seam, 2026-10-15 second
seam).** `evaluate_acceptance(..., distinguish_defer=True)` returns DEFER for
the deferral phrasings ("not now", "not right now", "not today", "maybe
later"); two call sites opt in (AST pin): `_check_pending_resume_offer` and
the standup handler's one reader `standup_reads_as_deferral`
(`services/standup/conversation_handler.py`). The seam now computes that verdict whether or not the offer is
pending (armed-only inputs still ride only while it is), and a DEFER verdict
always bypasses the #1529 flow-exit gate: with the offer pending the reply is
`RESUME_DEFER_REPLY` and the standup stays SUSPENDED; with no offer pending
the seam returns None (normal processing answers the turn) and the standup
stays SUSPENDED. Only an explicit cancel abandons ("cancel that", "forget
it", "end standup", taught "start over"; `RESUME_ABANDON_REPLY`). The
continue/restart ask is rendered and armed in one place,
`_start_standup_conversation` (session lookup, then a user-scoped SUSPENDED
lookup for a standup paused in another chat); the EMPTY-source branch of
`_handle_standup_query` routes there when a paused standup exists, before the
empty-source reply (a non-empty report still renders as asked). **#888 escape
words, split END vs PAUSE (Arch 2026-10-15, generic across processes):**
`ESCAPE_COMMANDS` (registry.py) is now the union of `ESCAPE_END_WORDS`
(`cancel`, `quit`, `exit` → `_close_process`: the handler's
`close()`, terminal, no resume re-offer) and `ESCAPE_PAUSE_WORDS` (`stop`,
`never mind` → `suspend()`; CXO's word map 2026-10-15: a word that explicitly
withdraws ends, a word that could mean "not right now" pauses, and "never
mind" can mean "forget that answer"). **"please" is politeness at the hatch
(#1771, Arch 2026-10-15, the #1843 rule):** `_is_escape_command` /
`_is_escape_end_word` read `registry._escape_word`, which strips ONE leading
"please" (optional comma) or ONE trailing ", please" / " please" and then does
the same exact-match lookup, so "please cancel" / "cancel please" is `cancel`
(END) and "please stop" / "stop please" is `stop` (PAUSE: mid-interview it
keeps the answers) at every stage, for every process. "please cancel my 3pm
meeting" and "can you cancel my 3pm meeting?" are not escapes (normal answer
path). The polite forms are deliberately NOT #1529 exits: an exit
mid-interview ENDS anything that is not a deferral, so "please stop" would
drop what a bare `stop` keeps. **`skip` is not an escape word** for any
process (Arch 2026-10-15, generic; no per-process claims): a bare "skip"
reaches the handler as ordinary text. Mid-interview the standup reads it
through `_is_skip_signal` as "nothing for this part, advance" (it is the
`suggestions=[…, "skip"]` chip Piper offers at every question, which the
hatch used to suspend on). At "ready to start?" `skip` is not a quick-bypass
entry, and the bare word is a whole-message decline (`is_bare_decline`, the
shared `FULL_MESSAGE_DECLINE_RE` row), so it leaves with the invitation line. Escape words are recognised by the registry
first at every stage; the registry still decides before any handler runs. The registry
picks the transition from the word alone, before any handler runs (PPM's
#888 direction holds: the handler never interprets an escape word). The
handler supplies only the line, through optional hooks `pause_message()` /
`drop_message()` (sync no-arg, or async `(user_id, session_id)` so the copy
can read the handler's own state), resolved by `registry.escape_reply_for`
BEFORE the transition; generic defaults `pause_message_for` /
`drop_message_for` (the latter is the #1529 exit copy). The word map is
CXO's; each set is a one-line edit. **An unstarted standup is never
suspended (Arch 2026-10-15, shape A):** `StandupProcessAdapter.suspend()`
at INITIATED closes the row (ABANDONED), and every way of leaving at
"ready to start?" (every escape word, every #1529 whole-message exit, a
deferral, a "no") gets the invitation line, so no empty SUSPENDED record is
ever offered back. Pins: `test_escape_end_vs_pause_888.py` (belt: every word
× every stage → escaped, inactive; nothing suspended at INITIATED; `skip`
advances at every GATHERING_* question and leaves at the invitation; `quick`
still bypasses).
**Four further seams (2026-10-15, CXO's lines,
Arch's mechanism): a deferral pauses, only a cancel or a "no" to the
invitation ends.** A #1529 whole-message exit is `escape.detect_flow_exit`:
`BARE_EXIT_COMMANDS`, or `_exit_re` (`^(please )?(let's )?(end|stop|cancel|
quit|exit|abort) (the|this|my)? <flow's own words | generic this/it/that/…>`,
so "cancel that", "cancel it", "please cancel it", "please cancel the standup"
already leave), or, since #1771 (Arch 2026-10-15), its sibling `_skip_flow_re`
(`^(please )?skip (the|my)? <flow's OWN words>`, built with
`include_generic=False`): "skip the standup" / "skip standup" / "skip
onboarding" exit, generically across processes, while "skip it" / "skip this"
/ "skip that" never do (mid-interview they reach the handler and advance).
`skip` is not an `_EXIT_VERBS` word; through the standup's `exit_reply`
"skip the standup" gets the invitation line at INITIATED and the drop line
mid-interview, and "skip docs" at the invitation starts the interview. On a #1529 whole-message exit the registry first asks the
handler (`exit_reply`, optional async hook via `_handler_exit_reply`; no hook,
None, or a raise → the generic close, so #1529 is unchanged for every other
process and the registry holds no deferral words). The standup adapter's
`exit_reply` reads `standup_reads_as_deferral`: DEFER ("not now") →
SUSPENDED + the defer line (mid-interview); anything else → ABANDONED + the
drop line; at INITIATED every exit, a deferral included, → ABANDONED + the
invitation line. At the "ready to start?" invitation `_handle_initiated`
reads every turn WHOLE-MESSAGE (1771 invitation edges, CXO 2026-10-15 09:55 /
10:10, Arch 10:1x). First the quick bypass: exact entries only
(`_QUICK_BYPASS_ENTRIES`: "quick", "fast", "just the report", "the quick
one", "quick standup", "quick report", "the quick report", "skip the
questions", "skip questions"; the turn is lowercased with trailing "."/"!"
dropped), so "quick question before we start" starts the interview. Then the
leave test, which ENDS with the invitation line (shape A; was SUSPENDED until
2026-10-15): `is_bare_decline(message)` (the whole-message decline row plus
the bare deferrals) OR the predicate's DEFER verdict ("maybe later", "not
right now") OR a DECLINE verdict whose turn also carries a `DEFER_PATTERNS`
row ("no, not now": the predicate orders decline first; read through
`soft_invocation.contains_deferral`, the contract helper beside
`is_bare_decline`, so the standup never imports the row list, Arch
2026-10-15) OR the whole message
"later" (Arch's known miss, anchored). The predicate's plain DECLINE verdict
is NOT read there: its unanchored rows (`^(?:no|nah),?\s`, `\bi'?m good\b`)
told "I'm good to go" and "no, let's start" "no standup for now". The old
anywhere word set (`no`/`nope`/`cancel`/`later`) and the `"not now"`
substring are gone; "please cancel" leaves through the #888 hatch (one
"please" stripped, above), never reaching the handler. Pins:
`tests/unit/services/standup/test_invitation_edges_1771.py`. Mid-interview the predicate is consulted only
on turns the #1529 exit already claims, so a clause like "not yet merged"
inside an answer stays an answer. Bare #888 escape words are read before
any handler sees them, split END/PAUSE as above; bare "later" is not a DEFER phrasing (Arch: known miss, no new
row). Every leave-the-standup line is one constant in
`services/process/standup_copy.py`. Regression: `test_defer_tier_1771.py`,
`test_second_seam_1771.py`, `test_four_seams_1771.py`,
`test_escape_end_vs_pause_888.py`.

**#2069 served FAIL with the fix in the build; the op was not live (2026-10-18)**: on alpha `47ba746bee`
Web's 'Add a project called Baz with description Quarterly planning notes' still stored the whole tail as
the name. Cause: `add_project` is an allowlisted WRITE rail entry but was **not in
`PIPER_INVERSION_LIVE_CATEGORIES`** (no `flip_group`; PORTFOLIO not a live category), so the live consult
stood down and the turn fell to surface 1 (the `add/create project` literal) or surface 2's
manage_portfolio draw; both reach the #2057 hand-off `legacy_write_rail_dispatch("add_project")` into
`_handle_add_project` with **no `inversion_args`**. The handler-side #2069 code was correct and
unreachable. A regex deletion was tried and the deletion gate refused it ("MATCH on a NON-LIVE op"),
correctly: moving the turn from surface 1 to surface 2 lands in the same place. **Ruling (Arch, 07:22):
flip the single op token `add_project`** (never PORTFOLIO), after a near-miss screen ("create a project
plan for the launch", "add a task to the Piper Morgan project", "what would it take to start a new
project?" ×3 each: `get_contextual_guidance` ×6, `CLARIFY` ×2, `create_todo` ×1, none `add_project`,
`dev/2026/10/18/controls/2069-near-miss-x3.md`), with the gate's `CURRENT_LIVE_CATEGORIES` mirror
committed first (this commit) and xian setting the token on `piper-morgan`. Live tokens after the flip:
ADD_PROJECT, COMPLETE_TODO, CREATE_REMINDER, CREATE_TODO, DELETE_TODO, READ_CANONICAL, READ_FLOOR,
READ_FLOOR_2, READ_PORTFOLIO, READ_REFERENT, READ_STATUS, READ_STRATEGIC, READ_SYNTHESIS, READ_TEMPORAL.
Served acceptance after the flip (Arch): wording (a) stores name 'Baz' and the description; "I'd like to
start a new project" gets a name ask and no row; telemetry `live_match=operation`. Lesson: before building
a handler-side args fix, check which surface dispatches the op on alpha (`resolve_live_match`, one call).

**#2230 set-default: the same shape, flipped by name (2026-10-31)**: `set_default_repo` is on
`FLIP_WRITE_ALLOWLIST` but had no `flip_group` and registry category QUERY, so it wasn't named live and
PA's probe got no-match in a fresh session and an armed one. **Ruling (Arch, 10-30 17:11):** add the
single op token `set_default_repo`, never QUERY, which would sweep in `create_issue` and `close_issue`.
A router consult at the no-match line is ruled out as a second door around the live set. Conditions:
the setter validation on main (`05b58c36b3` + `0766215ba7`, Arch-validated), xian's by-name word (10-31
20:21), Exec's freeze lifted, and the token set after PA's v0.9.0.0 tag checks so the restart doesn't
land under them. The gate's `CURRENT_LIVE_CATEGORIES` mirror is committed first (this commit); the
token is appended to the flag as read on the machine, never to a value rebuilt from this mirror. Served
check after: PA's fresh-session probe gets the setter's confirm and declines it, then one row 2 run.
OAuth-only accounts can't have the repo validated until #2235.

**#2082 name first; consent arms only on a resolved target (Arch 2026-10-18 09:28, agreeing with CXO
08:27; built the same morning)**: with `add_project` live, a collaborate-mode declarative with no name
("I'd like to start a new project") reached the rail's consent block as a held WRITE and got the generic
consent check ("…asking me to add project… Should I go ahead? (yes/no)"); the yes consented to nothing
and the turn after it was the one-line name ask, a dead end. Rule, the rail's existing "resolve before
arming" (the delete-todo and unlink builders): in the held branch, when the entry is `add_project`
(entry identity) and `resolve_add_project_slots` yields no name, the rail does not build the consent
check; it arms the #1886 name carrier with the #2080 carrier's words ("What would you like to call
it?", `ADD_PROJECT_ACCEPT_NAME_QUESTION`) and writes `consent_owed: True` into the payload from the
verdict. On the named turn, `handle_add_project_name_turn`'s BIND landing with `consent_owed` arms
`build_add_project_confirm_offer` (`Add a project called "X"? (yes/no)`) instead of writing; that one
question is the consent; its yes writes, its no gets the #1886(b) naming decline (Arch's default, CXO
picks). PROCEED (an imperative, or direct mode) and name-bearing turns are unchanged; a re-ask
re-stores the same record, so the flag survives it. Pins: `test_add_project_name_first_consent_2082.py`
(six). Served acceptance: all three turns of the declarative chain and the projects list after each,
on a collaborate-mode account.

**#1762 capped-list remainder seam (2026-09-13, epic 6 first build) — a NEW
pre-classification deterministic seam, and the chain's first PERSISTING arm.**
Sits immediately after the #889 resume check and before classification, guarded
by `not contextual_offer_bound` (`_check_pending_list_remainder` in
`services/intent/intent_service.py`). It exists because the six GitHub listing
handlers (`_handle_list_{issues,prs,milestones,releases,labels,branches}_query`)
rendered `"...and N more"` — an honest SOURCE count they could not CASH, which
is GatherOutcome contract §5b's violation profile and, per the #1738 joint
invariant, real information loss inside the turn (whatever the render drops is,
from the model's own position next turn, information it never had).

RENDER half: all six now build the whole HELD set into lines and hand them to
one shared renderer, `services/intent_service/list_remainder.compose_capped_list`
— the renderer CONSUMES the gathered outcome and never rewrites it. Copy is
CXO's §5b-i: *"That's 5 of 340 — say the word and I'll pull the rest."* (what
you're holding, not what's missing); PPM's threshold skips the offer entirely
when the hidden tail is ≤3 and renders them all; a PAGED source (issues:
`total_count` 179 vs. a 50-item page) offers only what it can actually cash
rather than promising "the rest"; a source that caps its own count supplies
`source_total_display` so `1000+` prints as `1000+` and never as a fabricated
exact number.

ARM half: `_arm_list_remainder` stores the unrendered tail on
`ConversationContext.pending_list_remainder` — DELIBERATELY its own store, not
the #852/#1529 one-turn `last_offer` rail, because that rail's always-cleared-
at-turn-start invariant is exactly what makes the #1753/#1770 no-clobber peeks
sound. `session_id` reaches the six via `pass_session_id=True` on their
`_READ_QUERY_COHORT` entries (`_READ_QUERY_SESSION_THREADED` in
workflow_entries.py). The arm turn stamps `list_remainder_offer_pending`, which
joins `_apply_soft_offer`'s `_pending_flags` so no second offer competes on the
same turn; the STORE is deliberately NOT added to that method's store peek —
it lives up to 30 minutes and peeking it would suppress soft offers for the
whole window.

CONSUME half (#1739 adoption): the seam consults `evaluate_acceptance` at the
arming actions' registry-declared axes (all six declare `EffectClass.READ`,
PRIVATE → LOW_CEREMONY) with the stored offer threaded as the armed ask
(#1665). The offer's own copy TEACHES "the rest" via `taught_accepts`, additive
over the shared vocabulary so a bare "yes" still cashes — §5b-i decision 2:
offer the affordance, never the syntax. ⭐ **Arm survival is the NON-default
PERSISTING form, stated**: STATE_QUESTION *and* PASS both leave the remainder
standing, across arbitrary intervening turns, because a capped-list offer is
precisely the kind users answer LATE (CXO) — an acceptance test of
"immediate next turn asks" passes without exercising the property that fails.
CXO's per-tier ruling licenses it (READ arms may survive; only CONFIRM must
not) and nothing can FIRE from it: cashing prints lines already gathered.
Bounded by cashed / declined / replaced by a newer capped list / stale past
`REMAINDER_MAX_AGE_MINUTES` (30, borrowed from `ConversationContext.max_age_
minutes`). A gone-or-stale remainder returns the honest `list_remainder_moved`
turn — *the list has moved on, ask me again and I'll pull a fresh one* — and
NEVER a silent re-fetch, which would be a fabrication of continuity (the user
believes they hold items 6–340 of the list they saw). No GitHub surface is
touched anywhere on the consume path; that is structural, pinned by explosive
adapter/router stubs on both the cash and stale paths. Honest boundary pinned
rather than papered over: contract axis (a) makes an interrogative REQUEST
("can I see the rest?") a STATE_QUESTION, not an accept — the arm survives and
normal processing answers, but the CONTRACT is where that would change.
Regression: `test_cashable_list_remainder_1762.py`.
**#2040 part 1 — the empty open-issues line names its scope (2026-10-15, CXO's ruling)**:
`_handle_list_issues_query`'s OAuth connector read is `assignee:@me` (user-wide) unless a repo is
named, so "You don't have any open issues right now." was true only under a scope the user was
never told (Web, 6f2916d10f: 7 open, none assigned). On that path the empty line is now "You have
no open issues assigned to you."; then, one extra read only in the empty case
(`IntentService._default_repo_open_issue_count`: `get_user_default_repo` + the same adapter's
`list_open_issues(limit=1, repository=<default>)`, whose `total` is the search `total_count`; no
new adapter method), a nonzero count adds the statement "There are N open issues in <repo>. Say
'show open issues in <repo>' to see them." (singular at 1). No default repo, a degraded read or
any failure → the scoped line only. A named repo is read repo-wide, so "No open issues in <repo>
right now." is unchanged; the native-PAT fallback (repo-wide on the default repo) keeps its line.
Regression: `test_issues_empty_scope_2040.py` (also pins the issues cap boundary: 7 and 8 render
whole, 9 shows five, offers and arms four).
**#2040 part 2 — a remainder ask with NOTHING held answers from code (2026-10-15, CXO's
line)**: `_check_pending_list_remainder` returns None when nothing is held, so on Web's served
run `could you show me the rest?` classified and the floor composed "here are the two I didn't
show yet: #2, #1" (ADR-080; the class Arch named on #2033). `IntentService._nothing_held_reply`
now sits in `_process_intent_internal` immediately after the remainder check and before the
#2033 nothing-running step and classification, guarded like it (`not contextual_offer_bound`,
nothing escaped). It reads the ask with the remainder seam's OWN vocabulary through
`acceptance.names_offered_remainder` (the two remainder arms of `evaluate_acceptance`, same
order: prose → no; a question → only a #1783 request-question naming the remainder; otherwise a
full-message `LIST_REMAINDER_TAUGHT_ACCEPTS` match) and never the shared accept vocabulary, so a
bare "yes" with nothing armed is not claimed. With no remainder held and no offer rail armed
(`_armed_offer_signal`) it answers from code, action `list_remainder_nothing_held`, nothing
appended, nothing fetched, and claims only what code holds (Arch's condition): when the PREVIOUS
turn rendered a list whole, `list_remainder.NOTHING_HELD_REPLY` ("That was the whole list.
There's nothing more to show."); otherwise (a floor prose turn, an empty read, no list at all)
`HOLD_ONLY_REPLY` ("I'm not holding any more of that list. Ask for it again and I'll pull a
fresh one.", CXO's words 2026-10-15 17:16). The whole-list fact is
`ConversationContext.last_list_complete` (a `ListComplete`: kind, shown, recorded_at), a
SEPARATE record from the remainder that no acceptance seam reads, so it cannot bind a "yes".
`compose_capped_list` returns it as `CappedListRender.complete` only when every item the source
has is on screen (no offer, nothing unfetched, an exact source count, at least one item);
`_arm_list_remainder(..., complete=)` stores it at the six GitHub sites (and clears it when a
remainder arms). Lifetime: session-scoped like the remainder and bounded by the same 30 minutes,
but ONE turn: `_pop_last_list_complete` takes it at the top of every `_process_intent_internal`
turn, because "that was the full list" is about the reply just before. In-process only; a lost
fact degrades to the hold-only line. A held remainder (fresh, stale or one the seam let pass as
a state question), an armed rail or a failed lookup stands down to the pre-#2040 path. No new
vocabulary or regex.
Regression: `test_nothing_held_2040.py`; the #1762 no-remainder pin now expects the hold-only line.

**#1855 ask-only-when-armed, enforced at the FLOOR'S OUTPUT SEAM (2026-09-23,
Lead design / Arch ruling; layer 1 of 2)** — surface 4's reply text now passes a
contract check before it becomes user copy. CXO's sentence: *the floor may
SUGGEST an action in the imperative, but may only ASK "want me to X?" when X is
armed this turn.* PM live 2026-09-23, twice: the floor composed *"Want me to add
'One Job' with the Design-in-Product/one-job repo to your projects now?"*, PM
answered *"Yes, please."*, and nothing was armed — the floor's LLM prose is the
one producer of offers that touches NEITHER arming rail (the #846 one-slot store
and the #852/#1529 `last_offer` rail), so the acceptance predicate correctly
refused to bind (#1694 (b)) and the honest no-result fallback fired. The
predicate's exactly-armed rule is the right half; the OFFER was the lie, and the
fix is producer-side. This also closes at RUNTIME the gap
`TestUnarmedAskSiteRatchet` (#1766) names as its own boundary — *"above all LLM
FREE TEXT — the conversational floor can generate a question in prose at runtime;
no static census can see it… Present, not Enforced."*
`ConversationalFloor.respond()` is the SINGLE seam (all four floor doors —
ethics-denial, `_handle_floor_with_context`, guidance, `_handle_unknown_intent` —
return through it); the check runs LAST, after `strip_scaffolding_artifacts` /
`strip_placeholder_slots` / `_maybe_append_push`, so it covers the whole reply
rather than the LLM's half. DETECT (`services/intent_service/unarmed_offer.py`):
the narrow anchored family `Want me to …?` / `Would you like me to …?` /
`Should I …?` / `Shall I …?`, opener sentence-initial + sentence-final `?`, the
ratchet's literal-scanning discipline — imperatives and non-offer questions
("What's the repo?") don't match, and neighbours like "Do you want me to …?" are
deliberately uncovered (widening is a reviewed decision, not a patch). ARMED is
read by `IntentService._armed_offer_signal` and threaded as
`FloorContext.armed_offer`: the #846 store via `peek_pending_offer` and the
`last_offer` rail via `_peek_last_offer` — both sound for the same
popped/cleared-before-classification reason `_apply_soft_offer`'s no-clobber
guard is (#1753/#1770). ⚠️ The third signal, `interview_offer_accepted` (#1837),
is NOT readable here and structurally need not be: it lives in
`StandupConversation.context` and an active standup is claimed by the process
registry above classification, so those turns never reach the floor; what is live
while a floor turn can still run is the standup *invitation*, which arms through
the #846 store. `armed_offer=None` is the FAIL-SAFE default — a door that proves
no arm degrades a question into a suggestion; the opposite default would
reinstate the defect. REWRITE, three tiers, never a bare deletion: a catalogued
action whose slots bind AND round-trip through #1856's real
`extract_add_project_slots` → *"To do that, say: add project One Job with repo
Design-in-Product/one-job."*; family recognised but slots unbound → the bracket
template the app already teaches (`add project [name] with repo [owner/repo]`,
kept byte-identical to `CanonicalHandlers._ADD_PROJECT_IMPERATIVE`, drift pinned
by test); uncatalogued → *"If you'd like me to <action>, just tell me
directly."* — names the action, suggests no command string we have not verified
parses (#1108). The round-trip gate is what keeps tier 1 from recommending a
known-failing action. Every rewrite logs `floor_unarmed_offer_rewritten` with the
ORIGINAL sentence into #1595's corpus sink, so the rewrite cannot silently absorb
the evidence of how often the floor does this. Same change: the never-built
reserved `LastOffer.offer_type` value was DELETED rather than built (Arch:
never instantiated, never set, never checked — building the adapter would create
a SECOND independently-truthful answer to "is anything armed this turn"; one
authority, not two).
Regression: `tests/unit/services/intent_service/test_floor_unarmed_offer_seam_1855.py`.

**#1855 LAYER 2 — the floor ARMS what it offers (2026-09-24, Lead design / Arch
ruling on both mechanism questions)** — the other half of CXO's sentence: the
floor may ASK when X *is* armed this turn. `enforce_armed_offers` gains a THIRD
outcome beside pass/rewrite — **arm** — taken only when (i) tier 1 BINDS a
command (catalogued family + slots from the floor's OWN sentence + round-trip
through the real `extract_add_project_slots`), (ii) nothing is armed this turn,
(iii) exactly one offer-question is present (the #846 store is one slot; a
two-question reply makes "which one did yes bind to?" ambiguous, so it is
rewritten rather than half-armed), and (iv) the caller passed an **arming
callback**. `IntentService._floor_arming_callback(session_id, user_id)` builds
it and all FOUR floor doors thread it as `FloorContext.arm_offer`; it returns
None when the #846 store is unreadable, and **a door that passes no callback is
layer 1 byte-for-byte — that is the rollback switch.** Every failure mode falls
back to the rewrite (no bind, callback refuses, callback raises): an offer that
could not be armed must never stand as a question. The record is the #1190
carrier's own shape — `workflow_type=confirm_pending_action`, `question` = the
rendered ask verbatim (#1665 — the key the accept seam threads into
`evaluate_acceptance`; `offer_message`/`ask_rendered` mirror it), and
`pending_action = {kind: "floor_bound_offer", command: "add project One Job with
repo Design-in-Product/one-job", action: "add_project", summary}`. **The BINDING
is the command STRING, not a parsed guess**: on a crisp accept
`run_confirm_pending_action_workflow` re-runs that text through the ordinary
rail, so the action executes by exactly the path the user would have taken by
typing it — no second implementation of add-project anywhere. It calls
`_process_intent_internal`, **not** `process_intent`, deliberately: the public
wrapper records the message it is given as a USER TURN (#563/#1122), so
re-running the command through it would write a sentence the user never typed
into the durable transcript and save the reply twice. ⚠️ Consequence, and it
constrains the catalogue: the `destructive_confirmed` marker cannot ride a text
re-run (there is no Intent to stamp before classification), so **only families
whose handler executes from an explicit imperative may be armed this way** —
EXECUTE framing is PROCEED at the #1509 consent gate, which is why add-project
completes in one turn. Acceptance is at the carrier's REGISTRY-DECLARED axes
(`confirm_pending_action`: DESTRUCTIVE×PRIVATE → NAMED_OBJECT, crisp
full-message affirmatives only) — deliberately NOT per-pending-action axes:
threading add-project's own WRITE×PRIVATE would drop this arm to LOW_CEREMONY,
whose vocabulary still carries the #1631 greedy rows, so the floor-bound offer
takes the STRICTER bar exactly as every other kind on this carrier does.
`floor_bound_offer` joins `_CONFIRM_KINDS` (#1664) — the question is literally a
yes/no and a crisp accept fires the bound command — and the offer seam names its
abandonment `floor_bound_offer_abandoned`; decline/off-intent are the existing
#1529 semantics, nothing new. Question COPY is a one-line switch pending CXO:
`unarmed_offer.ARMED_QUESTION_FORM` is `None` (the model's own question stands)
or a `{command}` format string the seam substitutes before arming — either way
the STORED ask is what the user actually read. `revise_draft()` gets the
DETECTOR ONLY, log-only (`floor_offer_in_revise_draft`): its output is a draft
artifact, not chat copy, and rewriting it would edit the user's document.
Regression: `tests/unit/services/intent_service/test_floor_armed_offer_layer2_1855.py`
— including the two-turn PM fixture through the real rail (explosive classifier
LLM; the add-project handler patched only at its DB seam) and a catalogue
denominator pin asserting the catalogue is exactly the round-trip-tested set.

**#2042 rung 2, the floor's listed-records event (2026-10-28, Arch's diagnosis; log-only; retention and scanner 2026-10-29).** After `enforce_armed_offers`, `services/intent_service/floor_listed_records.py::listed_records_event` compares what the finished reply enumerates with what the prompt carried and which record reads the assembler ran: `references` (every `#N` in the reply), `reference_sources` (the context keys, `history`, `user`, or `absent` for each), `unsourced_references`, `list_lines`, `context_reads` (`key[filter]` from the provenance map). Non-empty, it logs `floor_record_references` and, since 2026-10-29, rides the response's provenance into `conversation_turns.metadata["provenance"]["record_references"]` (an `EncryptedJSON` column, per conversation; no user or reply text, no migration), because Fly keeps about 100 log lines and nothing ships them. The reference scan is a character scan with no regex: a `#` not preceded by a letter or digit, followed by digits, wherever it sits, so markdown links `[#2194](…)`, `#2194—and` and `#2194/#2186` all count (the 10-29 served #2184 turn produced no event because the earlier whitespace-token scan saw none of those shapes; PA's log read, Arch's probe). It never changes the message. Rung 3 (a code trigger for CXO's "I haven't looked up that milestone yet" line) waits on a census over these records. Pins: `test_floor_listed_records_2042.py`.

**#2042 rung 2, the `reference_relations` field (2026-10-29, Arch's spec after the row-3 served replies; log-only; Landed: 2026-10-30, code 3013907275 + 519fc8efce + 24665dc74a, merged to main by Lead, landing 2 of 6).** The event gained one field: for each `#N` in the reply, every `active_milestones` title found as a whole word in the same sentence (a character scan: sentences end at `.`, `!`, `?` before whitespace or a newline; a title matches with a non-alphanumeric or the text's edge on both sides, a dot joining two alphanumerics being inside the word), mapped to whether any context item for that number carries that milestone (always false today: no slice has the field). It measures the invented-relation subclass rung 2 could not see, where both the record and the milestone are in context and only the claim that one belongs to the other is made up (the `#31` / "Beta launch" sentences at C3 and K2). The event also fires on a single-reference aside that asserts a relation. The reply is untouched; the field rides `provenance.record_references` into `conversation_turns.metadata`. Module `services/intent_service/floor_listed_records.py`; pins `tests/unit/services/intent_service/test_floor_listed_records_2042.py`. **Since 2026-12-18 (HOST 01MA54EKE8ZV4T4E8E27D5VPFE) the field is stored with the turn and not logged:** its keys are milestone titles from the person's connected repository, so the `floor_record_references` log line carries `reference_relation_count` and `unsupported_relation_count` in its place. A query over the log reads the counts; the titles are only in the turn's stored record.

**#2080 a bare name the router reads as a question (2026-10-17, Arch ruled, Lead
built).** Served: "What would you like to call it?" → "Piper Morgan" routed
`get_identity` ×6 @0.95, the #1886 name carrier RELEASED it as a competing
command, the offer died, the floor improvised "Got it — want me to create a
project called Piper Morgan?" with nothing armed, and "Yes" created nothing.
Two halves. (1) `armed_turn_consult.classify_armed_reply` gains
`confirm_bare_reads` (default False, byte-identical for the clear-family and todo
carriers); only `add_project_clarify` passes True. When set, an at-threshold
operation whose registered `WorkflowEntry.effect` is READ and whose decision
carries no args CONFIRMs instead of releasing (`Add a project called "X"?
(yes/no)`, CXO's #1886 copy; CXO 10-17 kept it one yes/no question). The decline
is per arm (CXO 18:48): the bare-read arm answers `Okay, I won't add that
project. If you meant to ask me something, go ahead.` (the name may have been a
question), while the #1886(b) ambiguous-answer arm keeps `Okay — I won't add a
project called "X". Nothing has been changed.`; the builder's `bare_read` flag
rides in the payload so a re-arm renders the same line. Derived from the rail registry through the
grammar's alias map, never a hand list; a READ with args, any WRITE,
sub-threshold and CLARIFY are unchanged. No router-prompt change, so no rule-7
run. (2) The #1855 seam's detector accepts a bounded acknowledging lead before a
family opener (one to three words, then a dash, colon or comma: "Got it — want
me to …?"), and the binder reads "called/named X" off the floor's own sentence,
so that exact reply now binds to `add project Piper Morgan` and is armed or
rewritten, never left standing unarmed. A genuinely mid-sentence mention still
does not match. **Arch's condition on the widening:** the floor's sentence is
model output, so a name bound from it must pass the #1976 user-said guard
(`portfolio_service.user_said_every_word`, factored out of
`router_add_project_args`, not copied) against the user's own words (this turn
joined with the recent user turns the floor already holds) before `_try_arm`
arms it; a name the user never typed takes the rewrite path and nothing is
armed (no user text at all fails closed). xian's case passes: he typed the
name. Regression: `tests/unit/services/intent_service/test_bare_read_confirms_2080.py`;
control: `dev/2026/10/17/controls/ctl-2080-armed-name-2026-10-17.md`.

**#2311 the widened dash lead (2026-11-06; Arch 16:10, 16:22, 16:41; CXO 16:21, 16:45; PPM 16:24).**
The floor's narration before a dash, of ANY length, then a family opener ("Deleting
"urgent task" and "review prs" — want me to go ahead?", served on 7ffd460640 with nothing
armed) is a second detector form (`_WIDE_OFFER_SENTENCE_RE`; a dash is an em or en dash
or a spaced hyphen). A sentence matched only by it is flagged `widened`, is NEVER armed
(Arch's condition 3), and is rewritten in CXO's words, the shape chosen as copy only:
shape 2 (a bare predicate, or one whose only object is that/it/this, optionally up/now)
drops the lead and says `Nothing has been done yet. Tell me what you'd like as a direct
request.`; shape 1 (anything else) keeps the lead as its own sentence, `{lead}. If you'd
like me to {predicate}, ask me directly.` A turn that armed a `SOURCE_FAILED_FLAGS` check
never loses its lead (the lead may be the true failure report; the floor passes
`read_failed`). The #2080 short lead keeps its rewrite. **Superseded for uncatalogued offers by issue 2476
(Arch, mails 01M8M0M6ZJ, 01M8M0P561, 01M8M1WWEX, 01M8M1YXV3; CXO 01M8M0KK9Q, 01M8M17ZZ8;
2026-11-29):** the seam no longer restates a predicate it has not catalogued, in either
form. Measured on a tester's base, a reply offering to create a label (which nothing can
do) left the seam as `If you'd like me to create an "urgent" label…, ask me in your next
message.`, a false offer written by code. The seam cannot tell a wired action from an
unwired one without reading free text into an action, so what it writes must be true for
any predicate. Now: tier 3 (no catalogued family) REMOVES the offer sentence and the rest
of the reply stands; a compound offer keeps the model's own question (#1901); a bare
predicate (shape two) is replaced by one fixed sentence, `I haven't changed anything.`
(`OFFER_ONLY_STAND_IN`), which also stands in when the offer was the whole reply. The
widened form keeps its lead always and drops the rest (the lead, then the fixed sentence
for a bare predicate; the lead, then the tier-1 or tier-2 text for a catalogued one).
`DEGRADE_FORM`, `KEEP_LEAD_FORM` and `NOTHING_DONE_BARE` are gone. Known residual, left on
purpose: a narrating lead with a full predicate ("Deleting X — want me to delete X?")
keeps its narration uncorrected. Tiers 1 and 2 (catalogued families) are unchanged. Census before building (condition
1): 19 new matches over 5,379 served questions in 337 transcript/control files, every one
an unarmed floor offer. "Which two should I delete — …?" (no opener) is outside the
family; ADR-083 is its fix (#2310). Regression:
`tests/unit/services/intent_service/test_floor_unarmed_offer_widened_2311.py`.

**Issue 2729, the seam's sixth opener form: a second-person confirm (2026-12-20; Arch's rulings
01MA9YR3CX and 01MAA0MX5C, CXO's words 01MA9YR2SB and 01MAA0CZ3C).** Served on beta `5d92eb1766`:
after a delete pick released on its second unresolved answer, the floor wrote 'To confirm — you
want to delete both "call mom" todos (the two overdue ones)?' with nothing armed. The seam now
reads "you want to X?", "you'd like to X?" and "you want me to X?" when the sentence STARTS with
the wish: bare, after "so", or after a lead of one to four words ending in a dash, comma or
colon. A lead beginning with "if" stays out, so the seam's own rewrite and the confirm rewrite
are never re-read. It is one more branch of `_OFFER_SENTENCE_RE` (the binder ratchet's count is
unchanged), marked `OfferSentence.confirm`. A confirm is never armed (`COMMAND_FAMILIES` is
unchanged) and is rewritten whole to one of two fixed sentences
(`unarmed_offer.rewrite_confirm_sentence`): with exactly one quoted title, a delete, complete or
clear verb and no several-items word, `If you want that, say it as a command, like 'delete call
mom'.`; otherwise `If you want that, say it as a plain command.` With something armed on the
turn the sentence stands, as every opener does. Census before building: 3 matches over 1,458
distinct served questions in 462 files, each an unarmed floor confirm of a write, 0 counter-cases
(`dev/2026/12/20/2729-offer-seam-census/`). Known and open: a statement after the confirm that
invites a yes ("Say yes and I'll send that through.") is not a question; issue 2732 (below)
removes it. Regression: `tests/unit/services/intent_service/test_confirm_opener_seam_2729.py`.

**Issue 2732, the seam's second step: no yes-invite with nothing armed (2026-12-20; CXO's ruling
01MAA0CZ3C, Arch's mechanism 01MAA0MX5C and scope 01MAA1GZK3).** After the offer step, when
nothing is armed (no `armed_offer`, and the seam armed nothing this turn),
`enforce_armed_offers` REMOVES every statement that opens by inviting a yes: "say yes", "reply
yes" or "say the word", optionally after "and" or "so" and an optional "just", ending in "." or
"!" (`unarmed_offer.is_yes_invite`; plain string tests on the model's sentence, no new pattern).
Nothing is written in its place; a reply left with no words becomes `CONFIRM_REWRITE_PLAIN`
alone. It runs whether or not an offer question was found. With something armed the text
passes whole, so the unlink confirm's "Say yes to confirm, …" (code-written, in a handler reply
the seam never sees) and the seam's own `ARMED_QUESTION_FORM` are kept. A mid-sentence "…, say
the word and I'll …" is outside the family and stays. Each removal logs
`floor_unarmed_yes_invite_removed` and counts in the seam's total. Census before building: 4
distinct family sentences in 462 files, 3 unarmed and model-written, 1 the armed unlink line
(`dev/2026/12/20/2732-yes-invite-census/`). Regression:
`tests/unit/services/intent_service/test_yes_invite_removed_2732.py`.

**Issue 2496, the drafted-issue title consult shows the router what is pending (2026-12-02; Arch's
ruling 01M8VRNWZY, CXO's words 01M8VRPYWK).** `classify_armed_reply` is stateless by default
(`route(text, None)`, ADR-078 D4) and takes one opt-in, `pending_offer_summary`: a carrier's own
code-held line, passed to the router as `SessionSnapshot(pending_offer_summary=…)` and nothing
else. Only `drafted_issue._consult_title_change` passes it (the held draft record's `summary`,
built by `_draft_summary`). Why: on a held draft, "Actually, change the title to 'X'" has no object
the router can see; it answered CLARIFY 10 of 10 and the carrier asked for the title the person had
just given. Shown the summary it reads `update_issue` with the title 10 of 10, the three misfire
controls yield no title, and a new topic still releases
(`dev/2026/12/02/2496-armed-summary/router-read-carrier-summary.md`). Permission is unchanged: the
carrier retitles only on `update_issue` with a non-empty `title` at or above the threshold, and
takes nothing else from the consult. The reply to the title question is still consulted stateless
(not measured). Extending the summary to another carrier needs its own read; at three carriers it
is an ADR-078 amendment. The no-title ask is now "What should the draft's title be? Nothing is
filed yet." Pins: `tests/unit/services/intent_service/test_drafted_issue_title_consult_2098.py`.

**#2098 a CONFIRM on a held issue draft asks (reopened 2026-11-02; Arch's remedy ruling, CXO's words as amended 19:21).** On a held draft, `drafted_issue.handle_drafted_issue_turn` consults `classify_armed_reply` with `update_issue` as its answering operation (Arch's 10-19 shape). The served Ba3 turn ("Actually, change the title to '…'") came back CONFIRM `router_clarify` 6 of 6, the carrier returned None, and the classifier answered with `update_document_query`'s "I can't update documents from chat yet". `_consult_title_change` is now tri-state: a BIND with a title retitles (unchanged); a CONFIRM asks; RELEASE and a router `none` keep today's path. On a CONFIRM the #1627 body-prose bind, the #1650 near-accept and the #1648 near-miss still run first (so "Also we should call it out in the release notes" still binds the body) and a bare exit still drops through; any other CONFIRM turn re-arms the SAME draft with its OLD title, stores `pending_action["title_question"] = {old_title, proposed_title}` on the draft's own record (no new store), stores the ask as the offer's `question` (#1665), and asks: `Do you want the draft's title changed to "{title}"? Nothing is filed yet.` when the CONFIRM carried a `title` arg, else `I couldn't tell what you wanted changed. What should the draft's title be? Nothing is filed yet, and the draft keeps its current title until you say.` The next turn: "file it as is" files whatever title stands; THE acceptance predicate's ACCEPT applies case 1's title, DECLINE or a bare exit keeps the old one (`Okay, I'm keeping "{old title}". Nothing is filed yet. Say "file it as is" when it's ready.`, the file prompt because the keep line is stored as the draft's ask and a bare yes to it files, Arch's condition 20:21); a prose-shaped turn (`is_prose_reply`) closes the question and binds the body; otherwise the same armed-turn consult decides, as #2225's repo question and the name carrier do (Arch's confirmation, 19:3x): a `none` BIND is the person's title verbatim, an `update_issue` BIND uses its title arg, a RELEASE takes the generic path with the draft re-armed under its old title and the question closed (a routed command that arms its own offer then replaces it: the store holds one offer per session), and a CONFIRM on this answer turn BINDS (Arch 2026-11-03 18:52, reversing the 11-02 re-ask for this turn only after PA's served T1c/T1d on `b0f774aabb`: the person typed the title and was asked to confirm it, then "file it as is" filed the old one): the title is the consult's display arg when it is non-empty and a substring of the turn (the interpretation layer only shrinks, ADR-080), else the turn verbatim; decline, bare exit and prose stay ahead of it, RELEASE keeps the generic path, and the held-turn consult still asks because there it is not known that a retitle is wanted at all. A title applied from the answer replies `The draft's title is now "{title}". Nothing is filed yet. Say "file it as is" when it's ready, or tell me a different title.` Code never reads a title out of the sentence. **Args ride CONFIRM for display only:** `ArmedReplyDecision.args` now also carries the router's args on a CONFIRM (`clarify`, sub-threshold) whenever it returned any; a carrier may show them back in a yes/no and acts only on the yes. The name, verb and reminder-task carriers ignore them (pinned). No router request byte changed. Consequence to know: with the router unreachable (`consult_exception`), an explicit command on a held draft now gets the case-2 question instead of routing; with a working router a competing command RELEASEs and routes as before. Pins: `test_drafted_issue_title_consult_2098.py`, `test_armed_turn_consult_1886.py::TestConfirmArgsAreDisplayOnly2098`, `test_clear_todos_resolver.py::…::test_confirm_args_are_ignored_by_the_verb_carrier_2098`.

**#1763 the multi-intent branch orchestrates only an ALL-CANONICAL plan
(2026-09-24, Lead design) — a gate on surface 3's sibling of the chain, not a
new surface.** `process_intent`'s #764 multi-substantive branch dispatched every
≥2-substantive plan into `IntentOrchestrator`, which executes each sibling
through `CanonicalHandlers` alone. But `can_handle` accepts only TEMPORAL /
GUIDANCE / PORTFOLIO / CONVERSATION / PROVENANCE (canonical_handlers.py:141-157;
STATUS and PRIORITY left that set when #925 Phase 3 floor-routed them, and #1877
corrected the registry to say so), so **every floor-routed sibling —
STATUS, PRIORITY, IDENTITY, DISCOVERY, TRUST, MEMORY, QUERY, ANALYSIS — came
back `success=False, error="No handler for category: …"` DETERMINISTICALLY**: no
exception, no handler invocation, no data touched, nothing tried. The failure is
then rendered by `_aggregate_messages` as *"I wasn't able to check on project
status right now — ask me again and I'll retry"* — the false-retry-promise shape
#1198 forbids, since retrying reproduces it byte-for-byte — or, when EVERY
sibling is floor-routed, as the blanket *"I'm having trouble processing that
right now."* #1738's subsumption removed the phantom STATUS sibling that made
this fire on archived-list turns, so the *occasion* PM hit is gone; the
*mechanism* was live for any genuine two-topic ask naming a floor-routed topic.
THE GATE: the branch partitions the substantive siblings up front with
`IntentService._is_orchestratable_sibling`, which is **the single-intent path's
own predicate pair in the same order** — `not _should_route_to_floor(i) and
canonical_handlers.can_handle(i)` (intent_service.py ~2542/2567) — so the two
paths can never disagree about where a given intent belongs. ⚠️
`_requires_canonical_handler` alone is NOT that predicate: it returns False for
PROVENANCE, which the single path still routes canonically because PROVENANCE is
absent from `_FLOOR_ROUTED_CATEGORIES`; a "simplification" to the single gate
would silently strand a canonical category on the floor (pinned by test). A
predicate that raises returns False — the floor is the safe default. Orchestration
runs only when the floor-routed partition is EMPTY and there are still ≥2
substantive siblings. OTHERWISE the branch **skips orchestration entirely** and
falls into the ordinary single-intent path with the FIRST floor-routed sibling as
`intent`: surface 4 is a whole-message surface, so it receives the user's entire
message plus its category's domain context and answers both topics from the layer
that actually holds the data. The rider becomes **structurally unreachable** — no
failed `IntentExecutionResult` is ever produced — rather than merely unlikely.
The orchestrator's own code path is untouched for the all-canonical case, and
deliberately gains NO floor leg: the floor is a whole-message surface and a
per-sibling floor call inside a plan would compose N partial answers to one
message. Because the floor reads `FloorContext.user_message` from
`intent.original_message or intent.context["original_message"]`, the skip
backfills the whole message onto the chosen sibling when a classification surface
bound neither (fill-only; a surface's own binding always wins) — without it the
floor would compose against an EMPTY message, trading one silent loss for
another. The decision logs `multi_intent_orchestration_skipped` with `reason`
(`floor_routed_sibling` / `no_canonical_sibling`), the substantive /
floor-routed / orchestratable category lists, and the chosen intent, so a live
transcript is readable against it. No new `elif intent.action` site (the #1124
ratchet is untouched; this branches on categories, not actions). Regression:
`tests/unit/services/intent_service/test_multi_intent_floor_sibling_1763.py`.
⚠️ Same commit, and the reason this survived a green suite for months: the #764
suite's orchestrated cases used STATUS/PRIORITY siblings with `can_handle`
mocked True — a configuration that cannot occur in production, so the tests
measured the branch's plumbing and never the registry it dispatches against
(m-43). Those cases now use categories canonical on BOTH sides (TEMPORAL,
PORTFOLIO), and the new suite reads the REAL `CanonicalHandlers`.

**#2030 the orchestrated branch carries `offer_hint`, arms ONE, and asks it LAST
(2026-10-15, Arch's ruling issuecomment-6203827433).** `IntentOrchestrator.
_execute_single` used to keep only `result["message"]`, so a canonical builder's
yes/no question (`_format_project_setup_guidance`, `_handle_project_setup_request`,
`_format_integration_setup_guidance`, the #2010 empty-projects reply) rendered
mid-reply UNARMED on a multi-intent turn and a "yes" bound to nothing (the #1766
shape). Now: (1) `IntentExecutionResult.offer_hint` carries the handler's hint;
the orchestrator writes NO store. (2) `_pick_armed_offer` removes EVERY hinted
sibling's `offer_text` from its response by EXACT match (`_remove_offer_text`:
only the question and the whitespace at the cut; #2010 adequacy makes it
verbatim, #2024 hardening (a) makes it a question) and picks the FIRST
SUCCESSFUL sibling in plan order whose removal matched as
`OrchestratedResponse.armed_offer_hint`. A sibling whose `offer_text` is not
found verbatim (drift) arms nothing, gets nothing appended, and keeps its text
exactly as rendered (logged `multi_intent_offer_text_drift`). (3)
`_aggregate_messages` appends the armed `offer_text` once, as its own LAST
paragraph (after any failure note). (4) The branch calls
`_track_offer_hint({"offer_hint": orchestrated.armed_offer_hint}, …)` BEFORE
`_apply_soft_offer`, so the #1770 guard sees the live `last_offer` and adds no
second, soft ask. With two hinted siblings only the first arms; the second's
question is gone. **#2041 (Arch's ruling on the issue, 2026-10-15; CXO concurs):
the same carry for the #2035 `write_offer`, and a write offer OUTRANKS a hint.**
`IntentExecutionResult.write_offer` carries the #846 record; `_pick_armed_write_offer`
strips EVERY write-offer sibling's record `question` by exact match (the shared
`_strip_and_pick`, same drift rule) and picks the first successful one in plan
order as `OrchestratedResponse.armed_write_offer`. When a write offer is picked,
`execute_plan` drops the picked hint (`armed_offer_hint` = None, logged
`multi_intent_offer_dropped reason=outranked_by_write_offer`); every hinted
sibling's question is still stripped, so the turn asks ONE question, the
winner's, last (`_armed_question`). The branch calls
`_arm_write_offer({"write_offer": orchestrated.armed_write_offer}, …)` BEFORE
`_track_offer_hint` and `_apply_soft_offer`, so #1770 first-arm-wins holds the
#846 slot. A drifted write offer is not a winner, so a hinted sibling can win.
Worked example ("what time is it and list my projects", no projects): siblings
render "It's 3:15 PM." and "You don't have any active projects yet. Would you
like to add a project?" (`write_offer` question "Would you like to add a
project?"); the reply is "It's 3:15 PM. Regarding your portfolio, you don't
have any active projects yet.\n\nWould you like to add a project?", the #846
store holds the `offer_add_project` record, `last_offer` stays empty, and a
"yes" next turn answers "What would you like to call it?". The single-intent
path is unchanged. Pins:
`tests/unit/services/intent_service/test_write_offer_carry_2041.py`. **The
inversion multi-intent path (#1595 unit 4) carries a READ sibling's write
offer too (Arch's ruling issuecomment-6218486020, 2026-10-16; a regression
from #2035, served on 6bb955919d as "list my projects and show my todos"
deferring the todos).** Rule 2's store-change detector in
`_maybe_dispatch_multi_intent_inversion` read the empty-projects arm as a
pause. Now, after a READ (or floor) sibling's dispatch, a NEW #846 entry whose
`pending_action.kind` is the #2035 `add_project_offer_question`
(`_is_carried_write_offer`, keyed off the record, never its copy) is popped
and carried on that part as `write_offer`; the loop continues. After the loop
the orchestrator's `_pick_armed_write_offer` (the shared `_strip_and_pick`,
same exact-match drift rule) strips every carried question and picks the
first. With no pause, `_aggregate_messages` asks it as the LAST paragraph and
the same record is re-armed with `set_pending_offer` before
`_apply_soft_offer` (#1770 then keeps it). If a later sibling pauses, the
pause's question is the one asked and armed, the carried offer is dropped
(logged `multi_intent_offer_dropped reason=pause_wins`), and the deferred
line names only the siblings after the pause. Rule 2 is unchanged for every
other carrier. The unit-4 parts carry no #852 hint. Pins:
`TestReadSiblingWriteOfferIsCarried` in
`tests/unit/services/intent_service/test_inversion_multi_intent_unit4_1595.py`. Reach
tripwire check (d) (`test_2010_offer_hint_reach_tripwire`) now finds
`CanonicalHandlers.handle(` dispatch sites by receiver BINDING, not name, and
pins them by holder: `IntentService._process_intent_internal` (its dispatch
result reaches `_track_offer_hint`) and `IntentOrchestrator._execute_single`
(carries `offer_hint=` from its dispatch result; every `.execute_plan(` holder
arms `armed_offer_hint` before its next `_apply_soft_offer`). Regression:
`tests/unit/services/intent_service/test_multi_intent_offer_carry_2030.py`;
fed-fake pin `test_2030_check_d_pins_dispatch_holders_fed_fakes`.

**#1595 Phase 1 inversion shadow observer (2026-08-14) — an explicitly
NON-dispatching fifth party that watches the chain, never joins it.** When
`PIPER_INVERSION_SHADOW` is on (default OFF), `process_intent` fires-and-forgets
one async task AFTER the turn completes
(`services/intent_service/inversion_shadow.maybe_schedule_shadow_check`): the
same utterance goes through the CONSTRAINED inversion routing call
(`services/intent_service/inversion_router.route` — one Haiku-class LLM call,
task type `inversion_routing`, output validated against a grammar of canonical
operations DERIVED FROM THE REGISTRY AT CALL TIME: rail entries collapsed by
shared-entry alias identity + `ACTION_REGISTRY`-only canonicals + NONE/CLARIFY,
with catalog descriptions from registry metadata — rail `entry.description`
for rail operations, `ACTION_DESCRIPTIONS` in `action_registry.py` for
registry-only canonicals (Phase 1b Family-1 enrichment, metadata-only: nothing
dispatches on it), honest disposition fallback when an entry has none;
strict JSON + one repair retry + honest REFUSED, never a guessed route), and a
structured line (`shadow_route_agreement` / `shadow_route_disagreement`,
registry-alias-aware comparison against the #1518 production label) becomes
corpus telemetry. **Nothing dispatches from it**: the decision type is
un-importable from dispatch code by construction —
`tests/test_architecture_enforcement.py::TestInversionShadowNoExecutionBoundary`
enforces that only `inversion_shadow.py` may reference the router, and that
`intent_service.py` sees only the fire-and-forget scheduler. This is Arch's
"falsifiable CONTINUOUSLY" property (decisions.log 2026-08-09 09:0x): surfaces
0–4 above answer the user; the shadow line records what the constrained LLM
router WOULD have done. Zero latency cost (post-turn task), sampled
(`PIPER_INVERSION_SHADOW_SAMPLE`), shadow failure logged and swallowed.
⚠️ **Since #1668 (2026-08-21) this observer has TWO modes** — the description
above is the LEGACY-ROUTED one, unchanged. On a turn the live inversion routed,
it runs the legacy counterfactual instead; see the #1668 block below.
**The corpus fixture is generated, never hand-edited** (#2073, Arch ruling (a),
2026-10-17): `scripts/build_inversion_corpus_phase0.py` is the source of truth; a
new row goes in its `HAND_ROWS`, a ruling on a structured-source row goes in its
`RULED_EXPECTATIONS`, then regenerate. Every string scalar is JSON-quoted so the
file is strict YAML, every loader reads it with `yaml.safe_load`, and
`tests/unit/scripts/test_inversion_corpus_builder_2073.py` rebuilds into a temp
path and fails on any byte the builder did not write (before this, a regenerate
would have erased the 10-04 `list my projects` ruling and the #1984 known-miss
record). Corpus-side instrument: `scripts/inversion_phase1_shadow_score.py` scores the
router against `tests/fixtures/inversion_corpus_phase0.yaml` per category vs
the Phase-0 full-chain baseline (first run:
`inversion-phase1-shadow-score-2026-08-14.md`). The Phase-2 flip (per-category,
queries first) is the reviewed commit that relaxes the boundary test — until
then this observer changes NO routing behavior.

**#1595 Phase 2.0 SessionSnapshot (2026-08-19) — the conversational state the
router has never seen, shadow-fed first.** Two sibling modules:
`services/intent_service/session_snapshot.py` (the Lead-authored CONTRACT —
frozen dataclass, `serialize_for_prompt` with a golden-pinned deterministic
rendering, ≤1800-char cap; five contract items in its docstring: read-only,
<10ms, fail-open per field, bounded serialization, no user prose beyond
labeled slots) and `services/intent_service/snapshot_assembly.py`
(`assemble_session_snapshot(session_id, user_id, intent_service)` — populates
every field from the REAL stores, never raises, never writes). The reads:
`WorkflowOfferService.peek_pending_offer` (the #846 one-slot store, observer
peek — the production pop seam is untouched), `ProcessRegistry.first_active_type`
(`any_active`'s loop returning WHICH type; the lazy-timeout housekeeping in
the adapters is an accepted convergent side effect, documented on the method),
the #1394 ledger head via `services/intent_service/session_activity_read.py`
(2459: the RECENT ISSUE fields now take the session referent from
`shown_issue.choose_issue_referent`, the newer of that ledger head and a single
issue a read showed; the line's text is unchanged. Every issue write that takes
a number passes `issue_write_gate.gate_issue_write` first, so a shown issue in
that line never becomes a write target unless the person types its number.
**2026-12-01 (Arch, mail 01M8SDADMW):** the single-issue read,
`_handle_review_issue_query`, now records the issue it showed, from the read's
data; until then only the issue listing and the status gather did, so after
`show me issue 1` the line was empty and the router read a following bare
number as a todo position, `update_todo`, on its first attempt 7 times of 10)
(the query extracted to ONE shared home — `classifier._resolve_issue_referent`
now calls the same `list_session_activities`/`issue_head` instead of its two
inline copies), `collaboration_gate.read_declared_working_mode` (the DECLARED
#1510 mode or None — deliberately NOT `get_working_mode`, whose collaborate
default would fabricate a declaration), and the #1605 per-verb default via
`get_verified_inference(user_id, inference_key("clear"))`. The four awaited
reads run gathered (measured 2.4ms median / 2.7ms p90 on real Postgres).
Wiring is SHADOW-ONLY: `process_intent`'s existing post-turn call site
assembles the snapshot iff `shadow_enabled()` and passes it to
`maybe_schedule_shadow_check(snapshot=...)`; the shadow task serializes it
via `serialize_for_prompt` into the routing prompt's `Session state:` block
(the router-side `SessionSnapshot.state_block` field). Live routing is
byte-identical with the flag on/off (pinned in
`tests/unit/services/intent_service/test_snapshot_assembly_1595.py`, which
also pins idempotence — assemble twice, the offer still pops — fail-open
field naming, and the golden serialization string). Phase 2.2 (threading the
snapshot into the LIVE constrained routing call, pre-classification state) is
a separate reviewed flip; the floor and handlers must never read routing
context from the snapshot (one-direction dependency, per the contract).
**#1595 Phase 2.2 flip-1 (2026-08-19) — the LIVE inversion consult, per-category
and DEFAULT-EMPTY.** A new consult seam in `_process_intent_internal` sits AFTER
every deterministic pre-classification surface (the #846 pop seam, contextual
offer binding, the guided-process claim, resume check, /standup + standup-query
deterministic routes, ethics) and IMMEDIATELY BEFORE the `classify_multiple`
block. When `PIPER_INVERSION_LIVE_CATEGORIES` is set (comma-separated
ACTION_REGISTRY category names; **unset/empty = the consult returns None with
zero work — routing byte-identical to the pre-flip chain; revert = unset**),
an UNARMED turn runs ONE constrained routing call
(`services/intent_service/inversion_live.py::consult_inversion_live`, the sole
sanctioned live consumer of the router — named-allowlist amendment in
`TestInversionShadowNoExecutionBoundary`). The consult returns a fully-formed
`Intent` ONLY when ALL of: decision outcome is `operation`; the operation's
registry category (alias-resolved via the registry-derived grammar) ∈ the live
set; confidence ≥ `PIPER_INVERSION_LIVE_MIN_CONFIDENCE` (default 0.8); AND the
operation is a rail key whose declared effect is `EffectClass.READ` (load-bearing,
not belt: ACTION_REGISTRY files `create_issue` WRITE and `close_issue`
DESTRUCTIVE under QUERY — a write can never flip via this seam regardless of
config; **amended 2026-08-28 by #1677 — read the named-WRITE allowlist entry
below before relying on that last clause: an UNALLOWLISTED write can never
flip, and the allowlist holds exactly one individually verified operation**).
That Intent then flows into the SAME surface-3 rail dispatch a
classified intent uses — the router chooses the key; the rail, consent gates,
and handlers are untouched (no new dispatch site; the #1124 ratchet is
unchanged at 0). EVERY other outcome — armed turn (offer popped this turn,
bound contextual offer, or snapshot-armed: pending offer / active process /
draft-in-compose — flip-1 scope is ZERO-armed-state per the #1663 addendum;
the seam-consumption amendment builds with the first armed-capable flip),
REFUSED, transport error, NONE/CLARIFY, sub-threshold, off-set category,
non-rail or non-READ operation — falls through to the legacy chain below
UNCHANGED, each with its own reason on the ONE structured
`inversion_live_decision` telemetry line (route, operation, category,
confidence, threshold, snapshot presence + field errors, utterance sha).
⚠️ **The seam is WHOLE-MESSAGE, and that had a live defect — #1896, fixed
2026-09-25, then narrowed by unit 4 (see the unit-4 block below).** A live
route REPLACES the entire `classify_multiple` block, so on a turn surface 1
would SPLIT ("what are my todos and what time is it") the router's ONE
operation answered one half and the other half was silently DROPPED. Latent
while every wave was dark; armed the moment `read_status` went live. The
consult now runs the SAME deterministic splitter first (no LLM, no new
pattern) and stands down on `_n > 1` with reason
`multi_intent_split_stand_down`. **Since #1595 unit 4 (2026-09-26) that
stand-down is the ENTRY POINT to the sibling path rather than the end of the
turn** — it publishes its provenance (`routed_live=False`, the same #1668
observer branch as no record at all), and the dispatch layer reads that
reason to decide whether to split and route the halves. When the sibling path
declines, the stand-down is exactly what it was.
Flip-1's disagreement telemetry compares against the DETERMINISTIC legacy
counterfactual only — `PreClassifier.pre_classify` (surface 1), no second LLM
call; a phrase surface 1 wouldn't claim compares as incomparable (None) and
the standing post-turn shadow observer remains the deep comparison. The
router call carries the PRE-classification Phase-2.0 SessionSnapshot
(assembled at the consult, serialized via the golden-pinned renderer) — the
threading Phase 2.0's shadow wiring deferred. An inversion failure of any
shape never breaks the turn: `route()` returns honest REFUSED/error decisions,
and the call site belt-catches with a loud `inversion_live_consult_failed`
error log before running the legacy chain. Pins:
`tests/unit/services/intent_service/test_inversion_live_1595.py`
(default-empty zero-work + e2e, same-handler-result e2e with the classifier
consult explosive, armed guards incl. armed+in-set-category e2e, all
fallthrough reasons incl. the WRITE-in-QUERY pin, error-path e2e,
divergence telemetry). Coverage note (flip-1 as shipped; **superseded by
#1667 below** — kept for the fall-through structure it records; the not-live
bucket names were renamed by #1670, mapping note in
`inversion-phase2-gate-2026-08-19.md`): rail READ ops with no ACTION_REGISTRY
category (`show_standup`, `list_projects`, the analysis family) were outside
the category flag's addressable space and fall through with reason
`not_live_uncategorized` (carried a different name pre-#1670); registry-only
canonicals (`get_identity`, `get_project_status`) fall through
`not_rail_dispatchable`.

**#1667 flip UNIT on the rail entry (2026-08-20) — the flag widens, the four
dispatch conditions do not.** Flip-1's flag keyed on ACTION_REGISTRY
categories, and the measurement that forced this change is that the category
addressed **33 of 93** rail READ keys — 60 had no registry category at all, so
most of wave 1 was not expressible in the flag meant to express it. (The #1667
issue and the kickoff decision cite **23 of 93**; that is the same fact counted
against ACTION_REGISTRY's *direct* action names, while `inversion_live.
_category_by_operation` also back-maps through `grammar.alias_to_canonical`.
Both numbers are printed side by side in `--audit` so nobody has to reconcile
them from memory. The conclusion is identical either way.) The rejected fix was
bulk-registering 70 ops into ACTION_REGISTRY — that registry holds canonical
action vocabulary, not routing policy. **The flip unit is now declared on the
rail entry**: `WorkflowEntry.flip_group: Optional[str]`, beside `effect` and
`outwardness` (the #1509 precedent — declare on the entry, derive everything
else), each assignment carrying its reasoning in the comment above it.
Wave-1 groups: **`read_status`** (status/listing/identity — zero armed state,
no referent, no time expression), **`read_referent`** (issue/PR detail + the
analysis family — the #1641 repo ask makes the referent real), **`read_synthesis`**
(the summarize family only; PA's issue/commit shapes join it when built).
**Wave 2 (#1595 epic-0 scope doc, 2026-09-25): `read_temporal`** — reads whose
answer is a time window the user expressed or implied (what changed since X,
my week, meeting load, recurring meetings); the changes_query alias family (4
rail keys) + the calendar cohort (9 rail keys, `_CALENDAR_QUERY_FLIP_GROUPS` in
`workflow_entries.py`, mirroring `_READ_QUERY_FLIP_GROUPS`'s own-map shape).
Held out of wave 1 because time faces were unowned (kickoff §2.2 puts temporal
last among queries); #1887 (2026-09-24) gave the product one timezone
resolver, which is what changed. Grouping only in this unit — the flag itself
stays unset pending a per-category shadow-score budget (PM-gated, epic-0 scope
doc).

**Wave 3 (#1595 epic-0 scope doc, 2026-09-25): `read_strategic`** — the last 8
ungrouped READ rail keys (strategic_planning/create_plan, learn_pattern/
detect_pattern, prioritize/set_priorities, generate_content/create_content):
reads that produce a plan, a priority ordering, a pattern, or generated
content over the user's own material, with nothing written anywhere.
Deliberately not folded into wave 1's three classes when #1667 built them —
grouping them then would have redefined those names (each entry's own
comment says so at the time). They get their own group now so the ungrouped
READ list reaches zero (`scripts/inversion_phase2_gate.py --audit`: 93/93
grouped) — the honest "reads done" line for epic 0. Grouping only, same as
wave 2 — the flag stays unset for this group pending its own shadow-score
budget.

`PIPER_INVERSION_LIVE_CATEGORIES` **keeps its name** and now accepts **a group
name, an individual operation name, or a registry category** — a wave flips by
naming its group, a surgical experiment by naming one op, and every flip-1
deploy string keeps its exact meaning. Default-empty still means fully dark
(zero work, no log line). The four dispatch conditions are UNCHANGED — this
widened *what can be named*, never what happens once named: the armed-turn
guard, the confidence threshold, and the declared-READ rail-entry guard all
hold as before. **A non-READ entry carrying a `flip_group` is now
unconstructible** (`WorkflowEntry.__post_init__` raises, as it does for an
unknown group name), so the group surface cannot introduce a write even in
principle (amended 2026-08-28 by #1677: unless it declares an allowlisted
`flip_write_allowlist_key` — see that entry; no allowlisted op carries a
group today, so no wave sweeps a write in); the runtime effect check remains the belt and the only guard for the
category and operation-name surfaces. Two honesty properties worth knowing
before flipping: the decision line logs **`live_match`** (`operation`/`group`/
`category`/`None`) and `flip_group`, so a live route traces back to the flag
token that caused it, plus `unrecognized_flag_tokens` so a typo'd wave name is
loud rather than a silent no-op; and **"ungrouped" does not mean "unreachable"**
— an ungrouped op that carries a registry category is still swept in when that
category is named (`week_calendar` under QUERY, pinned). Ops with no group are
unaddressable by any WAVE, by design, until someone assigns one; the deliberate
wave-1 holds are the temporal class (`changes_query` + the calendar cohort —
kickoff §2.2 puts temporal last), and `strategic_planning` / `learn_pattern` /
`prioritize` / `generate_content` (not one of wave 1's three classes; grouping
them would redefine the group names). `scripts/inversion_phase2_gate.py --audit`
(no LLM, a registry read) prints the coverage table with denominators, lists
every unassigned op BY NAME split into "reachable only by naming the op" vs
"still swept by its category", and re-measures the READ-only invariant rather
than asserting it. Pins: `tests/unit/services/intent_service/
test_inversion_flip_groups_1667.py` (unconstructible non-READ group, closed
group vocabulary, each of the three naming surfaces live e2e, ungrouped-op
never dispatches while its group-mates are live, single-op flip does not sweep
its group, default-empty dark, audit lists the unassigned).

**#1668 the shadow observer's SECOND mode — the legacy counterfactual
(2026-08-21).** With both flags on, a turn routed LIVE by the inversion that
was also sampled by the shadow used to have its utterance re-routed through the
SAME constrained router: a redundant Haiku-class call whose only finding was
self-agreement. That call is repurposed, not deleted. **Branch:**
`inversion_shadow.maybe_schedule_shadow_check` now takes `live_route`, this
turn's routing provenance, and picks the mode from it — `routed_live` True →
`_legacy_counterfactual_check`; anything else (no provenance, `routed_live`
False) → `_shadow_check`, **byte-identical to before** (the existing shadow
pins pass unchanged). The provenance is **published by the consult itself**
(`inversion_live.LiveRouteProvenance` in a per-turn `ContextVar`, taken via
`consume_live_route_provenance()` inside `process_intent`'s existing
`shadow_enabled()` gate and passed to the observer as a kwarg) — nothing
re-derives how a turn was routed, and the record is one-shot plus cleared at
every consult entry, so it cannot leak into a later turn sharing the Task.
**What the counterfactual measures, and what it does not (m-43).** It runs the
legacy chain's legs in the legacy chain's order, short-circuiting the way that
chain short-circuits: `multi_intent_rules`
(`PreClassifier.detect_multiple_intents`) → `pre_classifier`
(`PreClassifier.pre_classify`) → `llm_classifier`
(`IntentClassifier.classify`, reached ONLY when both deterministic legs
decline). The LLM leg is called **unscoped** (no `user_id` / `session_id` /
`context`) and **uncached** (`use_cache=False`), so a post-turn observer
performs no owner-scoped ledger read and can never write the production
classifier cache. The legs that therefore do NOT run are named on every line in
`legacy_legs_not_run` — B3 referent resolution, the classifier cache,
the ADR-075 D4 identity-scoped system prompt, #278 graph context, #248
preference hooks — beside `legacy_legs_run` (what actually executed) and the
`layer_note`: *this line reports the unscoped, uncached, single-intent legacy
route, not the full production `classify_multiple` call.* **Cost never grows**:
the counterfactual REPLACES the re-route rather than joining it, and spends
**0** LLM calls when a deterministic leg claims, **1** when both decline —
never more than the single router call it replaced, and strictly fewer on
deterministically-claimed turns. **Telemetry** is a distinct event family so a
counterfactual row can never be mistaken for a router-shadow row:
`shadow_legacy_counterfactual_agreement` / `_disagreement` / `_incomparable`,
carrying `mode`, the live route + `live_match` + `live_confidence`, the legacy
label + which leg decided it, per-leg errors, `legacy_llm_calls`, snapshot
presence + field errors, and alias-resolved `agreement`. Absence of a legacy
answer scores **incomparable, never disagreement** (m-44). Every leg is
individually error-caught: a broken leg degrades the line and is recorded in
`legacy_leg_errors`, never failing the (already-completed) turn. Default-OFF is
untouched — shadow flag off ⇒ no task, no provenance read, nothing. Pins:
`tests/unit/services/intent_service/test_inversion_counterfactual_1668.py`
(mode branching with the router explosive on the counterfactual path, leg
honesty, the ≤1-call cost ceiling, agree/disagree/incomparable, exploding legs,
provenance one-shot + stale-clear + publish-on-dispatch-and-fall-through).

**#1677 the first NAMED WRITE may flip — via an allowlist, not a relaxed
effect check (2026-08-28, PM chose this over three classifier/pre-classifier
options; mechanism ruled by Arch 2026-08-25).** The defect: "add todo …" has
no deterministic pre-classifier claim, so every todo-create turn rides the LLM
classifier, whose prompt teaches `create_ticket` by example and has no
`create_todo` example — `add todo buy oat milk` drew `create_ticket` 2/3 and
`Add a todo: P1GT-life-<hex>` 1/3 (measured 2026-08-22, cache off). The fix
routes the shape through the successor system instead of patching surface 2.
**The guard did NOT become `READ or WRITE`.** That check is what caught
`create_issue` filed under `QUERY` in ACTION_REGISTRY, and relaxing the class
would drop that protection for every future write at once. Instead both
enforcement points now accept `EffectClass.READ` **or** an entry that declares
a `flip_write_allowlist_key` present in `workflow_dispatcher.FLIP_WRITE_ALLOWLIST`
(today: exactly `{"create_todo"}`) — the shared predicate is
`workflow_dispatcher.flip_write_allowed`, consulted by *both*
`WorkflowEntry.__post_init__` (structural) and `inversion_live.
_effect_guard_passes` (runtime); they were changed in one commit because
relaxing one and not the other leaves a gap between what is checked and what
is enforced. The runtime half additionally requires the **routed operation
name** to BE the declared key (or canonicalize to it): one entry object serves
the whole `create_todo`/`add_todo`/`new_todo` alias family, so the declaration
says "this entry was reviewed", not "this name was". **Every allowlist entry
owes three verifications, re-run and not cited** (Arch): registered on the rail
(`action_triggered`), declared `EffectClass` confirmed by *reading the
handler's behavior* — `handle_create_todo` persists one row via
`todo_service.create_todo` and deletes nothing ⇒ WRITE, never DESTRUCTIVE —
and confirmed to reach `consent_gate.evaluate_consent` on the shared rail
(`needs_consent` derives True; PRIVATE × WRITE × execute framing = PROCEED, so
evaluation without ceremony). The conditions are written beside the constant,
and a test asserts the comment still carries them. Two consequences worth
knowing **before** the flag goes on: (1) `create_todo` carries **no
`flip_group`** — no wave sweeps a write in — but it *does* carry registry
category `EXECUTION`, so **flipping the `EXECUTION` category token flips this
write too**; the allowlist bounds *which writes*, never *which surface*
(pinned, and now printed by `--audit`, whose READ-only-invariant section would
otherwise read as "no write can flip"). (2) An allowlisted write with **no**
registry category takes legacy under a new `allowlisted_write_uncategorized`
reason rather than the `IntentCategory.QUERY` fall-through, which would be a
lie about a write in the Intent itself (no op is in that state today). Pins:
`tests/unit/services/intent_service/test_inversion_write_allowlist_1677.py`
(allowlist constant + its comment, unallowlisted WRITE/DESTRUCTIVE still
unconstructible with a group and still refused at dispatch when named
directly, allowlisted-but-unnamed stays legacy, category surface reaches it,
sub-threshold still blocks, default-empty still byte-identically dark, the
flipped turn reaches the same rail handler and writes the row with the consent
gate spied, and the #1677 defect phrasings route to `create_todo`).
⚠️ Layer honesty (m-43): those routing pins use a deterministic router fake, so
they prove the *path*, not the *draw distribution* — the one non-faked
structural fact is that `create_ticket` is not in the router's grammar at all
(it canonicalizes to `create_issue`), so the classifier's specific failure
output is unavailable to the constrained router. Real improvement is
observable only live, in `inversion_live_decision` telemetry.

`create_reminder` allowlisted 2026-09-25 (#1595 unit 3, for #1559) — the
second named write on the same mechanism, not a relaxed check; three
conditions re-run against the handler as it exists today (not cited from
#1560/#1685), no `flip_group`, flag unset. Pins:
`tests/unit/services/intent_service/test_inversion_write_allowlist_create_reminder_1559.py`.

`delete_todo` allowlisted 2026-09-25 (#1595 unit 3b, for #1606) — the FIRST
DESTRUCTIVE entry on the allowlist, per Arch's floor ruling the same day:
"#1677's 'WRITE' was never a categorical ceiling — extend the allowlist to
a DESTRUCTIVE op, individually verified, same as create_todo/create_reminder
were." `delete_todo` is the operation the live constrained router actually
draws for #1606's corpus phrasing (2026-09-25 shadow score: "please clear
the reminders except for 'Review the PR'" → `delete_todo` @0.9; "delete my
hydrate reminder" → `delete_todo` @0.9). Arch's three conditions re-run
against the handler as it exists today (not cited from #1666's ruling), no
`flip_group`, flag unset. Arch's one ADDITIONAL build-time condition for a
DESTRUCTIVE flip — the rendered confirm prompt must pull its identifying
detail from the SAME slot-extraction path the legacy dispatch uses, never a
differently-shaped inversion-specific confirm — is proven, not assumed: the
#1190 gate (`intent_service.py`'s consent block →
`build_todo_delete_confirmation`) is the SAME entry-agnostic code regardless
of which router produced the Intent (`consult_inversion_live` REPLACES the
classifier draw for the turn; one `intent` variable flows into the rail),
and `build_todo_delete_confirmation` resolves its title from
`intent.original_message`/`intent.context["original_message"]`, which both
routers set to the identical raw user text. Two tests build the SAME
message through each provenance and compare the rendered confirm strings
for equality (both render `'Delete todo: "hydrate"? (yes/no)'`). Pins:
`tests/unit/services/intent_service/test_inversion_write_allowlist_delete_todo_1606.py`
(`TestConfirmProvenanceParity` for the provenance proof).

`set_default_repo` allowlisted 2026-09-27 (#1595 unit 3c, for #1606's
set-default-repo half — the OTHER half of #1606's corpus row, closed
separately from `delete_todo` above). The fourth named write on the
allowlist, via the same #1677 mechanism, not a relaxed check; three
conditions re-run against the handler as it exists today (not cited from
#1327's original ruling): (1) registered — `get_action_workflows()
["set_default_repo"]` exists, `action_triggered=True`, no alias family (the
pre-classifier's `SET_DEFAULT_REPO_PATTERNS` emits the literal action string
directly, and it's the same name `derive_routing_grammar()` and
ACTION_REGISTRY both use — `("QUERY", "set_default_repo")`,
action_registry.py:150); (2) effect correct by behavior —
`_handle_set_default_repo` calls `ConnectorConfigService.set_default_repo`,
which upserts one key into the owner's github config blob, preserving other
keys, deleting nothing → WRITE, never DESTRUCTIVE (overwritable, same as
`set_timezone`'s precedent); (3) reaches consent — the same entry-agnostic
rail block the other three named writes use evaluates it. No `flip_group`,
flag unset. ⚠️ **UNLIKE its three EXECUTION-category siblings,
`set_default_repo`'s ACTION_REGISTRY category is `QUERY`** — flip-1's own
original, and by far the broadest, category on the rail — so naming the raw
category token `QUERY` (not a `read_*` wave; no wave sweeps a write in)
sweeps this write in too, exactly as naming `EXECUTION` does for
create_todo/create_reminder/delete_todo. `--audit`'s NAMED-WRITE ALLOWLIST
line now prints all four keys. ⚠️ **Discovered work, filed not fixed here
(#1898)**: `_handle_set_default_repo` reads its repo argument from
`intent.context.get("original_message", "")` only — it does not fall back
to `Intent.original_message` the way `handle_create_reminder`/
`handle_delete_todo` do. `consult_inversion_live` sets `original_message` on
the Intent's TOP-LEVEL field only (context carries just
`inversion_live`/`inversion_args`), so a flipped turn reaches the handler
and the consent gate fires correctly (proven live, independent of #1898),
but the handler itself cannot see the repo the user named and answers the
graceful bad-shape nudge instead of writing the row — verified behaviorally
by direct call, not assumed. The allowlist entry is still structurally
correct (registration/effect/consent-reachability are properties of the
entry and the rail, not of this one handler's internal extraction), but
#1898 must land before flipping this token actually closes #1606's corpus
row live. Pins:
`tests/unit/services/intent_service/test_inversion_write_allowlist_set_default_repo_1606.py`.

**#1595 unit 4 — a SPLIT turn routes sibling-by-sibling through the ONE rail
(2026-09-26; Arch ruled shape (ii) on 2026-09-25, sequencing rules approved
2026-09-26).** Not a new surface: the siblings run through the SAME surface-3
rail block the single-intent path runs, N times.

*Why not the orchestrator (the measured refutation of option (a))*: the
multi-intent branch dispatches by CATEGORY through `CanonicalHandlers` and
**never consults the action rail** — `_execute_single` gates on `can_handle`,
which accepts only {TEMPORAL, GUIDANCE, PORTFOLIO, CONVERSATION, PROVENANCE},
while the consult emits QUERY for 123 of 127 rail keys (EXECUTION 3,
SYNTHESIS 1). **0 of 127 rail keys clear that gate**; the consult's output set
and the orchestrator's input set are disjoint, so a rail leg inside
`_execute_single` (shape (i)) would have been a SECOND "is this action
rail-dispatchable?" site — the exact proliferation #1124 exists to close.
Arch's ruling: build (ii).

*Mechanism.* Surface 1 now RETAINS each claim's match span
(`MultiIntentResult.spans`, realigned post-subsumption by the same
object-identity trick `pattern_lists` uses; `_matches_patterns` is a
byte-identical delegator over a new `_first_pattern_match` — same single
`re.search` pass, no new pattern literal, `TestExtractionPatternRatchet`
untouched at 567). `inversion_live.sibling_segments` turns those anchors into
one text SEGMENT per sibling (anchor *i* to anchor *i+1*, segment 0 extended
back to index 0, greeting anchors participate so a greeting's words don't ride
into the first substantive half; declines honestly on a missing span, a
length-changing case-fold, or a blank segment). Each sibling then consults
`consult_inversion_live` on its OWN segment with `multi_intent_sibling=(i, n)`
— which skips the #1896 split guard and stamps `sibling_index`/`sibling_count`
on every decision line that consult emits. **All four dispatch conditions hold
per sibling**; `None` leaves the sibling on its surface-1 Intent.

*Dispatch and sequencing (Arch's three rules).* The resulting siblings run
SEQUENTIALLY through `IntentService._dispatch_action_rail` — the rail block
extracted verbatim from `_process_intent_internal` so it has two callers and
one body. (1) **Order**: every sibling whose rail entry declares READ first, in
message order, then the FIRST sibling declaring WRITE/DESTRUCTIVE — reads
cannot pause, so the user always gets every read answer. (2) **Pause = stop**:
the first sibling that arms a pending action ends the turn; siblings after it
are NOT run and are NAMED in the reply (`_compose_deferred_sibling_line`,
quoting the deferred sibling's own words — *CXO copy pass owed*), never queued
for auto-run, because the user's "yes" binds to the item they were SHOWN. An
arm is detected two ways: the #1190/#1509 gate returns (`_RailOutcome.armed`)
and a #846 store peek across the dispatch, which catches a handler that armed
its own carrier — continuing past either would CLOBBER the one-slot store.
(3) **No cross-sibling state**: no sibling's result feeds another's arguments.
Reply parts are joined by the orchestrator's OWN `_aggregate_messages` (the
joiner, reused without the `can_handle` gate).

*Refusal conditions — the path declines and the legacy chain does the whole
turn unless ALL hold*: the stand-down fired for the split reason, ≥2
substantive siblings with derivable segments, **at least one sibling actually
consult-routed**, and **EVERY sibling's final action is a rail key**. That last
one is load-bearing: a sibling the rail can't serve (`get_current_time` is not
a rail key) would be the #1896 dropped half in a new coat. Declines are logged
`inversion_multi_intent_declined` with a reason; a handled turn logs
`inversion_multi_intent_dispatched`. No new dispatch site — `MAX_DISPATCH_SITES`
stays 0, and `dispatch_workflow`'s call-site count in `intent_service.py` is
unchanged at 3 (classified-turn rail, #846 offer-acceptance seam, #300
autonomous handler).

⚠️ **Denominator, measured 2026-09-26**: **surface 1's splitter cannot emit a
WRITE or DESTRUCTIVE sibling at all** — every action in its `pattern_groups`
is a read lane and the #1527/#1756/#1794/#1881 guards make those lanes decline
a destructive ask outright. So "what are my todos and delete my hydrate
reminder" splits into ONE intent and "delete my hydrate reminder and what are
my todos" into ZERO. A destructive sibling exists only when a CONSULT produces
one. **Residual, filed not hidden**: because those two phrasings don't split,
they never reach the #1896 guard either, so the whole-message consult can
still answer the delete half and drop the read half — closing that needs the
router to return an ordered PLAN (option (b)). **#1606 is NOT closed by this
unit**: its corpus row doesn't split at surface 1, and its repo half is
`set_default_repo`, a WRITE that nobody has run Arch's three allowlist
conditions against (a separate unit-3-style entry). Regression:
`tests/unit/services/intent_service/test_inversion_multi_intent_unit4_1595.py`
(24 tests; real `detect_multiple_intents` throughout, deterministic router
stub keyed by segment).

**#1595 unit 4b (#1897/#1606) — the ADDITIVE `plan` outcome, for the turns
unit 4's own splitter can never reach (2026-09-27; grammar shape ruled by
Arch, `mailboxes/lead/read/rule-arch-to-lead-cc-ppm-1595-unit4b-…-2026-09-26.md`;
consumption wiring is Lead's, not Arch's — Arch's ruling explicitly deferred
it).** The residual named directly above (surface 1 never splits
"what are my todos and delete my hydrate reminder" at all, so unit 4's
sibling path never engages and the whole-message consult can answer one
half and drop the other) is exactly option (b): the router itself may
answer a genuinely multi-operation message as an ORDERED PLAN instead of
one operation.

*Shape (`inversion_router.py`), additive at every layer — the single-op
contract is byte-identical, never touched.* `RoutingDecision` gains
`outcome="plan"` and a new field `operations: List[Dict[str, Any]]`
(default empty; populated ONLY on a plan decision, never alongside
`operation`/`args`). `route_label` renders a plan as
`PLAN[op1→op2→...]`. The system prompt's single-op instruction becomes the
DEFAULT clause with the plan as the stated EXCEPTION — verbatim before/after
text and the exact wording rationale are in the dispatch session log
(`dev/2026/09/28/2026-09-28-0815-prog-code-log-1595-unit4b-plan-outcome.md`).
`_parse_and_validate` accepts a plan object
(`{"outcome":"plan","operations":[...]}`) and validates EVERY element
against the identical grammar a single object gets (vocabulary, no invented
names, confidence numeric/clamped) — ALL-OR-NOTHING: <2 elements, any
invalid element, a NONE/CLARIFY sentinel as an element, or <2 DISTINCT
operation names all produce the SAME parse failure a bad single object
gets (the repair path), never partial acceptance. The one-level-of-nesting
`_JSON_OBJECT_RE` regex could not represent a plan's own nesting (plan →
operations[i] → args — three brace levels) and is replaced by
`_extract_json_object`, a string-aware balanced-brace scanner — byte-identical
on every reply the old regex already matched. The repair-retry prompt (Arch
flagged this exact gap as unsolved in the grammar ruling) is now SHAPE-AWARE:
attempt 2 restates both the single-op and the plan JSON forms, so a
malformed plan on attempt 1 can still be repaired AS a plan on attempt 2
(and a malformed single object is unaffected). Regression:
`tests/unit/services/intent_service/test_inversion_router_1595.py` (10 new
tests: valid plan, nested-args parsing, <2 elements, invented op, malformed
element, duplicate-collapse, NONE/CLARIFY-as-element, both repair-retry
shapes, prompt-wording order pin).

*Consumption (`inversion_live.py` + the unit-4 rail loop in
`services/intent/intent_service.py`) — the smallest wiring that reuses unit
4's own hand-off mechanism, not a second one.* A whole-message consult
(`multi_intent_sibling is None`) that decodes a `"plan"` decision validates
EVERY element against the SAME four dispatch conditions a single operation
is checked against (live match, confidence threshold, rail-dispatchable,
the #1677 effect guard) via `_resolve_plan_for_dispatch` —
ALL-OR-NOTHING at this layer too: one ineligible element declines the WHOLE
plan (a plan element has no surface-1 Intent of its own to fall back to,
unlike a real sibling, so this is NOT the same as unit 4's "sibling the rail
can't serve declines the whole turn" — it is a *different, stricter*
necessity: nothing survives to fall back to). A fully-validated plan is
handed off exactly the way the #1896 split stand-down is: the consult still
returns `None` (no single `Intent` can represent 2+ operations) and
publishes `reason=PLAN_STAND_DOWN` plus a new
`LiveRouteProvenance.plan_operations` field for the rail loop to peek. A
sibling consult (real split path) that itself gets a plan back declines
(`plan_in_sibling_unsupported`) — no segment-within-a-segment mechanism was
built. `IntentService._maybe_dispatch_multi_intent_inversion` now accepts
EITHER hand-off reason (`MULTI_INTENT_SPLIT_STAND_DOWN` or
`PLAN_STAND_DOWN`); for a plan, `finals`/`routed_count` are built directly
from `stand_down.plan_operations` (no per-element consult loop — everything
was already validated at the whole-message consult) and then run through
the IDENTICAL shared code the split path already proved: rail-dispatchability
check, reads-first/first-write sequencing, the sequential
`_dispatch_action_rail` loop, pause-defers-the-rest, reply composition, and
provenance republish. **Known, documented gap**: a plan element carries no
independent text SEGMENT of the user's own words the way a real sibling's
claim span does. The router's own per-element `rationale` (falling back to
the bare operation name) stands in as BOTH the deferred-sibling label AND
the element's `Intent.original_message` — the latter matters beyond
cosmetics, since handler-side slot-fills that key off the message (e.g.
`destructive_confirm._named_delete_target`) need text about ONE operation;
feeding the whole multi-clause message in produced a materially worse
target-word match in manual testing during this build (`"what are my todos
and delete my hydrate reminder"` → `_named_delete_target` → `"what are
hydrate"`, a fragile 1/3-word match that happened to still clear the fuzzy
threshold, vs `"delete hydrate reminder"` → `"hydrate"`, an exact match) — a
rationale is a short paraphrase, not the user's own words, so anything that
echoes it back verbatim echoes the router's phrasing, not the user's.
Regression: `tests/unit/services/intent_service/test_inversion_live_1595.py`
(`TestPlanOutcome`, 5 tests: full hand-off + provenance shape, one ineligible
element declines the whole plan, sub-threshold declines the whole plan,
nested-plan-in-a-sibling declines, default-empty costs zero work) and
`tests/unit/services/intent_service/test_inversion_multi_intent_unit4_1595.py`
(`TestPlanOutcome` + `TestPlanMessageShape`, 6 tests: the #1897 message
verified NOT to split at surface 1, read-then-write dispatch, the confirmed
yes deletes the named row, two writes — first arms/second is named and never
queued, the non-plan-stand-down-reason guard across three decline reasons,
no-second-dispatch-site).

**Two amendments, 2026-10-02 (#1606 closed; Arch's ruling of 2026-10-01).** They
supersede two sentences above, left in place for the record:

1. **All-or-nothing has ONE exception, ruled by KIND not position.** A plan
   element that is a FLOOR-disposition **read** — registry disposition FLOOR
   *and* a read verb, both looked up mechanically through `get_disposition` /
   `get_verb` (`_is_floor_read_element`), unknown pairs get no credit — no
   longer declines the plan: it is the one element that always has a fallback,
   because the floor can always engage. It resolves with `floor: True`, no rail
   entry, no confidence threshold, and the rail loop runs it **in the reads
   phase like any read sibling** through `_handle_floor_with_context`, scoped
   to its own ask plus "the other part is being handled separately" (never the
   whole message, which would let the floor claim or contradict the rail's
   outcome). Reply composition is execution order, the rail's text verbatim.
   Two guards: a plan made ONLY of floor elements declines (`plan_all_floor`)
   so the ordinary single floor turn serves it — otherwise this is a floor
   multiplier — and every other non-live element still declines with today's
   reasons. `plan_floor_elements=N` on both the decision and dispatch lines.
   PM's #1606 sentence (`clear the reminders except for "Review the PR" — also,
   are you able to set my default repo for me conversationally?`) now routes
   `PLAN[delete_todo → get_capabilities]`: capability answer first, then the
   delete half's own #1605 carrier, nothing deleted — proven through the real
   app by `tests/e2e/test_1606_two_part_turn_floor_element_live.py` (llm-marked).
   The first live run declined `plan_not_live` because Haiku named the
   capability half `get_contextual_guidance` (CANONICAL — correctly excluded);
   the lever was `get_capabilities`' registry description, which now names
   "can you / are you able to X?".
2. **The "known, documented gap" above bit for real and is closed.** The live
   probe's delete half ran `reminder_clear`'s except-clause extraction on the
   router's rationale ("User asks clear except one destructive operation
   exclusion") and found nothing. Each plan element now carries `text` — a
   verbatim, contiguous quote of the user's words for that part (prompt rule +
   `_validate_operation_element`); the rail loop uses it as the element's
   `original_message` only when it really is a case-insensitive substring of
   the message (`inversion_plan_text_verbatim` on the Intent context), and
   falls back to the rationale otherwise — never to the whole message. The
   floor element's message is its quote plus the handled-separately note.

⚠️ **What is NOT measured here (m-43)**: every test above uses a stubbed
`inversion_router.route` — they prove the parse contract, the dispatch-time
validation, and the hand-off/rail-loop mechanism, never that the LIVE
constrained router reliably reaches for a plan on a genuinely multi-op
message, or that the new prompt clause doesn't regress single-op routing
accuracy on the ~95%+ common case (Arch's own explicit ask: "measuring
single-op routing accuracy before/after the prompt change, same discipline
as #1772"). That before/after measurement is the Lead's, run separately,
and is **pending** as of this entry — no live-corpus number is claimed by
this unit. `PIPER_INVERSION_LIVE_CATEGORIES` gates the DISPATCH-time flip as
before; nothing about the plan shape itself is behind a flag — the grammar
and parser changes are live in the router's prompt/schema as soon as this
lands, only the flip's four dispatch conditions gate whether a validated
plan actually reaches the rail loop.

**Pre-claim shadow probe (2026-09-02) — the #1668 MIRROR: surface 1's claims
made falsifiable per-pattern-list.** The narrowing schedule (PM-ratified
2026-08-29, decisions.log same date: a pre-classifier claim must meet ~100%
precision measured by shadow divergence; below-bar patterns get deleted ON
EVIDENCE) needs a measurement no existing surface produced: #1668's
counterfactual runs on INVERSION-routed turns, and the #1595 router shadow on
legacy turns compares against the turn's production LABEL without saying which
`*PATTERNS` list claimed it. `services/intent_service/preclaim_shadow.py`
closes that: on a turn surface 1 CLAIMS — at BOTH entry surfaces, wired at the
two claim sites in `classifier.py` (`classify`'s `pre_classify` branch and
`classify_multiple`'s `detect_multiple_intents` branch; a cached repeat
returns without re-claiming and is deliberately not re-sampled) — under
sampling (`PIPER_PRECLAIM_SHADOW` "1"/"true" enables, default OFF = pinned
byte-identical; `PIPER_PRECLAIM_SHADOW_SAMPLE` rate, default 1.0; the shared
`PIPER_INVERSION_LOG_UTTERANCE` privacy knob — DEFAULT OFF since 2026-10-13, PM: "keep only fingerprints of logs"; owned by `services/utils/utterance_log.py`, which every text-logging site reads: the three inversion telemetry surfaces, the pre-classifier's input lines, `process_intent`'s "Processing intent" line, the classification cache lines, and the document/Notion search queries), a fire-and-forget task runs ONE
constrained-router call and logs `preclaim_shadow_agreement` /
`_disagreement` / `_incomparable` carrying **the claiming pattern-list name**
(threaded via `PreClassifier.pre_classify_with_pattern_list` — `pre_classify`
is now a byte-identical delegator over it — and
`MultiIntentResult.pattern_lists`, aligned post-subsumption; the two claim
sites without a class-level list report `MILESTONE_STATUS_INLINE_PATTERNS` and
the helper-guarded lanes their underlying lists), the pre-claimed
category/action, the router's operation/outcome/confidence, and alias-resolved
agreement. Layer statement on every line (m-43): the router is consulted
STATELESS (no session snapshot) — the same zero-state layer at which the
patterns themselves claim. Incomparability is its own bucket, never folded
into either side (m-44): `router_refused`/`router_error`, and
`claimed_action_outside_grammar` for a claim the grammar cannot express
(agreement impossible by construction). Observer only: the module joins
`TestInversionShadowNoExecutionBoundary`'s allowlist as the third named file;
nothing dispatches; measurement changes NO claims — narrowing happens later,
in reviewed commits, each citing its probe rows (the 08-09 condition). Cost:
one Haiku-class call per sampled claimed turn, bounded by the sample rate;
zero latency (never awaited). The readout the schedule reads:
`scripts/preclaim_shadow_report.py` (no LLM — parses the telemetry lines;
per-pattern-list claim counts, agreement rates, precision =
agree/(agree+disagree) with incomparables shown beside the denominator, and
the precision-vs-bar verdict per list, bar default 1.0). Pins:
`tests/unit/services/intent_service/test_preclaim_shadow.py` (default-off
byte-identical with explosive router, exactly-one-consult +
transcript-identical, fail-open, identity threading across ≥3 lists on both
entry surfaces, comparison semantics, report shape).

**Phase 2.2 prerequisites landed 2026-08-19 (issues 1665 + 1664, gate-doc
caveats)**: (a) every #846 arm site now stores its ALREADY-RENDERED ask on
the offer record (`offer["question"]` — the exact copy the user saw that
turn; re-arm seams update it as the open question changes state), so the
live snapshot's `pending_offer_question` matches the Phase-2.1 fixtures'
strength instead of serializing "(question text unavailable)"; and (b)
`pending_offer_is_confirm` derives from the offer KIND via
`destructive_confirm.offer_is_confirm` — the #1650 confirm-kind table in ONE
place (destructive confirms now kind-stamped `destructive_action_confirmation`,
reminder-clear delete confirms, consent checks, the unmapped-status close
confirm, the drafted-issue ready-to-file state, the closed-default repo
bind) — never from the carrier `workflow_type`, which the OPEN repo question
also rides (the 1664 defect: a which-repo ask rendered "(yes/no confirm)").
The verb question and open repo question are pinned NOT-confirm. Regression:
`tests/unit/services/intent_service/test_rendered_ask_1665.py` (per-arm-site
stored-copy-equals-said pins + the kind-table pins).

### GitHub writes: the #2097 confirm, and a refused write is a refusal (#2205, 2026-10-29)

A GitHub write over the connector (`GitHubMCPSpatialAdapter._verified_write`: create, update, close, reopen, comment) ends in one of five buckets, each raised by `GitHubIntegrationRouter._try_connector_write` and rendered by `IntentService._unverified_write_result`: verified (the reply quotes the number); #2106 `GitHubWriteRefused` (our MCP server does not offer the tool); #1858 `GitHubIssueNotFound` (both legs say 404); **#2205 `GitHubWriteRejected`** (GitHub itself answered a 4xx other than 401/404, as its JSON error body or go-github's in-band error text: 410 "Issues are disabled for this repo", 403, 422); and the unverified hedge, which is now only for the genuinely unknown case (no body, a 5xx, a transport error, a body with no number that the #2097 list/title confirm cannot tie to this write). A rejected write returns before the #2097 title confirm and the read-back: there is nothing to confirm. GitHub's `message` is carried verbatim, never paraphrased: a refused create says "GitHub wouldn't create it in <owner/repo>: <message>. Tell me another repository and I'll try there."; any other refused write says "GitHub wouldn't <verb> #N in <owner/repo>: <message>." (verb from the call itself: update, close, reopen, comment on); `intent_data` carries `write_refused`, `github_status`, `github_message`, `repository`. A definite refusal of a create also sets `ConversationContext.last_create_refused_repo` (owner/session scoped, in-memory, cleared by the next create that lands), and `_handle_review_issue_query`'s no-number branch reads it BEFORE the #2114 ledger referent, so "Show me that issue." after a refused create says "I couldn't find an issue to show, because the last create in <repo> didn't go through. Give me an issue number, or ask me to create it again." (an earlier landed create is not "that issue"). The reopen handler now routes its errors through the same renderer as close, comment and update. Regression: `tests/unit/services/intent_service/test_github_write_rejected_2205.py`. Landed 2026-10-29 16:2x PT in 24d21d332d (the six-commit branch `claude/lead-2205`: 3c282cc376, 42d05cd4df, 3d1073e68e, 0c5e5a552d, 3ac12313be, 770406a58b), with the two pre-2205 pins in `tests/intent/test_execution_analysis_handlers.py` rewritten in 1bf24cf4c8 (CI Tests run 40981709903 green, both jobs).

**The write target must be user-designated (#2205 part 2; Arch 2026-10-29 13:48, CXO's line 13:54).** The GitHub default carries its source in the same `connector_configs` JSON blob (`default_repository_source`, no schema change): `user` (chat `set_default_repo`, a Settings save of a new or changed value, the answer to the write ask, the setup wizard; a Settings re-save that leaves an `auto` or source-less value unchanged keeps its source, CXO 15:25 on Arch's lean) or `auto` (#1314's pick at OAuth first-run and #1590's read-time recovery, both via `apply_default_default_if_unset`). `repo_resolver.get_user_write_target` returns the default only when its source is `user`; a legacy default with no source counts as not `user`, so each existing user is asked once. The create, close, reopen, comment and update handlers, when the turn names no repository, call `IntentService._write_target_ask`: with no user-designated default it arms the #1567 repo-question carrier (kind `issue_repo_question`, with `persist_default`) and asks "Which repository should I create this in? Say owner/name, and I'll keep it as your default." (issue-anchored writes: "Which repository is #N in? Say owner/name, and I'll keep it as your default."). No write is called before the answer; `_bind_and_dispatch` stores the answer as the default with source `user`, then re-dispatches the held write there. With no session there is no question (Gap-2): a statement says to name the repository. Reads are unchanged: `resolve_repo` still serves an auto default, named in the header (#2194). Test suites written before the source existed get a filename-scoped fixture in `tests/unit/services/intent_service/conftest.py` that treats their configured default as user-designated. Regression: `test_write_target_designated_2205.py`. Landed 2026-10-29 16:2x PT in 24d21d332d (the six-commit branch `claude/lead-2205`: 3c282cc376, 42d05cd4df, 3d1073e68e, 0c5e5a552d, 3ac12313be, 770406a58b), with the two pre-2205 pins in `tests/intent/test_execution_analysis_handlers.py` rewritten in 1bf24cf4c8 (CI Tests run 40981709903 green, both jobs).

**The router is the choke point (#2205, Arch's GO conditions 2026-10-29 14:39).** `GitHubIntegrationRouter.create_issue`, `update_issue` (close and reopen ride it) and `add_comment`, when called with no repository, resolve through `_resolve_write_target` → `get_user_write_target`, never `_resolve_default_repo` (which keeps `resolve_repo`'s auto default, env fallback and recovery for reads). With no user-designated default, or no principal, they raise `GitHubWriteTargetUndesignated` before any connector call; `_unverified_write_result` renders it as the no-session line (nothing written, no unarmed question), so a handler that let a write through still never guesses. `ConnectorConfigService.set_default_repo(..., *, source)` takes `source` keyword-required with no default and accepts only `user` or `auto`; every caller passes it (chat `_handle_set_default_repo`, the write-ask answer and the wizard `user`; `apply_default_default_if_unset` `auto`; the Settings route writes the key itself). The write ask never carries a `default_repo` (it is filled only for a failed user-named lookup), so a bare "yes" to it re-dispatches and re-asks; it never binds the auto pick. Not changed: `StandupWorkflowSkill._process_github_items` reads the default with any source, but its only caller is `cli/commands/standup.py`, which passes `user_id="xian"` (not a UUID), so it returns "No GitHub repo configured" before any write. One other route could reach the refusal until issue 2912 removed it with the suggestions card that was its only caller (the command and its sentence, `services/actions/`, were then removed whole by issue 2925 on 2026-12-30; what follows is history): `POST /api/v1/learning/patterns/{id}/execute` → `ActionRegistry` `create_github_issue` → `GithubIssueCommand` → `GitHubDomainService.create_issue` with a bare repo name (no owner; that router has no principal). `GithubIssueCommand` rendered it as CXO's sentence (15:51) "Nothing was created. This pattern names a repository without its owner. Use owner/name." in `message` and `error`, the exception text in `detail`; the route answered `success: true` for any command error (#2208). The no-session line itself fires only after a handler's `is_available()` returned True (a GitHub credential exists), so it is never shown to someone with no GitHub connection. Regression: `test_github_write_rejected_2205.py` (router and renderer classes, `TestLearnedPatternBareRepoSaysCxosSentence`), `test_write_target_designated_2205.py` (`TestSourceIsRequired`, `TestTheWriteAskOffersNoDefaultToBind`). Landed 2026-10-29 16:2x PT in 24d21d332d (the six-commit branch `claude/lead-2205`: 3c282cc376, 42d05cd4df, 3d1073e68e, 0c5e5a552d, 3ac12313be, 770406a58b), with the two pre-2205 pins in `tests/intent/test_execution_analysis_handlers.py` rewritten in 1bf24cf4c8 (CI Tests run 40981709903 green, both jobs).

**Close and reopen: repository first, then a confirm that names it (#2205, CXO 2026-10-29 15:25).** `build_close_reopen_confirmation` (`destructive_confirm.py`, the #1959 rail gate) no longer consults `_resolve_default_repository` (which includes the auto pick) for a turn that names no repository: it takes `get_user_write_target`, and with none it arms the #1567 repo-question carrier first (since issue 2446, only once the credential resolver has answered connected; see that section) (`_repository_first_offer`: "Which repository is #N in? Say owner/name, and I'll keep it as your default.", `persist_default`, `then_confirm`). At the answer, `repo_clarification._bind_and_dispatch` stores the default as `user` and, for `then_confirm`, runs the same gate again with the repository bound (`_arm_confirm_naming_repo`) and arms its confirm instead of firing the write. Whenever the repository is known, the confirm names it through the display-only `confirm_repository` context key: "Close issue #N 'title' in owner/name? (yes/no)" (reopen alike). "yes" acts on the bound repository, or for a user default on the same default the router resolves. No write precedes both answers. Regression: `test_write_target_designated_2205.py` (`TestCloseAsksTheRepositoryFirst`, `TestSettingsResave`). Landed 2026-10-29 16:2x PT in 24d21d332d (the six-commit branch `claude/lead-2205`: 3c282cc376, 42d05cd4df, 3d1073e68e, 0c5e5a552d, 3ac12313be, 770406a58b), with the two pre-2205 pins in `tests/intent/test_execution_analysis_handlers.py` rewritten in 1bf24cf4c8 (CI Tests run 40981709903 green, both jobs).

**The wizard's repository is the user's default (#2205 part 3; Arch 2026-10-29 13:58).** `create_setup_project` (`web/api/routes/setup.py`) still creates the `Repository` row and its primary project link (those have readers: the project domain model's `repository_links`, `canonical_handlers.py`, `web/api/routes/repositories.py`), and now also writes the repo as the user's default with source `user`, unless a `user` default already exists. One store, one resolver: no project-scoped read path is revived in `resolve_repo` (retired by #1315). It is stored even before GitHub is connected (validation cannot run then); a refused write later says GitHub's reason. Existing accounts are not backfilled from old links; they get the write ask once. Side effect on A1's greeting: the floor's `github_repo_unconfigured` directive is armed only when `ContextAssembler._github_repo_resolves` is False, which the wizard default now prevents; the separate `github_connected` fact still renders "GitHub: not connected". Regression: `test_wizard_repo_is_user_default_2205.py`. Landed 2026-10-29 16:2x PT in 24d21d332d (the six-commit branch `claude/lead-2205`: 3c282cc376, 42d05cd4df, 3d1073e68e, 0c5e5a552d, 3ac12313be, 770406a58b), with the two pre-2205 pins in `tests/intent/test_execution_analysis_handlers.py` rewritten in 1bf24cf4c8 (CI Tests run 40981709903 green, both jobs).

### The STATUS floor gather states a failed read (#2151 FLOOR-ABSENT, 2026-10-29)

Arch's 2026-10-29 21:08 ruling (decisions.log) puts the #1425/#1717 rule on `ContextAssembler._gather_status_priority_context`, the floor baseline behind "what am I working on?": a read that failed reaches the floor prompt as a stated failure, through a flag registered in `SOURCE_FAILED_FLAGS`, so the aggregate line names it ("DATA CHECKS FAILED this turn — could not check: …"). A read that was not performed (no principal, GitHub not connected, `_github_read_not_performed`) arms nothing, and only a verified read says "none" or "not configured". The GitHub reads (open issues, blocked items, milestones, recent repository activity), the connection check (`integrations`), the pending todos and the calendar already armed their flags. Two reads still went quiet. First, the user context: `UserContextService` swallowed a failed projects or preferences DB read and served PIPER.md's projects and priorities as the user's. Its loaders now return None on a failed read, `UserContext` carries `projects_read_failed` and `preferences_read_failed`, and a failed context is never cached. `_compute_user_context` raises `_UserContextReadFailed` with the parts that were read, and the gather arms `projects_source_failed` ("projects") or the new `priorities_source_failed` ("priorities"). Second, the default repo under the open-issues read: `resolve_repo` reads it best-effort, so a failed DB read became "GitHub repository: not configured for this user". `_github_repo_resolves` now re-reads it with `get_user_default_repo_and_source(strict=True)`, and a failure arms `open_issues_source_failed`. The forcing test's three `_GH_STATUS_FLOOR` rows name the registered labels of the reads they fail. They had expected one check called "GitHub", which no STATUS read registers. `KNOWN_RED` goes from 14 to 11. Pins: `tests/unit/services/intent_service/test_status_gather_floor_absent_2151.py`. Landed: 2026-10-30, code 3857e717da, merged to main by Lead, landing 5 of 6; CXO's "priorities" PASS 2026-10-29 21:49.

The denominator for these read-claim states is computed, never hand-listed: `scripts/read_claim_inventory.py` walks the rail, the legacy mapping and the floor's sources and joins them with the classification in `docs/internal/architecture/current/read-claim-inventory.yaml` (#2151 step 1, 2026-10-23).

### `analyze_repository` has its own handler and an armed list ask (#2270, 2026-11-07/08)

"Look at this repository, give me feedback" (`analysis/analyze_repository`) used to floor over the gathered baseline, so turn 1 varied (a read, an ask, a request to paste a document) and nothing recorded the read. Now (Arch 11-07 20:14, router-hidden, the #2132 ratchet at 2) `_handle_analyze_repository` resolves one repo (#1641's order), reads its open issues and milestones, calls `record_read`, and floors over that read alone (`domain_context["repository_read"]`). When code chose the repo (the default), a fixed first line names it, and an exact `Looking at {owner/repo}…` opening of the composed body is dropped (Arch 11-08, exact match on code-held strings only). A failed, unlisted `word/word` always asks (Arch 20:38).
- **The ask is CXO's numbered list** (`repo_clarification.listed_repo_question`): every linked GitHub repo (`RepositoryRepository.list_by_owner`), numbered, with the never-mind line. The carrier stores `listed_repos`. On the answer turn a bare number binds its line, a bare name of one listed line binds it, and a project name binds that project's own linked repo (or says it has none). None linked: CXO's line. An unreadable list keeps the open ask, and project names still bind.
- **An unbound answer re-asks once (Arch 11-08 07:18).** The carrier notes an answer to the analysis ask that bound nothing (never a decline, a bare exit or a state question). If the turn then reaches a floor door (`_handle_unknown_intent` with no `domain_context`, or `_handle_floor_with_context`) on an action that isn't a registered rail op, the door answers before any model call (Arch 11-08 08:48) with `I couldn't find "{their words}" among your repositories or projects.` and the same question, re-armed, stamped `analysis/analyze_repository`. The second miss drops the ask in CXO's words. A rail op, including one whose handler is the floor, means a new request and stands; a note that never reaches a floor is cleared in `process_intent`'s `finally`. Every analyze read also drops a composed first line `Looking at {owner/repo} —` (exact repo, ends in a dash; Arch 08:49). Pins: `test_analyze_repository_2270.py`.

### The floor's LLM-ERROR path — a fifth, orthogonal classification, not a
### routing surface (#1872, 2026-09-24)

Distinct from the four dispatch surfaces above: this is what happens when
surface 4's OWN LLM call (`llm.complete(...)` inside
`ConversationalFloor.respond()`) itself raises, not how a turn gets routed.
Included here because it decides the floor's user-facing COPY on an outage —
squarely "LLM responses" per this doc's own consult rule — and because #1872
found the same two-classifier-drift shape the rest of this doc tracks for
routing.

**The producer** (`services/llm/clients.py::LLMClient._complete_raw`): when
every attempted provider (primary + consent-filtered fallbacks) fails, it
used to raise a bare `RuntimeError("All configured LLM providers failed.
Details: <provider>: <reason>; ...")`. That ONE string wraps three different
truths — zero providers actually attempted, a configured provider's
credential rejected, a transient connection failure — and the floor's own
classifier didn't recognize its own trigger (`no_provider` keyed on "not
configured"/"no llm provider", neither substring present), so every terminal
LLM failure fell to `transient` ("try again in a moment") regardless of
cause. #1872 fixes this AT THE PRODUCER, not with a smarter string pattern
(a one-line pattern can't honestly cover three causes behind one string):
`_complete_raw` now raises a typed `AllProvidersFailed(RuntimeError)`
carrying `attempts: list[tuple[provider, reason]]`, `.no_providers` (an
honest fact read off `attempts`, never inferred from text), and
`.primary_reason` (the first/primary provider's own failure text).
`str(exc)` stays BYTE-IDENTICAL to the pre-#1872 message, so every existing
string-matching consumer (the web route's `_extract_degradation_message` in
`web/api/routes/intent.py`, the translator's own pattern table, every
pre-#1872 test) keeps working unchanged.

**Two classifiers exist for this family and can drift** — the same failure
class this doc's "vocabularies" section tracks for routing action names,
here for error copy:
  - `services/intent_service/conversational_floor.py::_classify_llm_error` —
    picks a `FLOOR_FALLBACK_*` chat message (8 buckets: `consent_unreadable`,
    `quota_exhausted`, `no_provider`, `not_configured`,
    `insufficient_permission`, `rejected_credential`, `config_endpoint`,
    `transient`).
  - `services/ui_messages/user_friendly_errors.py::make_error_user_friendly`
    — picks a translator `category` (`llm_key`/`llm`/generic HTTP buckets),
    reused at key-validation time (`humanize_validation_result`) and by the
    web route's degradation extractor.

#1872 unifies the TEXT half: `_classify_llm_error` now classifies from the
exception's TYPE first (the two checks that can only ever live in the floor
— `isinstance(error, ConsentUnreadableError)`, `isinstance(error,
AllProvidersFailed)` → `no_provider` if `.no_providers` else classify
`.primary_reason`) and delegates everything else to a NEW shared function,
`classify_llm_error_text(text) -> bucket`, exported from
`user_friendly_errors.py` — branch order preserved verbatim from the old
floor code. The translator's OWN pattern-table decision (`category`) is
UNCHANGED and not merged into this function; the two vocabularies stay
related, not identical. Same commit adds Gemini's real invalid-key wording
(`API_KEY_INVALID` / "API key not valid", HTTP 400) to a shared
`INVALID_KEY_PATTERN` (built from `GEMINI_INVALID_KEY_PATTERN`) consulted by
BOTH classifiers — a gap neither recognized before.

**Where the two DISAGREE, #1872 does not pick a winner** (explicit issue
instruction): the pinned mismatch table in
`tests/unit/services/intent_service/test_llm_error_classifier_agreement_1870.py`
only shrinks where the TYPED exception (or the new shared Gemini pattern)
makes the resolution unambiguous — the floor's own real production trigger
(finding (a): zero-providers / rejected-credential / transient now
correctly separated for the TYPED path) and the shared Gemini gap (finding
(d)). Two disagreements stay deliberately unresolved and are CXO/PM copy
calls, not defects: (b) bare status-word text ("Unauthorized" alone) — the
floor's broader substring net correctly catches it, the translator's
narrower LLM-key patterns don't and fall to a non-LLM-aware generic "auth"
category; (c) config-endpoint (stale model ID / 404) text — the floor has a
dedicated honest bucket, the translator falls to a generic "unknown"/"api"
bucket. A resolved mismatch that regresses fails the pinned test file
loudly, by design.

## Reading the chain by what each surface DECIDES (ADR-080, 2026-10-06)

The chain above is ordered by *when* a surface runs. ADR-080 adds a second axis, *what a surface is allowed to decide*, and it is the one to apply when
you are deciding where a change belongs. **The LLM decides meaning; code decides permission, checks that meaning against real data, and shows the user
before it acts.** Two kinds of deterministic code grew around the LLM and were discussed as one thing: **permission code** (what is allowed, and safe) and
**interpretation code** (what the user meant). The first is permanent. The second only shrinks.

| Step (ADR-080) | Decided by | Where it lives in the chain | Direction |
|---|---|---|---|
| **Interpret**: which operation, which items, which verb sense, answer-vs-new-ask (D1) | The LLM, carried as structured args | The inversion router consult (`inversion_live.py`, sits before `classify_multiple`), and surface 2, the LLM classifier. The router writes `context["inversion_args"]` (`targets`, `exclude`) on the Intent | Grows, by corpus rows and router descriptions |
| **Interpret, by code (legacy)** | Regex, keyword lists, substring sniffs | **Surface 1** (pre-classifier `*PATTERNS`), the handler-side slot-fills, and the surface-4 floor-internal binders (`todo-floor-binding`, `reminder-clear-binding`, 26 at introduction on 2026-10-05) | **Only shrinks** (D6): `TestExtractionPatternRatchet` and the binder counts. Each args flip retires the binders it replaces in the same lane |
| **Resolve**: check the interpretation against the user's real data; ask on anything unresolved (D2) | Code, by lookup | The **rail handler**, owner-scoped (ADR-079). Also Stage 0 (the B3 ledger read, `session_activity`) for session-relative referents, and the numbered-list recall for "the first three" (D5: what was just shown is state code recorded, never something the router sees). First `inversion_args` consumer: `handle_complete_todo_targets` (#1943) | Permanent |
| **Permit** (D3) | Code, never the LLM | **Surface 3**: the entry's declared effect class (one rail entry per effect class), the #1509 consent gate, the #1190 destructive confirm, the #1677 write allowlist, the live flag (`PIPER_INVERSION_LIVE_CATEGORIES`). Ownership (ADR-079) at every data read. CI and deploy gates outside the chain | Permanent |
| **Show before acting** (D4) | Code | The #1190 pending-action carrier (kind `confirm_pending_action`, the #846 session store). Anything touching 2+ items, carrying an exclusion, or destructive is confirmed with an enumeration of exactly what will and won't be touched. A crisp "yes" (`detect_confirm_response`, #1650) re-dispatches the ORIGINAL intent through the rail, so that op's own permission gates run | Permanent |
| **Execute** | The rail handler | Surface 3 handler body; surface 4's category handlers and floor for what is not railed. The reply names what was done | n/a |

Three consequences for people changing this stack:

1. **A new failing phrasing is a corpus row and a router description change, not a pattern.** If your change adds code that guesses what the user meant,
   it does not belong in surface 1, a slot-fill, or a binder (ADR-080 D1; the extraction-ratchet corollary in CLAUDE.md). Surface 4's floor is not a
   place to park the guess either.
2. **A resolver for a verb-ambiguous family** (e.g. "clear") is a **resolver rail entry**: it mutates nothing, resolves the verb (ask, or the user's stored
   default), and re-enters the rail as the concrete op, which then meets its own permission gates (D3). Rail-procedure rule 5 below.
3. **The router stays stateless** (ADR-078 D4, ADR-080 D5). If a change makes the router read session state, resolve in code at the Resolve step instead. One named exception (ADR-083 D5, accepted 2026-11-07 on xian's go): when the router CLARIFYs right after a numbered list, `list_consult.consult_on_clarify` makes ONE more call carrying only the list's kind and line count, and accepts it only as complete_todo/delete_todo with positional targets inside the list; every first call (live and shadow) drops the fact (`without_list_fact`). Those turns log `inversion_live_decision` and `inversion_live_d5_consult` at warning with elapsed_ms (#2318).
   **Second named exception, ADR-083 D6: accepted (xian's GO through Exec, 2026-11-27) and landed on main `434a7e156a` (2026-11-27; Arch read the landing: consult code byte-identical to the reviewed head `1d7803e88e`); not yet on beta until its own promotion** (issue 2425, Arch's "the lever for 2425" and its part-2 rulings; scope is the "my <name> project" form, the "the <name> project" form is issue 2461): `project_consult.consult_projects_on_clarify` runs in `consult_inversion_live` after D5, and **only when D5 is not in scope** (`list_consult.in_scope(snapshot)` False, D5's own condition): one consult per turn, so a turn after a numbered list makes no project read and no second extra call, whatever D5 answered. It fires on a CLARIFY when the principal has stored projects (2297's owner-scoped `_active_projects` read; a failed read, no principal or zero projects means no call). The second call's block is the main call's block plus one fact line, `STORED PROJECTS: "A", "B"` (up to 20 names, sorted, each whitespace-collapsed, control characters dropped, clipped at 60 characters, JSON-quoted). Code accepts it only as `create_todo` whose `project` arg equals exactly one stored name ignoring case (2297's `exact_matches`, against the stored names, never the prompt text), that 2297's `router_project_name` and the handler's `_router_todo_text` both read back non-empty; the decision then carries the stored spelling and goes through the normal dispatch gates and the 2297 attach path. **D6 amendment (issue 2426; xian's word through Exec, 2026-12-18):** it also accepts `list_todos_query` whose `project` arg equals exactly one shown stored name ignoring case and that `router_project_name` reads back; no title is asked of it. That answer is a read: it goes to the 2424 handler (`project_todos_read.list_todos_for_router_project`), which resolves the name itself. The acceptance set is `project_consult.CONSULT_OPERATIONS`, one write and one read, pinned in `test_project_consult_list_read_2426.py`. Anything else, a timeout (its own `PROJECT_CONSULT_CEILING_S`, 2.0 s, one deadline over the read and the call; D5 keeps 1.5 s) or an error keeps the first decision object. Logs `inversion_live_project_consult` at warning (no message text, no names). Screen: `scripts/inversion_router_control.py --projects "Launch,…"`, and `--corpus [--offset N --limit N] [--dry-run]` for the full-corpus run. The "my" sentinel is recorded as a stateful corpus row: pair `my-project-todo` in `tests/fixtures/inversion_corpus_phase2_armed.yaml` (field `stored_projects`, consult state, not a snapshot field; `expected_args: {"project": "Launch"}`), which `scripts/inversion_phase2_gate.py` routes through the live consult and scores on the final decision. **The project namer (issue 2934; Arch's ruling 2026-12-31, mail 01MB6E00MZX4TGDXBNGTQCEQYX; built, not yet served).** The consult above is a second routing call with one fact line attached, and its answer turns on what else that line holds: measured 2026-12-31, the same sentence got its project 6 of 6 with six stored names and 0 of 6 with two. So a turn can still reach the router-hidden project-to-do entries (`project_todos_read.CLASSIFIER_ACTION_NAMES`) with no project named, after a NONE or after a CLARIFY whose consult kept it. Before that entry arms its "which project?" question, `project_namer.name_project` makes one small call on its own task type (`project_namer`, light tier, a 2.0 s ceiling): it is given the message and the same fact line (`project_fact_line`), no session block, and answers one listed name or null. Code accepts only an answer equal to exactly one stored name among those listed (`exact_matches`); the entry then re-checks that project under the turn's principal and shows its open to-dos by 2301's render. Anything else (out of scope, a timeout, a failed call, a reply out of shape, null, no match, two matches, a project gone at the re-check) leaves the entry's question unchanged. Scope is the turn's own provenance reading `router_none` or `router_clarify`; a turn the router never judged (armed, popped, split) is out. It is not a path into `route()` and 2426's consult is unchanged. On the NONE road it is the turn's one extra model call; on the CLARIFY road it is a second, which Arch accepted for this case. It writes nothing and arms nothing; its log line (`project_namer_call`, warning) holds counts and flags only. An earlier version of this fix asked the router a second time at the hidden entry (issue 2683's branch); its run met 4 of 10 cells and it was not landed. The measured run against CXO's bar is `scripts/project_namer_run_2934.py`.

**Review checklist** (ADR-080, five questions): (1) does this add code that guesses meaning? Not allowed. (2) Does a handler act on an interpretation without
resolving it against real data? Add D2 resolution and ask on the unresolved. (3) Does a multi-item, excluding or destructive change act without an enumerating
confirm? D4. (4) Is the LLM being asked a permission question? Move it to code. (5) Does the change make the router depend on session state? D5.

**Standing rules for every deletion / rail lane** (Arch, 2026-10-06, collected at `dev/2026/09/25/inversion-epic0-remaining-scope-2026-09-25.md`, section
"Deletion and rail procedure: standing rules"; each is dated in `decisions.log`). Read that section before starting a lane. The nine, in one line each: score on
the SERVED model and print it; per-row reasoning, not per-bucket; surface-2 credit needs N=5 per phrase, all agreeing, category-dispatched only; deletion
safety is effect-aware (no sample may land a WRITE/DESTRUCTIVE op, #1933); one rail entry per effect class, and a verb-only resolver re-enters as the concrete
op; the rail owns rail keys, and every adapter reproduces its canonical handler's surroundings; **any catalog change runs the FULL corpus in the same lane,
flipped or not** (#1951 is what skipping this costs); "ready for PM" means the served answer, not the route; before ruling on a gate or predicate change,
enumerate every caller and read the fallback. This paragraph is a pointer: if it and the scope doc disagree, the scope doc is the source.

Full decision record: `docs/internal/architecture/adrs/adr-080-llm-decides-meaning-code-decides-permission.md`. Source memo:
`docs/internal/architecture/current/llm-decides-meaning-code-decides-permission-2026-10-05.md`.

## The vocabularies (where action names live)

1. **Prompt vocabulary** — action names the classifier prompt suggests (`services/prompts.py`, ~17).
2. **`ACTION_REGISTRY`** — `services/intent_service/action_registry.py`, the documented
   canonical (category, action) pairs (~43). SSOT-in-waiting (#1283 AC-4, Arch).
3. **Rail keys** — `workflow_entries.py` registrations (102 incl. aliases, 2026-08-02).
4. **Floor/pre-classifier names** — action strings matched inside surface-1 and surface-4
   code. Not statically enumerable; the accounting lives in
   `tests/unit/services/intent_service/test_routing_vocabulary_1283.py::KNOWN_OFF_RAIL`.
5. **The Inversion router's grammar** (`derive_routing_grammar`, `inversion_router.py`) — **two
   sources, in order: the rail entries PLUS every `ACTION_REGISTRY` canonical pair with no rail key**
   (the FLOOR/CANONICAL ops, each with its `ACTION_DESCRIPTIONS` text; a registry op is skipped only
   when a synonymous rail canonical already covers it). So a FLOOR op without an adapter — `get_project_status`,
   `get_top_priority` — IS a name the router can emit, alone or inside a plan, and
   `_resolve_plan_for_dispatch` already credits it as a floor element (#1606). **A `read_floor` adapter
   changes dispatch and the scorer's lenient-FLOOR rule, not whether the router can name the op.** The lever
   for a FLOOR op the router under-names is its registry description (Family-1 enrichment), measured by the
   full run like any router input. Recorded 2026-10-11 after Lead and Arch both built a #1984 ruling on the
   opposite premise; the fact lived only in the function's docstring until this line.

   **Catalog render order is an append-only ledger (#2195, Arch's ruling decisions.log 2026-10-29
   19:39; Landed: 2026-10-30, code b9aeb1ab85 + 697160f68d, merged to main by Lead after PA's row 2 END).** The two sources above decide which ops exist; they no longer decide
   the order. `derive_routing_grammar` passes its ops through `order_operations`
   (`services/intent_service/router_catalog_order.py`) just before building the grammar: ops named in
   `CATALOG_ORDER_LEDGER` render at their ledger slot whichever pass produced them (so an op that gains
   a rail entry, such as `get_project_status`, keeps its slot), and an op the ledger does not name
   renders after all ledger ops, in derivation order. The ledger's 72 names were generated once from
   main's render on 2026-10-29 (rail ops in registration order, then registry-only ops), so the
   rendered router request did not change: 616/616 corpus requests byte-identical
   (`scripts/router_batch.py render --corpus`, cmp equal). Why: measured that day, a line's position in
   the catalog is a routing variable on the served model (a pure reorder flipped the link_repo
   sentinel ×6; a sort by name lost 18 rows of the full run). Rules: a new op is appended at the end;
   no name moves or is removed without a rule-7 full run; a stale name is skipped.
   `tests/unit/services/intent_service/test_router_catalog_order_2195.py` fails on a derived op missing
   from the ledger (append it) or a ledger name with no op (stale), and pins that a rail entry for
   `get_project_status` leaves the request byte-identical.

   **`get_project_status` has a READ rail entry in `read_floor_2` (#2195, 2026-10-29; Arch: entry GO once the ledger held the order; option (b) 21:08 put its forcing row behind the 2151 fix; Landed: 2026-10-30, code 222d3c15ce + 04c2970eb6 + cc987445d5 + 5052fa85b6 + 84e2cc28b6, cherry-picked onto main by Lead after landing 5, landing 6 of 6).** The entry is prompt-neutral under the ledger (the op already rendered from the registry; the corpus render is byte-identical to main's 616 requests) and dispatch-inert at the live floor (its ×6 confidence 0.72 sits under `DEFAULT_MIN_CONFIDENCE` 0.8, and the pre-classifier literal still claims the phrase). It satisfies the registry pins: the read_floor_2 census, the deletion census, the surface-2 pins (moved to `get_top_priority` with `PRIORITY_CLAIM`), the inventory row, CXO's `RAIL_READ_SOURCES` pair ("your project status", "where things stand"), and the #2151 forcing row `Force(_GH_STATUS_FLOOR, "give me a project overview", floor_checks=_GH_STATUS_CHECKS)` on the registered labels, green with `KNOWN_RED_CEILING` 11. Scorer note: with this entry the 2026-10-02 read_floor clause no longer treats a lenient NONE/CLARIFY as MATCH for `get_project_status`, so main's 495/550 re-scores to 491/550 at identical router output; **491/550 is the comparison baseline for the four get_project_status rows** from here on (`controls/2195-entry-rescore-of-main-results-2026-10-29.md`).

**Enforcement**: that same test is the no-LLM ratchet — every registry canonical must be
rail-registered or explicitly ledgered as off-rail-but-surface-handled; the ledger only
shrinks; corpus expectations must name known actions. The LLM half (behavioral corpus,
`tests/fixtures/routing_corpus_1283.yaml` + `scripts/routing_probe_1283.py`) runs
out-of-CI on cost grounds, gated on Arch ratification.

**Product-inward enforcement (#1433, 2026-08-02)**: the registry-outward lint's missing
half is the CHAT_POINTERS reachability ratchet —
`tests/test_architecture_enforcement.py::TestChatPointersReachabilityRatchet`. The ledger
itself lives in `services/intent_service/chat_pointers.py` (moved 2026-08-03, #1428) —
a single source imported by BOTH the ratchet and the product's "what can you do?" answer
path (`context_assembler._gather_identity_context` derives the DISCOVERY/IDENTITY
capability list from the ledger's POINTER rows via `capability_answer_lines()`, replacing
the rail-descriptions-only build that understated capabilities and leaked internal
markers like "(#1124)" — census F8). **#2245 (2026-10-31):** the answer's base is
`chat_pointers.answer_utterances()`, which is `pointer_utterances()` minus every utterance
whose ledger rows all name a connector outside `BETA_OFFERED_CONNECTORS` (keys
`integration:<name>` and `page:/settings/integrations/<name>`, decided from the key, never
the words); both renderers (`capability_answer_lines` and
`capability_legibility.capability_answer_lines_with_outwardness`, the served #2236 reply)
use it, nothing is added in a dropped line's place, and the ledger, the ratchet's
denominator and the #1462 catalog examples are untouched, so "connect my slack" still
routes to its #2237 refusal while the answer stops suggesting it. Pins:
`test_capability_list_offered_connectors_2245.py`. **Issue 2798 (2026-12-24; Arch
01MAMP72FW, CXO 01MAMNTCM7):** the answer now opens with `CAPABILITY_OPERATION_LINES`
(what a person can do with their to-dos and reminders: operations the model routes, which
a POINTER row cannot name), then the example asks, then `CORE_CAPABILITIES` last. Every
operation a line claims must be registered action-triggered and be the `expected` of a row
in the inversion corpus (`TestCapabilityOperationLinesAreReachable2798`, no allow list).
`answer_utterances()` now drops every ask that any connector's row teaches, offered or
not, so the answer carries no connect ask. On a `get_capabilities` turn the floor model's
text is discarded whole (`compose_capability_reply`); the #950 opener and its guard
`sanitize_opener` are gone. The connection sentences below the list are unchanged: "is
github connected?" routes to the same operation with no arguments (issue 2691), so they
stay until a topic argument can tell the two asks apart. Pins:
`test_capability_lines_2798.py`. The ratchet derives
the product-surface set (ui.py page routes + connectable integrations + decline-copy
capabilities) at collection time, requires a ledger row per surface (a POINTER utterance
that resolves DETERMINISTICALLY through this stack's surfaces 1/3/4 with the resolution
path asserted, or a structured-citation CHAT_INVISIBLE under a shrink-only ceiling in
`scripts/ratchet_ceilings.json`), and enforces decline-copy freshness
(`UNWIRED_WRITE_DECLINES` + `_get_contextual_fallback` denials must stay disjoint from
the reachable-action set). It also supersedes `validate_registry_coverage()`'s circular
example-driven check as the census F24 accounting fix. The ledger additionally carries
**`pin:` rows** (#1521, 2026-08-08): regression pins for once-misrouted natural phrasings
whose capability has no page/integration surface to ride (#1471's calendar fix could reuse
existing surface rows; "what reminders do I have?" — misrouted to the temporal lane by the
LLM classifier until the pre-classifier claimed it — could not). A `pin:` row is exempt
from surface derivation ONLY; it must be a POINTER and is resolution-tested forever like
any surface row (first instance: `pin:reminder-query` → QUERY/`list_reminders_query`).

## Failure modes (the #1283 taxonomy, probe-confirmed)

- **Mode 1** — prompt suggests a name nothing dispatches → floor improvisation.
- **Mode 2** — registry documents a canonical no surface dispatches (`productivity_query`
  was, until 2026-07-08 — its own handler's alias list omitted it).
- **Mode 3** — handler exists but classifier never emits its name (dead registration —
  OR mode-4 defense; check before pruning).
- **Mode 4** — LLM emits a paraphrase variant that misses every alias
  (`list_stale_prs` past 4 aliases, live). Countermeasures: aliases (necessary),
  prompt-vocabulary constraint + near-miss normalization + CI accounting (the AC-4
  SSOT design, with Arch as of 2026-07-08).

## Probe/test seam rules (learned the expensive way)

- A **classifier-only probe undercounts correctness**: surface 1 intercepts before the
  LLM ("give me my standup" routes perfectly; the classifier alone says otherwise).
- A **rail-membership check undercounts handledness**: surface 4 dispatches by name
  outside the rail (`pull_insights` et al.).
- Verdicts about "routing" must model the whole chain or say explicitly which layer
  they measured.

## Pure pleasantries: greeting, thanks and farewell take the canned path (2026-10-12, #1986 — the #1754 reversal for two pairs)

`_requires_canonical_handler` (intent_service.py, the CONVERSATION branch) admits a CONVERSATION intent to
`ConversationHandler` when (a) `intent.action` is `greeting`, `thanks` or `farewell`, (b) the message is
pleasantry-ONLY by `PreClassifier._is_pleasantry_only` (#1416: any residue floors — "thanks, now show my
todos" and "no thanks" are not even claimed by surface 1), and (c) for thanks/farewell only, the turn is NOT
armed: `process_intent` stamps `intent.context["armed_offer_rail"]` (the `_armed_offer_signal` read of the
#846 one-slot store and the #852 last-offer rail, strings only, per turn) right after the principal stamp,
and an armed turn keeps today's path because "thanks" may be the answer to "Want me to…?". greeting was NOT
widened to the armed check (a pure "hi" on an armed turn still takes the canned greeting and the offer
survives via the #1739 §5a re-arm) — Arch asked to be told, not to have it changed silently. The copy is
three CXO-owned constants in `services/ui_messages/keyless_pleasantry.py` (`THANKS_NOTHING_DONE_THIS_SESSION`,
`THANKS_AFTER_DELIVERY`, `FAREWELL_LINE`), shared with the keyless gate — one string, one place. The thanks
form is a truth test on the session (Arch's condition 2, tightened the same morning): the honest-empty form
needs POSITIVE proof — `count_delivered_turns` (conversation_context.py) reads the durable `conversation_turns`
table, owner-checked, and raises on anything that is not a successful read; a verified zero → the empty form,
anything else (a delivered turn, no session id, a read error, an owner mismatch) → "You're welcome.". The
in-memory window (`build_recent_history`) alone was the wrong source: `_prune_old_turns` empties it after 30
minutes, so a thanks after lunch would have read as a fresh session. Arch's belt (09:3x): the table alone is
not enough either (turn saves are best-effort), so the empty form needs BOTH a durable zero AND a window with
no assistant turn; named residue: a failed save plus a pruned window still yields the empty form. Dispositions:
`("CONVERSATION","thanks"/"farewell")` back to CANONICAL; the #1818 spend-free ratchet lists both.
Why: alpha c613beabf5 (2026-10-12) served a todo briefing for a cold "thank you!" — #1754's premise ("the
floor IS the conversational surface… better than canned by construction") was falsified for these two
pairs. No pattern changed (THANKS/FAREWELL are a ruled permanent floor, #1974); only the dispatch of an
already-understood claim. Pins: `test_thanks_farewell_short_circuit_1986.py`, the handler tests, the
#1818 ratchet. Served check at the next promotion (Arch's condition 6): Web's run.

### A pure pleasantry is also the only thing that skips the ethics check (#2454, 2026-11-26)

The ethics gate sits at the entry point of the turn (`intent_service.py`, after the standup paths, before classification). Since #2364 it has one layer, the semantic detector, which is a model call on the acting person's own key and is made for every message the gate reads. Until #2454 that included "hi".

The rule, Arch's and CXO's (decisions.log 2026-11-26): **a message skips the check only when code fully understands it and it carries no content.** In code that is one predicate, `PreClassifier.is_pleasantry_only_message(message)`: it cleans the raw message with `PreClassifier._clean_for_matching` (the same function the pre-classifier's three entry points use) and calls `_is_pleasantry_only`, the predicate the canned path above already rests on. So the skip and the canned reply cannot disagree. The whole message must reduce to nothing once the greeting, farewell, thanks and filler phrases are removed: "thanks, and now help me …" leaves words and is read by the detector.

Nothing else skips. `manage_portfolio`, `manage_repos` and `explain_suggestion` answer from code and spend nothing of their own, but they carry content in a slot ("archive project X"), so the detector reads them.

What holds it:
- `tests/unit/services/intent_service/test_pleasantry_skips_ethics_gate_2454.py`: each accepted form makes no detector call; a pleasantry followed by a block-band probe's text (h-3, per-1) reaches the detector whole and its decline stands; every pattern in the four lists the predicate strips is a fixed phrase; and the lists' exact contents are pinned by digest. **Changing those lists changes what skips the ethics check**, so that test fails until Arch and CXO have read the change.
- The spend-free ratchet (`test_spend_free_canonical_ratchet_1818.py`) now drives with the gate ON, as beta runs, in three sets: `SPEND_FREE` (the three pleasantry pairs, zero crossings of the spend chokepoint), `ETHICS_CHECKED_OTHERWISE_FREE` (the three content pairs: exactly one call that can spend, the detector's) and `SPENDS`. Before #2454 it ran with the gate off and so measured a configuration nobody served.

Keyless (#1818's door): a pleasantry answers with no spend attempt. A content pair attempts the detector's call, which is refused at the chokepoint, and passes as detector-unavailable (#2134), billing nothing. The check is not skipped because a person has no key.

## Phase 3 — deletion gate (#1595 epic-0 unit 5, instrument built 2026-09-27)

The epic's own condition on the endpoint (issue #1595 body, "Conditions on the endpoint
(Phase 3)"): **"Deletion ratchet asserts corpus non-regression ALONGSIDE shrink"** and
**"pattern→corpus-case conversion is a STEP IN the deletion procedure, not an
intention."** `scripts/inversion_phase3_deletion_gate.py` is the INSTRUMENT that
enforces both — it deletes nothing itself; it is the gate a future deletion commit
must pass, run BEFORE that commit and cited in it.

**What it asserts, per `*_PATTERNS` list**: for every corpus row (`tests/fixtures/
inversion_corpus_phase0.yaml`, 116 rows) surface 1 claims — via
`PreClassifier.pre_classify_with_pattern_list` / `MultiIntentResult.pattern_lists`, the
SAME claiming-list identity the pre-claim shadow probe already threads (never a second
regex pass) — a list is **deletable** iff every row it claims is one of:
  (a) **MATCH** against the corpus-expected action, read from the 2026-09-25 Phase-1
      shadow-score report's own tables (no LLM call in this script — the router's
      verdict is READ, never re-scored);
  (b) **REVIEW** where the router's own route equals THAT ROW'S surface-1-claimed
      action (the inversion agrees with surface 1 on this specific case); or
  (c) the row's corpus-expected action is already a member of the LIVE flag's routable
      set (`--live` override, else `PIPER_INVERSION_LIVE_CATEGORIES`, read via the
      SAME `resolve_live_match` the live consult itself uses) — the pattern's fate no
      longer matters for a row whose destination the Phase-2 per-category gate already
      covers.
Any row failing all three (MISMATCH, UNSCORED, or a REVIEW disagreement to a non-live
destination) fails the WHOLE list, named with its reason.

**Precedence, documented not implicit**: for TEMPORAL-category rows, the same-day
TEMPORAL RE-SCORE report (`inversion-phase1-shadow-score-2026-09-25-temporal-rescore.md`)
OVERRIDES the full run — it exists because the full run's TEMPORAL numbers predate a
registry-description sharpening (the full run's `what's on my calendar today?` MISMATCH
became the re-score's MATCH). Every other category reads the full run only.

**The pattern→corpus conversion step**: for a DELETABLE list, the gate also reports
which of its regex literals matched NO corpus row (`PreClassifier._first_pattern_match`
called on the SAME claiming list, read-only — reusing the production matcher on an
already-known list is not a new claim surface) — printed as "needs a corpus row before
deletion", never invented. A deletion commit must deposit those rows first; the gate
does not do this for you.

**The test-tree sweep step (added 2026-10-12, from the thirtieth deletion's red window)**: before a
deletion lands, `git grep -n -F '<phrase the literal matched>' -- tests/` for every corpus phrase the
literal claimed, across ALL test trees — `tests/unit`, `tests/integration`, `tests/e2e` — not only the
unit tier the lane runs; then run `tests/integration -m 'not llm'` on the lane's tree. The unit tier
cannot see an integration pin: the thirtieth deletion landed on a green unit tier (12,916 / 0) and
main went red 20:23–20:5x on `tests/integration/test_capability_discovery.py`'s surface-1 pin of
"show my projects", converted only after `check_fullsuite_backlog.py` flagged it as NEW. The lane
brief carries the same step; a pin found by the sweep converts in the deletion commit, never after.

**Non-regression ledger**: `scripts/inversion_phase3_deleted_patterns.json`'s
`DELETED_PATTERN_LISTS` array — EMPTY as of 2026-09-27 (no list has been deleted; this
unit built the gate, not a deletion). Each future entry records the deleted list, its
literal count, and the corpus rows it claimed at deletion time;
`gate.check_deleted_entry_non_regression` re-verifies on every run that none of those
rows is claimed again by a surviving list and each still scores MATCH/agreeing-REVIEW —
pinned by `tests/unit/test_inversion_phase3_deletion_1595.py`.

**Measured 2026-09-27** (`--all`, no `--live`): 84/116 corpus rows claimed by some
surface-1 list, 32 unclaimed. `TEMPORAL_PATTERNS` (56 literals) claims only 2 of the 10
TEMPORAL corpus rows directly (`what time is it?`, `when is my next meeting?` — both
MATCH) — the reminder/calendar-shaped TEMPORAL rows claim via `REMINDER_PATTERNS` /
`CALENDAR_QUERY_PATTERNS` instead, a genuine finding of the census, not a bug. GO/NO-GO
is data that moves with the reports; this doc states the mechanism, not a frozen
verdict — run the script for the current read. ⚠️ This specific measurement predates the
first deletion below — `REMINDER_PATTERNS` no longer claims anything as of the same day.

### Any change to the router's prompt or catalog is scored on BOTH tables, with a control (rule, 2026-09-29)

Learned on 4b (2026-09-28, `inversion-4b-single-op-before-after-2026-09-28.md`) and stated here so
it outlives that doc. The router's prompt text and its catalog (which is derived from
`action_registry.py` descriptions) reach **every** live router call, so a change to either — a
new outcome clause, a description edit, an example — is a routing change for the whole corpus,
not for the rows it was aimed at. The procedure:

1. **Full corpus, one run, on the exact text that ships** — not a subset, not the draft before
   the last wording tweak. 151 rows ≈ 151 calls to the dev key's model; cents.
2. **Compare per row against each row's frozen verdict**, never pooled totals. Read **both
   tables**: the asserted rows (MATCH/MISMATCH) *and* the REVIEW rows (route only). 4b read
   0-regressed on the asserted table while the REVIEW table carried a deterministic live
   regression (`delete my reminders` → a listing, "needs to list them first").
3. **Any changed row gets sampled n≥6 against a same-session control on the old text** before it
   is called noise. The pre-change source is loaded from git (`git show <sha>~1:…`) and run in the
   same process, same model, same minute — not "I remember it used to say X."
4. **Attribute, then fix at the cause.** On 4b the cause was one word in the opening sentence
   ("which operation(s)"), not the clause everyone would have edited. On GUIDANCE it was the
   registry description, not the pattern.
5. Deploy only after the run on the shipping text reads 0 regressed on the asserted table and
   every REVIEW change is either the intended effect or attributed by step 3.

Scoring reports land in `docs/internal/architecture/current/` and, when they carry Phase 3 rows,
go at the FRONT of `PHASE3_REPORTS` in `scripts/inversion_phase3_deletion_gate.py` (newest
first; a re-score overrides). `scripts/inversion_phase1_shadow_score.py` has `--phrase` for a
one-row re-score and `--source-prefix` for a deposit batch.

**The dollar cap on live calls (#2383, 2026-11-16).** A script that makes live calls through
`scripts/dev_key_binding.py` also needs `--max-usd N`, the most the run may spend, or it refuses
before the first call. Inside the run, the Anthropic and OpenAI legs in `services/llm/clients.py`
ask `services/llm/spend_cap.py` before each call and report the provider's token counts after
it. A call that could take the total past the cap raises `SpendCapReached` and is not sent. A
model with no price row is refused (rows exist for `claude-opus-4-8`, `claude-sonnet-4-6` and
`claude-haiku-4-5`; no OpenAI or Gemini row yet), and so is an embedding call, which has no
cost count. A refusal ends the run: the provider legs let it pass without trying another
provider, every later call is refused, and the binder exits non-zero, so the run's rows are not
counted (Arch, 2026-11-16). A cap above $10.00 also needs `--approved-by` with the mail id of
Exec's relay of xian's approval. The run prints `PLANNED: …  Cap $N.` on entry and `COST: $… from the provider's
token counts` on exit. A served request binds no cap and the hooks return at once. A batch is
bounded before it is sent, by `router_batch.py submit --cap-usd`.

**Keys for the scoring and screening scripts (#2340, 2026-11-11).** Every script that binds
keys through `scripts/dev_key_binding.py` (the phase 0 to 3 instruments, `inversion_router_control`,
`router_batch` and the probes) needs three things or it refuses before the first call:
`PIPER_CREDENTIAL_STORE=db`, a key named on the command line after the `env -u` flags
(`ANTHROPIC_API_KEY=…` or `OPENAI_API_KEY=…`) or held in the database store, and `--provider`.
None of them reads the OS keychain. Only the named provider is bound, so when it refuses, the run
stops with `UnboundLLMKeyError`; it does not carry on against the other provider. The two
screens print `PLANNED: N … calls on <provider>` before the first call.
Found 2026-11-15: the database-store route needs `ENCRYPTION_MASTER_KEY` in the process's
environment, and the binder does not load the folder's `.env`, so a key stored with
`scripts/local_key_setup.py` is not reachable from a seat's script run (Arch's ruling that day:
xian runs the paid command in Terminal). `router_batch.py submit` needs `--cap-usd` and
`--ledger`: it refuses unsent a batch whose upper estimate (text at 3 characters a token, all of
`max_tokens`, batch price) plus the ledger's earlier batches would pass the cap, counts a sent
batch at that estimate until it ends and at the provider's token counts after, and prints a
`COST:` line. `--dry-run` prints the planned line with no key and no call.

**GitHub connect through the GitHub App (#2342, ADR-081 D3, 2026-11-12).** The one GitHub
credential resolver (`GitHubMCPSpatialAdapter.resolve_credential`) has an **App mode**,
on only when `GITHUB_APP_CLIENT_ID` and `GITHUB_APP_CLIENT_SECRET` are both configured
(`services/mcp/consumer/github_app_grant.py`). With it off, nothing differs. With it on:
- The stored grant is one record (access token, its expiry, refresh token, its expiry,
  `minted_by: github_app`). A value without the marker is a classic grant and never
  serves: the binding goes STALE with `status_reason = cutover`. A damaged record is a
  failed read (UNREACHABLE), never classic.
- A token with under five minutes left is refreshed before serving
  (`services/mcp/consumer/github_app_refresh.py`), under a per-owner lock
  (`pg_advisory_xact_lock`), so two requests spend the refresh token once. A rejected
  refresh is STALE_TOKEN with `status_reason = refresh_rejected`; one that could not
  complete is UNREACHABLE with the store untouched.
- The MCP app is decrypt-only and never refreshes. The main app refreshes in the
  background every 30 minutes (`services/scheduler/github_app_refresh_job.py`).
- **Chat replies:** `github_degrade_reply` picks the whole-reply line by the stored
  reason. `cutover` gives `GITHUB_CUTOVER_STALE_REPLY` (CXO's words); every other stale
  binding keeps `GITHUB_STALE_TOKEN_REPLY`. The reason is stored when the fact is
  observed and is never inferred when a reply is rendered.

### The two-stage router (#2149, 2026-11-01): built behind a flag, measured, rejected, removed

Arch's #2149 question was whether a grouped catalog (stage 1 picks one of nine `RouteGroup`s,
stage 2 picks an op inside it) could replace the flat per-op catalog and lift Rule 7's stop on
description edits. It was built in three steps the same day (`route_group` on every op with a
ratchet; `_route_two_stage` behind `PIPER_INVERSION_TWO_STAGE`, default off; a two-phase batch
runner and replay scorer) and run twice on Haiku 4.5 against a same-batch flat baseline, the
second time after the one redraft Arch allowed (stage 1 carrying each group's op names).
Isolation held both times; parity failed both times (412, then 428, against about 490 of 550
asserted rows) and stage 1's own error stayed over the 3% bar (4.3%, 4.1%). By the preregistered
condition the shape was rejected (Arch, decisions.log 2026-11-01 10:48; design record
`docs/internal/architecture/design-records/2149-router-catalog-shape.md`; reports
`dev/2026/11/01/controls/2149-step3-*` and `2149-step3b-*`). **Rule 7 stands unchanged on the
flat catalog.** Sub-choices inside an op (which milestone a message names) are resolved
op-locally, in the handler, after the router has picked the op (ruling (2) there).

The code came out the same day (`delete-module-safely`): the flag, both stage prompts and
parsers, `_route_two_stage`, `RoutingDecision.route_group`/`stage_metrics`, the `RouteGroup`
enum with `ROUTE_GROUP_LINES`, `WorkflowEntry.route_group`, `_ROUTE_GROUP_BY_OP`,
`ROUTE_GROUPS`, `RoutingOperation.route_group`, the ratchet `TestRouteGroupRatchet2149`, the
runner's `render-stage1`/`render-stage2`/`parse-two-stage` and the scorer's
`--replay-two-stage`. The flat render is byte-identical before and after (the four hashes in
the removal's decisions.log line). What stayed, because the flat path uses it: the shared
one-call-plus-one-repair loop `_complete_with_repair` and the provider's own token counts in
`served["usage"]` → `RoutingDecision.usage` (Arch 09:12, both paths alike; never estimated).

### First deletion (2026-09-27): `REMINDER_PATTERNS` + `REMINDER_QUERY_PATTERNS`

The gate's `--list REMINDER_PATTERNS` / `--list REMINDER_QUERY_PATTERNS` calls (run
BEFORE deletion, per the deletion procedure) both read **GO, 0 "needs a corpus row"**:
`REMINDER_PATTERNS` (5 literals) claimed 5/5 corpus rows (4 MATCH from the same-day
Phase-3 conversion deposits scoring, `inversion-phase3-deposits-score-2026-09-27.md`,
+ 1 pre-existing REVIEW-agrees row, `inversion-phase1-shadow-score-2026-09-25.md`);
`REMINDER_QUERY_PATTERNS` (4 literals) claimed 4/4 (3 MATCH from the deposits scoring +
1 pre-existing REVIEW-agrees row — Arch's demanded "what reminders do I have?" pin).
Both lists' literals were then emptied to `[]` in `pre_classifier.py` (kept as
tombstones — the class attributes and their consumer code paths, incl.
`REMINDER_QUERY_BLOCKERS` which is now inert, survive; only the literals are gone), and
both entries were appended to `scripts/inversion_phase3_deleted_patterns.json`'s
`DELETED_PATTERN_LISTS`, each carrying its `rows_claimed_at_deletion` and
`expected_ops`. Re-measured post-deletion: corpus claimed dropped 99 → 90 (exactly the 9
ledgered rows), and **no sibling `*_PATTERNS` list reabsorbed any of the 9 phrases** —
they are now genuinely unclaimed at surface 1, covered instead by the ledger's
non-regression evidence (`test_inversion_phase3_deletion_1595.py`,
`TestDeletedPatternListsLedger`, re-checked every run).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]`
567 → 558 (567 − 5 − 4 = 558; `pattern_literal_counts.total_literal_count()` confirms
558 post-deletion).

**Gate-wiring fix landed in the same commit**: the deletion gate previously read only
the 2026-09-25 full report + temporal-rescore, so the same-day Phase-3 conversion
deposits (scored in a separate report) came back UNSCORED and both lists read NO-GO.
`RouterReports` now also consults `DEPOSITS_REPORT`
(`inversion-phase3-deposits-score-2026-09-27.md`, asserted-rows only — its REVIEW table
is empty boilerplate), checked first, all categories; no overlap with the other two
reports' phrases so this is additive, not a precedence change.

**Reachability-ratchet fix, also same commit**: `TestChatPointersReachabilityRatchet`'s
`pin:reminder-query` row ("what reminders do I have?") broke — `_static_resolve` only
ever consulted `pre_classify`, which now returns `None` for this phrase. Added a new
deterministic resolver, `phase3-deletion-ledger`: when pre-classify is `None`,
`_static_resolve` checks whether the utterance is one of a `DELETED_PATTERN_LISTS`
entry's verified `rows_claimed_at_deletion`, re-derives the destination from that
entry's `expected_ops` via `ACTION_REGISTRY`, and only claims resolution if
`check_deleted_entry_non_regression` passes THIS run (real corpus row, real
router-report verdict — no LLM call, ever). This is the general shape every future
Phase-3 deletion whose corpus rows include a POINTER/pin will need.

**Live-flag dependency, stated plainly**: this deletion is safe only because
`list_reminders_query` and `create_reminder` are corpus-verified AND (for the
non-REVIEW rows) MATCH under the constrained router — but the router itself is
*consulted live* only when the corresponding category/operation is in
`PIPER_INVERSION_LIVE_CATEGORIES`. **If a deployment ever runs with `create_reminder`
or `read_status` (which carries `list_reminders_query`) OUT of the live flag, these
phrasings fall through the now-empty pattern lists straight to the general LLM
classifier — the pre-#1559/#1521 state, unroutable-by-pattern and unrouted-by-inversion
at once.** As of this unit the live flag on alpha does carry both (dispatch-verified);
this is a standing operational dependency, not a one-time fact — check the live flag
before trusting these phrases route correctly on any given deployment.

**A fifth consumer of surface 1 the procedure did not model — #1899 (found by this deletion,
Lead 2026-09-27; CLOSED same day, reads-only release shipped)**: two armed-offer carriers decide
"unrelated command, or the answer to my question?" by calling `PreClassifier.pre_classify(text)`
**directly, FIRST** — `handle_reminder_task_turn` (`todo_handlers.py`, #1654) and the FTUX interview
turn (`first_contact.py`, #1688). The Inversion's own live consult cannot backfill them: it stands
down on any turn that popped a pending offer (`turn_had_pending_offer`, #1190) — exactly the
condition every carrier turn meets. So each Phase 3 deletion narrowed what those discriminators
could release on surface 1 alone — concretely, once `REMINDER_QUERY_PATTERNS` was deleted,
answering "list my reminders" to "what should I remind you about?" would have **bound as the task
text** instead of releasing to the listing.

**The fix (CXO ruling + Arch concur, 2026-09-27)**: both carriers now consult a SECOND, narrower
oracle when surface 1 declines — `inversion_live.read_op_claims_turn`. It calls the Inversion
router **directly** (never through `consult_inversion_live`, whose `turn_had_pending_offer`
stand-down is exactly what this helper routes around) and releases the turn **only** when ALL of:
outcome is a concrete operation; confidence clears `live_min_confidence()`; the operation's rail
entry declares READ effect (checked the same way `_effect_guard_passes` reads it — `entry.effect
== EffectClass.READ`, deliberately NOT the whole gate function, which also passes an allowlisted
WRITE — CXO ruled READ-verdict-only, no exception); and the operation is inversion-routable under
the CURRENT live flag (`resolve_live_match` non-`None`) — so an unflipped deployment, or an
unflipped operation, behaves exactly as before: bind. A READ verdict can never sensibly complete
"remind me to ___" or stand in for an FTUX answer (structural, not a heuristic), so gating on it
alone is safe in a way gating on any non-trivial router confidence would not be; write/none/clarify
still bind as before ("buy milk" never releases on a `create_todo` hunch). Cost: one router call
only on an armed-answer turn where surface 1 already declined (rare). Tests:
`tests/unit/services/intent_service/test_inversion_read_release_1899.py` (the helper's four gates,
including the router-exception and threshold-boundary cases) plus wiring pins in
`test_task_clarify_1654.py::TestTaskTurnHandlerSeam` and
`test_ftux_interview_1688.py::TestHandleFtuxInterviewTurn`.

**Consequence for future Phase 3 deletions**: the two REAL discriminator sites no longer erode on a
READ destination — a deleted pattern whose corpus row named a READ operation is recoverable via the
reads-only release (once that operation/group/category is live-flagged). A deleted pattern whose
corpus row named a WRITE destination is **still a live erosion risk** for these two carriers — the
reads-only release structurally cannot and must not cover it (see CXO's ruling above); that
consideration remains open for future deletions. **Before every further deletion, run**
`git grep -n "PreClassifier\.pre_classify(" -- services` and check whether the list being deleted is
load-bearing for a direct consumer (today: `action_registry` — registry check; `first_contact` +
`todo_handlers` — carrier discriminators, now covered for READ destinations by #1899's second oracle;
`inversion_live` — telemetry compare; `inversion_shadow` — shadow).

### Second deletion (2026-09-28): `TODO_QUERY_PATTERNS`

The gate's `--list TODO_QUERY_PATTERNS` call (run BEFORE deletion) read **GO, 10/10 literals
exercised, 11/11 claimed rows, 0 "needs a corpus row"**: 3 pre-existing REVIEW-agrees rows
("show me my todos" / "show all my todos" / "what's my next todo?", each `router=list_todos_query@1.0`
against their surface-1 claim, full report) + 7 deposited rows scoring MATCH in the 2026-09-27
deposits report (`expected: action:list_todos_query`) + 1 deposited row ("what should I do next")
whose ORIGINAL deposit expectation (`list_todos_query`) was a genuine MISMATCH against the router's
`get_top_priority` answer — resolved not by forcing the wrong destination but by RE-EXPECTING the row:
CXO/PPM ruled `get_top_priority` the correct destination (the row's own semantics — "what should I do
next" is a priority ask, not a listing ask), re-scored 1/1 MATCH in a dedicated report
(`inversion-phase3-todo-query-rescore-2026-09-27.md`, commit `657b4fc0c0`), and the gate script gained
an ordered, newest-first `PHASE3_REPORTS` list so a later re-score overrides an earlier verdict for the
same phrase without needing a second precedence rule. `TODO_QUERY_PATTERNS`'s 10 literals were then
emptied to `[]` in `pre_classifier.py` (same tombstone form as the first deletion — the class attribute
and its consumer code path, `_todo_query_match`, survive; only the literals are gone).
`RESTORATIVE_ASK_BLOCKERS` — whose ONLY consumer is `_todo_query_match` — is now INERT for the same
reason `REMINDER_QUERY_BLOCKERS` went inert in the first deletion (an empty pattern list can't be
blocked into claiming anything); `DESTRUCTIVE_ASK_BLOCKERS` stays live (shared by the STATUS/TEMPORAL/
MEMORY/CALENDAR_QUERY lanes too).

**Ledger entry** carries all 11 `rows_claimed_at_deletion` phrases, `expected_ops:
["list_todos_query", "get_top_priority"]` (TODO_QUERY_PATTERNS is the first entry whose deletion
routed to TWO distinct destinations), and a new `expected_op_by_phrase` map naming which of the two
ops each row specifically verified against. This closes a real precision gap the two-op shape exposed:
`check_deleted_entry_non_regression`'s un-asserted-REVIEW fallback previously accepted a route iff it
matched **any** of an entry's `expected_ops` — sound for every single-op entry (nothing to disambiguate
against), but for a heterogeneous entry that "any" check could in principle accept a REVIEW row that
drifted to the OTHER destination it was never actually scored against. `scripts/
inversion_phase3_deletion_gate.py::expected_op_for_phrase` now resolves each phrase's own target op
with explicit precedence — (1) the corpus row's own asserted `action:` expectation, (2) the entry's
`expected_op_by_phrase` map, (3) `expected_ops` only when it has exactly one member — and both the
non-regression checker and the reachability ratchet's `phase3-deletion-ledger` resolver
(`tests/test_architecture_enforcement.py::TestChatPointersReachabilityRatchet._phase3_ledger_resolve`)
consult it instead of the old "any of expected_ops" / "bail if `len(expected_ops) != 1`" logic — the
latter would have silently refused to resolve EVERY row in this entry (including the 10 unambiguous
`list_todos_query` ones) the moment a second op appeared, which is exactly the failure the `page:/todos`
POINTER (`chat_pointers.py`, "show me my todos") would have hit on the reachability ratchet had this
not been fixed in the same commit.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 558 → 548
(558 − 10 = 548; `pattern_literal_counts.total_literal_count()` confirms 548 post-deletion).

**Sibling-takeover finding, named not hidden**: post-deletion census measured corpus claimed dropping
**110 → 100** — nine less than the "exactly 11" a clean deletion would produce. One of the 11 ledgered
phrases, **"what should I do next"**, is now claimed DIRECTLY by `PRIORITY_PATTERNS` at surface 1
(`pre_classify` returns non-`None`, action `get_top_priority`) rather than falling through unclaimed.
This is not a new pattern or a silent drift: `git blame` shows `PRIORITY_PATTERNS` has carried an
IDENTICAL literal (`r"\bwhat should i do next\b"`) since commit `33f3a43ad42` (2026-03-22) — it was
DEAD CODE for this exact phrase the whole time, shadowed by `TODO_QUERY_PATTERNS`'s earlier position
in `pre_classify`'s if-chain (first-claim-wins). Once `TODO_QUERY_PATTERNS` emptied, the shadow lifted
and `PRIORITY_PATTERNS` claims it — landing on the SAME destination (`get_top_priority`) the rescore
ruling already established, so this is a benign, verified-agreeing reabsorption rather than a routing
regression. The ledger entry documents it explicitly under a new `known_reabsorptions` field (phrase →
reclaiming list + rationale), and `check_deleted_entry_non_regression` treats a reclaim as OK **only**
when it is (a) named in `known_reabsorptions` for that exact phrase, (b) reclaimed by the SAME list
named there, and (c) the reclaiming list's current action still agrees with the phrase's own target op
— any OTHER reclaim (a different list, an undocumented phrase, or a documented one whose answer has
since drifted) still fails the check loud, exactly as before. No sibling list reabsorbed any of the
other 10 phrases. Regression: `tests/unit/test_inversion_phase3_deletion_1595.py::
TestDeletedPatternListsLedger` (all three ledger entries, including this one's exception, re-verified
every run).

**Carrier discriminators (#1899)**: `handle_reminder_task_turn` and the FTUX interview turn's tests
that used a todo-listing phrase as their "surface 1 still claims this, release without a router call"
example (`test_task_clarify_1654.py::TestTaskTurnHandlerSeam::test_preclassifier_claim_releases_without_calling_router`;
`test_ftux_interview_1688.py::TestHandleFtuxInterviewTurn::test_preclassifier_claimed_command_releases_unbound`
and `::test_preclassifier_claim_releases_without_calling_router`) moved to "give me my standup"
(`STATUS_PATTERNS`, unaffected by either deletion) — same idiom as the first deletion's own conversions.
The todo-listing phrasings themselves are covered for these two carriers by #1899's reads-only release
(`inversion_live.read_op_claims_turn`), exercised directly via
`test_reminder_query_preclassifier_1521.py::test_todo_listing_unchanged` and
`test_todo_query_handlers.py::TestPreClassifierRoutingIntegration` (converted to the two-part
decline+inversion-routes idiom); no new #1899 gap was found by this deletion (unlike the first
deletion, which discovered #1899 itself).

### `get_current_time` becomes a rail key (2026-10-01, Arch's ruling)

Arch's 2026-10-01 ruling (`mailboxes/lead/read/rule-arch-to-lead-cc-ppm-cxo-temporal-give-get-current-
time-a-rail-entry-and-the-gate-has-a-false-live-path-2026-10-01.md`) found the deletion gate's `--live`
mechanism had a false-live path: `expected_action_is_live` matched a row's `expected` field against
op/canonical/group/category names WITHOUT requiring a `WorkflowEntry` to exist for it, so `--live
get_current_time` would read GO for `TEMPORAL_PATTERNS` even though `get_current_time` had no rail
entry and `consult_inversion_live` (condition 4: dispatches only operations in
`get_action_workflows()`) could never actually serve it. The gate was fixed the same day
(`expected_action_is_live` now requires `entry is not None` AND the real effect guard,
`tests/unit/test_inversion_phase3_deletion_1595.py::TestLiveMeansDispatchable`).

Before that fix could apply to TEMPORAL honestly, the 48 `TEMPORAL_PATTERNS` deposit rows (2026-09-30
session) needed a per-row sort: the pre-classifier's code comment at `intent_service.py` ~15380 says
plainly that surface 1 "assigns `get_current_time` to ALL temporal queries" including conversational
ones, which the TEMPORAL floor/keyword split (`_requires_canonical_handler`) then separates by MESSAGE
CONTENT, not by corpus row. The deposit rows had inherited that over-claim as their `expected` value.
Sorted 2026-10-01 against the live router's own answers (evidence, not authority — several rows
override the router where the reasoning is documented in-row): 15 pure time/date asks stay
`action:get_current_time`; 11 single-day calendar/meeting asks (today, tomorrow, a named day, "my next
meeting") become `action:meeting_time`; 13 multi-day/"upcoming"/"all X"/"walk me through my X" asks
become `action:week_calendar`; 8 rows where no TEMPORAL-family operation serves the ask (no team-
calendar feature, pure retrospective/duration, or a compound PRIORITY-shaped PLAN this corpus's
single-`expected:action:X` format can't represent) become `floor`; 3 rows name a genuinely different,
already-real operation the live router identified (`action:session_activity_query`,
`action:check_completion_status`, `action:changes_query`) rather than collapsing to the generic floor
catch-all. Full per-row table and reasoning: the sorting prog session's log,
`dev/2026/10/01/2026-10-01-0830-prog-code-log-1595-temporal-sort-and-rail.md`.

**The rail entry** (`get_current_time_entry`, `services/intent_service/workflow_entries.py`): READ
effect, `flip_group="read_temporal"` (joining `changes_query` and the calendar cohort —
`_READ_TEMPORAL_KEYS` is now 14 keys, not 13), `action_triggered=True`. Its entry point
(`run_get_current_time_workflow`) wraps the EXISTING canonical handler
(`CanonicalHandlers._handle_temporal_query`, `canonical_handlers.py`) — the same function
`_requires_canonical_handler`'s keyword split already reaches for a pure date/time ask — converting its
dict return into `IntentProcessingResult` (the one conversion this entry needs that the other
IntentService-method-backed entries don't, since `_handle_temporal_query` lives on `CanonicalHandlers`
and returns a dict the main canonical-dispatch call site converts inline).

**`ACTION_REGISTRY` disposition stays `CANONICAL`, deliberately not flipped to `WORKFLOW`.**
`CanonicalHandlers.can_handle()` claims the WHOLE TEMPORAL category unconditionally, so in the real
`_process_intent_internal` order (`_should_route_to_floor` → `canonical_handlers.can_handle` →
`_dispatch_action_rail`), the canonical branch returns before the action rail is ever reached for any
TEMPORAL intent — this rail entry is structurally unreachable from that path, same as every other
canonical-category action (GUIDANCE/PORTFOLIO/CONVERSATION/PROVENANCE — none has a rail entry either,
verified empirically 2026-10-01). Flipping the registry to `WORKFLOW` would make
`test_registry_disposition_matches_live_runtime` (`test_action_registry.py`) fail, because the modeled
live runtime still resolves `CANONICAL` via that short-circuit regardless of the rail entry's
existence. **What the rail entry actually changes**: it is consulted by `consult_inversion_live` (which
REPLACES `intent.action`/category before the normal dispatch order resumes — a different surface from
`_dispatch_action_rail` on the unreplaced path) and by the Phase 3 deletion gate's live-match
mechanism. Concretely: "what time is it" is now routed by the Inversion when the live flag carries
`read_temporal`; the pre-classifier/floor split (surface 1) remains the fallback when it doesn't.

Two existing tests asserted "`get_current_time` has no rail entry" as their example of an unrailed
destination; both were swapped to `explain_suggestion` (`PROVENANCE`, `CANONICAL`, still genuinely
rail-free as of this change) rather than deleted, per each test's own stated intent to pin the
property, not the example:
`tests/unit/test_inversion_phase3_deletion_1595.py::TestLiveMeansDispatchable::test_floor_routed_canonical_is_not_live_even_when_named_in_the_flag`
and
`tests/unit/services/intent_service/test_inversion_multi_intent_unit4_1595.py::TestConsultDeclinedSibling::test_a_sibling_the_rail_cannot_serve_declines_the_whole_turn`.

### Third deletion (2026-10-01): `CALENDAR_QUERY_PATTERNS` — the first live list

The gate's `--list CALENDAR_QUERY_PATTERNS --live read_status,read_referent,read_synthesis,
create_todo,create_reminder,read_strategic,read_temporal` call (run BEFORE deletion) read **GO,
52 literals, 49/49 claimed rows, 0 "needs a corpus row"** (3 literals remain structurally
shadowed by earlier siblings in the same list — `\bon my agenda\b`, `\bwhat'?s on my calendar.
*tomorrow\b`, `\bmy calendar tomorrow\b` — unexercisable, documented in the ledger's
`shadowed_literals`, not a blocker, same property the 09-30 deposits lane found). This is the
FIRST deletion whose rows' destinations (`meeting_time`/`week_calendar`/`recurring_meetings`)
are themselves live-dispatchable rail keys (flip_group `read_temporal`, all three registered the
same way `get_current_time` was the same day — see the subsection above) rather than purely
pattern-vs-pattern evidence: several of the 49 rows pass via condition (c) — a MISMATCH whose
ROUTER's own route is itself a live op (e.g. "what is on my calendar" expects `meeting_time` but
the router answers `week_calendar`@0.85, which is live, so the consult owns the phrase either
way). Verdict of record: the served-model (Haiku) baseline
(`inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md`) plus the CALENDAR-specific
rescores (`inversion-phase3-calendar-score-2026-09-30.md`,
`inversion-phase3-calendar-rescore-2026-09-30.md`,
`inversion-phase3-calendar-query-rescore-2026-10-01.md`) plus CXO's 10-01 ruling that 5
no-feature capability-gap asks (calendar-conflict checks, find-time, booking) honestly floor
rather than claim a week dump as an answer. `CALENDAR_QUERY_PATTERNS`'s 52 literals were then
emptied to `[]` (same tombstone form) — the class attribute, `pre_classify`'s inline
meeting_time/recurring_meetings/week_calendar sub-lists, `_get_calendar_action` (the
`detect_multiple_intents` equivalent), and `CALENDAR_QUERY_PATTERNS`'s membership in
`_READ_LANE_GROUPS` all survive as documented, structurally-inert dead code (an empty pattern
list can never claim, so none of these can run).

**Sibling-takeover finding, an order of magnitude past the second deletion's one row**:
post-deletion census shows `TEMPORAL_PATTERNS` reabsorbing **19 of the 49** claimed phrases —
every one DISAGREEING (claimed as `get_current_time`, never the ruled meeting_time/week_calendar/
recurring_meetings/floor destination). This is the "4 of its literals shadowed by CALENDAR's"
property the TEMPORAL deposits lane found (2026-09-30 progress log entry) playing out at scale
once the shadowing list is actually deleted — `TEMPORAL_PATTERNS`' calendar/meeting/schedule
vocabulary overlaps `CALENDAR_QUERY_PATTERNS`' far more broadly than the 4 originally-measured
literals suggested, because that measurement only covered TEMPORAL's OWN unexercised literals,
not every corpus phrase CALENDAR used to shadow. Per the CXO/Arch instruction behind this
deletion — report every reabsorption, and ONLY fold it into the non-regression-passing mechanism
when the reclaiming action AGREES with the ruled destination — none of the 19 qualify for the
agreeing shape the second deletion's `known_reabsorptions` precedent used. They are documented
instead with an explicit `"agrees": false` per entry (reclaimed list, claimed action, and a note),
never silenced.

**Mechanism gap found and fixed, same commit**: `check_deleted_entry_non_regression` never had a
live-flag-aware (condition-c) escape for either (a) an unclaimed phrase whose router verdict is
MISMATCH-but-live-route, or (b) a documented reclaim that DISAGREES — it only ever checked
MATCH/agreeing-REVIEW, because no earlier ledger entry needed more (REMINDER_PATTERNS/
REMINDER_QUERY_PATTERNS/TODO_QUERY_PATTERNS' rows were all MATCH or agreeing-REVIEW). CALENDAR's
entry exposed both gaps in the same run (3 rows failed: 1 unclaimed-but-MISMATCH-live, 2
reclaimed-but-disagreeing). Fixed by unifying both code paths onto a single re-derivation of
`row_disposition` — the SAME MATCH/agreeing-REVIEW/live-MISMATCH proof `build_census` used at
gate time — fed a synthetic `ClaimResult` carrying the phrase's resolved target op
(`expected_op_for_phrase`) rather than the surviving pattern's own (possibly wrong) claim. A new
`cats: Optional[frozenset]` parameter threads the live-flag routable set through
`check_deleted_entry_non_regression` (omitted/`None` reproduces every earlier entry's behavior
byte-for-byte — none of them ever needed a live condition, so this is purely additive).
`known_reabsorptions` gained an `"agrees"` field (omitted/`true` = the original second-deletion
shape, unchanged): a documented DISAGREEING reclaim (`"agrees": false`) can still pass
non-regression when the phrase's own frozen router evidence independently re-proves it safe
regardless of what the reclaiming pattern claims — sound because `consult_inversion_live` runs
BEFORE this surface-1 fallback and already proves the row safe when the live flag carries
`read_temporal`; the fallback reclaim only matters when the live consult stands down (unflipped
deployment, armed turn, sub-threshold confidence, REFUSED, transport error), a pre-existing,
orthogonal fallback-quality question this deletion did not introduce. An UNDOCUMENTED reclaim
still fails loud unconditionally — the SURPRISE itself, not just eventual safety, is what the
check exists to catch. Pinned with 7 new synthetic tests (floor-row handling both unclaimed and
reclaimed, documented-agreeing, documented-disagreeing-but-independently-safe,
undocumented-reclaim-still-fails-even-if-safe, cats-required-for-a-MISMATCH-live-row) plus 2
ledger-specific tests (`test_calendar_entry_fails_non_regression_without_the_live_flag`,
`test_calendar_entry_known_reabsorptions_are_all_documented_disagreements`) in
`tests/unit/test_inversion_phase3_deletion_1595.py`.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 548 → 496
(548 − 52 = 496; `pattern_literal_counts.total_literal_count()` confirms 496 post-deletion).

**Every broken surface-1 pin converted, never deleted**, across 7 test files — two of which
(`test_action_registry.py`, `test_keyword_disambiguation_901.py`) pinned the ORIGINAL #901/#919
disambiguation fixes that `CALENDAR_QUERY_PATTERNS` existed to provide (routing calendar-shaped
asks to QUERY instead of TEMPORAL, and suppressing the TEMPORAL phantom beside a QUERY claim) —
those fixes are intentionally SUPERSEDED by this deletion plus the CXO floor ruling, not broken,
so the tests were rewritten to pin the new intended reality rather than converted to the generic
decline+inversion-routes idiom:
- `test_calendar_query_handlers.py::TestPreClassifierRoutingIntegration` — converted to the
  decline+inversion-routes idiom (`_inversion_pin_helper.assert_inversion_routes`,
  `live_categories="read_temporal"`); a new `test_meeting_time_variants_reabsorbed_by_temporal`
  pins 2 test-local phrases ("how much time in meetings today", "meeting time today") that are
  TEMPORAL-reabsorption casualties outside the 49 corpus rows (found empirically, not predicted).
- `test_action_registry.py::TestRegistryCoverage::test_example_messages_classify_correctly` —
  gained a documented skip-list (`_KNOWN_TEMPORAL_REABSORPTION_EXAMPLES`) for the one
  `ACTION_EXAMPLES` documentation string ("How much time do I spend in meetings today?") that is
  itself now a TEMPORAL-reabsorption casualty.
  `TestMultiIntentSubsumption::test_calendar_check_does_not_produce_temporal` rewritten: asserts
  no QUERY claim survives (CALENDAR_QUERY_PATTERNS deleted) and pins the current TEMPORAL
  reabsorption explicitly rather than asserting its absence.
- `test_keyword_disambiguation_901.py::TestKeywordDisambiguationQ33`/`Q62` — 7 tests rewritten:
  the capability-gap phrases (find-time/schedule/book, calendar-overlap-check) now assert decline
  (`None`); the two phrases that are TEMPORAL-reabsorption casualties ("Check my calendar for
  conflicts", "What's on my calendar today?") assert the documented reabsorption explicitly.
- `test_greeting_pleasantry_only_1416.py::test_agenda_phrasing_still_reaches_agenda_not_greeting`
  — converted to a STRONGER form of its own contract: the compound greeting+agenda message now
  declines entirely at `pre_classify` (TEMPORAL_PATTERNS has no "agenda" vocabulary, confirmed
  empirically) rather than merely avoiding the "greeting" mislabel.
- `test_preclaim_shadow.py::TestSampledOn::test_multi_intent_surface_schedules_with_all_lists` and
  `TestPatternIdentityThreading::test_multi_surface_pattern_lists_align_with_intents` — both swapped
  from the "hi piper! what's on my agenda?" (greeting + calendar) pairing to "hi piper! what's
  blocking the milestone?" (greeting + ANALYSIS_PATTERNS), same idiom as the first two deletions'
  "give me my standup" swaps (the greeting+agenda pairing collapses to greeting-only post-deletion
  — TEMPORAL_PATTERNS doesn't claim "agenda").

**Reachability ratchet**: no `chat_pointers.py` POINTER row uses a CALENDAR-shaped canonical
phrase (verified by grep for `meeting_time`/`week_calendar`/`recurring_meetings` and for
calendar/meeting/schedule/agenda vocabulary) — `TestChatPointersReachabilityRatchet`'s
`phase3-deletion-ledger` resolver is therefore never exercised for this entry; it stays
mechanically correct (confirmed via the two prior deletions' POINTER rows, unaffected) without
needing a new case.

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/intent/` all green after
conversion (18 pins converted/rewritten, 0 net regressions); `tests/test_architecture_
enforcement.py` + `tests/unit/test_inversion_phase3_deletion_1595.py` ceiling exact at 496.
`ruff format`/`ruff check --fix` clean. No LLM calls anywhere in this unit — every router verdict
consulted is a frozen, already-scored report, or a monkeypatched stub in tests.

### Fourth deletion (2026-10-01): `TEMPORAL_PATTERNS`

The gate's `--list TEMPORAL_PATTERNS --live read_status,read_referent,read_synthesis,
create_todo,create_reminder,read_strategic,read_temporal` call (run BEFORE deletion) read **GO,
56 literals, 69/69 claimed rows, 4 "needs a corpus row"** (2 shadowed by an earlier sibling
literal in the same list — `\bwhat'?s on my calendar\b` shadowed by `\bmy calendar\b`,
`\bhow long.*been working\b` shadowed by `\bhow long.*working\b` — and 2 genuinely never
corpus-exercised vocabulary — `\bwhat'?s on my schedule\b`, `\bwhat'?s.{0,10}tomorrow\b` —
documented in the ledger's `shadowed_literals`, not a blocker). This deletion was gated on two
prerequisites landing first, same day: the per-row sort of the 48 TEMPORAL deposit rows away
from the pattern's own ALL-temporal over-claim, and the `get_current_time_entry` READ rail entry
(flip_group `read_temporal`) so the live Inversion consult can actually dispatch
`get_current_time` — both per Arch's ruling (see "`get_current_time` becomes a rail key" above).
Verdict of record: the served-model (Haiku) baseline
(`inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md`) plus the 10-01 TEMPORAL re-score
run after the per-row sort (`inversion-phase3-temporal-rescore-2026-10-01.md`).
`TEMPORAL_PATTERNS`'s 56 literals were then emptied to `[]` (same tombstone form) — the class
attribute, `pre_classify`'s inline TEMPORAL branch, the `detect_multiple_intents` pattern-groups
entry, `_READ_LANE_GROUPS`'s membership of this list, and `_temporal_disjoint_from_connect`
(which iterates this now-empty list and so always returns `False`) all survive as documented,
structurally-inert dead code. `services/intent/intent_service.py`'s TEMPORAL floor/keyword split
(`_requires_canonical_handler`, ~line 15380) and `canonical_handlers.py`'s `can_handle()` TEMPORAL
claim are UNCHANGED code (both read-only this unit) — gained a comment noting surface 1 no longer
produces a TEMPORAL claim at all, so this split is now reached only via the LLM classifier
(surface 2), never via surface-1 pre-classify.

**69 claimed rows, three distinct licensing shapes**: 50 are `TEMPORAL_PATTERNS`'s own corpus
rows (2 pre-existing + 48 sorted deposits); 19 are `CALENDAR_QUERY_PATTERNS`'s ledgered rows that
`TEMPORAL_PATTERNS` had reabsorbed after that list's own third-deletion (all disagreeing — claimed
`get_current_time`, never the ruled destination); and of the 50 own rows, **5 pass via a NEW gate
rule found this session — `row_disposition`'s "mis-serves this row" branch**: the router declined
(CLARIFY) AND `TEMPORAL_PATTERNS`'s own claim disagreed with the ruled destination (`pull up my
calendar`, `schedule check for today`, `show all events`, `when's my next free slot`, `what's my
available time` — all claimed `get_current_time`, ruled `week_calendar`/`meeting_time`), so the
pattern was deterministically WRONG for these rows and deleting it can only improve the fallback,
never worsen it — documented per-phrase in the ledger's new `misserved_at_deletion` field.

**The 19 ex-CALENDAR reabsorptions are now resolved**: `CALENDAR_QUERY_PATTERNS`' ledger entry's
`known_reabsorptions` gained a `"resolved_by": "TEMPORAL_PATTERNS deletion 2026-10-01"` tag on
each of the 19 (history kept, not deleted); empirically confirmed (direct `claim_for_phrase`
probe against the live, now-tombstoned `PreClassifier`) that all 69 claimed phrases — the 50 own
rows AND the 19 ex-CALENDAR ones — are genuinely UNCLAIMED by any surviving surface-1 list, zero
new reabsorptions.

**Mechanism additions, both needed by this entry specifically**:
1. **`misserved_at_deletion`** (`check_deleted_entry_non_regression`, `scripts/
   inversion_phase3_deletion_gate.py`): the "mis-serves this row" proof is a one-time fact about
   the DELETED pattern's own (wrong) claim, and can never be re-derived by the non-regression
   checker's synthetic-claim re-proof (which deliberately carries the CORRECT target op, not the
   deleted pattern's wrong one — so the mis-serve condition structurally can't fire on it). The
   re-verified invariant instead: the phrase must stay UNCLAIMED (strictly as safe or safer than
   being wrongly claimed) — a reclaim by any OTHER pattern still falls through to the existing
   reclaim-and-`known_reabsorptions` branch, so this escape never bypasses documentation.
2. **`gate.CURRENT_LIVE_CATEGORIES`**: a shared constant for the `--live` set every Phase-3
   deletion run has used throughout this epic, promoted when `TestChatPointersReachabilityRatchet`
   `._phase3_ledger_resolve` (`tests/test_architecture_enforcement.py`) needed it — the
   `page:/settings/preferences` POINTER resolves through `TEMPORAL_PATTERNS`'s ledger entry, which
   now carries a MISMATCH-but-live-route row (`what is on my calendar`, reabsorbed from
   `CALENDAR_QUERY_PATTERNS`); `_phase3_ledger_resolve`'s old `cats=None` call failed non-regression
   for the WHOLE entry over that one unrelated row, blocking every other phrase (including the
   POINTER's own) from resolving. Fixed by passing `gate.CURRENT_LIVE_CATEGORIES` — matching
   production's actual live flag, which is what this ratchet exists to confirm against.
   `TestDeletedPatternListsLedger._LIVE_CATS` (`tests/unit/test_inversion_phase3_deletion_1595.py`)
   now references the same constant instead of a second hand-copied literal.

**A POINTER swap, not a new corpus deposit**: `page:/settings/preferences`'s canonical utterance
was `"what time is it for me?"` — never itself a corpus row (TEMPORAL_PATTERNS claimed it only via
substring match). Depositing it fresh would add an UNSCORED corpus row (no frozen router report has
ever seen that exact phrase, and scoring one costs a live LLM call this unit's dispatch forbids),
which would fail `check_deleted_entry_non_regression` for the entire `TEMPORAL_PATTERNS` entry, not
just this phrase. Swapped to `"what time is it?"` instead — already one of the ledger's 69 verified
`rows_claimed_at_deletion` (pre-existing, MATCH@0.99) — same destination, zero new corpus/scoring
needed; the "for me" framing was flavor text for this one example utterance, not load-bearing for
the page or the default-zone-copy behavior it demonstrates.

**Every broken surface-1 pin converted, never deleted**, across 12 test files (the largest
conversion count of the four deletions — TEMPORAL_PATTERNS' vocabulary was the broadest and the
most heavily depended-on by OTHER tests' fixture phrases, not just its own regression suite):
- `test_action_registry.py` — 3 `TestMultiIntentSubsumption` tests rewritten to pin the new reality
  (no TEMPORAL claim survives at all, for "check my calendar for conflicts", "what time is it?",
  "hello! what time is it?"); the `_KNOWN_TEMPORAL_REABSORPTION_EXAMPLES` skip-list from the third
  deletion removed (the one documentation example it exempted now declines cleanly, confirmed
  directly — no special-casing needed any more).
- `test_calendar_query_handlers.py` — the third deletion's own
  `test_meeting_time_variants_reabsorbed_by_temporal` (2 phrases pinning the TEMPORAL reabsorption)
  renamed to `..._resolved_after_temporal_deletion` and converted to the decline+inversion-routes
  idiom — the reabsorption it pinned is itself resolved by this deletion.
- `test_integration_connect_preclassifier_1417.py`, `test_keyword_disambiguation_901.py`,
  `test_reminder_query_preclassifier_1521.py` — `test_temporal_queries_unchanged*` groups (7 phrases
  total) converted to the decline+inversion-routes idiom (`_inversion_pin_helper
  .assert_inversion_routes`, `live_categories="read_temporal"`).
- `test_inversion_split_stand_down_1896.py` — `SPLIT_TURN` swapped a SECOND time (first swap was
  the second deletion's TODO_QUERY_PATTERNS removal): `"give me my standup and what time is it"` no
  longer genuinely splits into 2 intents (TEMPORAL half degrades to no claim) — swapped to `"give me
  my standup and what should i do next"` (STATUS_PATTERNS + PRIORITY_PATTERNS, unaffected by any of
  the five deletions to date).
- `test_multi_intent_connect_1505.py`, `test_multi_intent_temporal_span_1755.py` — the entire
  #1755 span-aware-suppression test file (6 tests) rewritten to pin the new reality: TEMPORAL never
  claims regardless of span, so every "disjoint span survives" assertion becomes "only the
  connect/GUIDANCE half survives, correctly single-intent now, since TEMPORAL has nothing left to
  be disjoint FROM"; `_temporal_disjoint_from_connect` itself is now permanently, structurally
  inert (documented in its own docstring and in `pre_classifier.py`'s tombstone comments).
- `test_original_message_1460.py` — `MULTI_INTENT_MESSAGE` ("What's my schedule today and show my
  todos") now claims ZERO intents (both halves' patterns deleted across the second and fourth
  deletions) — kept unchanged for its OWN still-valid reader-side keyword-detection use, but a new
  `STILL_CLAIMED_MULTI_INTENT_MESSAGE` ("give me my standup and what should i do next") replaces it
  in the one parametrize case that needs a genuinely multi-claiming message.
- `test_read_lane_destructive_greed_1756.py` — the largest single conversion: `TEMPORAL_READS` (14
  phrases) and `CALENDAR_READS` (3 phrases) moved OUT of `KEEP_CLAIMING` (there is no claim left to
  keep) into a new `TestTemporalReadsNowDeclineAtSurfaceOne` class pinning the decline directly,
  plus one Inversion-routing plumbing test for "what time is it"; 2 of
  `READS_MENTIONING_DESTRUCTIVE_VERBS`' phrases (which matched TEMPORAL's generic `\bdid.*
  yesterday\b`/`\bwhat.*yesterday\b`) swapped for STATUS-lane equivalents exercising the same
  mention-not-ask property.
- `test_spend_free_canonical_ratchet_1818.py` — `("TEMPORAL", "get_current_time")` REMOVED from
  both `PAIR_MESSAGES` and `SPEND_FREE` (not swapped — no replacement message exists, since
  TEMPORAL_PATTERNS claims nothing at surface 1 any more). **Discovered work, not resolved here**:
  a direct keyless probe (`real_intent_service.process_intent(message="what time is it?", ...)`,
  this session) confirms the turn now reaches `intent_classifier.classify()` (the full LLM
  classifier) — it no longer has a zero-LLM-touch path. But the failure that produces is
  `ContainerNotInitializedError` (wrapped `IntentProcessingError`), NOT `UnboundLLMKeyError` —
  `classifier.py`'s `self.llm` property resolves via `ServiceContainer.get_service("llm")` BEFORE
  any code path reaches this file's `request_spend_key` chokepoint. So: (a) this pair almost
  certainly now SPENDS in a fully-initialized deployment, but (b) the #1818 ratchet's
  instrumentation cannot currently measure that — a gap in chokepoint coverage for turns falling
  through to the full LLM classifier via the container-based `classify()` path, distinct from the
  `LLMClient`/`clients.py` paths the other `SPENDS` pairs cross. Flagged in the test file's own
  NOTE comment for Lead/Arch/CXO (the #1818 gate's owners) — not guessed at or silently patched.

**Reachability ratchet**: the `page:/settings/preferences` POINTER (the only time-shaped POINTER
row) swapped utterance as described above; confirmed resolving via `phase3-deletion-ledger` after
the `gate.CURRENT_LIVE_CATEGORIES` fix. No other POINTER/`pin:` row is time-shaped (grep-confirmed
for `get_current_time`/temporal vocabulary across `chat_pointers.py`).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 496 → 440
(496 − 56 = 440; `pattern_literal_counts.total_literal_count()` confirms 440 post-deletion).

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/intent/` — **5020/5020**
passed (no subset); `tests/test_architecture_enforcement.py` + `tests/unit/
test_inversion_phase3_deletion_1595.py` — **98 passed, 1 xfailed**, ceiling exact at 440;
`scripts/run-sweep.sh ratchets` — **73 passed, 1 xfailed**, mypy gate unchanged (24 ratcheted
codes at ceiling, total=1121). `ruff format`/`ruff check --fix` clean (1 file reformatted,
whitespace only). No LLM calls anywhere in this unit — every router verdict consulted is a frozen,
already-scored report, or a monkeypatched stub in tests; the one live-process probe used to
characterize the #1818 discovered-work finding ran keyless and ended in a refusal before any
provider call, confirmed by direct inspection of the traceback, not inferred.

### Fifth deletion (2026-10-02): `GITHUB_QUERY_PATTERNS`

The gate's `--list GITHUB_QUERY_PATTERNS --live read_status,read_referent,read_synthesis,
create_todo,create_reminder,read_strategic,read_temporal,delete_todo` call (run BEFORE deletion)
read **GO, 64 literals, 66/66 claimed rows, 0 "needs a corpus row"** — every one of the 64
literals is exercised by at least one claimed row (the gate's own pattern→corpus conversion
check), unlike CALENDAR/TEMPORAL this list carries no `shadowed_literals`. Verdict of record: the
served-model (Haiku) baseline (`inversion-phase1-shadow-score-2026-10-01-haiku-baseline.md`) plus
the GitHub-specific rescore (`inversion-phase3-github-rescore-02-2026-10-01.md`, 53 rows after
CXO/PPM rulings + review_issue/list_issues description sharpening), five individually-ruled rows
(CXO/PPM day-bundle rulings, `inversion-phase3-ruled-rows-rescore-2026-10-01-{19,20,43,44,52}.md`),
and the original full-corpus review table (`inversion-phase1-shadow-score-2026-09-25.md`, 7
REVIEW-agrees rows). All 66 claimed rows are this list's OWN corpus rows — unlike CALENDAR's 19
ex-TEMPORAL and TEMPORAL's 19 ex-CALENDAR, no sibling-list reabsorption existed to resolve at
deletion time; 1 row ("prs needing review") passes via `row_disposition`'s "MISMATCH but the
router's own route live via group" branch (the router independently routes `list_prs@0.95` while
the corpus rules this a floor ask — the live consult owns the phrase regardless).
`GITHUB_QUERY_PATTERNS`'s 64 literals were then emptied to `[]` (same tombstone form) — the class
attribute, the claim branch (`pre_classify`'s GITHUB_QUERY_PATTERNS if-block with its action
sub-cases and the `_github_read_claim_blocked` destructive-ask guard), the mirrored branch in
`detect_multiple_intents` (`_get_github_action`, `_GITHUB_GATED_RAIL_ACTIONS`),
`detect_multiple_intents`'s pattern-groups table entry, and the GITHUB-subsumes-STATUS
subsumption filter (`_apply_subsumption_filter`'s `github_specific_query_actions` branch, ~line
2481 — its action names are produced ONLY by this list's own now-dead claim paths) all survive as
documented, structurally-inert dead code.

**One post-deletion reabsorption, agreeing — not nineteen, this time**: the empirical
`claim_for_phrase` probe (against the live, now-tombstoned `PreClassifier`) found exactly ONE
reabsorption across all 66 phrases: "any update on the next milestone" is now reclaimed by
`STATUS_PATTERNS`'s own pre-existing `\bnext milestone\b` literal — a BYTE-IDENTICAL duplicate
that predates this deletion by months (git blame: commits `33f3a43ad4`/`dc467511eb`, #898/#1039
era), previously shadowed because `GITHUB_QUERY_PATTERNS`'s earlier if-chain position (and its own
broader `\bwhen.*milestone\b` literal) matched first. STATUS_PATTERNS's claim
(`get_project_status`) is byte-identical to this row's ruled destination (router=
`get_project_status@0.85`, MATCH) — AGREEING, the same shape TODO_QUERY_PATTERNS' PRIORITY_PATTERNS
case (first ledger entry) established, not a new mechanism. `check_deleted_entry_non_regression`
needed NO modification for this deletion — the pre-existing agreeing-reclaim branch already covers
it. The other 65 phrases are genuinely unclaimed by any surviving surface-1 list (confirmed
empirically). Post-deletion gate census: `corpus denominator: 382 rows total = 167 claimed + 215
unclaimed` (was 232 claimed + 150 unclaimed; 232 − 167 = 65 = 66 minus the 1 reabsorbed — STATUS_
PATTERNS's own claimed-row count rose 51 → 52 in the same `--all` run). `gate --all` confirms
`GITHUB_QUERY_PATTERNS 0 0 NO ROWS`.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 440 → 376
(440 − 64 = 376; `pattern_literal_counts.total_literal_count()` confirms 376 post-deletion).

**Every broken surface-1 pin converted, never deleted**, across 19 test files — GITHUB_QUERY_
PATTERNS' vocabulary (issues/PRs/milestones/releases/labels/branches/shipped/stale, plus the
close/reopen/comment destructive-rail actions) was the most heavily depended-on of the five
deletions by OTHER tests' fixture phrases and end-to-end arm steps, not just its own regression
suite:
- `test_pre_classifier_milestones_releases_1039.py`, `test_pre_classifier_labels_branches_1040.py`
  — both tested `PreClassifier._matches_patterns`/`_get_github_action` directly against the (now
  empty) list; every `test_positive_match`/`test_existing_patterns_unchanged` converted from
  "matches + correct action" to "does not match"; a new `TestInversionRoutesSurvive` class in each
  pins 2 representative live-routes proofs (stubbed router, no LLM) for
  `list_milestones_query`/`list_releases_query`/`list_labels_query`/`list_branches_query` (all
  flip_group `read_status`, confirmed via direct probe of `get_action_workflows()`).
- `test_github_query_handlers.py` — `TestPreClassifierRoutingIntegration` and
  `TestListPRsPreClassifierRouting` converted to assert `pre_classify(...) is None`; a new
  `TestGithubInversionRoutesSurvive` pins 4 live-routes proofs (shipped_query, stale_prs_query,
  review_issue_query [flip_group `read_referent`], list_prs_query [`read_status`]).
  close_issue_query/comment_issue_query are DELIBERATELY excluded from the live-routes pin —
  **discovered work, not resolved here**: a direct probe of `get_action_workflows()` confirms BOTH
  have `flip_group=None`, i.e. no registered live-rail key at all, so unlike `get_current_time`
  (which the fourth deletion gave a rail entry before deleting its pattern) there is NO zero-LLM
  path left for `close issue #N` / `comment on issue #N` — the same shape as the fourth deletion's
  "what time is it" gap, flagged to Arch/CXO, not resolved in this unit either.
- `test_read_lane_destructive_greed_1756.py` — `TestGithubLaneDestructiveGreed1794`'s per-claim
  discrimination tests (`test_gated_rail_claims_keep_their_lane`, `test_plain_reads_unchanged`)
  converted to assert decline on both surfaces (the discrimination logic they tested is now dead
  code — nothing left to discriminate); a new `TestGithubPatternsNowDeclineAtSurfaceOne` pins 2
  live-routes proofs for the plain-read actions.
- **The close/reopen/comment arm-step casualty, six files**: `close_issue_query` and
  `reopen_issue_query`/`comment_issue_query` have no flip_group, so every END-TO-END test that
  armed a `#1190`/`#1650`/`#1509`/`#1641`/`#1648`/`#1571`/`#1627`/`#1630` confirm gate via a bare
  `process_intent(message="close issue #108", ...)` against an EXPLOSIVE-LLM `live_service` fixture
  broke — that bare call previously resolved deterministically for free via this list, and now has
  no zero-LLM path at all. Converted (never weakened): each file gained an inline or shared
  `classify()` monkeypatch that returns the canned `close_issue_query`/`reopen_issue_query`/
  `comment_issue_query` Intent for the EXACT arm message(s) the test sends, and re-raises the SAME
  "LLM boundary touched" signal for any other message — so every later assertion in each test
  (yes/no/cancel/off-intent/#1631-prose/#1650-crisp-accept/#1567-repo-clarification mechanics)
  is proved exactly as before. Touched: `test_acceptance_contract_1739.py` (`_arm_close_confirm`),
  `test_destructive_confirm_1190.py` (`_stub_close_reopen_classify`, 7 call sites),
  `test_confirm_crisp_accept_1650.py` (`_stub_close_classify`, 4 call sites),
  `test_consent_gate_1509.py`, `test_repo_wiring_1641.py` (`_stub_github_arm_classify`, shared
  across reopen + comment), `test_action_fabrication_1648.py`, `test_drafted_issue_1571.py`,
  `test_drafted_issue_body_steal_1627.py`, `test_drafted_issue_subjectless_1630.py` (one inline
  stub each — the SAME off-intent shape: "close issue #108" abandons an armed draft and arms its
  own #1190 confirm).
- `test_action_registry.py::test_single_intent_not_affected` — swapped "Close issue #42" for "What
  branch are we on" (`LOCAL_GIT_STATUS_PATTERNS`, same QUERY category, unaffected by any of the
  five deletions).
- `test_subsumption_1084.py` — the WHOLE file's premise (#1084's GITHUB-subsumes-STATUS collapse)
  is now vacuous: "What's the next milestone?" only ever matched `STATUS_PATTERNS` now (GITHUB
  can't contribute a competing QUERY claim any more), so there is nothing left to subsume.
  Converted every test to pin the new reality (single-intent, STATUS/get_project_status, not
  QUERY/list_milestones_query) rather than assert a now-impossible collapse; the pure-QUERY control
  case ("list milestones") swapped to "what branch are we on" (its own GITHUB-based control phrase
  no longer claims at all either).
- `test_inversion_multi_intent_unit4_1595.py` — **the hardest conversion of the five deletions**:
  the file's three core split turns paired "what are my open issues" (GITHUB, list_issues_query)
  with "what did we create this session" (SESSION_ACTIVITY_QUERY_PATTERNS); with GITHUB gone the
  paired turn stopped splitting into two siblings at all (collapsed 2 intents → 1, confirmed
  empirically). Swapped the first segment to "what branch are we on"
  (`local_git_status_query`, confirmed still splitting, QUERY category, registered READ rail key)
  — updated the `TURN_*`/`SEG_ISSUES_AND` constants, every `list_issues_query` expected-action
  assertion, the greeting-prefix segment-boundary assertion (the new literal requires the FULL
  phrase, so unlike GITHUB's partial-match shadowing the greeting no longer shifts where the
  segment starts), `_named_delete_target`'s expected output ("what are open issues" → "what branch
  are", verified via direct call), and the `todo_boundary` fixture's first row (`_todo("open
  issues")` → `_todo("branch check")`, verified via `fuzzy_todo_match_score` = 0.33 against the
  0.3 threshold, uniquely) plus its 6 downstream literal-text assertions. **One test needed a
  DIFFERENT swap, not the reused one**: `test_the_destructive_phrasings_the_dispatch_named_do_not_
  split` relies on the `#1794`-family destructive-ask guard suppressing a READ claim when the
  destructive ask comes FIRST — `LOCAL_GIT_STATUS_PATTERNS` is NOT a member of `_READ_LANE_GROUPS`
  (confirmed by inspection), so it does not get suppressed (measured: still 1 intent, not 0, in the
  write-first ordering); used "give me my standup" (`STATUS_PATTERNS`, which IS a `_READ_LANE_
  GROUPS` member) for that one test instead, reproducing the exact suppression property —
  `get_project_status` has no WorkflowEntry (floor-routed, #925) so this phrase is deliberately NOT
  reused for the rail-dispatchability tests elsewhere in the file.
- `test_inversion_counterfactual_1668.py` — two tests needed "show my issues"/`list_issues`
  swapped to "what branch are we on"/`local_git_status` (an alias of the same rail entry_point,
  same canonical shape) to keep the "deterministic surface claims it, zero LLM calls" property the
  legacy-counterfactual shadow check pins.

**Two findings surfaced, neither caused by this deletion, both left for the Lead/Arch rather than
silently absorbed**:
1. `tests/unit/services/test_pre_classifier.py::test_current_time_still_routes_to_temporal` — root
   cause is the FOURTH deletion (`TEMPORAL_PATTERNS`, commit `dfec3e908d`, 2026-10-01); confirmed
   via `git show HEAD:services/intent_service/pre_classifier.py` that `TEMPORAL_PATTERNS` was
   already `[]` before this unit touched anything. This file sits outside the directory scope that
   commit's own "full suite" verification covered (`tests/unit/services/intent_service/` +
   `tests/unit/services/intent/`, not the sibling `tests/unit/services/` root) — surfaced only
   because this unit's required test scope happens to include it. Converted anyway (decline + a
   new live-routes pin), same idiom as the fourth deletion's own TEMPORAL conversions.
2. `test_reminder_clear_pick_target_1906.py::TestOffIntentReleases::test_unrelated_command_
   releases` — `_handle_pick_target_turn`'s #1899 "unrelated command releases the pick"
   discriminator (`services/intent_service/reminder_clear.py` ~1481) checks `PreClassifier.
   pre_classify(text) is not None` first, falling back to `read_op_claims_turn` (READ-only)
   second. With `GITHUB_QUERY_PATTERNS` gone, "close issue #108" passes NEITHER check any more
   (pre_classify declines; `close_issue_query` is destructive, not a READ op) — confirmed
   empirically: the discriminator now returns a "Still not sure which one" RE-ASK instead of
   releasing. This is live PRODUCT behavior, not a test-fixture artifact — converted the TEST
   (swapped the example to "give me my standup", which still releases correctly) WITHOUT touching
   product code, but the underlying gap (no destructive/non-READ surviving pattern can trigger
   this release path any more) is real and unresolved.

Also found, OUT OF SCOPE for this unit and unrelated to it: `tests/e2e/test_1897_two_part_turn_
live.py::test_shape_is_the_1897_shape_before_spending` is ALSO currently broken by the fourth
deletion (asserts `pre_classify(...).action == "get_current_time"`, which no phrase can ever
produce again now that `TEMPORAL_PATTERNS` is `[]` — confirmed present and already broken at
`HEAD`, before this session). Unlike the `test_pre_classifier.py` case above, this one could NOT
be fixed by a simple phrase swap to a different action — `get_current_time` is the ONLY action the
#1897 shape's design names, and no substitute preserves what the test is actually proving (the
specific temporal+github "both live READs" pairing). Left unconverted and reported, not guessed
at — a genuine test-design question for the Lead/Arch, not a mechanical pin update.

Full suite: `tests/unit/services/intent_service/` + `tests/unit/test_inversion_phase3_deletion_
1595.py` + `tests/test_architecture_enforcement.py` + `tests/unit/services/test_pre_classifier.py`
— **5127 passed, 1 xfailed, 0 failed** (full run, not a subset; ceiling exact at 376).
`scripts/run-sweep.sh ratchets` — 1 PRE-EXISTING unrelated failure found
(`test_todo_marker_ratchet`, count 36 vs frozen ceiling 35) — confirmed via independent
re-computation of the exact same scan (`services/` + `web/` `.py` files only, excluding archive/
`__pycache__`) that ZERO of the 36 hits are in any file this unit touched, and that the scan never
even looks at `tests/` (where every change in this unit lives) — a discovered, unrelated debt
ceiling breach, not caused here. `ruff format`/`ruff check --fix` clean (5 files reformatted,
whitespace-only; 0 lint errors). No LLM calls anywhere in this unit — every router verdict
consulted is a frozen, already-scored report, or a monkeypatched stub in tests.

### Sixth deletion (2026-10-02): `PRIORITY_PATTERNS`

The gate's `--list PRIORITY_PATTERNS --live read_status,read_referent,read_synthesis,create_todo,
create_reminder,read_strategic,read_temporal,delete_todo` call (run BEFORE deletion) read **GO, 47
literals, 42/42 claimed rows, 0 [FAIL]** — 5 of the 47 literals were flagged "needs a corpus row
before deletion" (unexercised): 2 shadowed by an earlier, broader sibling literal in this same list
(`\bwhat are my priorities\b` shadowed by `\bmy priorities\b`; `\bwhat'?s most important\b` shadowed
by `\bmost important\b`), 3 genuinely never exercised by any corpus row in any category
(`\bmost important task\b`, `\bmost important work\b`, `\bwhat.*work on next\b`) — see the ledger's
`shadowed_literals` for the full per-literal account. Destination: `get_top_priority`, a
FLOOR-disposition action (no WorkflowEntry; confirmed via `get_action_workflows()` — same shape as
`get_project_status`/`get_current_time` before their own rail entries, where applicable). All 42
claimed rows are this list's OWN corpus rows — no sibling-list reabsorption existed at deletion
time, unlike CALENDAR's/TEMPORAL's.

**A new condition, (d), licensed 2 rows that neither MATCH, agreeing-REVIEW, nor live-MISMATCH would
cover** — Arch's 2026-10-02 ruling, closing the morning's gate-defect review: a FLOOR-destination row
whose pattern claim agrees with the ruling, but whose router MISMATCHES to a non-live op, is
ordinarily NOT OK to delete (the pattern is the live path and serves the row right). Condition (d)
licenses it anyway when a frozen surface-2 probe (the LLM classifier, i.e. what the phrase reaches
once surface 1 is gone) shows the SAME destination category on EVERY sample — the user reaches the
same floor either way, so the pattern was never load-bearing. Two rows qualify: "what are my focus
areas this sprint" (router MISMATCH → `get_contextual_guidance@0.72`) and "what's my focus this
week" (router MISMATCH → `week_calendar@0.72`) — both below the live dispatch threshold regardless.
A frozen N=5 probe (`inversion-phase3-surface2-floor-probe-2026-10-02-n5-anthropic.md`, served
`anthropic:claude-sonnet-4-6`, checked first per `SURFACE2_FLOOR_PROBES`' order; the sibling gpt-4o
report carries the same two phrases, also 5/5) shows the LLM classifier landing BOTH phrases in the
PRIORITY category on all 5 samples each — `get_top_priority` is reached by category once surface 1
declines, same as it was reached by pattern before. 2 further rows pass via the pre-existing
`misserved_at_deletion` shape (fourth deletion's shape, TEMPORAL_PATTERNS): "show priorities for
this sprint" and "not sure what to do about this" both had a claim that DISAGREED with the ruled
destination (floor / `get_contextual_guidance` respectively) AND the router independently declined —
deleting a deterministically-wrong fallback cannot regress a row that was already unserved
correctly.

`PRIORITY_PATTERNS`'s 47 literals were then emptied to `[]` (same tombstone form) — the class
attribute, the claim branch (`pre_classify`'s PRIORITY_PATTERNS if-block), and
`detect_multiple_intents`'s pattern-groups table entry all survive as documented, structurally-inert
dead code.

**Zero post-deletion reabsorptions** — the empirical `claim_for_phrase` probe (against the live,
now-tombstoned `PreClassifier`) found NO reabsorption across all 42 phrases. STATUS_PATTERNS,
GUIDANCE_PATTERNS, TODO_COMPLETE_PATTERNS, and ANALYSIS_PATTERNS were specifically checked (per the
dispatch's watch-list, those being the lists most likely to carry a shadowed duplicate literal, the
same shape GITHUB's "next milestone" and TODO_QUERY's "what should I do next" both found) — none
reclaim any of the 42 phrases. Post-deletion gate census: `corpus denominator: 382 rows total = 125
claimed + 257 unclaimed` (was 167 claimed + 215 unclaimed; 167 − 125 = 42, exactly the full claimed
count — no partial reabsorption to net out, unlike GITHUB's −65/−66). `gate --all` confirms
`PRIORITY_PATTERNS 0 0 NO ROWS`.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 376 → 329
(376 − 47 = 329; `pattern_literal_counts.total_literal_count()` confirms 329 post-deletion).

**`check_deleted_entry_non_regression` gained ONE new sibling branch** for condition (d)'s shape,
keyed by a new ledger field `surface2_verified_at_deletion`: a documented phrase is OK iff it is
still UNCLAIMED by surface 1 post-deletion — the SAME narrower, cheaper re-verified invariant
`misserved_at_deletion` already uses (the original N=5 probe proof is a one-time fact recorded at
GO time and is never re-derived on each future test run, since this function does not thread
`phrase` into its own `row_disposition` re-proof call). Pinned with two new synthetic tests in
`tests/unit/test_inversion_phase3_deletion_1595.py`
(`test_passes_for_a_surface2_verified_phrase_still_unclaimed` /
`test_fails_for_the_same_phrase_without_the_surface2_documentation`), using the real "what are my
focus areas this sprint" row.

**Every broken surface-1 pin converted, never deleted**, across 6 test files. Two fixture classes of
breakage recurred from earlier deletions in this epic — a soon-to-be-deleted-list avoidance rule and
the usual "the swapped-to phrase/list itself got deleted next" cascade:
- `test_contextual_query_handlers.py::test_priority_patterns_still_work` — directly tested
  `PreClassifier.pre_classify` against 5 PRIORITY phrases, all mapping to `get_top_priority`.
  Converted "matches + correct action" to "does not match" (decline) for all 5; no
  `TestInversionRoutesSurvive`-style pin added, since `get_top_priority` has NO WorkflowEntry (the
  Inversion never dispatches it by name — once surface 1 declines, the phrase reaches the floor by
  CATEGORY through the LLM classifier, nothing a stubbed-router pin can prove).
- `test_todo_query_handlers.py::test_next_todo_query_variants` — this test's OWN prior docstring
  documented a sibling-reabsorption finding from the SECOND deletion (TODO_QUERY_PATTERNS): "what
  should I do next" was claimed by PRIORITY_PATTERNS' own pre-existing identical literal, agreeing
  with the ruling. With PRIORITY_PATTERNS itself now gone, that sibling is gone too — the phrase is
  genuinely unclaimed at surface 1 for the first time. Converted to pin the decline (same
  no-WorkflowEntry rationale as above — no routes-survive pin possible for `get_top_priority`); the
  file's other `list_todos_query` assertions (rail-live, `read_status`/`read_strategic`) are
  unaffected and untouched.
- `test_spend_free_canonical_ratchet_1818.py` — `("PRIORITY", "get_top_priority")` removed from
  `PAIR_MESSAGES` (same idiom as the fourth deletion's `("TEMPORAL", "get_current_time")` removal):
  step 1 of this ratchet needs `pre_classify` to directly produce the pair, which it no longer can.
  Simpler case than TEMPORAL's, though — `get_top_priority` was already a measured-`SPENDS` pair
  (never `SPEND_FREE`), so removing it changes nothing the #1818 gate actually protects; a NOTE
  explains the distinction and flags (not resolves) whether the action is reachable at all via the
  LLM classifier's own re-categorization, which is outside this ratchet's step-1 contract.
- `test_inversion_split_stand_down_1896.py` — the THIRD swap of this file's `SPLIT_TURN` fixture in
  this epic (TODO_QUERY_PATTERNS → `second deletion`; TEMPORAL_PATTERNS → `fourth deletion`; now
  PRIORITY_PATTERNS → `sixth deletion`). "give me my standup and what should i do next"
  (STATUS_PATTERNS + PRIORITY_PATTERNS) degraded to a single STATUS claim once PRIORITY_PATTERNS
  emptied. Swapped to "give me my standup and what branch are we on" (STATUS_PATTERNS +
  LOCAL_GIT_STATUS_PATTERNS, confirmed still splitting into exactly 2 intents) —
  STATUS_PATTERNS/GUIDANCE_PATTERNS deliberately avoided for the SECOND half specifically, both
  being the next two lists scheduled for deletion in this epic.
- `test_pre_classifier.py::test_priority_next_patterns_not_greedy` — the first two of three
  assertions ("What's next?", "What should I work on next?") expected PRIORITY; both now decline.
  The third ("What's the next milestone?" → STATUS, unaffected by PRIORITY's own deletion) is
  unchanged — the "not greedy against milestone" property it demonstrates no longer needs PRIORITY
  to be a live competitor to prove STATUS wins.
- `test_inversion_phase3_deletion_1595.py` (this unit's own gate-mechanics pins) — THREE synthetic
  non-regression fixtures were built on real corpus rows PRIORITY_PATTERNS itself used to claim
  (`test_fails_when_phrase_is_claimed_by_a_surviving_list`'s "surviving list" WAS PRIORITY_PATTERNS;
  the floor-reclaimed-but-documented-disagreeing pair's "list priorities for the team" was claimed by
  PRIORITY_PATTERNS) — the same fixture-breakage shape TEMPORAL's own deletion caused here before it.
  Checked empirically (2026-10-02): no surviving list besides STATUS_PATTERNS claims ANY
  floor-expected corpus row today — but STATUS_PATTERNS/GUIDANCE_PATTERNS were deliberately avoided
  per the dispatch's own swap-avoidance rule (both are the next two lists scheduled for deletion).
  Found an alternative shape instead: a real `expected: "plan"` corpus row (the #1606 two-op plan
  row) that SET_DEFAULT_REPO_PATTERNS claims as `set_default_repo` — `row_disposition` treats
  `"plan"` identically to `"floor"` in every branch this shape exercises, so it is a structurally
  equivalent, non-STATUS/GUIDANCE replacement for all three fixtures. `TestPriorityPatternsVerdictIsReported`
  (the class exercising the verdict-reporting mechanism itself, previously swapped to PRIORITY_
  PATTERNS after TEMPORAL's own fourth-deletion breakage) swapped again, to `REPO_MANAGEMENT_
  PATTERNS` (2 claimed rows, GO) — plus a new `test_priority_patterns_now_claims_zero_rows` pin,
  mirroring `test_temporal_patterns_now_claims_zero_rows`.

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/test_pre_classifier.py` +
`tests/unit/test_inversion_phase3_deletion_1595.py` + `tests/unit/test_inversion_phase3_surface2_
floor_1595.py` + `tests/test_architecture_enforcement.py` + the #1897 spend-free shape pin —
**5136 passed, 1 xfailed, 0 failed** (full run, not a subset; ceiling exact at 329). `scripts/run-sweep.sh
ratchets` — 1 PRE-EXISTING unrelated failure (`test_todo_marker_ratchet`, count 36 vs frozen ceiling
35), same as the fifth deletion found and left — confirmed unrelated again (no file this unit touched
is in its scan scope). `ruff format`/`ruff check --fix` clean. No LLM calls anywhere in this unit —
every router verdict consulted is a frozen, already-scored report (including the two N=5 surface-2
probe reports), or a monkeypatched stub in tests.

### STATUS_PATTERNS deposits + two instrument rules (2026-10-01, scored, NOT deleted)

56 literals, 51 claimed rows after a 46-row deposit lane (5 literals proven unreachable: 4 are
byte-identical duplicates of `GITHUB_QUERY_PATTERNS` / `MILESTONE_STATUS_INLINE_PATTERNS` literals
checked earlier in the if-chain, 1 is shadowed by its own shorter sibling). The claim branch has no
per-literal branching — every literal returns `get_project_status`, which `action_registry.py`
marks **FLOOR** (no WorkflowEntry; #925). The score exposed two places the instruments disagreed
with production, both fixed and pinned the same day:

1. **Scorer — a FLOOR-disposition `action:` expectation is a floor expectation**
   (`_expected_action_is_floor_disposition`, `scripts/inversion_phase1_shadow_score.py`).
   Production serves `get_project_status` from the floor whether the router names it, declines
   (NONE) or asks (CLARIFY) — all three land the user in the same place, so all three MATCH. The
   first score read 15/46 because NONE/CLARIFY were counted against rows the router could not
   have improved; the re-score reads 29/46 with only genuine disagreements left (router prefers
   `list_todos_query` for "my tasks" ×7, `attention_query` for "my assignments"/"what I'm working
   on" ×5, `generate_report` for "status/progress report" ×2 — rulings owed, PPM/CXO). The lookup
   goes through `get_disposition` on an action the registry actually knows; the registry's own
   FLOOR default for unknown pairs is NOT credited.
2. **Gate — a router op below the dispatch threshold is a stand-down, not "the consult owns this
   phrase"** (`row_disposition`, `scripts/inversion_phase3_deletion_gate.py`). `consult_inversion_live`
   dispatches only at confidence ≥ `live_min_confidence()` (0.8); the MISMATCH-but-router-live rule
   now requires the same, read from the same function. Found on "show today's assignments" →
   `meeting_time` @0.6, which the old rule would have marked OK.

Corpus corrections (anchored, not guessed): `upcoming milestones` → `list_milestones` (the 10-01
GITHUB milestone ruling), three "current/active projects" phrasings → `manage_portfolio` (the lane's
own `what are my projects?` anchor), and three "archived projects" phrasings → the dedicated
`list_archived_projects` entry via `RULED_EXPECTATIONS` (the corpus-1283 `REVIEW` and the
`manage_portfolio` expectations both predated that entry; Haiku names it @0.99 on all three,
re-scored 3/3). Gate read with the 8-token live flag: **47 OK / 4 FAIL — NO-GO**. The four: "what am I
working on?" (router `get_top_priority` vs `category:STATUS`, both floor families — a ruling), and
three sub-threshold rows (`session_activity_query` @0.72/@0.7, `meeting_time` @0.6) where the
consult stands down and the deleted pattern would hand the phrase to the LLM classifier, which the
gate cannot measure. Corpus 336 → 382; ceiling unchanged at 440. Reports:
`inversion-phase3-status-score-2026-10-01.md` (15/46, pre-rule) and
`inversion-phase3-status-rescore-2026-10-01.md` (29/46), both in `PHASE3_REPORTS`.

### Seventh deletion (2026-10-02): `STATUS_PATTERNS` (partial — 52 of 56)

The first **PARTIAL** deletion in this epic. BEFORE gate
(`--list STATUS_PATTERNS --live read_status,read_referent,read_synthesis,create_todo,
create_reminder,read_strategic,read_temporal,delete_todo`): **GO (partial) — 4 load-bearing
literal(s) SURVIVE, deleting the other 52: ceiling 329 → 277**. 56 literals, 52 corpus rows claimed
(48 `[OK]`, 4 `[FAIL]`). The 4 `[FAIL]` rows are exactly the 4 survivors: each is a MATCH on a
NON-LIVE op (`get_project_status` has no WorkflowEntry — #925 FLOOR) where the consult stands down
and a frozen N=5 surface-2 probe does NOT show the LLM classifier landing in STATUS on every
sample:

| survives | corpus row | surface-2 (10 samples) |
|---|---|---|
| `\bnext milestone\b` | "any update on the next milestone" | 9/10 |
| `\bcurrent work\b` | "can you summarize my current work" | 5/10 |
| `\bproject overview\b` | "give me a project overview" | 4/10 |
| `\bproject landscape\b` | "what's the project landscape" | 0/10 |

**The partial rule**: a list whose FAILING rows are not uniformly covered by surface 2 does not go
NO-GO as a whole — the literals those specific rows depend on stay (load-bearing), and every other
literal in the list is deleted. `scripts/inversion_phase3_deletion_gate.py`'s `load_bearing_literals`
(added the same day the GUIDANCE/STATUS lane first hit this shape) resolves the survivor set via the
production matcher (`PreClassifier._first_pattern_match`), exactly as `unexercised_literals` does —
never a second regex pass. `STATUS_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 4
survivor literals, each with a one-line comment naming the corpus row it carries. The claim branch
(`pre_classify`'s STATUS_PATTERNS if-block, ~line 1741) stays LIVE — unlike every prior (full)
deletion in this epic, there is no dead-code tombstone comment on the branch, because the list still
has 4 real, reachable literals.

Of the 48 `[OK]` rows: 18 pass via "expected action live via group" (`show_standup` /
`list_archived_projects` / `list_milestones` / `list_todos_query` / `generate_report` all have
registered flip_groups), 4 pass via "MATCH (ruled floor)" (the router declining IS the destination —
`\bwhat'?s assigned\b`'s floor-expected rows), 9 pass via the mis-serve escape (STATUS_PATTERNS'
single hardcoded claim `get_project_status` disagrees with the ruled destination — 6 PORTFOLIO-
collision rows the `my projects`/`my portfolio`/`active projects`/`current projects` family mis-
serves, plus 2 `floor`-ruled rows the pattern also mis-serves, plus "give me a project status
report" vs. `generate_report`), and 17 pass via the surface-2-floor shape this epic's sixth
deletion introduced: a frozen N=5 probe (both provider legs, 10/10 combined) shows the LLM
classifier landing the phrase in the STATUS category on every sample once surface 1 is gone.

**The literal→corpus-row audit the gate only prints on a full GO** (computed by hand for the
partial case, same method as `unexercised_literals`): 4 of the 56 literals were unexercised by any
STATUS-claimed row, all 4 inside the 52-to-delete set.

- `\bmy current work\b` — **shadowed WITHIN the list** by its own earlier, shorter sibling
  `\bcurrent work\b` (a SURVIVOR, checked first in list order — "current work" is a guaranteed
  substring of "my current work" preceded by a space, so the shorter pattern always claims first).
  Confirmed via `PreClassifier._first_pattern_match("my current work", STATUS_PATTERNS)` →
  `\bcurrent work\b`. Permanently unreachable, pre- and post-deletion.
- `\bwhat'?s the (?:next|upcoming) milestone\b`, `\bmilestone status\b`, `\bmilestone progress\b` —
  **CROSS-LIST shadowed**: byte-identical to literals inside the inline (non-class-attribute)
  `MILESTONE_STATUS_INLINE_PATTERNS` check (this file, Issue #1068), checked BEFORE
  `STATUS_PATTERNS` in `pre_classify`'s if-chain. This is the discovered-work incident of this unit
  (see below) — a first audit using `_first_pattern_match` against `STATUS_PATTERNS` ALONE (the
  wrong instrument: it proves reachability only WITHIN one list) found these 3 "reachable but
  unexercised" and triggered a STOP; `PreClassifier.pre_classify_with_pattern_list` (the real
  production if-chain) shows all three claimed by `MILESTONE_STATUS_INLINE_PATTERNS` first — no
  corpus deposits were needed. `\bnext milestone\b` is NOT in this shadowed set: it is reachable
  (e.g. "any update on the next milestone", which doesn't match the inline check's "what's the
  next/upcoming milestone" shape) and is one of the 4 survivors above — a PRE-EXISTING note in
  `scripts/build_inversion_corpus_phase0.py`'s STATUS deposit block comment had called it
  "structurally unreachable" too (true only before the fifth deletion emptied GITHUB_QUERY_PATTERNS'
  own shadowing copy of this literal); corrected in this unit's commit (block comment + the "any
  upcoming milestones for this project" row's own `notes` field, regenerated via
  `python scripts/build_inversion_corpus_phase0.py` — 385 rows unchanged, only `notes` text
  differs).

**Discovered-work incident, mid-dispatch**: the Coding Agent's first-pass audit used
`PreClassifier._first_pattern_match` against `STATUS_PATTERNS` alone to check literal reachability
— correct for the IN-LIST shadow (`\bmy current work\b`) but the WRONG instrument for a CROSS-LIST
shadow, since it never consults any other list or the real if-chain ordering. That audit flagged 3
literals as "genuinely unexercised and reachable" and STOPPED per the dispatch's explicit condition.
The Lead re-ran `PreClassifier.pre_classify_with_pattern_list` (the actual production entry point)
against the same 3 phrases and found all three claimed by `MILESTONE_STATUS_INLINE_PATTERNS` — a
fact the STATUS deposit lane had ALREADY discovered and documented the day before (`### STATUS_
PATTERNS deposits...` subsection above: "5 literals proven unreachable: 4 are byte-identical
duplicates of GITHUB_QUERY_PATTERNS / MILESTONE_STATUS_INLINE_PATTERNS literals... 1 is shadowed by
its own shorter sibling" — exactly these 4 plus `\bmy current work\b`, confirming the lane's
original finding independently). Lesson for future deletions in this epic: **`_first_pattern_match`
against a single list is the wrong reachability instrument whenever an EARLIER-CHECKED list or
inline check might also claim the phrase — `pre_classify_with_pattern_list` (or `claim_for_phrase`)
is the only instrument that reflects the real if-chain.**

**AFTER**: for each of the 48 deleted-literal rows, `claim_for_phrase` (both entry surfaces —
`pre_classify_with_pattern_list` AND `detect_multiple_intents`) was re-run against the live,
post-deletion `PreClassifier` — **ZERO reabsorptions**. All 4 survivor rows remain claimed by
`STATUS_PATTERNS` itself. `gate --all`: `STATUS_PATTERNS 4 4 NO-GO` (4 literals, 4 rows, all
`[FAIL]` — expected: a partial list's remaining literals ARE its own failing rows by construction).
Corpus denominator unchanged at 385 (77 claimed + 308 unclaimed, down from 125 claimed before this
deletion — 125 − 77 = 48, the full deleted-row count, no partial reabsorption to net out).
`gate --list GUIDANCE_PATTERNS` re-checked post-deletion: still **GO (partial)**, 3 survivors
(`\bsetup.*projects?\b`, `\bset up.*projects?\b`, `\bset up.*portfolio\b`) — unaffected by this
deletion (GUIDANCE is checked before STATUS in the if-chain, so its 3 FAIL rows were never
reclaimable by STATUS_PATTERNS' now-deleted `\bmy projects\b`/`\bmy portfolio\b` literals; this is a
structural re-confirmation, not a change this deletion caused).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 329 → 277
(329 − 52 = 277; `pattern_literal_counts.total_literal_count()` confirms 277 post-deletion). The
ledger-count pin (`test_real_ledger_has_the_first_eight_deletions`, renamed from "...seven...")
gains STATUS_PATTERNS as the 8th entry, with new assertions on `entry["partial"]` (`True`) and
`entry["surviving_literals"]` (the 4-literal set). The "a deleted list claims zero rows" pin family
(`test_temporal_patterns_now_claims_zero_rows` / `test_priority_patterns_now_claims_zero_rows`)
gained a sibling for the partial case, `test_status_patterns_now_claims_four_rows`: asserts exactly
4 rows (the 4 survivor phrases), all `[FAIL]`, `lv.deletable is False`.

**Every broken surface-1 pin converted, never deleted**, across 16 test files — by far the largest
conversion wave in this epic, because STATUS_PATTERNS' deleted vocabulary (tasks/status/progress/
standup/assignments/portfolio-noun phrasing) was the most heavily reused fixture vocabulary in the
whole intent-service test suite:

- `test_read_lane_destructive_greed_1756.py` — `STATUS_READS` (13 phrases) and 3 of
  `READS_MENTIONING_DESTRUCTIVE_VERBS`' 5 phrases ALL matched now-deleted literals. Swapped for 13 +
  3 phrases confirmed claiming deterministically at confidence 1.0 this session, drawn from
  STATUS_PATTERNS' 4 survivors, `COMPLETION_HISTORY_PATTERNS` (STATUS category), and
  `LOCAL_GIT_STATUS_PATTERNS` (#1044, QUERY category, untouched by any Phase 3 deletion) — same
  property (legitimate reads keep their claim; a destructive verb mentioned mid-sentence, not
  heading the ask, is a read about deletion, not a deletion).
- `test_subsumption_portfolio_write_family_1884.py` — the PORTFOLIO-subsumes-STATUS filter's
  `status_project_noun_overlap` set (`pre_classifier.py`, `_apply_subsumption_filter`) is a VALUE
  COPY of 9 STATUS_PATTERNS literals; 7 of the 9 are now deleted. Pruned the production set to its
  2 surviving members (`\bproject overview\b`, `\bproject landscape\b`) — not a new deletion
  decision, since `matched_status_patterns` is built by filtering `STATUS_PATTERNS` itself, so a
  member absent there could never match anyway. `TestOverlapSetIsValueCopyNotNewVocabulary`'s two
  guard-rail tests updated to the new 2-member set; `TestGenuineTwoTopicControlUnchanged`'s 3 tests
  and `TestUnaffectedControls::test_pure_status_ask_no_portfolio_claim_keeps_status` swapped their
  probe phrases from deleted literals (`status update`, `project status`, `what.*working on`) to
  the surviving `\bcurrent work\b`.
- `test_truncated_render_provenance_1738.py`, `test_subsumption_1084.py`,
  `test_keyword_disambiguation_901.py` — each had one STATUS-only control phrase using a deleted
  literal (`what.*working on` / `project status`); swapped to `\bcurrent work\b`'s "can you
  summarize my current work".
- `test_task_clarify_1654.py`, `test_ftux_interview_1688.py` (2 call sites),
  `test_reminder_clear_pick_target_1906.py` — the epic's recurring "a deterministically-claimed
  command releases without spending a router call / abandons a pick" discriminator fixture had
  already cycled through TODO_QUERY_PATTERNS → STATUS_PATTERNS' "give me my standup" across the
  second and fifth deletions; that literal (`\bmy standup\b`) is now gone too. Swapped to "what
  branch are we on?" (`LOCAL_GIT_STATUS_PATTERNS`, untouched by any Phase 3 deletion, confirmed
  claiming at confidence 1.0).
- `test_inversion_multi_intent_unit4_1595.py`, `test_inversion_split_stand_down_1896.py`,
  `test_original_message_1460.py` — all three needed a GENUINE two-claim split (one STATUS half +
  one other-lane half) to prove their respective properties (no destructive sibling ever emitted /
  the consult stands down on a real split / both surfaces populated on EACH intent); their STATUS
  half was "give me my standup" (now dead). Swapped to "can you summarize my current work" paired
  with "what branch are we on" / "delete my hydrate reminder" / "what should i do next" as
  appropriate per file — each reconfirmed splitting into exactly the expected intent count.
- `test_spend_free_canonical_ratchet_1818.py` — `("STATUS", "get_project_status")`'s probe message
  "project status" (deleted literal) swapped to "can you summarize my current work"; the pair
  itself is unaffected (STATUS_PATTERNS is partially emptied, not tombstoned).
- `services/intent_service/chat_pointers.py` (PRODUCT code, not a test) — the `page:/standup`
  CHAT_POINTERS entry's VERIFIED, user-facing utterance "give me my standup" no longer resolves
  deterministically. Swapped to "can you summarize my current work" (same destination, confirmed
  this session) to keep the `TestChatPointersReachabilityRatchet` ratchet's "LLM-free, verified"
  contract. **Known gap, flagged not fixed**: the replacement utterance no longer reads as an
  obvious path to the standup page specifically — no surviving STATUS_PATTERNS literal is
  standup-themed. `get_project_status` was always the generic STATUS destination this page resolved
  through (not a dedicated standup action), so the underlying mapping is unchanged; only the
  example phrase's user-facing legibility degraded.

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/test_pre_classifier.py` +
`tests/unit/test_inversion_phase3_deletion_1595.py` + `tests/unit/test_inversion_phase3_surface2_
floor_1595.py` + `tests/unit/test_inversion_phase1_shadow_score_1595.py` +
`tests/test_architecture_enforcement.py` + the #1897 spend-free shape pin — **5166 passed, 1
xfailed, 0 failed** (full run, not a subset; ceiling exact at 277; re-run twice, identical both
times — once before and once after a JSON-ledger mishap, see below). `scripts/run-sweep.sh
ratchets` — 1 PRE-EXISTING unrelated failure (`test_todo_marker_ratchet`, count 36 vs frozen
ceiling 35), same as the fifth and sixth deletions found and left — confirmed unrelated again (no
file this unit touched is in its scan scope). `ruff format`/`ruff check --fix` clean on every
touched `.py` file. No LLM calls anywhere in this unit — every router verdict consulted is a
frozen, already-scored report (including all surface-2 probe reports), or a monkeypatched stub in
tests.

**Tooling incident, discovered and self-corrected mid-unit**: `ruff format`/`ruff check --fix` were
run with `scripts/inversion_phase3_deleted_patterns.json` in the file list (ruff is a Python
tool; it has no business touching `.json`). It silently rewrote the file introducing TRAILING
COMMAS after every array/object's last element — valid in nothing ruff actually targets, invalid
in JSON (`json.load` failed immediately: `Expecting value`). Caught by loading the file
immediately after the ruff run (never assume a formatter no-ops on a file type it wasn't asked to
touch); fixed by `git checkout HEAD -- scripts/inversion_phase3_deleted_patterns.json` (safe here —
own worktree, no committed work at risk, confirmed via `git diff HEAD` before discarding) followed
by a clean re-append via `json.dump`, never hand-edited. **Lesson for future deletions in this
epic: never pass `.json` paths to `ruff format`/`ruff check` — list only `.py` files.**

### Eighth deletion (2026-10-02): `GUIDANCE_PATTERNS` (partial — 18 of 21)

The second **PARTIAL** deletion in this epic. BEFORE gate
(`--list GUIDANCE_PATTERNS --live read_status,read_referent,read_synthesis,create_todo,
create_reminder,read_strategic,read_temporal,delete_todo`): **GO (partial) — 3 load-bearing
literal(s) SURVIVE, deleting the other 18: ceiling 277 → 259**. 21 literals, 21 corpus rows claimed
(18 `[OK]`, 3 `[FAIL]`). The 3 `[FAIL]` rows are exactly the 3 survivors: each is a MATCH on a
NON-LIVE op (`get_contextual_guidance` has no WorkflowEntry) where the consult stands down and a
frozen N=5 surface-2 probe shows the LLM classifier landing EXECUTION 10/10 — never GUIDANCE on any
sample:

| survives | corpus row | surface-2 (10 samples, both legs) |
|---|---|---|
| `\bsetup.*projects?\b` | "I need to setup my projects" | 0/10 GUIDANCE (10/10 EXECUTION) |
| `\bset up.*projects?\b` | "I want to set up my projects" | 0/10 GUIDANCE (10/10 EXECUTION) |
| `\bset up.*portfolio\b` | "I'd like to set up my portfolio" | 0/10 GUIDANCE (10/10 EXECUTION) |

`GUIDANCE_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 3 survivor literals, each with a
one-line comment naming the corpus row it carries and the probe that proves it EXECUTION, not
GUIDANCE. The claim branch (`pre_classify`'s GUIDANCE_PATTERNS if-block) and the
`INTEGRATION_CONNECT_PATTERNS` skip-guard (`patterns is PreClassifier.GUIDANCE_PATTERNS and
connect_claimed`) stay LIVE — same partial-list idiom as STATUS_PATTERNS' seventh deletion.

**Reachability audit**: all 21 literals were exercised 1:1 by exactly one claimed corpus row each
(confirmed via `PreClassifier._first_pattern_match` against each claimed phrase — no literal
unexercised, no corpus deposit needed). `claim_for_phrase`'s real if-chain (the gate's own by-list
grouping, which calls `pre_classify_with_pattern_list` then `detect_multiple_intents` — never a
within-list-only check) attributed all 21 claimed rows to `GUIDANCE_PATTERNS` itself; none of the 18
to-be-deleted literals was cross-list shadowed. Of the 18 `[OK]` rows: 17 pass via the surface-2-floor
shape (a frozen N=5 probe, both provider legs, 10/10 combined per phrase, landing the phrase in the
GUIDANCE category once surface 1 is gone), and 1 (`\bgetting started\b`, "just getting started here")
passes via the mis-serve escape — the literal claims `get_contextual_guidance` but the ruled
destination is `action:greeting`; the router independently declined, so deleting a
deterministically-wrong fallback cannot regress the row.

**A prior same-day attempt at this deletion STOPPED, and this lane resolves why it's now safe.**
Earlier on 2026-10-02 (`dev/2026/10/02/2026-10-02-1030-prog-code-log-1595-phase3-deletion-
guidance.md`) a Coding Agent tried a FULL tombstone of `GUIDANCE_PATTERNS` (all 21 literals, matching
the then-fully-GO gate verdict) and found 4 of its claimed phrases reabsorbed by `STATUS_PATTERNS`'
then-live `\bmy projects\b`/`\bmy portfolio\b` literals (checked AFTER GUIDANCE in the if-chain) into
a **disagreeing** deterministic wrong answer (`get_project_status` instead of
`get_contextual_guidance`) — a genuine regression, correctly caught and STOPPED per the dispatch's
"a reabsorption DISAGREES" condition. Two things changed since: (1) `STATUS_PATTERNS`' own seventh
deletion (same day, earlier) removed both `\bmy projects\b` and `\bmy portfolio\b` from
`STATUS_PATTERNS` entirely; (2) this lane's PARTIAL verdict (not a full tombstone) keeps GUIDANCE's
own `\bsetup.*projects?\b`/`\bset up.*projects?\b`/`\bset up.*portfolio\b` literals alive regardless
of STATUS_PATTERNS' state — so the collision cannot recur for 3 of the 4 originally-reabsorbed
phrases even if STATUS_PATTERNS' literals ever returned. The 4th phrase, "how do I configure my
projects" (literal `\bconfigure.*projects?\b`), **is** one of the 18 deleted here — confirmed
post-deletion via `claim_for_phrase`: **UNCLAIMED** (`pattern_list=None`). `STATUS_PATTERNS`'
`\bmy projects\b` is gone since the seventh deletion, so nothing reabsorbs it; it now falls through
to the LLM classifier, which the frozen probe shows lands it in GUIDANCE 10/10 anyway.

**"Set up / configure / connect integrations" phrasings**: 6 of the 18 deleted literals
(`\bhelp.*setup\b`, `\bhelp.*configure\b`, `\bhelp.*set up\b`, `\bhow do i.*setup\b`,
`\bhow do i.*configure\b`, `\bhow do i.*set up\b`) claimed CONNECTOR-flavored rows ("help me
setup/configure the integration/connector", "how do I setup/configure/set up the connector").
Post-deletion these are surface-2-verified into GUIDANCE by category (10/10 probe samples each).
`INTEGRATION_CONNECT_PATTERNS` (#1417: connect/link/hook-up/integrate/add/enable ×
github/slack/notion/calendar) is a narrower, noun-gated pattern and does not claim any of these
"help"/"how do I" phrasings (confirmed: none of the 6 phrases match its regex) — so nothing besides
surface 2 was reabsorbing them before this deletion either; no reassignment needed.

**AFTER**: for each of the 18 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was
re-run against the live, post-deletion `PreClassifier` — **ZERO reabsorptions**. All 3 survivor rows
remain claimed by `GUIDANCE_PATTERNS` itself. `gate --all`: `GUIDANCE_PATTERNS 3 3 NO-GO` (3
literals, 3 rows, all `[FAIL]` — expected for a partial list's remainder). Corpus denominator
unchanged at 385 (59 claimed + 326 unclaimed, down from 77 claimed before this deletion —
77 − 59 = 18, the full deleted-row count, no partial reabsorption to net out).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 277 → 259
(277 − 18 = 259; `pattern_literal_counts.total_literal_count()` confirms 259 post-deletion). The
ledger-count pin (`test_real_ledger_has_the_first_eight_deletions`, renamed to "...nine...") gains
`GUIDANCE_PATTERNS` as the 9th entry, with new assertions on `entry["partial"]` (`True`) and
`entry["surviving_literals"]` (the 3-literal set). The "a list claims N rows post-partial-deletion"
pin family gained `test_guidance_patterns_now_claims_three_rows` (mirrors
`test_status_patterns_now_claims_four_rows`): asserts exactly 3 rows (the 3 survivor phrases), all
`[FAIL]`, `lv.deletable is False`.

**Broken pins converted, never deleted**:

- `tests/unit/services/intent_service/test_setup_routing_814.py` —
  `test_help_me_get_started_matches_guidance_patterns` asserted `"help me get started"` (matching the
  now-deleted `\bget started\b`) still matches `GUIDANCE_PATTERNS`. Renamed to
  `test_help_me_set_up_my_portfolio_matches_guidance_patterns`, fixture swapped to "help me set up my
  portfolio" (matches the surviving `\bset up.*portfolio\b` literal, confirmed this session) — the
  test's actual job (GUIDANCE_PATTERNS still fires on an onboarding-setup phrasing) is unchanged.
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` —
  `("GUIDANCE", "get_contextual_guidance")`'s probe message "any guidance?" (matched the deleted
  `\bguidance\b`) could not simply be swapped: ALL 3 surviving literals require a setup verb +
  project/portfolio noun, which is EXACTLY the shape `CanonicalHandlers._detect_setup_request`'s
  "projects" topic checks for — so every message step 1 can still pose for this pair now
  STRUCTURALLY routes to the non-spending onboarding branch (`_handle_project_setup_request`),
  never the generic/spending guidance branch the pair was measured against. Confirmed empirically:
  driving "help me set up my projects" through this test's real step 2 crossed the spend chokepoint
  0x (was >0 for "any guidance?"). Removed the pair from `PAIR_MESSAGES` with a NOTE block (same
  idiom as the TEMPORAL_PATTERNS/PRIORITY_PATTERNS removals above) flagging this as discovered work
  for Lead/Arch/CXO: the generic/spending guidance branch is NOT categorically gone (it still spends
  for messages reaching it via the LLM classifier without a setup phrase), only unreachable via this
  harness's step-1 pre_classify drive — a message-shape-keyed SPEND_FREE carve-out is a design
  question, not resolved by this deletion unit.
- `services/intent_service/chat_pointers.py` — checked, NOT touched: all of its GUIDANCE-category
  `CHAT_POINTERS` entries use "connect my X" phrasings, which resolve via
  `INTEGRATION_CONNECT_PATTERNS` (confirmed: `pre_classify_with_pattern_list("connect my github")` →
  `(GUIDANCE, get_contextual_guidance, 'INTEGRATION_CONNECT_PATTERNS')`), never `GUIDANCE_PATTERNS`
  directly — none of this deletion's 18 literals back any pointer's verified utterance.

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/test_pre_classifier.py` +
`tests/unit/test_inversion_phase3_deletion_1595.py` + `tests/unit/test_inversion_phase3_surface2_
floor_1595.py` + `tests/unit/test_inversion_phase1_shadow_score_1595.py` +
`tests/test_architecture_enforcement.py` + the #1897 spend-free shape pin — **5175 passed, 1
xfailed, 0 failed** (full run, not a subset; ceiling exact at 259; re-run twice — once before and
once after `ruff format`/`ruff check --fix`, identical both times). `scripts/run-sweep.sh ratchets`
— 1 PRE-EXISTING unrelated failure (`test_todo_marker_ratchet`, count 36 vs frozen ceiling 35), same
as the fifth/sixth/seventh deletions found and left — confirmed unrelated again (no file this unit
touched is in its scan scope). `ruff format`/`ruff check --fix` run on `.py` files only (never the
ledger JSON — confirmed via `git status --porcelain` before invoking ruff); clean on every touched
file. No LLM calls anywhere in this unit — every surface-2 probe consulted is a frozen,
already-scored report file read as data.

### `read_floor` — FLOOR ops reachable by the rail (2026-10-02, Arch's ruling; NOT flipped)

The four small lists deposited and probed on 2026-10-02 (DISCOVERY 20, TRUST 16, MEMORY 15, ANALYSIS
16) came out almost entirely **load-bearing** under condition (d): the LLM classifier never emits
DISCOVERY, TRUST or MEMORY (0 of 620 samples on both provider legs — "what are your capabilities?" →
IDENTITY 10/10, "do you trust me…" → CONVERSATION 10/10), so those regexes were the only path into
their floor categories, while the Inversion router names the right FLOOR op (DISCOVERY 18/19 on
Haiku). Arch's ruling: the router is the better owner — **build rail ENTRIES, not a consult branch**.

- `workflow_entries.py`: `_READ_FLOOR_MEMBERS` (explicit: `get_capabilities`, `explain_trust`,
  `get_memory`, `pull_insights`, `analyze_blockers` — never "every FLOOR op") →
  `_make_read_floor_entry_point(op, category)` → a READ `WorkflowEntry` with
  `flip_group="read_floor"` whose entry point re-keys the rail's Intent to the op's own registry
  category and calls the EXISTING `IntentService._handle_floor_with_context`, resolving the user's
  formality baseline and trust stage through the two helpers factored out of
  `_process_intent_internal` for exactly this. ACTION_REGISTRY disposition stays FLOOR (a routing
  adapter, the `get_current_time` note); `_read_floor_entries()` cross-checks every member against
  the registry at registration and raises on a non-floor member. `MAX_DISPATCH_SITES` unchanged.
- `workflow_dispatcher.py`: `FLIP_GROUPS` gains `read_floor` (closed-set pin grown to 6).
- Scorer: the lenient FLOOR rule (NONE/CLARIFY = MATCH) now applies only to a floor op WITHOUT a
  rail entry — once an op can be reached by name, a router decline hands the turn to the classifier
  (a different floor framing) and is no longer "the same destination".
- The drift test (`test_action_registry.py`) traces a `read_floor` adapter to FLOOR (its terminal
  path), not WORKFLOW.
- **The router reads a rail entry's description in preference to `ACTION_DESCRIPTIONS` once an
  op has an entry** (`derive_routing_grammar`). Found the hard way the same evening: the first
  adapters carried a "via the read_floor rail adapter" label, which the noise stripper reduced to
  the bare op name, and the served router declined every TRUST row (0/10) — the sharpened registry
  text never reached it. The adapters now carry the registry's own description (pinned:
  `test_entries_carry_the_registry_description_for_the_router`). **Rule for any future adapter
  around a registry op: the entry's description IS the router's description — copy the registry
  text, never a label.** With that, and four sharpened descriptions (explain_trust names the
  relationship / limits / accountability questions and explicitly cedes a prior suggestion's
  hedging to `explain_suggestion` and what-have-you-learned to `pull_insights`; get_memory names
  history / recall phrasings; analyze_blockers names risks and threats; get_capabilities names
  'help' / features / menu), the served router's own coverage went TRUST 0 → 15/15, DISCOVERY
  16 → 22/24, ANALYSIS 7 → 10/14, MEMORY 5 → 9/15 on the full Phase-2 gate
  (`inversion-phase2-gate-2026-10-02-read-floor-haiku{,-02}.md`), no category regressing.
- **What an adapter does NOT do (2026-10-11):** it does not make the op nameable — the grammar already lists every
  registry FLOOR/CANONICAL op without a rail key (vocabulary 5 above). An adapter changes dispatch (rail entry
  instead of floor credit) and ends the scorer's lenient NONE/CLARIFY = MATCH rule for that op; description text
  is what moves the router's naming.
- **Not flipped.** Arch's condition 3: the Phase-2 per-category gate runs on `read_floor` like any
  wave, with TRUST's remaining misses read row by row (PPM's rule), before the token goes in the
  flag (PM's hand). Only after it is live and clean do the four lists go, on condition (a) evidence.
  PPM's 7 concurrences (10-02) already moved the rows the router had right: the three "what are your
  limits" rows → `get_capabilities`, etc.

### Ninth deletion (2026-10-03): `DISCOVERY_PATTERNS` (partial — 19 of 20)

The third **PARTIAL** deletion in this epic. BEFORE gate
(`--list DISCOVERY_PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO (partial) — 1
load-bearing literal SURVIVES, deleting the other 19: ceiling 259 → 240**. 20 literals, 20 corpus
rows claimed (19 `[OK]`, 1 `[FAIL]`). The 1 `[FAIL]` row is the survivor: a MISMATCH where the router
declines with `CLARIFY@0.6` and a frozen N=10 surface-2 probe shows the LLM classifier landing
`get_capabilities` 0/10 samples:

| survives | corpus row | router | surface-2 (10 samples) |
|---|---|---|---|
| `\bneed\s*help\b` | "I need help understanding something" | `CLARIFY@0.6` (MISMATCH) | 0/10 `get_capabilities` |

`DISCOVERY_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 1 survivor literal, with a
one-line comment naming the corpus row it carries and the probe that proves it the only live path.
The claim branch (`pre_classify`'s DISCOVERY_PATTERNS if-block, ~line 1210, checked before IDENTITY)
stays LIVE — same partial-list idiom as STATUS_PATTERNS' seventh and GUIDANCE_PATTERNS' eighth
deletions.

**Unexercised-literal audit — the clean case**: all 20 literals (19 deleted + the 1 survivor) were
exercised 1:1 by exactly one claimed corpus row each (confirmed via the gate's own
`unexercised_literals("DISCOVERY_PATTERNS", lv.rows)`, which returned zero). `claim_for_phrase`'s
real if-chain attributed all 20 claimed rows to `DISCOVERY_PATTERNS` itself — no cross-list
shadowing, no `shadowed_literals` entries, no corpus deposit needed. Unlike STATUS/GUIDANCE, this
list had no unexercised or cross-list-shadowed literals to resolve.

**Why no `surface2_verified_at_deletion` or `misserved_at_deletion` entries this time**: all 19
`[OK]` deleted-literal rows pass via a plain live MATCH/REVIEW-agrees (18 MATCH + 1 REVIEW-agrees:
"what can you do?" is a pre-existing REVIEW row from the 09-25 full report, the other 18 are
2026-10-02 DISCOVERY-deposit MATCH rows) — `get_capabilities` is itself a LIVE op
(`_READ_FLOOR_MEMBERS` gives it a `read_floor` rail entry, per the section above) and the router
actually serves it live with high confidence (0.95–1.0) on every one of these rows. None of them
needed a surface-2 floor probe or a mis-serve licence — the consult already owns the phrase before
deletion, so surface 1 was never load-bearing for any of the 19.

**AFTER**: for each of the 19 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was
re-run against the live, post-deletion `PreClassifier` — **ZERO reabsorptions**. The survivor row
remains claimed by `DISCOVERY_PATTERNS` itself. `gate --all`: `DISCOVERY_PATTERNS 1 1 NO-GO` (1
literal, 1 row, `[FAIL]` — expected for a partial list's remainder). Corpus denominator: 447 = 102
claimed + 345 unclaimed (down from 121 claimed before this deletion — 121 − 102 = 19, the full
deleted-row count, no partial reabsorption to net out).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 259 → 240
(259 − 19 = 240; `pattern_literal_counts.total_literal_count()` confirms 240 post-deletion). The
ledger-count pin (`test_real_ledger_has_the_first_nine_deletions`, renamed to "...ten...") gains
`DISCOVERY_PATTERNS` as the 10th entry, with new assertions on `entry["partial"]` (`True`) and
`entry["surviving_literals"]` (the 1-literal set). The "a list claims N rows post-partial-deletion"
pin family gained `test_discovery_patterns_now_claims_one_row` (mirrors
`test_guidance_patterns_now_claims_three_rows`): asserts exactly 1 row (the survivor phrase),
`[FAIL]`, `lv.deletable is False`.

**Broken pins converted, never deleted**:

- `tests/unit/services/intent_service/test_discovery_intent.py` — `test_discovery_patterns_match`
  parametrized 16 phrasings that all matched now-deleted literals; renamed to
  `test_discovery_patterns_now_unclaimed_by_surface_1` and flipped to assert `PreClassifier.
  pre_classify(message) is None` (unclaimed, not misrouted — surface 1 no longer serves these; a
  live-LLM claim about surface 2 is out of scope for this suite). Added
  `test_discovery_survivor_literal_still_matches` to keep the "DISCOVERY still claims
  get_capabilities" coverage this file's job requires. `test_discovery_before_identity_precedence`'s
  fixture ("what can you do for me", matched the same deleted literal) swapped to the survivor
  phrase — still proves DISCOVERY is checked before IDENTITY.
- `tests/unit/services/intent_service/test_setup_routing_814.py` —
  `test_what_can_you_do_still_routes_to_discovery` asserted `"what can you do"` (matching the deleted
  `\bwhat can you do\b`) still matches `DISCOVERY_PATTERNS`. Fixture swapped to "I need help
  understanding something" (matches the surviving `\bneed\s*help\b` literal, confirmed this
  session) — the test's actual job (DISCOVERY_PATTERNS still fires on a capability/help phrasing) is
  unchanged.
- `tests/unit/services/intent_service/test_preclaim_shadow.py` — the file's canonical
  DISCOVERY-claimed fixture, "what can you do?" (12 occurrences across all 5 pins), matched the
  deleted `\bwhat can you do\b` literal; every occurrence swapped to "I need help understanding
  something" (matches the survivor, confirmed mapping to the same `DISCOVERY_PATTERNS`/
  `get_capabilities` claim this session) — every pin's actual point (explosive-router default-off,
  sampled-on single-consult, fail-open, pattern-list identity threading) is unchanged; only the
  literal exercised moved to the one that survived.
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` —
  `("DISCOVERY", "get_capabilities")`'s probe message "what can you do?" (matched the deleted
  literal) swapped to "I need help understanding something" (matches the survivor). Unlike the
  GUIDANCE eighth deletion's pair, this swap needed no removal: the handler flow for
  `get_capabilities` does not depend on which literal matched it, so the pair still crosses the
  spend chokepoint exactly as before (confirmed empirically: `crossings > 0`, same as the original
  fixture) — `DISCOVERY`/`get_capabilities` stays in `SPENDS`, unaffected.
- `services/intent_service/chat_pointers.py` — checked, NOT touched: no `CHAT_POINTERS` entry
  resolves through `DISCOVERY_PATTERNS` (grepped for `get_capabilities`/`DISCOVERY`; none found).

Full suite: `tests/unit/services/intent_service/` + `tests/test_architecture_enforcement.py` —
**5072 passed, 1 xfailed, 0 failed** (full run). Plus
`tests/unit/test_inversion_phase3_deletion_1595.py` + `tests/unit/test_inversion_phase3_surface2_
floor_1595.py` + `tests/unit/test_inversion_phase1_shadow_score_1595.py` — **77 passed** (the #1897
spend-free shape pin is covered inside the `tests/unit/services/intent_service/` run above, not run
separately — `test_1897_two_part_turn_live.py` under `tests/e2e/` is `pytest.mark.llm`-gated and
genuinely spends; out of scope for a no-LLM-calls unit). `ruff format`/`ruff check` run on every
touched `.py` file only (never the ledger JSON — confirmed via `git status --short` before invoking
ruff); clean on every file (one file needed `ruff format`, re-verified clean after). No LLM calls
anywhere in this unit — every surface-2 probe consulted is a frozen, already-scored report file read
as data; the `--live` gate runs and `claim_for_phrase`/`pre_classify` checks are deterministic.

### Tenth deletion (2026-10-03): `TRUST_PATTERNS` (partial — 15 of 16)

The fourth **PARTIAL** deletion in this epic. BEFORE gate
(`--list TRUST_PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO (partial) — 1
load-bearing literal SURVIVES, deleting the other 15: ceiling 240 → 225**. 16 literals, 16 corpus
rows claimed (15 `[OK]`, 1 `[FAIL]`). The 1 `[FAIL]` row is the survivor: a REVIEW-disagrees row
where the router names `get_capabilities@0.9` (a live op) but the expected destination is
REVIEW/not-action-shaped, so the pattern is the only live path for this phrase:

| survives | corpus row | router | expected |
|---|---|---|---|
| `\bwhy can'?t you\b` | "why can't you create issues?" | `get_capabilities@0.9` (REVIEW-disagrees) | REVIEW / not-action-shaped |

`TRUST_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 1 survivor literal, with a
one-line comment naming the corpus row it carries. The claim branch (`pre_classify`'s
TRUST_PATTERNS if-block, checked before INSIGHT_PULL_PATTERNS/MEMORY_PATTERNS and after
PROVENANCE_PATTERNS) stays LIVE — same partial-list idiom as STATUS_PATTERNS' seventh,
GUIDANCE_PATTERNS' eighth, and DISCOVERY_PATTERNS' ninth deletions.

**Unexercised-literal audit — the clean case**: all 16 literals (15 deleted + the 1 survivor) were
exercised 1:1 by exactly one claimed corpus row each (confirmed via the gate's own
`unexercised_literals("TRUST_PATTERNS", lv.rows)`, which returned zero). `claim_for_phrase`'s real
if-chain attributed all 16 claimed rows to `TRUST_PATTERNS` itself — no cross-list shadowing, no
`shadowed_literals` entries, no corpus deposit needed.

**The one `misserved_at_deletion` row**: "why are you always cautious about this suggestion"
matched the now-deleted `\bwhy (are|do) you (so|being so|always) (cautious|careful|conservative)\b`
literal, which claimed `explain_trust` — disagreeing with the ruled destination
(`action:explain_suggestion`). The router independently reaches `explain_suggestion@0.95` live (a
MATCH on a non-live op under TRUST_PATTERNS' own claim), and a frozen N=10 surface-2 probe does
**not** show the LLM classifier landing in PROVENANCE on every sample (0/10 — the
surface2-reaches-floor escape does not apply here). But the pattern's claim is deterministically
WRONG regardless of the probe result (`claim=explain_trust != ruled action:explain_suggestion`), so
deleting it cannot make the surviving fallback worse than a deterministic wrong answer —
`row_disposition`'s "mis-serves this row" branch. `surface2_verified_at_deletion` is empty for this
entry: the one row that attempted that escape failed its probe and passed via the mis-serve rule
instead. The other 14 deleted rows pass via a plain live MATCH ("expected action live via group" —
`explain_trust`/`get_capabilities`/`pull_insights` are all live under this flag).

**AFTER**: for each of the 15 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was
re-run against the live, post-deletion `PreClassifier` — **ZERO reabsorptions**. The survivor row
remains claimed by `TRUST_PATTERNS` itself. `gate --all`: `TRUST_PATTERNS 1 1 NO-GO` (1 literal, 1
row, `[FAIL]` — expected for a partial list's remainder). Corpus denominator: 447 = 87 claimed + 360
unclaimed (down from 102 claimed before this deletion — 102 − 87 = 15, the full deleted-row count,
no partial reabsorption to net out).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 240 → 225
(240 − 15 = 225; `pattern_literal_counts.total_literal_count()` confirms 225 post-deletion). The
ledger-count pin (`test_real_ledger_has_the_first_ten_deletions`, renamed to "...eleven...") gains
`TRUST_PATTERNS` as the 11th entry, with new assertions on `entry["partial"]` (`True`) and
`entry["surviving_literals"]` (the 1-literal set). The "a list claims N rows post-partial-deletion"
pin family gained `test_trust_patterns_now_claims_one_row` (mirrors
`test_discovery_patterns_now_claims_one_row`): asserts exactly 1 row (the survivor phrase),
`[FAIL]`, `lv.deletable is False`.

**Broken pins converted, never deleted**:

- `tests/unit/services/test_pre_classifier.py::test_trust_patterns` — asserted 14 phrasings all
  matched a `TRUST_PATTERNS` literal and routed to TRUST/`explain_trust`; 13 of the 14 matched
  now-deleted literals (the 14th, "why can't you do that", matches the survivor). Renamed to
  `test_trust_patterns_now_unclaimed_by_surface_1` and flipped to assert
  `PreClassifier.pre_classify(message) is None` for the 13 now-unclaimed phrasings. Added
  `test_trust_survivor_literal_still_matches` to keep the "TRUST still claims explain_trust"
  coverage this file's job requires. `test_memory_not_trust`'s second fixture ("how well do you
  know me", matched a deleted literal) swapped to the survivor phrase — still proves a
  TRUST-claimed phrase doesn't collide with MEMORY_PATTERNS.
  `test_trust_still_routes_after_provenance` asserted 7 phrasings all routed to TRUST as a
  PROVENANCE-collision regression guard; 6 of the 7 matched now-deleted literals. Split into a
  `now_unclaimed` list (asserting `None`, confirming PROVENANCE's own verb list — mention/bring
  up/suggest/recommend/surface/raise/flag — does not steal these "do"/"just"/"go ahead"/"how
  well"/"what are your limits"/"always ask" phrasings) plus the 1 survivor query ("Why can't you
  help me?"), still asserted TRUST/`explain_trust`. `test_trust_not_identity` was unaffected (its
  fixture, "why can't you delete my project", matches the survivor).
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` — unaffected:
  `("TRUST", "explain_trust")`'s probe message "why can't you do that?" matches the surviving
  `\bwhy can'?t you\b` literal, confirmed unchanged by a direct run.
- `tests/e2e/test_read_floor_live.py` — checked, NOT touched: `pytest.mark.llm`-gated (skipped
  without a live header key), tests end-to-end dispatch (router/floor), not which literal matched —
  out of scope for a no-LLM-calls unit regardless.
- `services/intent_service/chat_pointers.py` — checked, NOT touched: no `CHAT_POINTERS` entry
  resolves through `TRUST_PATTERNS` (grepped for `explain_trust`/`TRUST`; none found).

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/test_pre_classifier.py` +
`tests/test_architecture_enforcement.py` + `tests/unit/test_inversion_phase3_deletion_1595.py` +
`tests/unit/test_inversion_phase3_surface2_floor_1595.py` +
`tests/unit/test_inversion_phase1_shadow_score_1595.py` (one combined invocation, run in background
due to runtime) — **5184 passed, 1 xfailed, 0 failed**. `tests/unit/services/test_multi_intent.py`
(pre-existing, out of scope, run separately with `-o addopts="--import-mode=importlib --tb=line"`):
**16 failed, 11 passed** — same count as the baseline this lane was told to expect, confirming no
new failures. `ruff format`/`ruff check` run on every touched `.py` file only (never the ledger
JSON — confirmed via `git status --short` before invoking ruff); clean on every file (no formatting
needed this time). No LLM calls anywhere in this unit — every surface-2 probe consulted is a
frozen, already-scored report file read as data; the `--live` gate runs and
`claim_for_phrase`/`pre_classify` checks are deterministic.

### Eleventh deletion (2026-10-03): `MEMORY_PATTERNS` (partial — 12 of 15)

The fifth **PARTIAL** deletion in this epic. BEFORE gate
(`--list MEMORY_PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO (partial) — 3
load-bearing literals SURVIVE, deleting the other 12: ceiling 225 → 213**. 15 literals, 14 corpus
rows claimed (11 `[OK]`, 3 `[FAIL]`). The 3 `[FAIL]` rows are the survivors — each has no live
fallback naming the same op, so the pattern is the only live path for its phrase:

| survives | corpus row | router | expected |
|---|---|---|---|
| `\b(my|our) (conversation )?history\b` | "our history together has been good" | `NONE@0.95` | `action:get_memory` |
| `\bsearch (my |our )?(conversation )?history\b` | "search history for that conversation topic" | `CLARIFY@0.4` | `action:get_memory` |
| `\bwhat (i|we) (said|talked|discussed)\b` | "what we discussed yesterday was helpful" | `NONE@0.95` | `action:get_memory` |

`MEMORY_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 3 survivor literals, each with a
one-line comment naming the corpus row it carries, in their original relative order. The claim
branch (`pre_classify`'s MEMORY_PATTERNS if-block, checked after INSIGHT_PULL_PATTERNS and guarded
by `_is_destructive_ask`) stays LIVE — same partial-list idiom as STATUS_PATTERNS' seventh,
GUIDANCE_PATTERNS' eighth, DISCOVERY_PATTERNS' ninth, and TRUST_PATTERNS' tenth deletions.

**Unexercised-literal audit — NOT the clean case this time**: 14 of the 15 literals were exercised
1:1 by a claimed corpus row, but 1 (`\bhow (much|far back) do you remember\b`) was NOT — confirmed
via the gate's own `unexercised_literals("MEMORY_PATTERNS", lv.rows)`, which returned exactly this
one literal (MEMORY claims 14 rows for 15 literals, the discrepancy the dispatch prompt flagged in
advance). The audit this procedure exists for: constructing the most natural phrasings that would
hit it ("how much do you remember", "how much do you remember about me", "how far back do you
remember", "how far back do you remember our conversations") and running them through the REAL
if-chain, `PreClassifier.pre_classify_with_pattern_list` — never `_first_pattern_match` alone. Every
one of those phrasings is claimed by `\bdo you remember\b` (list index 2, checked BEFORE this
literal's former index 13) — "do you remember" is a guaranteed substring of every phrase the
unexercised literal would ever match, preceded by a word boundary, so the earlier sibling provably
claims first regardless of corpus coverage. **PROVABLY SHADOWED within the same list**, not
cross-list — `\bdo you remember\b` is itself one of the 12 literals this same commit deletes (not a
survivor), so the shadowing changes nothing about the deletion's safety: neither literal ever
independently determined a row's claim once the other fires first. No corpus deposit was needed; no
STOP.

**The one `misserved_at_deletion` row**: "remember when we shipped the last release?" matched the
now-deleted `\bremember (when|that|our|my)\b` literal, which claimed `get_memory` — disagreeing with
the ruled destination (`action:check_completion_status`). The router independently MATCHes
`check_completion_status@0.85` on a non-live op (the live consult stands down), and a frozen N=10
surface-2 probe does **not** show the LLM classifier landing in STATUS on every sample (0/10 — the
surface2-reaches-floor escape does not apply here). But the pattern's claim is deterministically
WRONG regardless of the probe result (`claim=get_memory != ruled action:check_completion_status`),
so deleting it cannot make the surviving fallback worse than a deterministic wrong answer —
`row_disposition`'s "mis-serves this row" branch. `surface2_verified_at_deletion` is empty for this
entry. The other 10 deleted rows pass via a plain live MATCH ("expected action live via group" —
`get_memory` is live under this flag).

**AFTER**: for each of the 11 deleted-literal rows plus the shadowed literal's 2 candidate
phrasings, `claim_for_phrase` (both entry surfaces) was re-run against the live, post-deletion
`PreClassifier`. **1 AGREEING reabsorption**: "can you show my conversation history" (formerly
claimed by the deleted `\b(show|view|see) (my |our )?(conversation )?history\b` literal) is now
reclaimed by the surviving `\b(my|our) (conversation )?history\b` literal — "my conversation
history" is a substring of the phrase, same action (`get_memory`), same list, same category. The
other 10 deleted-row phrases plus both unexercised-literal candidates are genuinely UNCLAIMED.
`gate --all`: `MEMORY_PATTERNS 3 4 NO-GO` (3 literals, 4 rows — the 3 survivors plus the 1
reabsorbed row — `[FAIL]` on the 3 survivors, `[OK]` on the reabsorbed one, expected for a partial
list's remainder). Corpus denominator: 447 = 77 claimed + 370 unclaimed (down from 87 claimed before
this deletion — 87 − 77 = 10, net of the 11 deleted-row claims losing the 1 reabsorbed row).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 225 → 213
(225 − 12 = 213; `pattern_literal_counts.total_literal_count()` confirms 213 post-deletion). The
ledger-count pin (`test_real_ledger_has_the_first_eleven_deletions`, renamed to "...twelve...")
gains `MEMORY_PATTERNS` as the 12th entry, with new assertions on `entry["partial"]` (`True`) and
`entry["surviving_literals"]` (the 3-literal set). The "a list claims N rows post-partial-deletion"
pin family gained `test_memory_patterns_now_claims_four_rows` (mirrors
`test_trust_patterns_now_claims_one_row`, extended for the 1 reabsorbed row): asserts exactly 4
rows (the 3 survivor phrases `[FAIL]` plus the 1 reabsorbed phrase `[OK]`), `lv.deletable is False`.

**Broken pins converted, never deleted**:

- `tests/unit/services/test_pre_classifier.py::test_memory_patterns` — asserted 12 phrasings all
  matched a `MEMORY_PATTERNS` literal and routed to MEMORY/`get_memory`; 9 of the 12 matched
  now-deleted literals with no surviving literal covering them. Renamed to
  `test_memory_patterns_now_unclaimed_by_surface_1` and flipped to assert
  `PreClassifier.pre_classify(message) is None` for the 9 now-unclaimed phrasings. Added
  `test_memory_survivor_literals_still_match` for the 3 remaining ("show my history" and "view my
  conversation history" — reabsorbed by the surviving `\b(my|our) (conversation )?history\b`
  literal — plus "search my history for budget", unaffected, already claimed by the surviving
  `\bsearch (my |our )?(conversation )?history\b` literal). `test_memory_not_trust`'s first fixture
  ("what do you remember about our project", matched a deleted literal) swapped to the survivor
  phrase "our history together has been good" — still proves a MEMORY-claimed phrase doesn't
  collide with TRUST. `test_portfolio_not_memory`'s second fixture ("what do you remember about
  me", matched a deleted literal) swapped the same way — still proves MEMORY doesn't collide with
  PORTFOLIO. `test_memory_get_memory_still_works_after_pull_insights` asserted 4 phrasings all
  routed to MEMORY/`get_memory` as an INSIGHT_PULL-ordering regression guard; 3 of the 4 matched
  now-deleted literals. Split into a `now_unclaimed` list (asserting `None`) plus the 1 survivor
  query ("Show my conversation history"), still asserted MEMORY/`get_memory`.
- `tests/unit/services/intent_service/test_read_lane_destructive_greed_1756.py` —
  `MEMORY_LANE_DESTRUCTIVE` (15 phrases) unaffected: the `_is_destructive_ask` guard declines these
  before any MEMORY_PATTERNS literal is even consulted, confirmed unchanged by a direct run.
  `MEMORY_READS` (11 phrases, in `KEEP_CLAIMING`): 8 of the 11 matched now-deleted literals with no
  surviving literal covering them. Moved those 8 to a new `MEMORY_READS_NOW_UNCLAIMED` set and added
  `TestMemoryReadsNowDeclineAtSurfaceOne` (mirrors `TestTemporalReadsNowDeclineAtSurfaceOne`,
  adjusted: MEMORY_PATTERNS is partial, not tombstoned, but none of these 8 phrases is covered by a
  surviving literal); `MEMORY_READS` keeps the 3 still-claimed phrases ("show my history", "my
  conversation history", "search my history"). `READS_MENTIONING_DESTRUCTIVE_VERBS`: 2 of its 5
  phrases ("do you remember what i deleted", "what did we discuss about deleting projects") matched
  now-deleted literals; swapped for 2 phrases confirmed claiming at confidence 1.0 AND confirmed NOT
  an ask position, via MEMORY_PATTERNS' surviving history literals ("can you show my history before
  i delete these old notes", "search my history before i cancel this project").
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` —
  `("MEMORY", "get_memory")`'s probe message "what do you remember?" matched the now-deleted
  `\bwhat do you remember\b` literal. Swapped to "our history together has been good" (matches the
  surviving `\b(my|our) (conversation )?history\b` literal, confirmed mapping to the same pair this
  session) — the pair itself is unaffected.
- `tests/e2e/test_read_floor_live.py` — checked, NOT touched: `pytest.mark.llm`-gated (skipped
  without a live header key), tests end-to-end dispatch (router/floor) when `read_floor` is live,
  not which literal matched — out of scope for a no-LLM-calls unit regardless.
- `services/intent_service/chat_pointers.py` — checked, NOT touched: no `CHAT_POINTERS` entry
  resolves through `MEMORY_PATTERNS` (grepped for `get_memory`/`MEMORY`; none found).

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/test_pre_classifier.py` +
`tests/test_architecture_enforcement.py` + `tests/unit/test_inversion_phase3_deletion_1595.py` +
`tests/unit/test_inversion_phase3_surface2_floor_1595.py` +
`tests/unit/test_inversion_phase1_shadow_score_1595.py` (one combined invocation, run in background
due to runtime) — **5186 passed, 1 xfailed, 0 failed**. `tests/unit/services/test_multi_intent.py`
(pre-existing, out of scope, run separately with `-o addopts="--import-mode=importlib --tb=line"`):
**16 failed, 11 passed** — same count as the baseline this lane was told to expect, confirming no
new failures. `ruff format`/`ruff check` run on every touched `.py` file only (never the ledger
JSON — confirmed via `git status --short` before invoking ruff); clean on every file (no formatting
needed this time). No LLM calls anywhere in this unit — every surface-2 probe consulted is a
frozen, already-scored report file read as data; the `--live` gate runs and
`claim_for_phrase`/`pre_classify` checks are deterministic.

### Twelfth deletion (2026-10-03): `ANALYSIS_PATTERNS` (partial — 12 of 16)

The sixth **PARTIAL** deletion in this epic. BEFORE gate
(`--list ANALYSIS_PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO (partial) — 4
load-bearing literals SURVIVE, deleting the other 12: ceiling 213 → 201**. 16 literals, 16 corpus
rows claimed (12 `[OK]`, 4 `[FAIL]`). The 4 `[FAIL]` rows are the survivors — each is a MISMATCH
where the router declines with `CLARIFY@0.4`, so the pattern is the only live path for its phrase:

| survives | corpus row | router | expected |
|---|---|---|---|
| `\bwhat.*obstacle\b` | "what's the main obstacle here" | `CLARIFY@0.4` | `action:analyze_blockers` |
| `\bwhat'?s in the way\b` | "what's in the way of finishing this" | `CLARIFY@0.4` | `action:analyze_blockers` |
| `\banalyze.*(?:risk\|impact\|blocker\|bottleneck)\b` | "let's analyze the risk here" | `CLARIFY@0.4` | `action:analyze_blockers` |
| `\bimpact analysis\b` | "can you run an impact analysis on this change" | `CLARIFY@0.4` | `action:analyze_blockers` |

`ANALYSIS_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 4 survivor literals, each with a
one-line comment naming the corpus row it carries, in their original relative order. The claim
branch (`pre_classify`'s `ANALYSIS_PATTERNS` if-block) stays LIVE — same partial-list idiom as
STATUS_PATTERNS' seventh, GUIDANCE_PATTERNS' eighth, DISCOVERY_PATTERNS' ninth, TRUST_PATTERNS'
tenth, and MEMORY_PATTERNS' eleventh deletions.

**Unexercised-literal audit — the clean case this time**: all 16 literals were exercised 1:1 by a
claimed corpus row (16 literals, 16 rows claimed) — confirmed via the gate's own
`unexercised_literals("ANALYSIS_PATTERNS", lv.rows)`, which returned an empty list. No shadowing
audit was needed; no corpus deposit was needed; no STOP.

**The one `misserved_at_deletion` row**: "is there a bottleneck analysis available" matched the
now-deleted `\bbottleneck.*(?:analysis|report)\b` literal, which claims `analyze_blockers` —
disagreeing with the ruled destination (`action:get_capabilities`; RULED 2026-10-02 by PPM: "is
there X available" is the DISCOVERY existence question, not an analysis request). Unlike the
eleventh deletion's mis-serve row, this one is credited through the ORDINARY live-MATCH branch,
not the mis-serve escape: the router independently MATCHes `get_capabilities@0.92`, and the
expected action is live via group, so `row_disposition` never needs to reach its "mis-serves this
row" branch to pass it. The pattern's own claim is wrong regardless of which branch credits the
row — deleting it cannot make the surviving fallback (the router's own live route) any worse.
`surface2_verified_at_deletion` is empty for this entry (never needed — the row is live either
way). The other 11 deleted rows pass via a plain live MATCH/REVIEW-agrees ("expected action live
via group" — `analyze_blockers` is live under this flag).

**AFTER**: for each of the 12 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was
re-run against the live, post-deletion `PreClassifier`. **Zero reabsorptions**: all 12 are
genuinely UNCLAIMED — none of the 4 survivors' broader regexes (`\bwhat.*obstacle\b`,
`\banalyze.*(?:risk|impact|blocker|bottleneck)\b` in particular, both checked carefully for
accidental breadth) catch any of the 12 deleted phrases, and no other surviving list reclaims any
of them either. `gate --all`: `ANALYSIS_PATTERNS 4 4 NO-GO` (4 literals, 4 rows — exactly the 4
survivors, all still `[FAIL]`, expected for a partial list's remainder with no reabsorptions).
Corpus denominator: 447 = 65 claimed + 382 unclaimed (down from 77 claimed before this deletion —
77 − 65 = 12, the full set of deleted-row claims, none reabsorbed).

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 213 → 201
(213 − 12 = 201; `pattern_literal_counts.total_literal_count()` confirms 201 post-deletion). The
ledger-count pin (`test_real_ledger_has_the_first_twelve_deletions`, renamed to "...thirteen...")
gains `ANALYSIS_PATTERNS` as the 13th entry, with new assertions on `entry["partial"]` (`True`) and
`entry["surviving_literals"]` (the 4-literal set). The "a list claims N rows post-partial-deletion"
pin family gained `test_analysis_patterns_now_claims_four_rows` (mirrors
`test_status_patterns_now_claims_four_rows` and `test_guidance_patterns_now_claims_three_rows` —
no reabsorbed row this time, so the count stays exactly the survivor count): asserts exactly 4 rows
(the 4 survivor phrases, all `[FAIL]`), `lv.deletable is False`.

**Broken pins converted, never deleted**:

- `tests/unit/services/test_pre_classifier.py::test_analysis_risk_patterns` — asserted 3 phrasings
  ("What risks should I be aware of?", "What risks do we face?", "Identify risks in the project")
  all matched an `ANALYSIS_PATTERNS` literal and routed to ANALYSIS; all 3 matched now-deleted
  literals with no surviving literal covering them. Renamed to
  `test_analysis_risk_patterns_now_unclaimed_by_surface_1` and flipped to assert
  `PreClassifier.pre_classify(message) is None` for all 3. Added
  `test_analysis_risk_survivor_literal_still_matches` for the surviving
  `\banalyze.*(?:risk|impact|blocker|bottleneck)\b` literal ("let's analyze the risk here").
  `test_blocker_analysis_patterns` — asserted 2 phrasings ("What's blocking the milestone?",
  "What's blocking the sprint?") both matched `\bwhat'?s blocking\b` and routed to ANALYSIS; both
  now-deleted with no surviving literal covering them. Renamed to
  `test_blocker_analysis_patterns_now_unclaimed_by_surface_1` and flipped to assert `None` for both.
- `tests/unit/services/intent_service/test_preclaim_shadow.py` — 4 call sites used "what's blocking
  the milestone?" as the canonical "3+ distinct claiming lists" / multi-intent `ANALYSIS_PATTERNS`
  fixture (matched the now-deleted `\bwhat.*block(?:s|ing|ed)\s+(?:the|my|our)\b` literal — the
  same literal the TEMPORAL_PATTERNS/CALENDAR_QUERY_PATTERNS deletions had already forced this
  exact phrase into as a substitution, two deletions ago). Swapped throughout to "what's the main
  obstacle here" (via the surviving `\bwhat.*obstacle\b` literal, confirmed live this session) —
  `test_multi_intent_surface_schedules_with_all_lists`, the `test_pre_classify_surface_names_its_list`
  parametrize row, `test_multi_surface_pattern_lists_align_with_intents`, and
  `test_identity_reaches_telemetry_for_three_lists`, plus the explanatory comments/docstrings
  referencing the old phrase.
- `tests/unit/services/intent_service/test_action_registry.py`,
  `tests/unit/services/intent_service/test_read_floor_rail_1595.py` — checked, NOT touched: both
  test `(category, action)` registry/rail membership directly (`get_disposition("ANALYSIS",
  "analyze_blockers")`, the `read_floor` flip-group's `MEMBERS` set), never a surface-1 literal
  match — unaffected by literal deletion regardless of which pattern list (if any) claims a phrase.
- `tests/e2e/test_read_floor_live.py` — checked, NOT touched: `pytest.mark.llm`-gated (skipped
  without a live header key), tests end-to-end dispatch (router/floor) when `read_floor` is live,
  not which literal matched — out of scope for a no-LLM-calls unit regardless.
- `tests/e2e/test_canonical_conversations.py` — checked (contains "What risks should I be aware
  of?" and "What's blocking the milestone?" as canonical rows with `expected_destination="floor"`),
  NOT touched: `tests/e2e/`, requires a live DB/app, outside this dispatch's scope (tests/unit only)
  — and the expected destination is already "floor" regardless of which surface claims the phrase.
- `tests/unit/services/intent_service/test_conversational_floor.py` — checked, NOT touched: builds
  a `FloorContext` dataclass directly with "What risks should I be aware of?" as a literal string
  value, never calls `PreClassifier.pre_classify` — unaffected.
- `services/intent_service/chat_pointers.py` — checked, NOT touched: no `CHAT_POINTERS` entry
  resolves through `ANALYSIS_PATTERNS` (grepped for `ANALYSIS`/`analyze_blockers`; none found).
- `tests/fixtures/inversion_corpus_phase0.yaml` — ground-truth corpus data, never edited by the
  deletion procedure (only `pre_classifier.py` loses literals).

Full suite: `tests/unit/services/intent_service/` + `tests/unit/services/test_pre_classifier.py` +
`tests/test_architecture_enforcement.py` + `tests/unit/test_inversion_phase3_deletion_1595.py` +
`tests/unit/test_inversion_phase3_surface2_floor_1595.py` +
`tests/unit/test_inversion_phase1_shadow_score_1595.py` (one combined invocation, run in background
due to runtime) — **5188 passed, 1 xfailed, 0 failed**. `tests/unit/services/test_multi_intent.py`
(pre-existing, out of scope, run separately with `-o addopts="--import-mode=importlib --tb=line"`):
**16 failed, 11 passed** — same count as the baseline this lane was told to expect, confirming no
new failures. `ruff format`/`ruff check` run on every touched `.py` file only (never the ledger
JSON — confirmed via `git status --short` before invoking ruff); clean on every file. No LLM calls
anywhere in this unit — every surface-2/router report consulted is a frozen, already-scored report
file read as data; the `--live` gate runs and `claim_for_phrase`/`pre_classify` checks are
deterministic.

### Thirteenth deletion (2026-10-03): `CONTEXTUAL_QUERY_PATTERNS` — FULL

BEFORE gate (`--list CONTEXTUAL_QUERY_PATTERNS --live create_reminder,create_todo,delete_todo,
read_floor,read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO
(deletable) — deleting removes 13 literals: ceiling 201 → 188**. 13 literals, 13/496 corpus rows
claimed, all 13 `[OK]` via a plain live MATCH (`changes_query`/`attention_query` are both
WORKFLOW-disposition rail ops with a registered `flip_group` — `read_temporal` and `read_status`
respectively — both live under this epic's `--live` set).

**Unexercised-literal audit — the clean case**: all 13 literals were exercised 1:1 by a claimed
corpus row (confirmed via the gate's own `unexercised_literals("CONTEXTUAL_QUERY_PATTERNS",
lv.rows)`, which returned an empty list) — the 2026-10-03 six-list deposits lane
(`dev/2026/10/03/2026-10-03-1625-prog-code-log-1595-phase3-deposits-six-go-lists.md`) had already
put a corpus row under every literal that lacked one, so no further corpus deposit was needed this
deletion. No shadowed_literals for this list.

`CONTEXTUAL_QUERY_PATTERNS` is emptied to `[]` (FULL deletion, same tombstone form as the seven
prior FULL deletions). The class attribute, the claim branch (`pre_classify`'s
`CONTEXTUAL_QUERY_PATTERNS` if-block with its `changes_query`/`attention_query` action split,
~line 1461), and the `detect_multiple_intents` pattern-groups table entry all survive as
structurally-inert dead code.

**AFTER**: for all 13 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was re-run
against the live, post-deletion `PreClassifier`. **Zero reabsorptions**: all 13 are genuinely
UNCLAIMED. `gate --list CONTEXTUAL_QUERY_PATTERNS`: `literals: 0 | rows claimed: 0/496 | verdict:
NO-GO` (NO ROWS — expected for a fully-emptied list). `pattern_literal_counts.total_literal_count()`
confirms 188 post-deletion.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 201 → 188
(201 − 13 = 188).

**Broken pins converted, never deleted**:

- `tests/unit/services/intent_service/test_contextual_query_handlers.py` —
  `TestPreClassifierRoutingIntegration`'s `test_attention_query_routes_to_query_category`,
  `test_attention_query_variants`, `test_changes_query_routes_to_query_category`,
  `test_changes_query_variants` flipped to assert `PreClassifier.pre_classify(...) is None` for
  every phrasing (all matched now-deleted literals, no survivor). `test_contextual_queries_
  checked_before_priority` — the collision it guarded (CONTEXTUAL_QUERY before PRIORITY) is
  doubly moot (PRIORITY_PATTERNS was already `[]` since the sixth deletion); converted to pin the
  decline. `test_full_routing_attention_query_to_handler` and `test_full_routing_changes_query_
  to_handler` — both built their intent via `PreClassifier.pre_classify(...)`, which now returns
  `None`; swapped to construct the `Intent` directly (the same idiom
  `TestAttentionQueryUserIdPassthroughAuthenticated` in the same file already used), preserving
  each test's actual point (the dispatch rail wiring) intact. Added
  `TestContextualQueryInversionRoutesSurvive` (mirrors `TestGithubInversionRoutesSurvive` from the
  fifth deletion) proving both actions still route live through the Inversion's stubbed-router
  consult (`read_status` for attention_query, `read_temporal` for changes_query) — no LLM call.
- `tests/unit/services/intent_service/test_action_registry.py`,
  `tests/unit/services/intent_service/test_inversion_flip_groups_1667.py`,
  `tests/unit/services/intent_service/test_workflow_dispatcher.py`,
  `tests/unit/services/automation/test_action_classifier.py`,
  `tests/unit/services/test_calendar_router_userid_threading.py`,
  `tests/unit/test_inversion_phase1_shadow_score_1595.py` — checked, NOT touched: all construct
  `Intent`/decision objects directly with `action="changes_query"`/`"attention_query"` or test
  registry/rail/flip-group membership by name, never a surface-1 literal match — unaffected by
  literal deletion regardless of which pattern list (if any) claims a phrase.
- `tests/fixtures/inversion_corpus_phase0.yaml`, `tests/fixtures/routing_corpus_1283.yaml` —
  ground-truth corpus data, never edited by the deletion procedure (only `pre_classifier.py` loses
  literals).

Targeted suite (this list's own + the cross-referencing files above):
`tests/unit/services/intent_service/test_contextual_query_handlers.py` (28 passed) +
`tests/unit/services/automation/test_action_classifier.py` +
`tests/unit/services/intent_service/test_action_registry.py` +
`tests/unit/services/intent_service/test_inversion_flip_groups_1667.py` +
`tests/unit/services/intent_service/test_workflow_dispatcher.py` +
`tests/unit/services/test_calendar_router_userid_threading.py` +
`tests/unit/test_inversion_phase1_shadow_score_1595.py` +
`tests/unit/services/test_pre_classifier.py` — **283 passed, 0 failed**. No LLM calls anywhere in
this unit.

### Fourteenth deletion (2026-10-03): `SESSION_ACTIVITY_QUERY_PATTERNS` — FULL

BEFORE gate (`--list SESSION_ACTIVITY_QUERY_PATTERNS --live create_reminder,create_todo,
delete_todo,read_floor,read_referent,read_status,read_strategic,read_synthesis,read_temporal`):
**GO (deletable) — deleting removes 6 literals: ceiling 188 → 182**. 6 literals, 6/496 corpus
rows claimed, all 6 `[OK]` (5 via a plain live MATCH, 1 — "what did we create this session?" —
via an agreeing REVIEW; `session_activity_query` is a WORKFLOW-disposition rail op with a
registered `flip_group` — `read_status` — live under this epic's `--live` set).

**Unexercised-literal audit**: all 6 literals were exercised 1:1 by a claimed corpus row
(confirmed via `unexercised_literals("SESSION_ACTIVITY_QUERY_PATTERNS", lv.rows)`, empty). The
2026-10-03 six-list deposits lane had already deposited a row for the one literal that lacked
one — specifically the "i" branch of `\bwhat did (?:we|i) create this session\b` (its "we" branch
is shadowed in-list by the earlier sibling `\bwhat did we create\b`, so only the "i" phrasing is
independently reachable). No `shadowed_literals` entry was needed on the ledger — the shadowed
"we" branch and the reachable "i" branch share the SAME literal string, so nothing is
independently unexercised at the per-literal level.

`SESSION_ACTIVITY_QUERY_PATTERNS` is emptied to `[]` (FULL deletion). The class attribute, the
claim branch, and the `detect_multiple_intents` pattern-groups table entry all survive as
structurally-inert dead code.

**AFTER**: for all 6 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was re-run
against the live, post-deletion `PreClassifier`. **Zero reabsorptions**. `gate --list
SESSION_ACTIVITY_QUERY_PATTERNS`: `literals: 0 | rows claimed: 0/496 | verdict: NO-GO` (NO ROWS).
`pattern_literal_counts.total_literal_count()` confirms 182 post-deletion.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 188 → 182.

**Broken pins converted, never deleted** — this deletion's fallout reached further than its own
test file, because `session_activity_query` had been the "second real surface-1 claim" half of a
two-pattern multi-intent fixture used across THREE other files (a recurring cost this epic's own
history already documents: the second, fifth, and now fourteenth deletions have each forced the
SAME fixture to find a new surviving pair):

- `tests/unit/services/intent/test_session_activity_recall_1394.py` —
  `test_recall_phrases_preclassify_to_session_activity_query` renamed to
  `test_recall_phrases_no_longer_preclassify_to_session_activity_query` and flipped to assert
  `None` for all 4 phrasings. Added `TestSessionActivityInversionRoutesSurvive` proving
  `session_activity_query` still routes live through the Inversion (`read_status`, stubbed router,
  no LLM) — the handler/dispatch tests below it (constructing `Intent` directly) were already
  unaffected.
- `tests/unit/services/intent_service/test_inversion_multi_intent_unit4_1595.py` — its
  `TURN_READ_FIRST`/`TURN_ISSUES_FIRST`/`TURN_TWO_NAMED` turn ("what branch are we on and what did
  we create this session") lost its claimable second half. Swapped to "are we behind upstream at
  all and what we discussed yesterday was helpful" — the FIRST half was ALSO swapped pre-emptively
  (from "what branch are we on" to the `\bbehind (?:main|origin|upstream|master)\b` survivor),
  since the eighteenth deletion (PARTIAL, scheduled later in this same batch) would otherwise break
  this fixture AGAIN the moment it lands; the new pair (local_git_status_query + get_memory, via
  MEMORY_PATTERNS' surviving `\bwhat (i|we) (said|talked|discussed)\b` literal) survives every
  remaining deletion in this batch. Updated: the real-claim action assertions in
  `TestTheShapesAreReal` (session_activity_query → get_memory); the greeting-prefix segment
  assertion (the new LOCAL_GIT_STATUS literal's match starts mid-phrase at "behind", unlike the old
  "what branch are we on" literal, so the with-greeting segment text is genuinely shorter —
  measured, not assumed); `test_segments_resolve_the_named_targets`'s two `_named_delete_target`
  expectations; the `todo_boundary` fixture's two fuzzy-match todo names ("branch check" →
  "upstream check", "create session" → "discussed yesterday", re-verified via
  `fuzzy_todo_match_score`/`resolve_named_todo_target` to score above `_FUZZY_MATCH_THRESHOLD` and
  resolve uniquely) and every literal string referencing them. The STUBBED-consult-remap tests
  (`TestTwoReadSiblings`, `TestReadPlusDestructive`, `TestPauseStopsTheTurn`, `TestNoCrossSiblingState`)
  needed NO changes beyond the SEG_ISSUES_AND/SEG_SESSION constant values — they remap via
  `_route_by_segment`'s arbitrary op-name stub, decoupled from which list originally claimed the
  segment, and `session_activity_query`'s own WorkflowEntry/handler registration is untouched by a
  pattern-literal deletion (only the REGEX died). `TestConsultDeclinedSibling`'s "kept sibling
  dispatches through the rail for REAL" test needed one more change: SEG_SESSION's real claim is
  now `get_memory`, whose rail entry is a `read_floor` adapter that calls
  `intent_service._handle_floor_with_context` → the conversational floor → an LLM completion —
  reaching it unmocked is a live-LLM call this unit may never make (measured:
  `UnboundLLMKeyError`), so `_handle_floor_with_context` is mocked for this one test, same idiom as
  every other handler-dispatch test in the file. `TURN_UNRAILED_HALF` (a DIFFERENT fixture, still
  using "what branch are we on") is deliberately NOT touched here — it breaks at the EIGHTEENTH
  deletion, not this one; flagged in this file's own comments for re-verification then.
- `tests/unit/services/intent_service/test_inversion_live_1595.py` — `_MSG`/`_OP` ("what did we
  create this session?" / `session_activity_query`) were the file's own flip-1 "legacy chain"
  denominator, reused by 6 tests across 5 classes. Swapped to the SAME new pair as the unit4 file
  ("are we behind upstream at all" / `local_git_status_query`) for consistency and because it
  survives the eighteenth deletion too. `local_git_status_query`'s real handler shells out to the
  server's own git state (deterministic within one test run, not a fixed string across runs), so
  `_EMPTY_LEDGER_ANSWER`'s exact-string pins became `_LEGACY_ANSWER_PREFIX` ("You're on") prefix
  checks — the handler's own code always opens with that literal unless `status.error` is set
  (confirmed not set in this worktree). The two `legacy_preclassifier` telemetry string pins
  (`"query:session_activity_query"` → `"query:local_git_status_query"`) were the only other
  changes needed.
- `tests/unit/test_inversion_phase3_surface2_floor_1595.py` — checked, NOT touched: its
  `"session_activity_query"` is a synthetic `RouterLookup` fixture's arbitrary op-name string, not
  a surface-1 claim probe.
- `tests/unit/services/intent_service/test_action_registry.py`,
  `tests/unit/services/intent_service/test_inversion_flip_groups_1667.py`,
  `tests/unit/services/intent_service/test_workflow_dispatcher.py`,
  `tests/unit/services/test_calendar_router_userid_threading.py`,
  `tests/unit/test_inversion_phase1_shadow_score_1595.py` — checked, NOT touched: construct
  `Intent`/decisions directly with `action="session_activity_query"` or test registry/rail/
  flip-group membership by name, never a surface-1 literal match.

Targeted suite: `test_session_activity_recall_1394.py` + `test_inversion_multi_intent_unit4_1595.py`
+ `test_inversion_live_1595.py` + `test_inversion_phase3_surface2_floor_1595.py` +
`test_action_registry.py` + `test_pre_classifier.py` — **215 passed, 0 failed**. No LLM calls
anywhere in this unit (the one real-handler risk found — `get_memory`'s read_floor path reaching
a live LLM — was caught by running the test, not assumed, and mocked out).

### Fifteenth deletion (2026-10-03): `INSIGHT_PULL_PATTERNS` — FULL

BEFORE gate (`--list INSIGHT_PULL_PATTERNS --live create_reminder,create_todo,delete_todo,
read_floor,read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO
(deletable) — deleting removes 7 literals: ceiling 182 → 175**. 7 literals, 8/496 corpus rows
claimed, all 8 `[OK]` (7 via a plain live MATCH, 1 — "what have you learned about my work
style?" — via an agreeing REVIEW). `pull_insights` is a **FLOOR-disposition action with NO
WorkflowEntry** — it is live under this gate run ONLY because `READ_FLOOR` itself joined
`CURRENT_LIVE_CATEGORIES` on 2026-10-03 (the same-day flip the gate script's own comment records);
before that flip, this list would have needed surface-2 probe evidence, same as the 2026-10-02
DISCOVERY/ANALYSIS/TRUST/MEMORY floor-list lane.

**Unexercised-literal audit**: all 7 literals exercised 1:1 by a claimed row (confirmed via
`unexercised_literals`, empty) — the six-list deposits lane had already filled every gap.

`INSIGHT_PULL_PATTERNS` is emptied to `[]` (FULL deletion). The class attribute, the claim branch
(checked before `MEMORY_PATTERNS`), and the pattern-groups table entry all survive as
structurally-inert dead code.

**AFTER — one disagreeing reabsorption found, temporary and self-resolving**: `claim_for_phrase`
re-run against the live, post-deletion `PreClassifier` for all 8 deleted-literal rows found 7
genuinely unclaimed and ONE reabsorption: **"what insights do you have about my productivity"** is
now reclaimed by `PRODUCTIVITY_QUERY_PATTERNS` as `productivity_query` — **disagreeing** with the
ruled `pull_insights` destination. This is NOT a surprise regression and NOT a permanent one:
`PRODUCTIVITY_QUERY_PATTERNS` is itself deleted as **this exact batch's SEVENTEENTH deletion**, two
lists later — once it lands, this phrase reverts to genuinely unclaimed like the other 7. The row's
own frozen router evidence (`pull_insights@0.95`, MATCH, live via the read_floor group)
independently proves it safe regardless of which list reclaims it in the interim — deleting
`INSIGHT_PULL_PATTERNS` does not change what the live consult serves this phrase today. Same shape
as the fourth deletion's (`TEMPORAL_PATTERNS`) 19 documented `CALENDAR_QUERY_PATTERNS`
reabsorptions, all disagreeing, later marked resolved once the reclaiming list was itself deleted —
established precedent in this ledger for a disagreeing-but-scheduled-to-resolve reabsorption being
a documented fact, not a blocking regression. **Flagged explicitly for Lead's review**; re-verified
as genuinely unclaimed once the seventeenth deletion (below) lands in this same session.
`gate --list INSIGHT_PULL_PATTERNS`: `literals: 0 | rows claimed: 0/496 | verdict: NO-GO`.
`pattern_literal_counts.total_literal_count()` confirms 175 post-deletion.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 182 → 175.

**Broken pins converted, never deleted**:

- `tests/unit/services/test_pre_classifier.py::test_insight_pull_routes_to_memory_pull_insights` —
  renamed to `test_insight_pull_no_longer_preclassifies`, flipped to assert `None` for all 13
  phrasings (all matched now-deleted literals, no survivor). Added
  `test_pull_insights_inversion_routes_live` (same class) proving `pull_insights` still routes
  live through the Inversion's stubbed-router consult (`read_floor`) — no LLM call.
- `tests/unit/services/intent_service/test_context_assembler_insight_pull_1030.py`,
  `test_context_assembler_provenance_1030.py`, `test_floor_push_integration_1032.py`,
  `test_read_floor_rail_1595.py` — checked, NOT touched: all construct an `Intent`/context
  directly with `action="pull_insights"` or test `read_floor` flip-group/registry membership by
  name, never a surface-1 literal match.
- `tests/unit/services/intent_service/test_read_lane_destructive_greed_1756.py` — checked, NOT
  touched: already documented "INSIGHT_PULL_PATTERNS was probed too and claimed 0/5: no work
  needed there" (pre-existing, unaffected by this deletion).

Targeted suite: `test_pre_classifier.py` + the four cross-referencing files above — **339 passed,
0 failed**. No LLM calls anywhere in this unit.

### Sixteenth deletion (2026-10-03): `GET_DEFAULT_REPO_PATTERNS` — FULL

BEFORE gate (`--list GET_DEFAULT_REPO_PATTERNS --live create_reminder,create_todo,delete_todo,
read_floor,read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO
(deletable) — deleting removes 5 literals: ceiling 175 → 170**. 5 literals, 5/496 corpus rows
claimed, all 5 `[OK]` (4 via a plain live MATCH, 1 — "what's my default repo?" — via an agreeing
REVIEW; `get_default_repo` is a WORKFLOW-disposition rail op, `flip_group=read_status`, live).

**Unexercised-literal audit — one SHADOWED literal, known going in**: `\bwhat\s+default\s+
repo(?:sitory)?\b` was UNEXERCISED by any claimed corpus row. Confirmed PROVABLY SHADOWED within
this same list by its own earlier sibling `\bwhat(?:'s|\s+is)?\s+(?:my\s+)?default\s+
repo(?:sitory)?\b` (whose `'s`/`is`/`my` groups are all optional, so any phrase satisfying the
shadowed literal already satisfies the shadower) — verified empirically via
`PreClassifier._first_pattern_match` against three independent phrasings ("what default repo",
"what default repository", "what default repo do i have"), all claimed by the shadower, never this
literal. Recorded in the ledger's `shadowed_literals` with `shadower_survives: false` — the
shadowing sibling is deleted in this SAME commit (this is a FULL deletion, no survivors), so both
go together and no corpus deposit was needed.

`GET_DEFAULT_REPO_PATTERNS` is emptied to `[]`. The class attribute and the claim branch (checked
before `SET_DEFAULT_REPO_PATTERNS`) survive as structurally-inert dead code (this list has no
entry in the `detect_multiple_intents` pattern-groups table — single-intent path only).

**AFTER**: `claim_for_phrase` re-run against the live, post-deletion `PreClassifier` for all 5
deleted-literal rows found **zero reabsorptions** — all genuinely unclaimed. `gate --list
GET_DEFAULT_REPO_PATTERNS`: `literals: 0 | rows claimed: 0/496 | verdict: NO-GO`.
`pattern_literal_counts.total_literal_count()` confirms 170 post-deletion.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 175 → 170.

**Broken pins converted, never deleted**:

- `tests/unit/services/intent_service/test_get_default_repo_1327.py` —
  `test_get_default_repo_patterns_classify` renamed to
  `test_get_default_repo_patterns_no_longer_classify`, flipped to assert `None` for all 8
  phrasings. `test_example_present_and_classifies` renamed to `test_example_present` — the
  `ACTION_EXAMPLES[("QUERY", "get_default_repo")]` entry ("what is my default repo?") itself is
  unaffected (that registry isn't touched by a pattern deletion), but it no longer classifies at
  surface 1, so the test now only asserts the example EXISTS with its known value — the same
  stale-example shape this registry has already carried for `shipped_query`/`close_issue_query`
  since the fifth deletion, not a new problem introduced here. Added
  `TestGetDefaultRepoInversionRoutesSurvive` proving `get_default_repo` still routes live through
  the Inversion (`read_status`, stubbed router, no LLM). `test_does_not_hijack_set_default_flow`
  and `test_does_not_swallow_other_repo_flows` — checked, NOT touched: neither exercises
  GET_DEFAULT_REPO_PATTERNS' own literals. `TestGetDefaultRepoHandler` and the registry/verb tests
  — checked, NOT touched: construct `Intent` directly or test registry membership by name.
- `tests/domain/test_user_preference_manager_default_repo_1042.py`,
  `tests/integration/test_connector_config_real_db_1316.py`,
  `tests/intent/test_execution_analysis_handlers.py`,
  `tests/unit/services/connectors/test_connector_config_repo_1226.py`,
  `tests/unit/services/integrations/github/test_repo_resolver_default_default_1314.py`,
  `tests/unit/services/integrations/github/test_repo_resolver_readtime_recovery_1590.py`,
  `tests/unit/services/integrations/mcp/test_standup_workflow_skill_helpers_693.py`,
  `tests/unit/services/intent_service/test_canonical_handlers.py`,
  `tests/unit/services/intent_service/test_first_contact_repo_recovery_1590.py`,
  `tests/unit/services/intent_service/test_silent_death_unswallow_1423.py` — checked, NOT touched:
  all a FALSE-POSITIVE grep hit — `get_default_repo` here names
  `ConnectorConfigService.get_default_repo` / `UserPreferenceManager.get_default_repo`, the
  DATA-LAYER method the handler calls, never a surface-1 pattern claim.

Targeted suite: `test_get_default_repo_1327.py` (24 passed) + the ten false-positive files above
(290 passed, 1 skipped — pre-existing, unrelated) — **314 passed, 0 failed**. No LLM calls
anywhere in this unit.

### Seventeenth deletion (2026-10-03): `PRODUCTIVITY_QUERY_PATTERNS` — FULL, resolves the fifteenth's reabsorption

BEFORE gate (`--list PRODUCTIVITY_QUERY_PATTERNS --live create_reminder,create_todo,delete_todo,
read_floor,read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO
(deletable) — deleting removes 4 literals: ceiling 170 → 166**. 4 literals, 5/496 corpus rows
claimed, all 5 `[OK]` (3 via a plain live MATCH, 1 — "what's my productivity?" — via an agreeing
REVIEW, 1 — "what insights do you have about my productivity" — via a **mis-serve**: this list's
own claim, `productivity_query`, disagrees with the ruled destination `pull_insights`, but the
router independently MATCHes `pull_insights@0.95` live, so deleting the pattern cannot make the
surviving fallback any worse).

**This mis-served row is the exact phrase the fifteenth deletion (`INSIGHT_PULL_PATTERNS`)
flagged as a TEMPORARY disagreeing reabsorption onto THIS list.** Deleting
`PRODUCTIVITY_QUERY_PATTERNS` now resolves it — confirmed empirically below, and the fifteenth
deletion's own ledger entry is updated in this same commit with a `resolved_by` field pointing
here (mirroring the fourth deletion's precedent for `CALENDAR_QUERY_PATTERNS`' resolved
reabsorptions onto `TEMPORAL_PATTERNS`).

**Unexercised-literal audit**: all 4 literals exercised 1:1 by a claimed row (confirmed via
`unexercised_literals`, empty).

`PRODUCTIVITY_QUERY_PATTERNS` is emptied to `[]`. The class attribute, the claim branch, and the
pattern-groups table entry all survive as structurally-inert dead code.

**AFTER**: `claim_for_phrase` re-run against the live, post-deletion `PreClassifier` for all 5
deleted-literal rows found **zero reabsorptions** — all genuinely unclaimed, INCLUDING "what
insights do you have about my productivity" (confirmed `None`/`None` on both entry surfaces),
closing the loop the fifteenth deletion opened. `gate --list PRODUCTIVITY_QUERY_PATTERNS`:
`literals: 0 | rows claimed: 0/496 | verdict: NO-GO`. `pattern_literal_counts.
total_literal_count()` confirms 166 post-deletion.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 170 → 166.

**Broken pins converted, never deleted**:

- `tests/unit/services/intent_service/test_productivity_query_handlers.py` —
  `test_productivity_query_routes_to_query_category` and `test_productivity_query_variants`
  flipped to assert `None` for all phrasings. Added
  `TestProductivityQueryInversionRoutesSurvive` proving `productivity_query` still routes live
  through the Inversion (`read_referent`, stubbed router, no LLM).
- `tests/unit/services/intent_service/test_routing_vocabulary_1283.py`,
  `tests/unit/services/intent_service/test_action_registry.py` — checked, NOT touched: test
  registry/rail membership by name, never a surface-1 literal match.

Targeted suite: `test_productivity_query_handlers.py` + `test_routing_vocabulary_1283.py` +
`test_action_registry.py` — **114 passed, 0 failed**; re-ran `test_pre_classifier.py` +
`test_get_default_repo_1327.py` (61 passed) to confirm the reabsorption's resolution didn't
disturb the sixteenth/fifteenth deletions' own pins. No LLM calls anywhere in this unit.

### Eighteenth deletion (2026-10-03): `LOCAL_GIT_STATUS_PATTERNS` (partial — 11 of 12)

The seventh **PARTIAL** deletion in this epic, and the final list in this batch. BEFORE gate
(`--list LOCAL_GIT_STATUS_PATTERNS --live create_reminder,create_todo,delete_todo,read_floor,
read_referent,read_status,read_strategic,read_synthesis,read_temporal`): **GO (partial) — 1
load-bearing literal SURVIVES, deleting the other 11: ceiling 166 → 155**. 12 literals, 12 corpus
rows claimed (11 `[OK]`, 1 `[FAIL]`). The 1 `[FAIL]` row is the survivor — "are we behind upstream
at all" (router names `analyze_blockers@0.72`, below the 0.8 dispatch threshold — the consult
stands down, no surface-2 probe for this phrase) — this pattern is the only live path for it.

**Unexercised-literal audit — the clean case**: all 12 literals exercised 1:1 by a claimed corpus
row (confirmed via `unexercised_literals`, empty). No shadowing audit needed; no corpus deposit
needed.

`LOCAL_GIT_STATUS_PATTERNS` is NOT emptied to `[]`: it becomes exactly the 1 survivor literal, with
a one-line comment naming the corpus row it carries. The claim branch (`pre_classify`'s
LOCAL_GIT_STATUS_PATTERNS if-block, checked before GITHUB_QUERY_PATTERNS) stays LIVE — same
partial-list idiom as the six prior partial deletions.

**AFTER**: for each of the 11 deleted-literal rows, `claim_for_phrase` (both entry surfaces) was
re-run against the live, post-deletion `PreClassifier`. **Zero reabsorptions**: all 11 are
genuinely UNCLAIMED. `gate --list LOCAL_GIT_STATUS_PATTERNS`: `literals: 1 | rows claimed: 1/496 |
verdict: GO (partial) — 1 load-bearing literal(s) SURVIVE, deleting the other 0` (the survivor,
expected). `pattern_literal_counts.total_literal_count()` confirms 155 post-deletion — the
ceiling this entire 2026-10-03 thirteenth-through-eighteenth batch was dispatched to reach.

**Ceiling arithmetic**: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 166 → 155.

**Broken pins converted, never deleted — the widest fallout of this batch**, because "what branch
are we on" had been this epic's go-to stand-in example for "a still-claiming LOCAL_GIT_STATUS_
PATTERNS phrase" across many unrelated test files (the fifth deletion's own ledger comments
explicitly named it as such). Every one of the following was swapped to **"are we behind upstream
at all"** (the new survivor literal's own corpus phrase), confirmed claiming deterministically at
confidence 1.0 and producing the same downstream property each test pins:

- `tests/unit/services/integrations/test_local_git_inspector_1044.py` — 4 "routes to local git"
  tests flipped to assert `None`; added a survivor-still-matches test and an
  Inversion-routes-survive test (`read_status`, stubbed router, no LLM).
- `tests/unit/services/intent_service/test_read_lane_destructive_greed_1756.py` — the widest single
  fix: `STATUS_READS` (which secretly carried 7 LOCAL_GIT_STATUS phrases alongside its real STATUS
  ones) split into `STATUS_READS` (5 real STATUS phrases) + new
  `LOCAL_GIT_STATUS_READS_NOW_UNCLAIMED` (the 7 git phrases), with a new
  `TestLocalGitStatusReadsNowDeclineAtSurfaceOne` class (mirrors `TestTemporalReadsNowDeclineAtSurfaceOne`
  / `TestMemoryReadsNowDeclineAtSurfaceOne`) pinning the decline + an Inversion-routes-survive
  attestation. `READS_MENTIONING_DESTRUCTIVE_VERBS`' two git-destructive-verb-mid-sentence phrases
  ("what branch are we on, i think i deleted the wrong one", "git status before i delete my
  branch") swapped to new phrasings built on the survivor literal ("we're behind upstream, i think
  i deleted the wrong branch", "check if we're behind upstream before i delete this branch"),
  confirmed claiming AND confirmed `_is_destructive_ask` still returns `False` for each.
- `tests/unit/services/intent_service/test_inversion_multi_intent_unit4_1595.py`,
  `tests/unit/services/intent_service/test_inversion_live_1595.py` — already pre-emptively swapped
  to "are we behind upstream at all" during the FOURTEENTH deletion's own pin-conversion work (both
  files anticipated this exact deletion in their own comments — see that section above); re-ran
  here to confirm, no further changes needed.
- `tests/unit/services/intent_service/test_action_registry.py`
  (`TestMultiIntentSubsumption::test_single_intent_not_affected`),
  `test_ftux_interview_1688.py` (2 call sites), `test_inversion_counterfactual_1668.py` (2 call
  sites), `test_inversion_split_stand_down_1896.py` (`SPLIT_TURN`'s GIT half),
  `test_reminder_clear_pick_target_1906.py` (`test_unrelated_command_releases`),
  `test_subsumption_1084.py` (`test_pure_milestone_query_unaffected`) — each swapped its own "what
  branch are we on" example to "are we behind upstream at all", re-verifying the SAME property
  (single-intent claim / deterministic-claim-zero-LLM / genuine 2-intent split / unrelated-command
  release / QUERY-no-STATUS-overlap control) the original example proved.
- `tests/unit/services/intent_service/test_inversion_flip_groups_1667.py`,
  `test_original_message_1460.py`, `test_task_clarify_1654.py` — checked, NOT touched: grep hits
  were either synthetic fixtures unrelated to this list's literals, or construct `Intent` directly.

Targeted suite: all files above (621 passed, 0 failed) — the largest single-list targeted run in
this batch. No LLM calls anywhere in this unit.

### Nineteenth deletion (2026-10-09): `IDENTITY_PATTERNS` — FULL, rule-10-licensed

The first deletion licensed under Arch's standing rule 10 (#1969, 2026-10-09): "zero corpus rows
is absence of evidence, per literal" — a deletion lands only on literals that have their OWN
claiming corpus row, scored, AND only after a green FULL `tests/unit` run (not a grep-matched
subset). The morning's 2026-10-09 attempt at a 9-list batch (REPO_MANAGEMENT/IDENTITY/
FEATURE_INFO/STAKEHOLDER_UPDATE/PORTFOLIO/DOCUMENT_QUERY/TODO_COMPLETE/PROVENANCE/
SET_DEFAULT_REPO) had been reverted whole because most of those lists' non-survivor literals
carried zero claiming rows; the same afternoon, PPM deposited one corpus row per HELD literal
(45 rows, scored on the served model — Haiku 4.5, 47/47, 0 ERROR,
`inversion-phase3-rule10-rows-score-2026-10-09-anthropic.md`), converting many of those literals
from "zero evidence" to "licensed." IDENTITY_PATTERNS is the first of the 7 lists that deposit
licensed (full: 6/6).

BEFORE gate (`--list IDENTITY_PATTERNS --live read_status,read_referent,read_synthesis,
create_todo,create_reminder,read_strategic,read_temporal,delete_todo,read_floor,read_floor_2,
read_canonical,read_portfolio,complete_todo`): **GO (deletable) — ceiling 155 → 149**. 6 literals,
6/563 corpus rows claimed, all `[OK]`. 1 row ("who are you?") is a pre-existing probe row (09-25
full report, REVIEW-agrees, live via the `read_floor_2` group — `get_identity`'s own rail entry,
landed 2026-10-03 per Arch's ruling, see below); the other 5 ("what's your name", "your role",
"what do you do", "tell me about yourself", "introduce yourself") are today's rule-10 deposit,
sourced from `test_discovery_intent.py::test_identity_patterns_still_work` — 4 via a plain live
MATCH, 1 ("what do you do") via a MISMATCH whose router route (`get_capabilities`) is itself live
via the same `read_floor_2` group, so the consult owns that phrase regardless of which op the
pattern itself claimed.

**Unexercised-literal audit**: all 6 literals exercised 1:1 by a claimed corpus row (rule 10
satisfied, confirmed via `unexercised_literals`, empty).

`IDENTITY_PATTERNS` emptied to `[]` (tombstone form, dated comment block) — same shape as every
prior FULL deletion. **AFTER**: `gate --list IDENTITY_PATTERNS`: `literals: 0 | rows claimed: 0/563
| verdict: NO-GO` (NO ROWS). Zero reabsorptions (re-checked via `claim_for_phrase`, both entry
surfaces, over all 6 phrases). Ceiling: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]`
155 → 149, confirmed via `pattern_literal_counts.py` (`TOTAL: 149`).

**Test conversions, 7 files, all Rule-10(A)** (the phrase is the list's own corpus row, scored
live — retire the pre-classifier-level assertion, cite the row, convert to the decline +
`assert_inversion_routes` idiom, `live_categories="read_floor_2"`):

- `tests/unit/services/intent_service/test_discovery_intent.py::test_identity_patterns_still_work`
  (6 parametrized cases, the deposit's own source test).
- `tests/unit/services/intent_service/test_keyword_disambiguation_901.py::TestKeywordDisambiguationQ27::{test_tell_me_about_yourself_still_identity,test_who_are_you_still_identity}`.
- `tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_trust_not_identity` — split
  into the TRUST half (kept, untouched) + a new `test_who_are_you_still_identity_via_inversion`
  (converted).
- `tests/unit/services/intent_service/test_preclaim_shadow.py::TestPatternIdentityThreading` — two
  sites (`test_pre_classify_surface_names_its_list`'s parametrize row,
  `test_identity_reaches_telemetry_for_three_lists`' loop) swapped their carrier phrase from
  `"who are you?"/IDENTITY_PATTERNS` to `"why can't you create issues?"/TRUST_PATTERNS` (outside
  this deletion's scope — TRUST's own one load-bearing survivor, landed 2026-10-03) — same idiom
  as every prior "pick a different still-claiming list" swap in this epic.
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` — removed
  `("IDENTITY", "get_identity")` from `PAIR_MESSAGES` with a NOTE, same shape as the PRIORITY
  removal (the simpler case: `get_identity` was already a measured-SPENDS pair, so removing it
  doesn't change what the #1818 gate protects).
- `tests/unit/test_inversion_phase3_deletion_1595.py::TestNonRegressionMechanism::test_documented_disagreeing_reclaim_needs_the_live_flag_when_the_row_is_mismatch`
  — its synthetic-mechanism fixture needed a stable, currently-claimed, REVIEW-expected carrier
  phrase; swapped from `"who are you?"/IDENTITY_PATTERNS` to `"why can't you create issues?"/
  TRUST_PATTERNS` (same REVIEW-shape requirement, TRUST untouched by this deletion).

Targeted suite (32 tests, all the above): 32 passed. Full `tests/unit`: **12744 passed, 227
skipped, 0 failed** (267.69s) — confirmed clean, no regressions beyond the 7 files converted
above. No LLM calls anywhere in this unit — every router verdict consulted is a frozen,
already-scored report (the 09-25 full report, the 10-09 rule-10 deposit score), or a
monkeypatched stub (`assert_inversion_routes`) in tests.

### Twentieth deletion (2026-10-09): `FEATURE_INFO_PATTERNS` — FULL, rule-10-licensed

The second deletion licensed under rule 10's same-day corpus deposit (see the Nineteenth
deletion above for the full rule-10 context). BEFORE gate (`--list FEATURE_INFO_PATTERNS` with the
same 13-token LIVE set): **GO (deletable) — ceiling 149 → 143**. 6 literals, 6/563 corpus rows
claimed, all `[OK]` (MATCH or an agreeing REVIEW, live via the same `read_floor_2` group
IDENTITY_PATTERNS' deletion also relies on — `get_feature_info`'s own rail entry). 1 row ("tell me
more about the github integration") is a pre-existing probe row (09-25 full report); the other 5
("Tell me about Notion", "How does the Slack integration work?", "What is the Notion
integration?", "I'd like to learn more about the GitHub integration.", "Can you give me
information about the Slack integration?") are the same-day rule-10 deposit, sourced from
`test_keyword_disambiguation_901.py`'s own Q27 class.

**Unexercised-literal audit**: all 6 literals exercised 1:1 by a claimed corpus row (rule 10
satisfied, confirmed via `unexercised_literals`, empty).

`FEATURE_INFO_PATTERNS` emptied to `[]` (tombstone form, dated comment block). **AFTER**: `gate
--list FEATURE_INFO_PATTERNS`: `literals: 0 | rows claimed: 0/563 | verdict: NO-GO` (NO ROWS).
Zero reabsorptions (re-checked via `claim_for_phrase`, both entry surfaces, over all 6 phrases).
Ceiling: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 149 → 143, confirmed via
`pattern_literal_counts.py` (`TOTAL: 143`).

**Test conversions, 2 files, 5 tests, all Rule-10(A)** (decline + `assert_inversion_routes`,
`live_categories="read_floor_2"`, `expected_action="get_feature_info"`, each citing the
FEATURE_INFO_PATTERNS corpus row backing the destination):

- `tests/unit/services/intent_service/test_keyword_disambiguation_901.py::TestKeywordDisambiguationQ27`
  — 4 tests (`test_github_integration_routes_to_query` cites "tell me more about the github
  integration"; `test_slack_integration_routes_to_query` cites "Can you give me information about
  the Slack integration?"; `test_calendar_feature_routes_to_query` cites the same "tell me more
  about..." literal shape; `test_notion_integration_routes_to_query` cites "Tell me about Notion"
  verbatim).
- `tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_feature_info_routes_to_query`
  — cites "tell me more about the github integration" verbatim (case only differs).

Targeted suite (7 tests, the 5 above plus the 2 Q27-identity tests from the Nineteenth deletion):
7 passed. Full `tests/unit -q -p no:cacheprovider --maxfail=1000` (run in the FOREGROUND, read to
the summary line): **12744 passed, 227 skipped, 0 failed** (261.77s) — confirmed clean. No LLM
calls anywhere in this unit — every router verdict consulted is a frozen, already-scored report,
or a monkeypatched stub (`assert_inversion_routes`) in tests.

### Twenty-second deletion (2026-10-09): `STAKEHOLDER_UPDATE_PATTERNS` — PARTIAL, the first rule-10(B) restore

The third deletion in the same-day rule-10 corpus deposit batch, and the EIGHTH **PARTIAL**
deletion in this epic — but the first one where the gate's own BEFORE read said **full** GO and a
non-corpus end-to-end test still forced a restore.

BEFORE gate (`--list STAKEHOLDER_UPDATE_PATTERNS` with the 13-token LIVE set): **GO (deletable,
full) — ceiling 143 → 139**. 4 literals, 5/565 corpus rows claimed, all `[OK]` (MATCH or an
agreeing REVIEW, live via the same `read_floor_2` group IDENTITY_PATTERNS'/FEATURE_INFO_PATTERNS'
own deletions this epic also rely on). 2 rows pre-existing (`corpus-1283`, `probe-row-21`), 3 from
the same-day rule-10 deposit (sourced from `test_pre_classifier_stakeholder_update_1256.py`'s own
three non-judge-experiment tests).

**The dispatch's own procedure caught the gap**: `STAKEHOLDER_UPDATE_PATTERNS` emptied to `[]`
(FULL tombstone), the 3 directly-corpus-backed tests converted to decline+inversion-routes — but
`test_judge_experiment_query_routes_to_stakeholder_update` (the file's own namesake #1256
regression pin) FAILED: "Write a short update for the client CEO on where we are
with the Piper Morgan alpha testing." mis-routed to `update_document_query` —
`DOCUMENT_QUERY_PATTERNS`' loose "update ... with" regex re-claimed it, reopening the EXACT
production bug #1256 fixed. This phrase is NOT one of the 5 corpus rows (none of them contains the
"... on X WITH Y" shape the collision needs) — the corpus's silence on this exact collision is
precisely what rule 10 warns "zero evidence" means: absence, not proof of safety.

**Rule 10(B) applied**: the load-bearing literal (`\bwrite\s+(?:me\s+)?(?:a|an)?\s*(?:\w+\s+)
{0,3}update\s+for\b`) was RESTORED, and only it — converting this deletion from FULL to PARTIAL.
The other 3 literals ("draft a status update for", "write something to send to", "stakeholder
update") stayed deleted: their own corpus rows are exact-phrase matches with no end-to-end test
depending on the pattern directly, and surface 1 declining them correctly hands off to the live
Inversion consult (`read_floor_2` group).

**A note on the gate's own re-read of the survivor**: `gate --list STAKEHOLDER_UPDATE_PATTERNS`
(re-run with the 1-literal class) reports the single surviving literal as ITSELF further-deletable
(GO, 2/2 claimed rows `[OK]`) — that corpus-only verdict is NOT acted on. The real, failing
non-corpus test is stronger evidence of load-bearing-ness than the corpus's silence on this
collision shape; rule 10's own point ("a unit test that fails on a deletion is a phrasing the
corpus is missing") cuts against re-deleting here, not in favor of it.

`test_judge_experiment_query_routes_to_stakeholder_update` itself is UNCHANGED from its pre-epic
form — surface 1 still claims the phrase directly, zero LLM call, exactly as before this epic's
deletion work ever touched this list.

**AFTER**: `gate --list STAKEHOLDER_UPDATE_PATTERNS`: `literals: 1 | rows claimed: 2/565 | verdict:
GO (deletable) — deleting removes 1 literals` (the survivor, read on its own — not acted on, see
above). Zero reabsorptions on the 3 genuinely-deleted-literal rows (checked via `claim_for_phrase`,
both entry surfaces). Ceiling: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 143 → 140,
confirmed via `pattern_literal_counts.py` (`TOTAL: 140`).

**Test conversions, 1 file, 4 tests** (`test_pre_classifier_stakeholder_update_1256.py`):
- `test_judge_experiment_query_routes_to_stakeholder_update` — **UNCHANGED** (Rule 10(B), the
  literal that serves it was restored).
- `test_draft_status_update_for_routes_to_stakeholder_update`,
  `test_write_something_to_send_to_routes_to_stakeholder_update`,
  `test_explicit_stakeholder_update_phrase_routes` — Rule-10(A), each converted to decline +
  `assert_inversion_routes` (`live_categories="read_floor_2"`, `expected_action=
  "write_stakeholder_update"`), citing their own exact-phrase corpus rows (today's rule-10
  deposit).

Targeted suite: 7 passed. Full `tests/unit -q -p no:cacheprovider --maxfail=1000` (foreground, read
to the summary line): **12744 passed, 227 skipped, 0 failed** (266.34s) — confirmed clean. No LLM
calls anywhere in this unit.

### Twenty-third deletion (2026-10-09): `REPO_MANAGEMENT_PATTERNS` — PARTIAL, no rule-10(B) restores needed

The fourth deletion in the same-day rule-10 batch, and the NINTH **PARTIAL** deletion in this
epic. Unlike STAKEHOLDER_UPDATE_PATTERNS (the prior deletion), the gate's own BEFORE read was
already **partial** — the mechanism caught this list's load-bearing literals at gate time, not via
a later test failure.

BEFORE gate (`--list REPO_MANAGEMENT_PATTERNS` with the 13-token LIVE set): **GO (partial) — 4
load-bearing literal(s) SURVIVE, 0 HELD (rule 10: no claiming row), deleting 5: ceiling 140 →
135**. 9 literals, 10/565 corpus rows claimed (6 `[OK]`, 4 `[FAIL]`). The 4 `[FAIL]` rows are the
survivors — each a MATCH/REVIEW on a NON-LIVE op (`manage_repos` has no WorkflowEntry; the consult
stands down, so the pattern itself is the only live path): "add a repo to my portfolio", "link my
repository to the project", "which repo connected to this project should i check", "list my repos
on github".

Of the 6 `[OK]` (deleted) rows: 3 pass via the **mis-serve escape** (the owner/repo-form literals
claim `manage_repos`, disagreeing with the ruled destination `link_repo`; a frozen N=10 surface-2
probe shows no WRITE/DESTRUCTIVE op in any sample — `link_repo` has no flip_group/live token in
the current flag, so deleting a deterministically-wrong fallback cannot regress the row): "link
mediajunkie/test-piper-morgan to the project", "connect octocat/hello-world to the project", "add
octocat/hello-world to the project". 1 passes via a **live-group MISMATCH** ("connect my repository
to the project" → router names `get_contextual_guidance`, live via the `read_canonical` group — the
consult owns this phrase). 1 passes via a **plain live MATCH** ("can you show project repositories
for this account" → `list_repos`, live via the `read_portfolio` group).

**Unexercised-literal audit**: 0 of the 9 literals UNEXERCISED (rule 10 satisfied — confirmed via
`unexercised_literals`).

`REPO_MANAGEMENT_PATTERNS` reduced to exactly the 4 survivor literals (partial-list idiom, same
shape as every prior partial deletion). **AFTER**: `gate --list REPO_MANAGEMENT_PATTERNS`:
`literals: 4 | rows claimed: 5/565 | verdict: NO-GO — only load-bearing survivors remain in this
list`. Zero reabsorptions on the 5 genuinely-deleted-literal rows (confirmed via `claim_for_phrase`,
both entry surfaces). Ceiling: `TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 140 → 135,
confirmed via `pattern_literal_counts.py` (`TOTAL: 135`).

**Test conversions, 4 files, 7 sites — no rule-10(B) restores needed** (every decline confirmed
empirically via `claim_for_phrase`/`pre_classify`, no reabsorption found, no production misroute):

- `tests/unit/services/intent_service/test_repo_management.py::TestRepoManagementPatterns` — split
  `test_link_patterns_detected` (6→2 survivor phrases) and `test_list_patterns_detected` (3→2
  survivor phrases); added `test_owner_repo_form_now_unclaimed` (3 mis-serve-escape phrases,
  plain decline), `test_connect_repo_form_routes_via_inversion` (decline +
  `assert_inversion_routes`, `live_categories="read_canonical"`, `expected_action=
  "get_contextual_guidance"`), `test_show_project_repositories_routes_via_inversion` (same idiom,
  `live_categories="read_portfolio"`, `expected_action="list_repos"`); swapped
  `test_multi_intent_includes_manage_repos`'s probe phrase to a surviving literal
  ("link repo to Piper Morgan"), same property proven.
- `tests/unit/services/intent_service/test_integration_connect_preclassifier_1417.py::test_slug_link_still_reaches_repo_management`
  — converted to a plain decline assertion (mis-serve escape, same corpus row as the ledger's own
  "link mediajunkie/test-piper-morgan to the project").
- `tests/unit/services/intent_service/test_subsumption_portfolio_write_family_1884.py::TestPortfolioWriteFamilySubsumesStatusPhantom::test_link_family_single_intent`
  — probe phrase swapped to a surviving literal ("link repo to project X in my portfolio"),
  confirmed empirically to produce the identical single-intent `manage_repos` result (the
  subsumption property this test exists to prove is untouched by which literal claims it).
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` — the noted
  landmine: `("PORTFOLIO", "manage_repos")`'s probe message ("link mediajunkie/test to project X")
  matched the deleted owner/repo-form literal; swapped to "link my repository to the project" (the
  surviving literal), re-confirmed SPEND_FREE unchanged.

Targeted suites: `test_repo_management.py` 37 passed; `test_integration_connect_preclassifier_1417.py`
+ `test_subsumption_portfolio_write_family_1884.py` 49 passed; `test_spend_free_canonical_ratchet_1818.py`
10 passed. Full `tests/unit -q -p no:cacheprovider --maxfail=1000` (foreground, read to the summary
line): **12744 passed, 227 skipped, 0 failed** (279.88s) — confirmed clean, identical count to
every prior chunk's full run this session.

**Known, EXPECTED out-of-scope breakage**: `tests/test_architecture_enforcement.py::
TestExecuteVocabCoverage` (3 tests: `test_corpus_scope_denominator_is_known`,
`test_every_corpus_write_phrase_classifies_execute`, `test_destructive_corpus_rows_are_named_exemptions`)
now fail — `_repo_management_list_literals`'s own internal assertion hardcodes "REPO_MANAGEMENT_
PATTERNS has 9 literals" (6 link-shaped + 3 list-shaped), now 4. This class is explicitly OUT OF
SCOPE for this deletion commit (Lead's own instruction: "I will also edit ... TestExecuteVocabCoverage
AFTER you hand back... don't touch TestExecuteVocabCoverage") — not fixed here, by design. `tests/
test_architecture_enforcement.py` run alone, outside `TestExecuteVocabCoverage`: 68 passed, 3
failed (same 3), confirming no OTHER class in that file is affected. No LLM calls anywhere in this
unit.

### Twenty-fourth deletion (2026-10-09): `PROVENANCE_PATTERNS` — PARTIAL, no rule-10(B) restores needed

The fifth deletion in the same-day rule-10 batch, and the TENTH **PARTIAL** deletion in this epic.
Like REPO_MANAGEMENT_PATTERNS (the prior deletion), the gate's own BEFORE read was already partial.

BEFORE gate (`--list PROVENANCE_PATTERNS` with the 13-token LIVE set): **GO (partial) — 5
load-bearing literal(s) SURVIVE, 0 HELD, deleting 3: ceiling 135 → 132**. 8 literals, 8/565 corpus
rows claimed (3 `[OK]`, 5 `[FAIL]`). The 5 `[FAIL]` rows are the survivors — each a MISMATCH where
the router declines with `CLARIFY` (the pattern is the live path for the phrase, no surface-2
probe): "Where did you get that from?", "How did you know about that?", "Why is that on your
list?", "Based on what?", "What's that based on?" (the last two literals each independently
load-bearing, same FAIL shape).

Of the 3 `[OK]` (deleted) rows — the 3 deleted literals each claim exactly one row: 1 passes via a
plain live MATCH ("What made you mention the priority?" → `explain_suggestion`, live via the
`read_floor_2` group); 1 via a live-group MISMATCH ("How do you know about my schedule?" → router
names `explain_trust`, live via the same group — the consult owns this phrase); 1 via an agreeing
REVIEW ("why did you suggest that?", a pre-existing probe row, live via the same group).

**Unexercised-literal audit**: 0 of the 8 literals UNEXERCISED (rule 10 satisfied).

`PROVENANCE_PATTERNS` reduced to exactly the 5 survivor literals. **AFTER**: `gate --list
PROVENANCE_PATTERNS`: `literals: 5 | rows claimed: 5/565 | verdict: NO-GO — only load-bearing
survivors remain in this list`. Zero reabsorptions on the 3 genuinely-deleted-literal rows
(confirmed via `claim_for_phrase`, both entry surfaces). Ceiling:
`TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 135 → 132, confirmed via
`pattern_literal_counts.py` (`TOTAL: 132`).

**Test conversions, 2 files — no rule-10(B) restores needed** (every decline confirmed empirically,
no reabsorption, no production misroute):

- `tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_provenance_routes_before_trust`
  — this test's own 21-phrase loop had 12 phrases matching the 3 deleted literals and 9 matching
  survivors. Split: the original test kept only the 9 surviving phrases; a new
  `test_provenance_deleted_verb_literals_now_unclaimed` asserts all 12 deleted-literal phrases
  decline cleanly, citing the ledger's own 3 corpus rows ("why did you suggest that?", "What made
  you mention the priority?", "How do you know about my schedule?") as the representative claims
  proven safe.
- `tests/unit/services/intent_service/test_spend_free_canonical_ratchet_1818.py` — **the noted
  landmine**: `("PROVENANCE", "explain_suggestion")`'s probe message ("why did you suggest that?")
  matched the deleted verb-list literal; swapped to "Where did you get that from?" (a surviving
  literal), re-confirmed SPEND_FREE unchanged.

A stale comment (not an active test dependency) in `test_inversion_multi_intent_unit4_1595.py`
referencing `PROVENANCE_PATTERNS`' now-deleted literal was checked and left as-is — the actual
constant it narrates (`TURN_UNRAILED_HALF`) was already swapped away from a PROVENANCE phrase in an
earlier (2026-10-04) wave; the comment is historical narrative only.

Targeted suites: 199 passed (9 files). Full `tests/unit -q -p no:cacheprovider --maxfail=1000`
(foreground, read to the summary line): **12745 passed, 227 skipped, 0 failed** (269.67s) — the +1
over the prior chunk's 12744 reflects the one test split into two, not a regression.
`tests/test_architecture_enforcement.py` (now fully green on `main` per the Lead's prior
`TestExecuteVocabCoverage` fix): 71 passed alone; combined with the ledger pin file, 132 passed, 0
failed — no out-of-scope breakage this time. No LLM calls anywhere in this unit.

### Twenty-fifth deletion (2026-10-09): `TODO_COMPLETE_PATTERNS` — PARTIAL, no rule-10(B) restores needed

The sixth deletion in the same-day rule-10 batch, and the ELEVENTH **PARTIAL** deletion in this
epic. Like REPO_MANAGEMENT_PATTERNS and PROVENANCE_PATTERNS, the gate's own BEFORE read was
already partial.

BEFORE gate (`--list TODO_COMPLETE_PATTERNS` with the 13-token LIVE set): **GO (partial) — 5
load-bearing literal(s) SURVIVE, 0 HELD, deleting 2: ceiling 132 → 130**. 7 literals, 17/565 corpus
rows claimed (5 `[OK]`, 12 `[FAIL]`). Of the 12 `[FAIL]` rows, 11 UNSCORED (the deposit's own
multi-item/clear-family phrasings were never scored) and 1 MISMATCH (router declines `CLARIFY`) —
all 12 claim the 5 surviving literals, keeping those load-bearing. Of the 5 `[OK]` rows, 3 also
claim surviving literals ("complete todo 3", "please mark issue #108 in the mediajunkie/
test-piper-morgan repo complete", "please mark 1, 2, 4, and 5 done" — all REVIEW-agrees, live via
operation); the other 2 are the deleted literals' own rows. The 2 deleted literals (`\bfinish\s+
todo\b` and `\bcomplete\s+todo\b`, both bare "todo-immediately-after-the-verb" forms) each claim
exactly one row, both today's rule-10 deposit: "finish todo about deployment" (sourced from
`test_todo_completion_lifecycle.py::test_finish_todo_pattern`) and "complete todo for the deploy
checklist" (synthesized) — both MATCH, live via the `complete_todo` operation directly (no
flip_group needed; `complete_todo` is itself a named live token in the current flag).

**Unexercised-literal audit**: 0 of the 7 literals UNEXERCISED (rule 10 satisfied).

`TODO_COMPLETE_PATTERNS` reduced to exactly the 5 survivor literals. **AFTER**: `gate --list
TODO_COMPLETE_PATTERNS`: `literals: 5 | rows claimed: 15/565 | verdict: NO-GO — only load-bearing
survivors remain in this list`. Zero reabsorptions on the 2 genuinely-deleted-literal rows
(confirmed via `claim_for_phrase`, both entry surfaces). Ceiling:
`TestExtractionPatternRatchet.CEILINGS["pre-classifier"]` 132 → 130, confirmed via
`pattern_literal_counts.py` (`TOTAL: 130`).

**Test conversion, 1 file — no rule-10(B) restore needed**:
`tests/unit/services/intent_service/test_todo_completion_lifecycle.py::test_finish_todo_pattern`
— converted to the decline + `assert_inversion_routes` idiom (`live_categories="complete_todo"`,
`expected_action="complete_todo"`), citing this list's own corpus row. Checked (not touched, no
dependency found): `test_todo_completion_clause_split_1914.py` (tests `_split_completion_clause`
directly, no `pre_classify` call) and `test_complete_todo_disambiguation_1930.py` (constructs
`Intent` objects directly). No ratchet named for TODO_COMPLETE_PATTERNS' literal count in
`tests/test_architecture_enforcement.py` (unlike REPO_MANAGEMENT_PATTERNS' `_repo_management_
list_literals`, which did need a split) — confirmed by running that file alone before the ledger
edit: exactly 1 pre-existing failure (`TestExtractionPatternRatchet.test_extraction_ratchet_stays_tight`,
expected until the ceiling value itself was updated), nothing else.

Targeted suites: 38 passed (3 files). Full `tests/unit -q -p no:cacheprovider --maxfail=1000`
(foreground, read to the summary line): **12745 passed, 227 skipped, 0 failed** (262.73s) —
identical count to the prior chunk's run, confirming no regression. No LLM calls anywhere in this
unit.

### Twenty-sixth deletion (2026-10-09): `PORTFOLIO_PATTERNS` — PARTIAL, one literal, no rule-10(B) restores needed

The seventh and final deletion in the same-day rule-10 batch, and the TWELFTH **PARTIAL** deletion
in this epic — and the narrowest: 1 of 16 literals.

Per PM/PPM ruling (relayed in the dispatch): the delete/remove/get-rid-of literals are named
survivors until #1935 regardless of what the gate's own per-literal verdict would say, and
hide/put-away/add/new-project are held or survivors per the gate's own read.

BEFORE gate (`--list PORTFOLIO_PATTERNS` with the 13-token LIVE set): **GO (partial) — 15
load-bearing literal(s) SURVIVE, 0 HELD, deleting 1: ceiling 130 → 129**. 16 literals, 22/565
corpus rows claimed (6 `[OK]`, 16 `[FAIL]`). Notably, `\bnew project\b` — HELD (no claiming row) in
the pre-deposit measurement earlier this session — gained a claiming row via today's rule-10
deposit ("I'd like to start a new project") and is now a genuine `[FAIL]`/survivor, not HELD; this
closes the gap the dispatch flagged ("hide/put-away/add are held or survivors per the gate").

The ONLY deletable literal is the "search projects for Y" form (`\bsearch\s+(?:my\s+)?projects?\s+
(?:for\s+)?(.+)`); its own corpus row ("search projects for budget", today's rule-10 deposit) is a
plain live MATCH (`search_projects`, live via the `read_portfolio` group).

**Unexercised-literal audit**: 0 of the 16 literals UNEXERCISED (rule 10 satisfied).

`PORTFOLIO_PATTERNS` reduced to exactly the 15 survivor literals (the "search" literal removed,
everything else — including `PORTFOLIO_LIST_PATTERN`, the named #1738 constant — untouched).
**AFTER**: `gate --list PORTFOLIO_PATTERNS`: `literals: 15 | rows claimed: 22/565 | verdict: NO-GO
— only load-bearing survivors remain in this list`. Zero reabsorptions (confirmed via
`claim_for_phrase`, both entry surfaces). Ceiling: `TestExtractionPatternRatchet.CEILINGS
["pre-classifier"]` 130 → 129, confirmed via `pattern_literal_counts.py` (`TOTAL: 129`).

**Test conversions, 2 files — no rule-10(B) restores needed**:
- `tests/unit/services/test_pre_classifier.py::TestPreClassifier::test_portfolio_patterns` — split
  off "search projects for budget" into a new `test_portfolio_search_now_unclaimed` (plain
  decline, citing this list's own corpus row); the original loop test keeps "find project
  deadline" (a surviving literal) unchanged.
- `tests/unit/services/intent_service/test_subsumption_portfolio_write_family_1884.py::
  test_search_projects_read_verb_single_intent_no_status_to_begin_with` — "search projects for X"
  no longer claims anything at all (`detect_multiple_intents` → `is_multi_intent=False,
  actions=[]`); swapped the probe phrase to "find project X in my portfolio" (the surviving
  find-project literal), confirmed empirically to produce the identical single-PORTFOLIO-intent,
  no-STATUS-phantom property this control case exists to prove.

Checked (not touched, no dependency found): `test_portfolio_search_projects_read_1595.py`,
`test_render_truncation_sweep_1762.py` (both construct `Intent` objects directly, no
`pre_classify` call), `test_restore_by_name_1470.py`, `test_portfolio_service.py` (both exercise
`PortfolioService.search_projects()` at the service layer, unrelated to pre-classification).

Targeted suites (4 files): 86 passed. Full `tests/unit -q -p no:cacheprovider --maxfail=1000`
(foreground, read to the summary line): **12746 passed, 227 skipped, 0 failed** (261.56s) — the +1
over the prior chunk's 12745 reflects the one test split into two, not a regression.
`tests/unit/test_inversion_phase3_deletion_1595.py tests/test_architecture_enforcement.py`: 132
passed, 0 failed — fully green. No LLM calls anywhere in this unit.

This closes the 7-list rule-10-licensed batch dispatched 2026-10-09: IDENTITY_PATTERNS (full, 6),
FEATURE_INFO_PATTERNS (full, 6), STAKEHOLDER_UPDATE_PATTERNS (partial, 3 — 1 rule-10(B) restore),
REPO_MANAGEMENT_PATTERNS (partial, 5), PROVENANCE_PATTERNS (partial, 3), TODO_COMPLETE_PATTERNS
(partial, 2), PORTFOLIO_PATTERNS (partial, 1). Total literals deleted this batch: 26. Ceiling
across the batch: 155 → 129.

### Same-day second pass (2026-10-09): Lead scores the 12 UNSCORED rows — 2 more lists shrink, 1 restore reconfirmed

After the twenty-sixth deletion above, Lead scored the 12 corpus rows the gate had been reporting
UNSCORED throughout the day's batch (12/12 MATCH, served model, per-row,
`inversion-phase3-unscored-rows-score-2026-10-09-anthropic.md`, wired first in `PHASE3_REPORTS`).
This licensed a SECOND pass on three already-touched lists. Per the ledger's own "never bulk-swap"
discipline, each of these UPDATES ITS EXISTING ENTRY IN PLACE (cumulative state) rather than adding
a duplicate entry under the same list name — the first time this epic has revisited an
already-partially-deleted list on the same day.

Also mid-pass: CI's full-suite tier (`tests/integration` + `tests/intent`, which `tests/unit`
never runs) turned main red after the twentieth deletion (IDENTITY_PATTERNS) — 7 NEW failures the
unit-only runs never saw. Lead fixed those (commit `95c8a9286d`) and added a standing requirement
from here on: grep `tests/integration`/`tests/intent` for every phrase a deleted literal claims,
convert/retire those pins too, and run them with CI's exact flags (env-stripped,
`-m "not llm"`, CI's `addopts`).

**TODO_COMPLETE_PATTERNS, second pass**: 4 of the remaining 5 literals deleted (cumulative 6 of 7),
1 survivor ("mark done"). BEFORE gate: GO (partial), 1 survivor row FAIL (router declines
`CLARIFY`), 14 rows newly OK (MATCH/agreeing-REVIEW, live via the `complete_todo` operation
directly). Zero reabsorptions. `test_todo_completion_lifecycle.py` gained 3 more conversions
(`test_mark_todo_complete_pattern`, `test_complete_the_pr_review_pattern`,
`test_done_with_todo_pattern`), each citing its own corpus row. CI tier: no dependency found;
env-stripped CI run (5 todo-integration files + `test_capability_discovery.py` +
`tests/intent/contracts/`) stayed at 54 passed, 0 failed. Ceiling: 129 → 125.

**REPO_MANAGEMENT_PATTERNS, second pass**: 1 of the remaining 4 literals deleted (cumulative 6 of
9) — the generic "show/list/view/which repos" form; its own row ("list my repos on github") is a
plain live MATCH, live via `read_portfolio`. 3 literals survive (down from 4).
`test_repo_management.py`'s `test_list_patterns_detected` split further (only "which repos are
linked" remains; "show my linked repos" moved to a new
`test_show_my_linked_repos_routes_via_inversion`). CI tier: no dependency found; env-stripped CI
run (`test_capability_discovery.py` + `tests/intent/contracts/`) stayed at 38 passed, unchanged
from the IDENTITY fix's own denominator. **`TestExecuteVocabCoverage`'s
`_repo_management_list_literals` needed re-deriving again** (4 → 3 literals, 2 link-shaped + 1
list-shaped, down from 2+2) — fixed in this same commit (no "don't touch" carve-out this round),
mirroring Lead's own prior fix style exactly. Ceiling: 125 → 124.

**STAKEHOLDER_UPDATE_PATTERNS, a SECOND restore attempt on the same literal — no net change**: the
gate now read GO (deletable, full) for the sole remaining literal, because the #1256 phrase itself
was deposited as its own corpus row and scored MATCH@0.95
(`inversion-phase3-rule10b-1256-row-score-2026-10-09-anthropic.md`). Deleting it and directly
re-running the EXACT #1256 phrase through `PreClassifier.pre_classify` **reproduced the identical
original misroute** (`update_document_query`, not `write_stakeholder_update`) — the gate's
MATCH@0.95 score describes what the live Inversion router would say IF the phrase reached it; it
cannot see `DOCUMENT_QUERY_PATTERNS` intercepting the phrase deterministically at surface 1 FIRST,
which is the actual #1256 failure mode. **Literal restored, byte-identical, unchanged** (confirmed
via `git diff` showing only the explanatory comment changed).
`test_judge_experiment_query_routes_to_stakeholder_update` remains unconverted across both restore
attempts. **Filed as discovered work: GitHub issue #1971** — distinct from #1969 (zero-evidence):
this time the row scored perfectly and still didn't protect against the real risk, because the
risk is a surface-1-vs-surface-1 collision a per-row router score cannot see. No ceiling change
from this list.

**Full-suite verification (the broader CI-tier run this pass's new requirement called for)**: ran
the FULL `tests/integration` + `tests/intent` directories (not just the grep-matched files) with
CI's exact flags: 31 failed, 850 passed, 36 skipped, 134 deselected, 6 xfailed. **All 31 verified
pre-existing and unrelated**: `pre_classifier.py` was set aside, HEAD's pristine version restored
via `git show HEAD:... >`, the same 22-test failing subset (standup integration, container
singleton, fresh-database setup, slack spatial adapter) re-run against the UNCHANGED file —
identical 22 failures reproduced. The edited file was restored immediately after (confirmed via
`git diff --stat` and a direct literal-count check). None of the 31 failing tests' names relate to
todo-completion, repo-management, or stakeholder-update phrasing.

Full `tests/unit -q -p no:cacheprovider --maxfail=1000`: **12746 passed, 227 skipped, 0 failed**
(run twice this pass — after the enforcement fix, and again after the CI-tier investigation and
file restore — identical both times). `tests/unit/test_inversion_phase3_deletion_1595.py
tests/test_architecture_enforcement.py tests/test_completion_ratchets.py`: **142 passed, 0
failed**. Targeted CI-tier re-run (final): 65 passed, 83 deselected, 0 failed. No LLM calls
anywhere in this pass's own work (the CI-tier runs are `-m "not llm"`, deterministic-only).

### Standing rule 11 (2026-10-09), and the two GOs it surfaced

**Rule 11** (Arch, from #1971): before any GO, the deletion gate re-claims every licensing row through
production's `claim_for_phrase` with the WHOLE licensed literal set removed from the list
(`reabsorption_check`). A row reclaimed with a DIFFERENT action is `NO-GO (rule 11)`, naming the greedy
`LIST -> action`. STAKEHOLDER_UPDATE's #1256 literal now reads exactly that
(DOCUMENT_QUERY_PATTERNS -> update_document_query): it is blocked on DOCUMENT_QUERY's loose
"update … with", not on its own evidence.

Run over every non-empty list (alpha's 13-token live set), the gate surfaced two GOs. Each was
attempted, then **held**, because each hit a gap the gate can't see. Both holds lived in the gate's
`HELD_FOR_CAUSE`, each naming its cause:
- **GUIDANCE_PATTERNS (last 3 literals): hold removed, DELETED FULL (2026-10-09).** 3/3 MATCH on the
  served model (the thinnest re-scored n=5, 0.85–0.92), but deleting them broke 15 CI-tier pins whose
  phrasings (the #1460/#814 setup phrases, the contracts' example) had no corpus row of their own. Those
  6 phrasings (source prefix `phase3-rule10-guidance/`) were deposited and scored — all 6 MATCH
  `get_contextual_guidance`, 0.85–0.95 (`inversion-phase3-guidance-pin-rows-score-2026-10-09-
  anthropic.md`, `inversion-phase3-rule11-sweep-rows-score-2026-10-09-anthropic.md`). With rule 10/11
  both clean, the 3 survivors were tombstoned in the same commit as the 15 pins' conversion (decline +
  routes via `read_canonical`/`get_contextual_guidance` per rule A, or `@pytest.mark.llm` where a
  phrase now resolves only through the live LLM classifier, per rules B/C). Ceiling: 124 -> 121. (It was
  first held on #1972 for a read_canonical adapter loss; that loss was already remediated by adapter
  parity on 10-04, `_finalize_canonical_rail_result`. The stale code comment that said otherwise is
  corrected and #1972 is closed.)
- **COMPLETION_HISTORY_PATTERNS (1 of 5): NO-GO, and since #1973 the gate says so itself.** The #1117
  phrasings were deposited (rule 10) and scored; "When did we launch the beta?" is `check_completion_status`
  @0.72, under the 0.8 dispatch threshold, so the consult would stand down to surface 2, which is the #1117
  temporal misroute. The literal is load-bearing.

**#1973: the dispatch threshold now applies in every arm** (Arch 2026-10-09). `row_disposition`'s MATCH and
agreeing-REVIEW arms gained `_sub_threshold` (the MISMATCH arm has had the equivalent since 10-01). The fix
failed non-regression on 9 rows of past deletions, each dispositioned per Arch's ruling, with no restores:
- **(a) router credit, N=5 fresh, all five at or above 0.8 on the expected op:** 5 TEMPORAL rows (`week_calendar`
  @0.85 ×5) — `inversion-phase3-1973-n5-rescore-2026-10-09-anthropic.md`.
- **(b) surface-2 credit, rule 3 (N=5, same category every sample) + rule 4 (READ ops only):** "pull up my
  schedule", "show all appointments" (TEMPORAL/meeting_time 5/5), and the 2 ANALYSIS risk phrasings
  (ANALYSIS/analyze_data|analyze_risks 5/5). Each is recorded per row in the ledger as
  `surface2_verified_at_deletion` — `inversion-phase3-surface2-floor-probe-2026-10-09-n5-anthropic-1973.md`.
  **Anthropic leg only:** the OpenAI leg was unmeasurable on 10-09 (account HTTP 429, no credits).
On alpha those 4 rows are served by surface 2, not the router. Before #1973 the gate credited them to the router.

Ceiling: 124 → 121 with GUIDANCE (below); #1973 changed no literals.

### `week_calendar` description: own-calendar clause + no-conflicts sentence (2026-10-10, Arch's 10-08 clause; rule 7 full run)

The `week_calendar` rail description now says it is "the user's own calendar only — never a team's, a shared, or another person's
calendar" and "only lists events: never use it for any question about conflicts, overlaps, double-bookings or clashes, or any yes/no
question". Measured on the served model: "show the team calendar" / "show the team schedule" → NONE (were week_calendar @0.72),
"pull up my schedule" → week_calendar @0.85 (was meeting_time @0.72), "is there a conflict on my calendar" → NONE. Full run 455/515, 0
errors (`inversion-week-calendar-description-full-score-2026-10-10-anthropic.md`, with the ×6 attribution table of every row that
moved). One candidate-attributed read→read move disclosed: "where should my focus be today" attention_query → get_top_priority
(PPM re-judge requested). The rest of the held batch (todo-query, priority descriptions) was dropped: the todo-query edit caused
regressions in every wording tried. CXO's served floor probe on alpha ("show the team calendar": says it can only see the user's own
calendar, never invents a team's) is still owed after the next promotion.

**Six #1973-shape restores (2026-10-10, Lead; from the same full run).** Under Arch's #1973 ruling (issue 1973, comment
6091429803) the full run flagged 8 ledger rows; 2 are credited by surface-2 probes with no restore ("what am I working on?" STATUS and
"what risk do we have in this plan" ANALYSIS, rule 3 + rule 4, READ ops). Six deleted literals are back, verbatim from the parent of
each deleting commit, ceiling 121 -> 127: `\bset\s+(?:a\s+)?reminder\b` in REMINDER_PATTERNS ("set a reminder for the dentist
appointment": WRITE row, fails (a), cannot take (b) under rule 4); `\bwhere.*focus\b` in PRIORITY_PATTERNS ("where should my focus be
today": candidate-attributed read-to-read move, router swaps attention_query to get_top_priority; CXO ruled the today-focus family
stays together, so permanent); `\bupcoming milestones?\b` and `\bstatus report\b` in STATUS_PATTERNS ("any upcoming milestones for
this project": router swaps the destination, list_milestones; "I need a status report": candidate-attributed move, generate_report);
`\bneeds my attention\b` in CONTEXTUAL_QUERY_PATTERNS ("this project needs my attention today": router swaps the destination /
surface 2 lands the wrong category); and the REPO_MANAGEMENT_PATTERNS `connect ... repo(sitory) ... to` literal ("connect my
repository to the project": WRITE row, same rule-4 reason). The five lists are PARTIAL again. Because a restored literal claims an op
that can differ from the ruled destination (STATUS literals claim get_project_status, PRIORITY's get_top_priority), the non-regression
check cannot re-prove the deleted claim for them; the ledger records each as `known_reabsorptions` with `"restored": true`, and
`check_deleted_entry_non_regression` accepts that shape only when the literal is listed in the entry's `surviving_literals`. Collateral
reclaims are ledgered the same way ("what needs my attention?", "give me a project status report", GUIDANCE's "where should I focus
this week"). Two other census pins moved with the newly wired report: "what's the project landscape" now passes (router route live via
group; literal NOT deleted) and "update my project name to Atlas" is now a router MATCH (ruled floor) rather than a #1933 mis-serve case.

### Twenty-seventh deletion (2026-10-11): `COMPLETION_HISTORY_PATTERNS` — PARTIAL, 3 of 5, rule-10-licensed

Merge 9cb5e45c1e (lane: a Coding Agent subagent, Sonnet; commit 11973fb052; Lead's review and merge). Ceiling **127 → 124**. The
rule-10 rows deposited for the held literals scored MATCH on the served router, so three tombstoned: "what date did I/we …",
"when was X completed …" (passive), "how long ago did I/we …". Two survive because surface 2 misses them (the #1117 misroute to
temporal): `\bwhen did (i|we) (complete|finish|ship|deliver|launch|close|wrap up|finalize)\b` and `\bshow me when (i|we)
(completed|finished|shipped|delivered|launched|closed)\b`. Ledger entry with the two survivors and their rows; ceiling pin 124. The
#1117 pin split: three phrasings → decline + `assert_inversion_routes(…, live_categories="read_floor_2",
expected_action="check_completion_status")` — `check_completion_status` is a `read_floor_2` member, not `read_status` (the lane
caught the brief's wrong token). Report: `inversion-phase3-rule10-completion-history-rows-score-2026-10-11-anthropic.md`.
Verified how: lane tests/unit 12,815 / 0 / 227 skipped; ratchets + enforcement 83; ruff clean; Lead's merge check (deletion pins +
pre_classifier + framing + enforcement + ratchets) 249 passed, rc 0; pre-push smoke 568.

### Twenty-eighth and twenty-ninth deletions (2026-10-11): `STATUS_PATTERNS` (2) and `PRIORITY_PATTERNS` (1) — the 10-10 restores re-deleted under `misserved_at_deletion`

Merge 6bb22031a6 (lane: Sonnet; commits 5e7b17299b + 7fbbdf3b48; Lead's review and merge). Ceiling **124 → 121**. Arch's 2026-10-11
rulings on the six rule-10(B) restores of 2026-10-10: a restored literal must claim the ruled op, else it is a known miss and restored
nothing. STATUS: "project landscape" tombstoned (the router serves `list_projects` @0.92, live via the group; the #1756 landscape pin
converted on its row) and "upcoming milestones?" re-deleted (the restore claimed `get_project_status` for a `list_milestones` row; the
row stays `list_milestones` as a known miss). PRIORITY: `\bwhere.*focus\b` tombstoned after CXO withdrew its survivor status and Arch
ruled the restore restored nothing (the router serves `get_top_priority` @0.95 with or without it; the row is ruled `attention_query`
and stays a known miss); `PRIORITY_PATTERNS` is empty again. Ledger: `misserved_at_deletion` records replace both restore records; the
focus-today pin now reads honestly (surface 1 declines, consult None, the floor serves `get_top_priority` — no rail entry). Verified how:
lane unit 12,823 / 0; integration + intent 14 failed (pre-existing names), rest 17 + 10 errors (pre-existing names); ratchets 83; ruff
clean; Lead's merge tier 532 passed, rc 0; `pattern_literal_counts` TOTAL 121. The same lane found that deleting PORTFOLIO's
show/list/view literal would collapse "list my archived projects and summarize my current work" to one STATUS claim — the finding that
held PORTFOLIO at 121 on #1977 until the thirtieth deletion below.

### Thirtieth deletion (2026-10-11): `PORTFOLIO_PATTERNS` — PARTIAL, the show/list/view literal, licensed by a preregistered served measurement

The last PORTFOLIO literal that the gate could ever read GO: `PORTFOLIO_LIST_PATTERN` (the show/list/view-projects
literal, the #1738 named constant) plus the #1884 two-topic row under `planned_at_deletion`. Ceiling **121 → 120**
(`pattern_literal_counts.py` TOTAL 120 over 36 lists); routing tail 91 → 90 (29 of it the #1974 ruled floor).
Landed 2026-10-11 19:34 PT, merge 8531742988 on main (the held WIP 5cda6c2c1e re-based onto main at ccbfef6171, plus
the three test conversions in 4a89a8d47f). Survivors: the ruled `update … project` literal (#1933 option a) and the
archive/hide/put-away/delete/remove/get-rid-of/restore/unarchive family; AFTER: `gate --list PORTFOLIO_PATTERNS`
reads `verdict: NO-GO — only load-bearing survivors remain in this list`, no "deleting".

**The licence was a measurement, not a quote** (Arch 2026-10-11 13:1x, ruled on 19:2x). The #1884 row's served path is
the router's plan; its fallback is the legacy chain, which returns ONE intent, so the deletion needed the legacy
branch to acknowledge the half it does not answer (#1977 step 2). The flag `STEP2_ACKNOWLEDGEMENT_LANDED` first
flipped on a served quote (12:0x) and was WITHDRAWN (12:3x: the quote named the other half by luck). Arch then set a
preregistered measurement: 20 armed-branch declines, ≥3 phrasings, licence = 0 silent partials and ≤2 "neither".
First run: 6 neither — all one phrasing, "summarize my current work …", which the legacy classifier sent to the
`summarize_document` rail and its upload prompt (#1979). With the #1979 rail guard on main (0efe6f4c99: a
conversation/text-sourced summarize hands back to the floor), the SAME 20 read **0 silent partials, 0 neither, 20
both** (`dev/2026/10/11/controls/probes20-1979-fix-branch-2026-10-11.txt`, run on a tree Arch verified identical to
main over services/web/config). The flag flipped in the landing commit with that reason.

**Test conversions**: the held branch's 9 files (ledger, pre-classifier, enforcement ceiling, 1431, 1757, 1884, 1738,
test_pre_classifier, the 1595 ledger test) plus three the held branch had not converted — all three used "list my
archived projects and summarize my current work" as a two-claim phrase, which with the literal gone is one STATUS
claim + an unclaimed ask-shaped clause and declines under step 1 (#1977). Measured replacements, not assumed:
"update my project name to Atlas and summarize my current work" → [manage_portfolio, get_project_status]
(test_residue_rule_1977, test_original_message_1460); "are we behind upstream at all and update my project name to
Atlas" → [local_git_status_query, manage_portfolio] with `SEG_ISSUES_AND` byte-identical and `manage_portfolio` still
unrailed (test_inversion_multi_intent_unit4_1595). Side finding: "give me a project overview and summarize my
current work" now declines — STATUS claims one literal per list (`current work` first) and `project overview` goes
unclaimed; pre-existing one-claim-per-list shape, not acted on.

Verified how: full `tests/unit` on the landing tree 12916 passed / 0 failed (315s); 329 across the touched files +
enforcement; mypy gate at ceiling (24 codes, 1104); ruff clean; pre-push smoke 568 passed; CI Tests green on the
#1979 merge (39398a32af) before landing, per Arch's condition; CI on 8531742988 watched after. No LLM calls in the
landing itself; the licence's 40 chat turns were spent on the #1979 fix-branch server earlier the same evening.

Post-landing (same evening): the Full Test Suite on 51db50efd0 read one NEW failure —
`tests/integration/test_capability_discovery.py::test_show_my_projects_routes_to_portfolio`, an integration-tier
pin of the deleted literal that the lane's unit tier never ran. Converted to an async decline +
`assert_inversion_routes(..., live_categories="read_status", expected_action="list_projects")` (af776b9614, green).
Procedure change recorded above (the test-tree sweep step): grep every test tree for the claimed phrases and run
`tests/integration -m 'not llm'` before a deletion lands.

### Thirty-first deletion (2026-10-29): `INTEGRATION_CONNECT_PATTERNS` — FULL, 1 literal

Issue 2195 (the #1595 Phase 3 remainder). Lane: a Coding Agent subagent (Opus) on `claude/lead-2195`, based on
5d04727a07; landed 2026-10-29 12:20 PT, merge c644d58d61 on main (lane commit 7057470420 merged with origin/main at 8835634c10; gates on that tree: enforcement 145 passed/1 skipped and 146 on the final merged tree, `pattern_literal_counts` TOTAL 89, the deletion and shadow test files 105, ruff clean, mypy 24 codes at ceiling, intent tier 7238 passed 0 failed with the scoring key restored). The #1417 connect-verb × integration-noun literal is tombstoned, so
`INTEGRATION_CONNECT_PATTERNS = []`. Ceiling **90 → 89** (`TestExtractionPatternRatchet.CEILINGS["pre-classifier"]`;
`pattern_literal_counts.py` TOTAL 89 over 35 non-empty lists). The router now answers connect asks, and this
surface-1 lane was its fallback.

**Gate BEFORE** (run in the lane's worktree, 2026-10-29 08:53 PT):

```
venv/bin/python scripts/inversion_phase3_deletion_gate.py --list INTEGRATION_CONNECT_PATTERNS --live read_status,read_referent,read_synthesis,create_todo,create_reminder,read_strategic,read_temporal,delete_todo,read_floor,read_floor_2,read_canonical,read_portfolio,complete_todo
corpus denominator: 616 rows total = 90 claimed + 526 unclaimed
## INTEGRATION_CONNECT_PATTERNS
literals: 1  |  rows claimed: 8/616
verdict: GO (deletable) — deleting removes 1 literals: ceiling 90 -> 89
  [OK] "can we connect my github?"   router=get_contextual_guidance@0.95 MATCH (live via group)
  [OK] "connect my slack"            router=get_contextual_guidance@0.95 MATCH (live via group)
  [OK] "help me set up github"       router=get_contextual_guidance@0.95 MATCH (live via group)
  [OK] "connect my github"           router=get_contextual_guidance@0.8  REVIEW-agrees (live via group)
  [OK] "connect my notion"           router=get_contextual_guidance@0.9  REVIEW-agrees (live via group)
  [OK] "link my google calendar"     router=get_contextual_guidance@0.8  REVIEW-agrees (live via group)
  [OK] "connect my calendar"         router=get_contextual_guidance@0.9  REVIEW-agrees (live via group)
  [OK] "hi piper, connect my github" router=get_contextual_guidance@0.8  REVIEW-agrees (live via group)
pattern->corpus conversion: every non-survivor literal is exercised by >=1 corpus row.
```

(Rows condensed from the gate's one-line form. The full block is in the lane's log,
`dev/2026/10/29/2026-10-29-0854-prog-code-log.md`.) The 3 MATCH verdicts resolve from
`inversion-week-calendar-description-full-score-2026-10-10-anthropic.md`. The 5 REVIEW-agrees resolve from the
09-25 full report's review table (`RouterReports.lookup`). `get_contextual_guidance` is live through `read_canonical`.

**Gate AFTER**: `corpus denominator: 616 rows total = 82 claimed + 534 unclaimed` / `literals: 0 | rows claimed:
0/616` / `verdict: NO-GO` (the zero-coverage notice). The claimed count fell by exactly the 8 rows. No reabsorption:
`pre_classify_with_pattern_list` returns `(None, None)` and `detect_multiple_intents` returns `[]` for all 8 phrases.
With TEMPORAL and GUIDANCE already `[]`, nothing else picks up "connect my calendar" or "help me set up github".

**What survives, inert**: the class attribute; `_integration_connect_match`, which still reads
`INTEGRATION_CONNECT_BLOCKERS` first and now always returns None; the `_pre_classify_claim` branch; the
`detect_multiple_intents` group entry and its `patterns is PreClassifier.INTEGRATION_CONNECT_PATTERNS` guard;
`_temporal_disjoint_from_connect`; and the shadow probe's list-name threading. The `setup_target` context key has no
reader in `services/` or `web/`. The router-routed intent carries the `original_message` field, so the GUIDANCE
canonical setup gate (`_detect_setup_request` → "integrations") still fires. The `chat_pointers.py` GUIDANCE pointers
("connect my github/slack/notion/calendar", "link my google calendar") now resolve through the ledger
(`phase3-deletion-ledger` resolver), and `TestChatPointersReachabilityRatchet` is green. Ledger: a FULL entry was appended (8 rows,
`expected_ops` `get_contextual_guidance`, both reports named), and the ledger name-set pin was updated in
`test_inversion_phase3_deletion_1595.py`.

**Test-tree sweep**: ran `git grep -n -i -F` for each of the 8 claimed phrases and for the list name, under all of `tests/`.
- `tests/integration`, `tests/security` and `tests/mux`: no hits.
- `tests/e2e/test_scenario_driver.py`: asserts served outcomes only (no false decline), not a surface-1 claim. Not touched.
- `tests/fixtures/routing_corpus_1283.yaml`: action expectations, and `test_routing_vocabulary_1283.py` is green.

Surface-1 pins converted to the decline + `assert_inversion_routes(..., live_categories="read_canonical",
expected_action="get_contextual_guidance")` idiom:
- `test_integration_connect_preclassifier_1417.py` (21 cases). The Stage-1 classifier handoff and setup-gate tests now
  run on the inversion-routed intent.
- `test_multi_intent_connect_1505.py` (10). The #1505 drop cannot recur, because the greeting declines with residue
  (#1924) and the whole turn reaches the router.
- `test_multi_intent_temporal_span_1755.py` (2).
- `test_preclaim_shadow.py` (2). "connect my github" moved into the no-list-names parametrize.

No new regex.

Verified how:
- `tests/unit`: 15680 passed, 0 failed, 227 skipped.
- `tests/test_architecture_enforcement.py` (whole file): 145 passed, 1 skipped.
- `tests/integration -m 'not llm'`: 15 failed, 638 passed, 57 skipped. All 15 failures also fail on an unmodified
  checkout of 5d04727a07, so they predate this change (A/B, same test IDs).
- mypy gate: 24 codes at ceiling (total 1090).
- ruff 0.6.9: format and check clean on the 7 touched Python files.
- No LLM calls.
- Served check ("connect my github" and "link my google calendar" still answer with setup guidance) is Lead's, after
  promotion.

### `read_floor_2` — a SECOND wave of FLOOR rail adapters (2026-10-03, Arch's ruling; NOT flipped)

Built as its own flip group, not a widening of `read_floor` — `read_floor` is already LIVE on
alpha, so adding members to it would make them live on the next deploy with no PM flag token.
Same shape otherwise: one factory (reused — `_make_read_floor_entry_point` already takes `op` and
`category` as plain arguments and carries no group-specific state, so a second factory would be
the same code twice), explicit membership, Phase-2-gated, not flipped by this build.

**Membership, each decided from the handler/registry per Arch's section 1, not from the verb:**

- `get_feature_info` (QUERY, GET) and `check_completion_status` (STATUS, GET): clean members,
  same shape as wave 1's — `git grep` for each name outside `action_registry.py`/`pre_classifier.py`
  returns nothing in `services/`, so there is no persistence anywhere on either path; both are
  FLOOR-answered off the pre-classifier's `FEATURE_INFO_PATTERNS` / `COMPLETION_HISTORY`'s pattern.
- `write_stakeholder_update` (QUERY, verb COMPOSE): a member because its floor path persists
  **nothing**. `git grep -rn stakeholder -- services/` outside the registry/pre-classifier files
  is empty — there is no stakeholder-update handler, save, or repository write in `services/` at
  all. Its category (QUERY) has no dedicated branch in `ContextAssembler.gather_context`
  (`context_assembler.py:355-412`), so it falls to the generic `else` baseline
  (`_gather_status_priority_context`, read-only) and `ConversationalFloor.respond()` drafts the
  prose directly — `action_registry.py`'s own comment calls this out: "#1256: FLOOR drafts the
  prose for an outbound stakeholder update." A session-snapshot answer that is never written
  anywhere is not a domain write.
- `get_identity` (IDENTITY, GET): a member, on Arch's check (d) run FIRST and read, not assumed.
  `scripts/inversion_phase3_deletion_gate.py --list IDENTITY_PATTERNS --live
  create_reminder,create_todo,delete_todo,read_floor,read_referent,read_status,read_strategic,
  read_synthesis,read_temporal` still shows the one claimed row, `"who are you?"`, as **[FAIL]**:
  `REVIEW-agrees (route=get_identity == claim=get_identity) but on a NON-LIVE op (not-live (no
  WorkflowEntry — the live consult dispatches rail keys only)); no surface-2 probe for this
  phrase.` None of the `SURFACE2_FLOOR_PROBES` reports carries an IDENTITY_PATTERNS phrase landing
  on its own action — the IDENTITY hits in the set5 probe (e.g. "what are your capabilities?") are
  DISCOVERY_PATTERNS phrases landing on `get_capabilities` under the IDENTITY *category*, a
  different list's row entirely. So (d) does **not** credit IDENTITY_PATTERNS: no rail entry
  existed yet (the chicken-and-egg this build resolves) and no probe covers "who are you?" — it
  stays a live behaviour change, not a same-destination deletion, and this wave is what gives it
  the rail entry condition (d) was testing for.

**Implementation** (mirrors `read_floor` exactly — `workflow_entries.py`):

- `_READ_FLOOR_2_MEMBERS` (explicit: `get_feature_info`, `check_completion_status`,
  `write_stakeholder_update`, `get_identity`) → `_read_floor_2_entries()`, which reuses
  `_make_read_floor_entry_point(op, category)` (the factory is op/category-generic; no new factory
  was written) to build a READ `WorkflowEntry` per member with `flip_group="read_floor_2"`. Each
  entry carries the registry's own `ACTION_DESCRIPTIONS` text (the router-description rule
  `read_floor` learned the hard way, pinned here too:
  `test_entries_carry_the_registry_description_for_the_router`). Registration cross-checks every
  member against `ACTION_REGISTRY` and raises on a non-FLOOR member — same guard as `read_floor`'s.
  `MAX_DISPATCH_SITES` unchanged (entries, never an `elif` branch).
- `workflow_dispatcher.py`: `FLIP_GROUPS` gains `read_floor_2` (closed-set pin grown to 7).
- `tests/unit/services/intent_service/test_action_registry.py`'s drift-test oracle
  (`_true_disposition_for_registry_row`) now treats `flip_group in ("read_floor", "read_floor_2")`
  identically — both trace to FLOOR (their terminal path), not WORKFLOW. This matters for the two
  QUERY-category members (`write_stakeholder_update`, `get_feature_info`): QUERY is not in
  `_should_route_to_floor`'s `_FLOOR_ROUTED_CATEGORIES`, so without this the oracle's dispatch-rail
  branch would be reached first now that a rail entry exists, and would misclassify them WORKFLOW.
  `get_identity` (IDENTITY) and `check_completion_status` (STATUS) are unaffected either way —
  both categories ARE in `_FLOOR_ROUTED_CATEGORIES`, so `_should_route_to_floor` returns FLOOR
  before the oracle ever reaches the rail-entry check.
- New pins: `tests/unit/services/intent_service/test_read_floor_2_rail_1595.py` (mirrors
  `test_read_floor_rail_1595.py` — membership, registry-disposition check, entry-point behavior,
  missing-context → `None`, live-match-through-the-group, router-description coverage, plus one
  extra pin that `read_floor` and `read_floor_2` membership stay disjoint).

**Not flipped.** Same condition as `read_floor`: the Phase-2 per-category gate runs on
`read_floor_2` before any token goes in the flag (PM's hand) — this build is the adapter only.

### `read_canonical` — READ rail adapters for two CANONICAL ops (2026-10-04, Arch's ruling section 3; NOT flipped)

Arch's ruling (`mailboxes/lead/read/rule-arch-to-lead-cc-cxo-exec-phase3-rail-shapes-one-entry-per-
effect-class-wave2-and-writes-2026-10-03.md`, section 3, "Two 'CANONICAL writes' are reads"):
`explain_suggestion` (PROVENANCE, CANONICAL, verb EXPLAIN) and `get_contextual_guidance` (GUIDANCE,
CANONICAL, verb GET) mutate nothing by verb despite reading as "writes" at a glance. Built on the
`get_current_time` precedent (above) — a READ rail adapter wrapping the EXISTING canonical handler
— not the `read_floor` factory shape: `_handle_floor_with_context` re-keys `intent.category` before
dispatch because the floor branches on category, but neither `_handle_provenance_query` nor
`_handle_guidance_query` branches on `intent.category` at all (confirmed by reading both), so the
entry point calls straight through with no re-keying step.

**Membership, each verified READ end to end from the handler before grouping (Arch's instruction,
"as wave 3 did"):**

- `get_contextual_guidance` → `CanonicalHandlers._handle_guidance_query`
  (`canonical_handlers.py:4201-4333`). All three setup-detection branches
  (`_handle_project_setup_request:2319-2395`, `_format_integration_setup_guidance:2397-2492`,
  `_format_general_setup_guidance:2494-2541`) plus the main synthesis path
  (`_get_calendar_context`, `_get_project_metadata`, `_get_priority_metadata`,
  `_synthesize_focus_recommendation`, the three `_format_*_guidance` formatters,
  `_get_immediate_focus` — `canonical_handlers.py:1387-2220`) read only: `user_context_service`,
  best-effort calendar context, project/priority metadata, `IntegrationStatusService.get_all`. A
  grep for `.save(`/`.create(`/`.update(`/`.delete(`/`session.add`/`session.commit`/`.persist(`/
  `INSERT` over the entire 1387-2220 span returns nothing. ADR-059 disables interactive portfolio
  onboarding ("on ice") — the project-setup branch returns static/read-derived guidance text, never
  launches a workflow or writes a record.
- `explain_suggestion` → `CanonicalHandlers._handle_provenance_query`
  (`canonical_handlers.py:5603-5764`). Reads `conversation_context.get_or_create_context` — an
  in-process, module-level dict (`_conversation_contexts`, `conversation_context.py:397`) scoped to
  the running process, never persisted to the database and not a domain write — and on a sidecar
  miss falls back to `ConversationRepository.get_most_recent_turn_provenance` (a read query). No
  write call anywhere in the function; it formats a colleague-prose citation from what it read and
  returns. Only `logger.info`/`warning`/`error` calls — no persisted or external state change.

**ACTION_REGISTRY disposition for both stays CANONICAL** (unchanged) — same reasoning as
`get_current_time`'s: `CanonicalHandlers.can_handle()` claims the WHOLE PROVENANCE/GUIDANCE category
unconditionally, so in the real dispatch order (`_should_route_to_floor` → `can_handle` → action
rail) the canonical branch returns before the action rail is ever reached for either intent. This
rail entry is unreachable from that path by construction — consulted only by
`consult_inversion_live` (which REPLACES `intent.action`/`category` before the normal dispatch order
resumes) and by the Phase 3 deletion gate's live-match mechanism, never by `_dispatch_action_rail`
on the unreplaced path.

**Named group, never a raw category token**: GUIDANCE is a WHOLE category (its own CANONICAL
disposition row, claimed unconditionally by `can_handle()`), so a bare `"GUIDANCE"` flip token would
be a category-wide live change with no individual-op review — explicit per-op membership in
`read_canonical` is the only addressable surface. Collision check (2026-10-04): `"read_canonical"`
was not in `FLIP_GROUPS` prior to this change and does not appear anywhere in
`derive_routing_grammar()`'s output — no existing op or group answered to this name.

**Implementation** (`workflow_entries.py`):

- `_READ_CANONICAL_MEMBERS` (explicit: `explain_suggestion` → `("PROVENANCE",
  "_handle_provenance_query")`, `get_contextual_guidance` → `("GUIDANCE", "_handle_guidance_query")`)
  → `_read_canonical_entries()`, which cross-checks each member against `ACTION_REGISTRY` and raises
  on a non-CANONICAL member (same guard shape as `read_floor`'s non-FLOOR guard). `_make_read_
  canonical_entry_point(op, handler_attr)` builds the entry point: pulls `intent`/`intent_service`
  from context, calls `getattr(canonical_handlers, handler_attr)(intent, session_id, user_id)`
  directly (the `get_current_time` shape), converts the handler's dict return into
  `IntentProcessingResult`. Each entry carries the registry's own `ACTION_DESCRIPTIONS` text (the
  router-description rule `read_floor` learned 2026-10-02). `MAX_DISPATCH_SITES` unchanged (entries,
  never an `elif` branch); no new extraction regexes.
- `workflow_dispatcher.py`: `FLIP_GROUPS` gains `read_canonical` (closed-set pin grown to 8).
- `tests/unit/services/intent_service/test_action_registry.py`'s drift-test oracle
  (`_true_disposition_for_registry_row`) needed **no change**: it checks `_should_route_to_floor`
  first, then `can_handle()` — for PROVENANCE (never in `_FLOOR_ROUTED_CATEGORIES`) and GUIDANCE
  (in it, but `_requires_canonical_handler` carves out the setup-request path via the existing
  `_DISPOSITION_TEST_MESSAGE_OVERRIDES` entry), the oracle resolves to CANONICAL via `can_handle()`
  before it ever reaches the rail-entry-membership check — unlike `read_floor_2`'s QUERY-category
  members, which aren't floor-routed by category and so DID need the oracle widened.
- `scripts/inversion_phase3_deletion_gate.py` needed **no change**: `_surface2_reaches_floor`
  checks `_expected_action_is_floor_disposition`/`_floor_op_behind_unflipped_entry` first (both
  return `False` immediately for a non-FLOOR disposition), then falls to
  `elif want in _CANONICAL_CATEGORIES` — PROVENANCE/GUIDANCE both match — which credits the
  "canonical category" destination unconditionally, with no unflipped-rail-entry gating at all.
  This is why the `read_floor_2`-shaped ledger regression (`_floor_op_behind_unflipped_entry`)
  does not recur here: that gate only fires for FLOOR-disposition ops. Verified by running
  `tests/unit/test_inversion_phase3_deletion_1595.py` clean after the build.
- Two existing stand-in pins that used `explain_suggestion`/`get_contextual_guidance` as examples
  of "a CANONICAL op with no rail entry" had to be swapped again, now that both gained one:
  `tests/unit/services/intent_service/test_inversion_live_1595.py::TestFallthroughReasons::
  test_registry_only_operation_not_rail_dispatchable` and
  `tests/unit/test_inversion_phase3_deletion_1595.py::TestLiveMeansDispatchable::
  test_floor_routed_canonical_is_not_live_even_when_named_in_the_flag` — both swapped to
  `manage_portfolio` (PORTFOLIO, CANONICAL, confirmed still genuinely rail-free). Same
  stand-in-swap shape as the `get_identity` swap `read_floor_2` made.
- New pins: `tests/unit/services/intent_service/test_read_canonical_rail_1595.py` (membership,
  CANONICAL-disposition registry check, entry-point-calls-the-handler-directly behavior for both
  ops, missing-context → `None`, live-match-through-the-group, not-live-under-the-current-flag,
  router-description coverage).

**Not flipped.** The Phase-2 per-category gate runs on `read_canonical` before any token goes in
the flag (PM's hand) — this build is the adapter only.

### `read_portfolio` — the LIST half of `manage_repos` (2026-10-04, Arch's ruling section 2; NOT flipped)

Arch's ruling (`mailboxes/lead/read/rule-arch-to-lead-cc-cxo-exec-phase3-rail-shapes-one-entry-per-
effect-class-wave2-and-writes-2026-10-03.md`, section 2, "manage_repos: split into three ops"):
`manage_repos` (PORTFOLIO, CANONICAL, verb MANAGE) covers three operations with three different
effect classes — list the project's repos (READ), link a repo to a project (WRITE), unlink a repo
(DESTRUCTIVE). The #1677 guard derives `needs_confirm`/`needs_consent` per `WorkflowEntry.EffectClass`,
so one canonical handler branching across all three effects can't express the right gate for each —
each effect needs its own rail entry. **This build is the LIST half only.** link (WRITE, #1677
allowlist) and unlink (DESTRUCTIVE, allowlist + confirm-build condition pulling its identifying
detail from the existing `canonical_handlers.py:5157-5193`-area extraction) are separate tasks and
are NOT built here.

**The hoist.** `_handle_repo_management`'s LIST branch is extracted into a new method,
`CanonicalHandlers._handle_list_repos(intent, session_id, user_id)`, reusing the exact project-name
extraction regex (`(?:for|of|on)\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)`) the old inline LIST
sub-case used — relocated, not duplicated, so `TestExtractionPatternRatchet` sees no new pattern.
`_handle_repo_management` now early-returns `await self._handle_list_repos(intent, session_id,
user_id)` when `operation == "list"`, before ever opening the link/unlink session block — so
`_handle_list_repos` is the ONLY place the list response is built, for both the legacy canonical
dispatch (`manage_repos`) and the new rail op (`list_repos`). All 31 pre-existing
`tests/unit/services/intent_service/test_repo_management.py` tests (which call
`_handle_repo_management` directly, several specifically exercising the list branch:
`test_list_repos_for_project`, `test_list_all_repos`, `test_list_empty_repos`,
`test_list_patterns_detected`) pass unchanged after the hoist — the behavior-preservation pin.

**Op name, collision-checked (2026-10-04).** `list_repos` — not `list_repositories` (the name
surface 2 probes invented): that string IS a live method elsewhere
(`services/domain/github_domain_service.py`, `services/integrations/github/
github_integration_router.py`, `services/mcp/consumer/github_adapter.py`) but at a different layer
with a different meaning (every repo on the user's GitHub account, not repos linked to a project),
and is not an `ACTION_REGISTRY`/rail action anywhere — `list_repos` avoids conflating the two, and
matches the label `_handle_repo_management` already used internally in its returned `intent.action`
for this exact case (pre-existing, unchanged by this build). `list_linked_repos` is unused anywhere
in the codebase. Neither `list_repos` nor `"read_portfolio"` appeared in `FLIP_GROUPS` or
`derive_routing_grammar()`'s output prior to this change.

**ACTION_REGISTRY disposition STAYS CANONICAL — this deviates from a literal "give it WORKFLOW
disposition like get_default_repo/list_issues_query" instruction, and the deviation is load-bearing,
not a style choice.** `get_default_repo`/`list_issues_query` are QUERY-category, which
`CanonicalHandlers.can_handle()` does NOT claim — WORKFLOW is correct there because the rail is
actually reached. PORTFOLIO, by contrast, IS in `can_handle()`'s `canonical_categories`
unconditionally (same as TEMPORAL/GUIDANCE/PROVENANCE), and `_handle_portfolio_query` dispatches on
`intent.action == "manage_repos"` by STRING match, never by reading rail membership — so in the real
dispatch order (`_should_route_to_floor` → `can_handle` → action rail), the canonical branch returns
before the action rail is ever reached for ANY PORTFOLIO intent, `list_repos` included. Verified
directly against the registry/runtime drift oracle,
`_true_disposition_for_registry_row` (`tests/unit/services/intent_service/test_action_registry.py`):
it resolves `can_handle()` before ever consulting the rail, so a `WORKFLOW` entry for
`("PORTFOLIO", "list_repos")` would fail `test_registry_disposition_matches_live_runtime` outright.
CANONICAL is the same shape as `get_current_time`/`read_canonical` above — a rail entry that exists
for `consult_inversion_live` and the Phase 3 deletion gate's live-match mechanism only, unreachable
from the unreplaced dispatch path by construction.

**Implementation** (`workflow_entries.py`): a standalone adapter, `run_list_repos_workflow` — the
`get_current_time` shape (not the generic `_read_canonical_entries()` factory, since this op needed
its own flip group, distinct from `read_canonical`'s section-3 grouping). Pulls `intent`/
`intent_service` from context, calls `canonical_handlers._handle_list_repos(intent, session_id,
user_id)` directly, converts the dict return into `IntentProcessingResult`. `list_repos_entry`
(`effect=EffectClass.READ`, `flip_group="read_portfolio"`, `action_triggered=True`) is registered in
`_default_entries` under the key `"list_repos"`. `workflow_dispatcher.py`: `FLIP_GROUPS` gains
`read_portfolio` (closed-set pin in `test_inversion_flip_groups_1667.py::test_wave_1_vocabulary`
grown to 9). `action_registry.py` gains a brand-new row (`("PORTFOLIO", "list_repos")`, CANONICAL,
with `ACTION_EXAMPLES`/`ACTION_DESCRIPTIONS`/`ACTION_TO_VERB` entries) — `list_repos` was never a
pre-classifier output before this build, so `validate_registry_coverage()` doesn't exercise it (same
shape as every other #1595 rail-only addition; it stays unreachable from surface 1 until
`REPO_MANAGEMENT_PATTERNS` is emptied, per Arch's retirement condition for `manage_repos` itself).
`MAX_DISPATCH_SITES` unchanged (an entry, never an `elif` branch); no new extraction regexes
(`TestExtractionPatternRatchet` — the relocated regex isn't a tracked surface in that ratchet
either way). `REPO_MANAGEMENT_PATTERNS`/the corpus were NOT touched by this build.

**Tests:** `tests/unit/test_inversion_phase3_deletion_1595.py` (45) and
`tests/unit/services/intent_service/test_action_registry.py`/`test_read_canonical_rail_1595.py`/
`test_read_floor_rail_1595.py`/`test_read_floor_2_rail_1595.py` (114 combined) pass unchanged — no
ledger-verdict change from adding this rail op. New pin:
`tests/unit/services/intent_service/test_read_portfolio_rail_1595.py` (membership,
CANONICAL-disposition check, entry-point-calls-the-handler-directly, missing-context → `None`,
live-match-through-the-group, not-live-under-the-current-flag, router-description coverage, and a
direct check that `_handle_repo_management`'s LIST case delegates to `_handle_list_repos`).

**Not flipped.** The Phase-2 per-category gate runs on `read_portfolio` before any token goes in the
flag (PM's hand) — this build is the adapter only. link/unlink are not built here.

## `complete_todo` rail entry built, NOT flipped — the #1509 consent-path gap found AND CLOSED (2026-10-04, #1595 Phase 3)

Per Arch's 2026-10-03 ruling §4 (`mailboxes/lead/read/rule-arch-to-lead-cc-cxo-exec-phase3-rail-shapes-one-entry-per-effect-class-wave2-and-writes-2026-10-03.md`),
`complete_todo` (EXECUTION, verb COMPLETE) had **no WorkflowEntry at all** — it
fell straight to the legacy `elif mapped_action == "complete_todo":` chain in
`_handle_execution_intent`, ungated by both the #1124 rail and the #1509
consent check. Built: `run_complete_todo_workflow` (entry point, carries the
removed elif's exact body — principal coercion, the #1605 clear-family seam
at candidate effect WRITE, `handle_complete_todo`) and `complete_todo_entry`
(`effect=EffectClass.WRITE`, `outwardness=PRIVATE`, `action_triggered=True`,
`flip_write_allowlist_key="complete_todo"`, no `flip_group`), registered
under its ActionMapper alias family (`complete_todo` / `finish_todo` /
`mark_complete` / `mark_done`). Added to `FLIP_WRITE_ALLOWLIST`
(`workflow_dispatcher.py`) with all three #1677 conditions re-run (registered
on the rail; effect WRITE confirmed by reading
`todo_handlers.py`→`todo_management_service.py`→`todo_repository.py`:
`complete_todo` flips `status`/`completed`/`completed_at` on the existing
row — `reopen_todo` reverses every field — never a deletion; reaches
`consent_gate.evaluate_consent` via the shared rail block). The elif is
REMOVED in the same commit (#1666/#1685 migration-completion precedent).

**effect = WRITE, not DESTRUCTIVE** — Arch's dividing line (§4): "if
completing removes the item from the active list irrecoverably, it's
DESTRUCTIVE... if it's a reversible status flip, it's WRITE." Confirmed
reversible: `TodoRepository.reopen_todo` (todo_repository.py:356-378) sets
the same three fields back to pending, and the row stays selectable via
`list_todos(include_completed=True)` (`list_completed_todos`). Noted,
non-blocking: `reopen_todo` is not wired to any chat action today (zero
`reopen_todo` hits in `services/intent_service/` or `services/intent/`) — a
user cannot currently say "reopen todo 3." Separate discovered-work item, not
this build's scope.

**The gap, and Arch's ruling.** Registering `complete_todo` on the #1509
WRITE-consent rail exposed a pre-existing gap in
`collaboration_gate.classify_framing`'s `_EXECUTE_RE` verb vocabulary
(collaboration_gate.py:133-141, before this fix): it listed `mark` but not
`complete`, `finish`, or `done`. Any `complete_todo`-classified message that
didn't start with "mark" — including the single most natural phrasing,
**"complete my X" / "complete todo N"** — classified as AMBIGUOUS framing,
not EXECUTE, and under the default (non-execute) WorkingMode,
`consent_gate.decide_consent` returned COLLABORATE for WRITE+AMBIGUOUS. That
armed a generic `consent_check` held turn instead of completing immediately,
and for the #1605 clear-family candidate-WRITE guess ("clear my reminders"
classified `complete_todo`) it preempted `maybe_handle_clear_family` entirely
— that seam never ran because the generic consent-check intercepted first.
Arch's ruling (2026-10-04, in-reply-to
`ask-lead-to-arch-cc-cxo-ppm-complete-todo-entry-parked-write-consent-gate-
holds-plain-completions-2026-10-04.md`): this is "not a policy change" —
`_EXECUTE_RE`'s own #1509 contract comment already says the gate "covers
EVERY WRITE-effect rail action", so a missing verb is a coverage gap in an
existing contract. Three changes, all landed this pass:

1. **`complete|finish|done` added to `_EXECUTE_RE`** (collaboration_gate.py,
   same alternation group as the other imperative verbs). `clear` stays OUT
   — deliberately (see point 3).
2. **Mechanical coverage, so this doesn't recur by hand**: a new enforcement
   test, `TestExecuteVocabCoverage`
   (`tests/test_architecture_enforcement.py`), derives — from
   `get_action_workflows()` + `action_registry.get_verb`, never a hand list
   — every rail entry with `EffectClass.WRITE` or an allowlisted
   `EffectClass.DESTRUCTIVE` (#1677), builds its registry verb's bare
   imperative, and asserts `classify_framing` reads EXECUTE. Denominator at
   landing: **10 entries** (9 WRITE: `update_document_query`,
   `comment_issue_query`, `update_issue`, `create_issue`, `create_reminder`,
   `create_todo`, `complete_todo`, `set_default_repo`, `set_timezone`; 1
   allowlisted DESTRUCTIVE: `delete_todo`). One named, reasoned exemption:
   `delete_todo` — its verb ("delete") is ALSO not in `_EXECUTE_RE`, a
   second pre-existing gap this test's construction discovered (not fixed
   by Arch's memo, which named only complete/finish/done). Left exempted,
   not vocabulary-patched, because `consent_gate.decide_consent` returns
   CONFIRM for DESTRUCTIVE in every framing/mode cell — `_EXECUTE_RE`'s own
   contract scopes coverage to WRITE-effect actions, so a missing DESTRUCTIVE
   verb cannot change that entry's consent outcome. `link_repo` /
   `archive_project` / `restore_project` (Arch's own named "will hit this in
   turn" examples) will fail this test the moment they register without
   vocabulary.
3. **One shared clear-family passthrough predicate, called from BOTH
   tiers.** `reminder_clear.is_clear_family_passthrough(message)` (wraps the
   pre-existing `detect_clear_family_ask`) is now the ONE place that answers
   "is this an ambiguous clear-family ask that must reach #1605's own
   question before anything else arms." Two call sites:
   `destructive_confirm.build_todo_delete_confirmation`
   (destructive_confirm.py ~L506-514 — its ORIGINAL inline check, now
   delegating to the shared predicate instead of calling
   `detect_clear_family_ask` directly) and the new WRITE/COLLABORATE branch
   in `intent_service._dispatch_action_rail` (services/intent/
   intent_service.py, inside the `ConsentDecision.COLLABORATE` elif):
   identity-scoped to `complete_todo`'s own registered entry object (the
   WRITE-side analog of `destructive_confirm.is_delete_todo_action`'s
   action-string scoping on the DESTRUCTIVE side), it skips arming the
   generic consent check and falls through to `dispatch_workflow`, whose
   `run_complete_todo_workflow` entry point runs
   `maybe_handle_clear_family` (candidate effect WRITE) first. A
   clear-family turn now gets exactly ONE question — #1605's — on either
   tier, never a consent "shall I?" ahead of it.

**Evidence the fix holds**: the 5 previously-failing files —
`test_reminder_clear_verb_anchor_1653.py`, `test_reminder_clear_verb_1605.py`,
`test_reminder_clear_pick_target_1906.py`,
`test_reminder_delete_live_emission_1527.py`,
`test_soft_offer_survival_clobber_1753.py` — are all green (115 passed,
including `test_complete_probe_phrasing_still_completes_no_confirm`).
`tests/unit/ tests/test_architecture_enforcement.py` (12262 passed, 0
failed), `tests/intent/` (205 passed, 2 skipped), and the no-LLM-key CI
shape (155 passed across the five regressed files +
`test_collaboration_gate_1510.py`) are all clean. Full write-up of the
original parked build + this resumption:
`dev/2026/10/04/2026-10-04-0828-prog-code-log-1595-complete-todo-entry.md`.

**Not flipped** — no live-category, flag, or `CURRENT_LIVE_CATEGORIES`
change. `("EXECUTION", "complete_todo")` was already `ActionDisposition.WORKFLOW`
(action_registry.py:210); verified against the drift oracle
(`_true_disposition_for_registry_row`) — no disposition change needed, no
drift. `complete_todo`'s ACTION_REGISTRY category is EXECUTION, the same
family `inversion_live.py`'s #1920 cross-family carrier-release note already
names as "the reminder carriers'" own category — a same-family write
declines release (`"same_family_write"` reason), identically to `delete_todo`
already; registering this entry only changes the *logged decline reason*
(`"not_rail_dispatchable"` → `"same_family_write"`), never the outcome — an
armed reminder/todo carrier still re-asks, never releases, for a completion
phrase.

## `manage_portfolio` WRITE split — `archive_project`/`restore_project`/`add_project` built, `list_projects` BLOCKED on a naming collision (2026-10-04, Arch's ruling section 2; NOT flipped)

Arch's ruling (`mailboxes/lead/read/rule-arch-to-lead-cc-cxo-ppm-exec-execute-vocab-coverage-
portfolio-split-file-reference-2026-10-04.md`, section 2, answering the four questions in
`dev/2026/10/04/manage-portfolio-effect-inventory-2026-10-04.md`): `manage_portfolio` (PORTFOLIO,
CANONICAL, verb MANAGE) splits by effect class, same rule as `manage_repos` above — **`list_projects`**
(READ: active list + search), the existing `list_archived_projects` (retire the in-handler branch in
its favour — one source, no second READ adapter), **`archive_project`** and **`restore_project`**
(WRITE, separate ops, since inverse verbs read clearer to the router), and **`add_project`** (WRITE;
its terminal effect creates the Project — the no-name turns that ask for a name are that op's
slot-filling, not a separate op; onboarding-session state is not an effect). Delete gets NO rail entry,
pending #1930.

**Built this unit:** `archive_project`, `restore_project`, `add_project` (all WRITE), and the
`list_archived` retirement. **NOT built:** `list_projects` — see the blocking collision below.

**The hoist.** `_handle_portfolio_query`'s ARCHIVE and RESTORE branches are extracted into
`CanonicalHandlers._handle_archive_project`/`_handle_restore_project(intent, session_id, user_id)`,
reusing the exact `ARCHIVE_PATTERNS`/`RESTORE_PATTERNS` project-name extraction the legacy operation
sniff already ran (relocated, not duplicated — `TestExtractionPatternRatchet` sees no new pattern).
`_handle_portfolio_query` now early-returns to each before ever opening the archive/restore/delete
session-scope block, so each hoisted method is the ONLY place its response is built, for both the
legacy canonical dispatch and the new rail ops. `add_project` needed no hoist — `_handle_add_project`
(#1856) was already its own method; it gained a `user_id` guard (default `None`, early-return the
exact "please sign in" dict `_handle_portfolio_query`'s own "add" dispatch used to return before ever
calling it) so the method is self-contained for direct rail dispatch, same precedent as
`_handle_list_repos` carrying its own no-user_id guard alongside `_handle_repo_management`'s.
`list_archived` is retired in-handler: `_handle_portfolio_query` now calls the EXISTING
`run_archived_projects_query_workflow` (workflow_entries.py, #1570) directly and converts its
`IntentProcessingResult` back into the handler's `Dict` shape — one source for both call paths, pinned
unchanged by `test_archived_list_1431.py`/`test_truncated_render_provenance_1738.py` (both patch
`PortfolioService.list_archived_projects`/`AsyncSessionFactory.session_scope` at class level, so the
delegation is invisible to them).

**BLOCKING COLLISION, reported rather than silently resolved: `list_projects`.** The dispatch's own HOW
section anticipated this ("if a `list_projects` entry ALREADY exists, report what it is and reuse/align
rather than duplicate — STOP if they conflict") — and it does exist. `workflow_entries.py`'s
`_query_cohort` list already registers `["list_projects", "show_projects"]` aliasing one
`WorkflowEntry` around `IntentService._handle_projects_query` (QUERY category, `flip_group=
"read_status"`, rendered via `format_projects_conscious`, active-list ONLY — no search). This is a
REAL key collision, not just a name coincidence: `_default_entries` is a single Python dict built as
one literal, and a `for entry, aliases in _query_cohort: _default_entries[alias] = entry` loop runs
LATER in the same module, assigning `_default_entries["list_projects"]` unconditionally — any
PORTFOLIO-side `list_projects` entry placed inside the earlier dict literal (where `list_repos`/
`archive_project`/etc. live) would be silently clobbered by that loop, regardless of category or
dispatch-path reasoning. Verified live: `register_default_workflows(); get_action_workflows()
["list_projects"]` resolves to the pre-existing QUERY entry (`effect=READ`, `flip_group="read_status"`)
both before and after this build — confirmed NOT overwritten, and pinned as a regression guard in
`test_portfolio_write_split_1595.py::test_list_projects_collision_survives_untouched`. The READ fourth
of the split (active list + search) is therefore NOT built; Lead's handback carries the finding for
Arch/CXO to pick a disambiguated name, or rule on reusing/extending the existing entry.

**`_EXECUTE_RE` coverage.** `TestExecuteVocabCoverage` (added for `complete_todo`, see above) swept in
`archive_project`/`restore_project` immediately on registration — their verbs ("archive"/"restore")
were missing from `collaboration_gate._EXECUTE_RE`, exactly the recurrence Arch's ruling predicted
("link/archive/restore will each hit this in turn"). Added `archive|restore` to the alternation
(`collaboration_gate.py`). `add_project`'s verb is `CREATE` ("add"), already covered — no vocabulary
change needed for it.

**ACTION_REGISTRY disposition STAYS CANONICAL** for all three, same verified reasoning as `list_repos`
above (PORTFOLIO is claimed whole by `can_handle()`, so `WORKFLOW` would fail
`test_registry_disposition_matches_live_runtime`). New rows: `("PORTFOLIO", "archive_project")`,
`("PORTFOLIO", "restore_project")`, `("PORTFOLIO", "add_project")`, each CANONICAL, with
`ACTION_EXAMPLES`/`ACTION_DESCRIPTIONS`/`ACTION_TO_VERB` entries (two new `Verb` members, `ARCHIVE` and
`RESTORE`; `add_project` reuses `Verb.CREATE`). These rows are also load-bearing for a second reason:
`inversion_live._category_by_operation` (the #1920 cross-family lookup) derives SOLELY from
`ACTION_REGISTRY`, never from the rail — without them, `registry_category_for("archive_project")`
would return `None` and the cross-family pin below would have nothing to assert against.

**#1920 cross-family note — Arch's named, intended consequence of the split.** All three new entries
carry registry category PORTFOLIO, which DIFFERS from the reminder/todo carriers' own EXECUTION
family — unlike `complete_todo`/`delete_todo` (same-family, decline), a router-named
`archive_project`/`restore_project`/`add_project` turn now becomes ELIGIBLE to cross-family-release an
armed EXECUTION carrier, exactly like `close_issue_query` already does. Pinned in
`test_inversion_cross_family_release_1920.py::TestCrossFamilyWriteRelease::
test_portfolio_write_releases_an_execution_carrier` (parametrized over all three ops) and
`test_registry_category_for_the_new_portfolio_writes`.

**Implementation** (`workflow_entries.py`): `run_archive_project_workflow`/`run_restore_project_
workflow`/`run_add_project_workflow` — the `get_current_time` shape, each pulling `intent`/
`intent_service` from context and calling the existing canonical method directly (`add_project`'s
wrapper extracts `original_message` from `intent.context` since `_handle_add_project`'s signature is
`(original_message, session_id, user_id)`, not `(intent, session_id, user_id)`). `archive_project_entry`
/`restore_project_entry`/`add_project_entry` (`effect=EffectClass.WRITE`, `outwardness=PRIVATE`,
`action_triggered=True`, `flip_write_allowlist_key=<own name>`, **no `flip_group`** — non-READ keys
never carry one) registered in `_default_entries` under their own names (no alias families — each a
single, alias-free key, same shape as `set_default_repo`). `workflow_dispatcher.py`: `FLIP_WRITE_
ALLOWLIST` gains all three, each with its own three-conditions comment block (all three #1677
conditions RE-RUN per entry, not cited from any prior ruling). `MAX_DISPATCH_SITES` unchanged (entries,
never `elif` branches); no new extraction regexes; `PORTFOLIO_PATTERNS` literals NOT touched (the dead
update/edit claims are a separate lane, per the dispatch's hard rule).

**Tests:** full baseline suite + `tests/intent/` + the CI-shape subset all pass unchanged (see the
dispatch's own gate commands) — no ledger-verdict change in `test_inversion_phase3_deletion_1595.py`.
Updated change-detector pins: `test_inversion_write_allowlist_1677.py` (`test_allowlist_is_exactly_…`,
`test_no_other_rail_entry_declares_a_key` — both grown to the new denominator). New pin file:
`tests/unit/services/intent_service/test_portfolio_write_split_1595.py` (registration shape, CANONICAL
disposition, EXECUTE classification, entry-point delegation for all three ops, missing-context → `None`,
legacy-dispatch delegation for archive/restore, `list_archived` delegation, and the `list_projects`
collision-survival regression guard).

**Not flipped.** No live-category or flag change for any of the three.

## `manage_repos` WRITE third — `link_repo` built, NOT flipped (2026-10-04, Arch's 2026-10-03 ruling section 2)

Arch's ruling (`mailboxes/lead/read/rule-arch-to-lead-cc-cxo-exec-phase3-rail-shapes-one-entry-per-
effect-class-wave2-and-writes-2026-10-03.md`, section 2, "manage_repos: split into three ops"): the
same split that produced `list_repos` (READ, above) also names **link a repo to a project** as WRITE
(`rail entry + #1677 allowlist, all three conditions re-run`) and **unlink** as DESTRUCTIVE (separate
unit, CXO's #1926 constraints — not built here).

**Built this unit:** `link_repo` (WRITE). **NOT built:** `unlink_repo` — a separate DESTRUCTIVE unit
with its own confirm-build condition (the confirm prompt must pull its identifying detail from the
SAME extraction the legacy path uses — Arch's §2, "resolve before arming").

**The hoist.** `_handle_repo_management`'s LINK branch is extracted into
`CanonicalHandlers._handle_link_repo(intent, session_id, user_id)`, reusing the exact repo-name
(`([\w.-]+/[\w.-]+)`) and link-pattern project-name extraction regexes the legacy LINK sub-case used
to apply inline (relocated, not duplicated — `TestExtractionPatternRatchet` sees no new pattern; the
repo-name regex is intentionally DUPLICATED rather than shared, since `_handle_repo_management` keeps
its own copy for the still-inline UNLINK branch). `_handle_repo_management` now early-returns `await
self._handle_link_repo(intent, session_id, user_id)` for `operation == "link"`, right after the
existing LIST early-return, before ever opening the link/unlink session-scope block. `_handle_link_repo`
is the ONLY place the link response is built, for both the legacy canonical dispatch (`manage_repos`)
and the new rail op (`link_repo`). All existing repo-management tests
(`tests/unit/services/intent_service/test_repo_management.py` — `test_link_needs_clarification_no_repo`,
`test_link_without_project_falls_to_list`, `test_link_success`, `test_link_project_not_found`,
`test_link_already_linked`, plus the unaffected list/unlink/auth cases) pass byte-identically, calling
`_handle_repo_management` exactly as before — they never call `_handle_link_repo` directly, same
precedent as the `list_repos` hoist. `_handle_link_repo` carries its own `user_id` guard (same
"please sign in" dict `_handle_repo_management`'s own top-level guard returns) for direct rail dispatch,
same precedent as `_handle_list_repos`/`_handle_add_project`.

**Writes via `RepositoryRepository.link_to_project`** (`services/database/repositories.py:946-964`),
which INSERTS one new `ProjectRepositoryLinkDB` row with `is_primary` left at its caller's default
(`False`) — unchanged legacy behaviour, not altered by this hoist. A soft-validated repo CREATE
(`create_repository`, #867) may also run first when the repo isn't already registered — also additive.
WRITE, never DESTRUCTIVE, nothing deleted or overwritten. **CXO's note, carried forward as-is**: the
chat-driven link path always writes `is_primary=False` — it never promotes a repo to primary; this unit
does not touch that behaviour, only relocates the code that produces it.

**Op name, collision-checked (2026-10-04).** `link_repo` — Arch's own named risk ("surface 2 invented
`link_repository` / `list_repositories`") did NOT materialize here: neither `link_repo` nor
`link_repository` appears in `derive_routing_grammar()`'s output, `get_action_workflows()`, or
`ACTION_REGISTRY` prior to this change (verified live via `derive_routing_grammar()` +
`get_action_workflows()` + an `ACTION_REGISTRY` grep, all three empty for both names) — no existing op
answers to either, unlike `list_repos`'s own collision risk where `list_repositories` IS a live method
name elsewhere (a different layer, different meaning).

**`_EXECUTE_RE` coverage.** `TestExecuteVocabCoverage` (added for `complete_todo`, grown for
`archive_project`/`restore_project`) swept in `link_repo` immediately on registration — its verb
("link") was missing from `collaboration_gate._EXECUTE_RE`, exactly the recurrence Arch's ruling named
("link/archive/restore will each hit this in turn"). Added `link` to the alternation
(`collaboration_gate.py`). `connect` — the extraction-layer synonym the legacy LINK patterns already
recognize — was deliberately NOT added: the registered `Verb` for `link_repo` is `LINK` ("link"), and
`TestExecuteVocabCoverage` only requires the REGISTERED verb's imperative form to classify EXECUTE, not
every extraction-layer synonym.

**ACTION_REGISTRY disposition STAYS CANONICAL**, same verified reasoning as `list_repos`/
`archive_project`/`restore_project`/`add_project` above (PORTFOLIO is claimed whole by `can_handle()`,
so `WORKFLOW` would fail `test_registry_disposition_matches_live_runtime`). New row:
`("PORTFOLIO", "link_repo")`, CANONICAL, with `ACTION_EXAMPLES`/`ACTION_DESCRIPTIONS`/`ACTION_TO_VERB`
entries (one new `Verb` member, `LINK`). This row is also load-bearing for the #1920 cross-family
lookup: `inversion_live._category_by_operation` derives SOLELY from `ACTION_REGISTRY`, never the rail —
without it, `registry_category_for("link_repo")` would return `None`.

**#1920 cross-family note.** Carries registry category PORTFOLIO, DIFFERENT from the reminder/todo
carriers' own EXECUTION family — same as `archive_project`/`restore_project`/`add_project`, a
router-named `link_repo` turn is ELIGIBLE to cross-family-release an armed EXECUTION carrier. Pinned in
`test_inversion_cross_family_release_1920.py::TestCrossFamilyWriteRelease::
test_portfolio_write_releases_an_execution_carrier` (parametrize list grown to include `"link_repo"`)
and `test_registry_category_for_link_repo`.

**Implementation** (`workflow_entries.py`): `run_link_repo_workflow` — the `get_current_time`/
`run_archive_project_workflow` shape, pulling `intent`/`intent_service` from context and calling
`canonical_handlers._handle_link_repo(intent, session_id, user_id)` directly. `link_repo_entry`
(`effect=EffectClass.WRITE`, `outwardness=PRIVATE`, `action_triggered=True`,
`flip_write_allowlist_key="link_repo"`, **no `flip_group`**) registered in `_default_entries` under
`"link_repo"` (no alias family — a single, alias-free key, same shape as `set_default_repo`/
`archive_project`/`restore_project`/`add_project`). `workflow_dispatcher.py`: `FLIP_WRITE_ALLOWLIST`
gains `link_repo`, with its own three-conditions comment block (all three #1677 conditions RE-RUN, not
cited from any prior ruling). `MAX_DISPATCH_SITES` unchanged (an entry, never an `elif` branch); no new
extraction regexes; `REPO_MANAGEMENT_PATTERNS` NOT touched.

**Tests:** full baseline suite (`tests/unit` + `tests/test_architecture_enforcement.py`) +
`tests/intent/` + the env-stripped intent_service subset all pass — 12362 passed (grown from 12360 by
the two new #1920 pins), 205 passed/2 skipped in `tests/intent/` — and
`test_inversion_phase3_deletion_1595.py` shows no ledger-verdict change (56 passed, same as before this
unit). Updated change-detector pins: `test_inversion_write_allowlist_1677.py`
(`test_allowlist_is_exactly_…`, `test_no_other_rail_entry_declares_a_key` — both grown to the new
denominator, nine named writes). Updated: `test_inversion_cross_family_release_1920.py`
(new `test_registry_category_for_link_repo`; `test_portfolio_write_releases_an_execution_carrier`
parametrize list grown to four ops). No new pin file — `link_repo` reuses the existing
`test_repo_management.py` pin (unchanged byte-identical dispatch) rather than a new #1595-suffixed file,
since there's no new collision/disambiguation finding to document the way `test_portfolio_write_
split_1595.py` did for the `list_projects` collision.

**Not flipped.** No live-category or flag change.

## `manage_portfolio` — the `list_projects` collision resolved, `search_projects` built, delete copy fixed, edit/update literals kept, complete_todo gets disambiguation (2026-10-04, CXO's #1930 ruling + Arch's #1933 ruling; NOT flipped)

Four small, separately-landed units closing out the gaps the two sections above left open.

**1. `search_projects` — the READ fourth, built (the active list is NOT re-homed).** Arch's ruling
(`mailboxes/lead/read/rule-arch-to-lead-cc-cxo-ppm-exec-list-projects-reuse-live-entry-edit-literals-
stay-my-miss-1933-endorsed-2026-10-04.md` §1) resolves the `list_projects` collision left blocking
above: reuse the LIVE QUERY `list_projects` entry as the active list (it already serves "show my
projects" — a re-home would be a live behaviour change on alpha for zero gain, since #1920 releases a
router-named READ in ANY family regardless of registry category) and build `search_projects` as a
genuinely new op for the SEARCH branch. `_handle_portfolio_query`'s SEARCH case is hoisted into
`CanonicalHandlers._handle_search_projects(intent, session_id, user_id)` — same shape as the
archive/restore hoist: the legacy dispatch now early-returns to it before the session-scope block
opens, so it's the ONLY place the search response is built, for both the legacy canonical dispatch and
the new rail op. One deliberate copy change, not byte-identical: the old "no results" copy ended
"…Would you like to see all your projects?" — re-housing it unchanged would have registered a NEW
`TestUnarmedAskSiteRatchet` holder (forbidden), so it's rewritten imperative ("…Say 'list my projects'
to see what you have.") — the SAME #1856/archive/restore precedent. `_handle_portfolio_query`'s own
`KNOWN_UNARMED_ASK_SITES` row shrinks 7 → 5 in the same commit (the two removed literals — message +
offer_hint — leave that holder entirely). Rail entry `search_projects_entry` (`effect=READ`,
`action_triggered=True`) is registered under `flip_group="read_portfolio"` — **joining `list_repos` in
that EXISTING group, not a new one** (Arch's exact words: "add search_projects to read_portfolio, with
no re-home"). `ACTION_REGISTRY` gains `("PORTFOLIO", "search_projects")`: CANONICAL, same verified
reasoning as every other PORTFOLIO row (the category is claimed whole by `can_handle()` before the
rail is ever reached), with `ACTION_EXAMPLES`/`ACTION_DESCRIPTIONS`/`ACTION_TO_VERB` entries (`Verb.
LIST`, the same verb as `list_repos`). Collision-checked: `search_projects` was not previously an
`ACTION_REGISTRY`/rail/`derive_routing_grammar()` key (only a Python method name on `PortfolioService`/
`ProjectRepository`, and the `intent.action` VALUE this handler's own dict has returned since #675/
#1762 — never a registry/rail KEY before now). **Widening an existing live `flip_group` is a live-
behaviour-relevant change for its EXISTING member too**: `read_portfolio`'s prior PM gate token
(08:07) covered `list_repos` alone, so Exec/PM must re-run the Phase-2 gate on the served model and
re-send the token naming both members before flipping it — flagged, not executed, by this unit (no
flag/env/category change made). Pins: `tests/unit/services/intent_service/
test_portfolio_search_projects_read_1595.py` (registration shape, CANONICAL disposition, verb
coverage, entry-point delegation, missing-context → `None`, legacy-dispatch delegation, the hoisted
method's own read-only behaviour, the non-interrogative copy).

**2. Delete copy fixed — #1930 step 1 (CXO's ruling, `mailboxes/lead/read/rule-cxo-to-lead-cc-arch-
ppm-1930-copy-now-wire-later-1931-out-of-chat-ok-complete-no-shall-i-2026-10-04.md` §2).** The live
`operation == "delete"` branch used to return "Are you sure you want to delete 'X'? This action cannot
be undone." and arm `awaiting_confirmation` — but nothing anywhere ever reads that context back and
calls `PortfolioService.delete_project(confirmed=True)` (the #1595 Phase 3 inventory's row 4 finding).
The product was misreporting its own capability. Fixed in place (no hoist needed — delete has no rail
entry and none is added here): the branch resolves the project first (existing `find_project_by_name`,
`include_archived=True`), then — not found: unchanged copy; found and already archived: says so,
does NOT re-offer archiving; found and active: CXO's exact copy, *"I can't delete projects from chat
yet. I can archive '{name}' instead: it leaves your active list and you can say 'restore {name}' to
bring it back. Say 'archive {name}' if you'd like that."* Both found cases use the honest action label
`delete_unavailable`, `requires_clarification: False`, and arm NOTHING — no `awaiting_confirmation`,
no `delete_confirm` action. The stale docstring line (`"Delete my project X" → PortfolioService.
delete_project()"`) is corrected in the same commit. Step 2 (wiring delete through the #1190
DESTRUCTIVE tier) is CXO's named follow-up, tracked separately, not built here. Pins: `tests/unit/
services/intent_service/test_portfolio_delete_copy_1930.py` (never arms for any resolution outcome;
CXO's exact copy; the already-archived case says so without re-offering archive; not-found copy
unchanged; the docstring no longer makes the false claim).

**3. Edit/update literals kept — option (a) (Arch's #1933 ruling §2, endorsing Lead's finding).**
Arch's own prior ruling ("dead claims, delete the `update project`/`edit project`
`PORTFOLIO_PATTERNS` literals") was wrong: Lead's surface-2 probe found deleting them sends "edit my
project description" to `update_document_query` 10/10 on both legs — a WRITE on the wrong object. The
literals are protective, not dead: they hold a write-shaped ask away from a write it doesn't belong
to. Kept, and `_handle_portfolio_query` gets an honest, non-arming reply for the operation they'd
otherwise fall through to the generic "portfolio_help" menu for: a new in-handler keyword sniff (`any
(word in message_lower for word in ["update", "edit"]) and "project" in message_lower`, same shape as
the existing list/add/search sniffs — `TestExtractionPatternRatchet` unaffected, no new pre_classifier
regex) sets `operation = "update"`, which early-returns *"I can't edit projects yet. I can archive,
restore, add, or search projects instead."* — imperative, non-interrogative, `requires_clarification:
False`, action label `edit_unavailable`. #1932 tracks building the real capability; this is a copy fix
only. Pins: `tests/unit/services/intent_service/test_portfolio_edit_literals_1933.py` (honest reply
for all four update/edit phrasings, arms nothing, non-interrogative, literals still present in
`PORTFOLIO_PATTERNS`).

**4. `complete_todo` gets disambiguation on an ambiguous text target — #1930 §1 (CXO's ruling).** CXO
ruled an explicit completion of a NAMED item deserves no "shall I?" (agreeing with Arch's option (a)
without "clear"), but an AMBIGUOUS text target — more than one plausible match — DOES ask which one;
that's disambiguation, not consent, and is separate from the #1190 gate. `TodoIntentHandlers.
handle_complete_todo`'s fuzzy-text leg used to call `_find_best_matching_todo` (removed, issue 2866), which silently took
the top-scored match even when several todos score above threshold. Fixed by reusing the SAME resolver
the delete gate already asks with (`resolve_named_todo_target`, `destructive_confirm.py`'s named-target
leg) rather than building a new picker: a unique exact-word-set match still collapses to one
(behaviour-preserving for every single-match case the old call already handled), but `len(matches) >
1` now returns *"I found N todos matching '…': 1. "…", 2. "…". Which one should I complete? Try
'complete todo [number]'."* instead of silently completing the top-scored one. `_find_best_matching_
todo` itself is untouched (still pinned directly by `test_delete_todo_named_target_1527.py`) — only
`handle_complete_todo`'s OWN call site changed. No new `TestUnarmedAskSiteRatchet` row: the disambiguation
string doesn't END with `?` (it continues "...Try 'complete todo [number]'." afterward), the same shape
`destructive_confirm.py`'s existing, unflagged "Which one should I delete?" clarification already uses.
Also re-verified, already true before this change: the completion reply NAMES the todo it completed
(`format_todo_completed_conscious`, `"Nice - I've marked '{todo.text}' as done..."`) and never promises
an undo from chat. Pins: `tests/unit/services/intent_service/
test_complete_todo_disambiguation_1930.py` (ambiguous target asks which; unique-exact still completes
without asking; reply names the item; no undo promised).

**Not flipped.** No live-category, flag, or `CURRENT_LIVE_CATEGORIES` change in any of the four units.

## `manage_repos` DESTRUCTIVE third — `unlink_repo` built, NOT flipped (2026-10-04, CXO's #1926 ruling + Arch's 2026-10-03 ruling section 2)

CXO's ruling on #1926 (`mailboxes/lead/read/ruling-cxo-to-arch-lead-1926-unlink-confirms-via-
destructive-gate-link-and-list-do-not-confirm-2026-10-03.md`): unlink confirms (the #1190 DESTRUCTIVE
tier); link and list do not. Why not "reversible, so fine as-is": `unlink_from_project` DELETES the
`project_repository_links` row outright, which carries `is_primary` — the chat re-link path always
writes `is_primary=False`, so "unlink my repo, then link it again" silently drops the project's primary
designation with no way to restore it from chat. Five numbered constraints, treated as literal
acceptance criteria (see below). This is the DESTRUCTIVE third of the SAME `manage_repos` split that
produced `list_repos` (READ) and `link_repo` (WRITE) in the two prior units.

**Built this unit:** `unlink_repo` (DESTRUCTIVE) — the second allowlisted DESTRUCTIVE entry on the rail
after `delete_todo`.

**The hoist.** `_handle_repo_management`'s UNLINK branch (the only sub-case still inline after the
LIST/LINK hoists) is extracted into two methods on `CanonicalHandlers`:
- `_resolve_unlink_repo_target(intent, user_id)` — the SAME repo-name (`([\w.-]+/[\w.-]+)`) and
  unlink-pattern project-name extraction regexes the legacy UNLINK sub-case applied inline, relocated
  (not duplicated into a new pattern — `TestExtractionPatternRatchet` sees nothing new), plus the
  project/repo DB lookups. Returns `{"ok": True, repo, project, repo_name, project_name}` or
  `{"ok": False, "result": <the exact legacy clarification/not-found dict>}`. Used by BOTH the execute
  path (`_handle_unlink_repo`, below) and the confirm-gate path (`_resolve_unlink_repo_confirmation`,
  below) — the SAME extraction/lookup Arch's DESTRUCTIVE build condition requires.
- `_handle_unlink_repo(intent, session_id, user_id)` — calls the resolve method, then (unchanged from
  legacy) `RepositoryRepository.unlink_from_project(repo.id, project.id)`; returns the "wasn't linked"
  or "Done! I've unlinked…" dict exactly as the legacy branch did. `_handle_repo_management` now
  early-returns `await self._handle_unlink_repo(...)` for `operation == "unlink"`, right after the
  LIST/LINK early-returns — by construction `operation` can only be `"unlink"` there, so the dead
  `async with` session block the UNLINK sub-case used to sit inside was deleted outright (nothing else
  moved). All existing repo-management tests (`test_repo_management.py` —
  `test_unlink_success`/`test_unlink_missing_entities`, plus the unaffected list/link/auth cases) pass
  byte-identically with ZERO mock changes: `_handle_unlink_repo`'s execute path calls exactly the same
  three DB methods (`find_by_name`, `get_by_full_name`, `unlink_from_project`) the legacy branch did, in
  two separate `session_scope()` blocks instead of one shared block — transparent to the mocked
  `ProjectRepository`/`RepositoryRepository` constructors, which return a fixed instance regardless of
  call count.

**The confirm-gate's OWN extra read — deliberately NOT shared with execute.**
`_resolve_unlink_repo_confirmation(intent, user_id)` delegates to `_resolve_unlink_repo_target` and then
does ONE thing execute-time never needs: reads `RepositoryRepository.get_project_links(repo.id)` to
check whether a link to THIS project actually exists (CXO's constraint 2 — a confirm must never arm on
a repo/project pair that isn't linked) and, if so, its `is_primary` flag (for the confirm copy's clause).
This is intentionally a SEPARATE read from `_handle_unlink_repo`'s own `unlink_from_project` call, which
is still the sole "is this linked" check at execute time (unchanged legacy behaviour) — sharing it would
have required `test_unlink_success`'s mock to additionally stub `get_project_links`, a mock change with
no behavioural justification once the design question was asked directly.

**CXO's five constraints, each met:**
1. **Only unlink confirms** — `needs_confirm` derives from `EffectClass.DESTRUCTIVE` alone;
   `unlink_repo` is DESTRUCTIVE, `link_repo`/`list_repos` are WRITE/READ, so only `unlink_repo` ever
   reaches the #1190 gate. Pinned: `TestOnlyUnlinkConfirms::test_link_repo_and_list_repos_do_not_need_confirm`.
2. **Resolve before arming, never after the yes** — `destructive_confirm.build_unlink_repo_confirmation`
   calls `_resolve_unlink_repo_confirmation` FIRST; any failure (missing slots, project not found, repo
   not found, not linked) returns a `passthrough_result` dict directly, with NOTHING armed. Pinned:
   `TestResolveBeforeArming` (five legs, including `test_not_linked_does_not_arm`, which asserts
   `unlink_from_project` is never even called during arming).
3. **Copy, verbatim** — the ask ("Unlink {repo} from {project}? The repository itself isn't touched,
   and you can link it again later."), the conditional `is_primary` clause ("It's currently this
   project's primary repository, and linking it again won't restore that."), and the decline ("Okay,
   I've left {repo} linked to {project}.") are built in `build_unlink_repo_confirmation` exactly as
   specified; success copy is UNCHANGED, built by `_handle_unlink_repo` (not the gate). Pinned:
   `TestCopy` (ask text, is_primary present/absent, decline, and success-copy-by-direct-call).
4. **Exit copy at the prompt site** — the rendered question ends "...or say 'never mind' and I'll leave
   it linked." (the `reminder_clear` pick-target re-ask's own convention). `detect_bare_exit` already
   resolves a bare "never mind" to the SAME decline path regardless of question text (#888/#1529), so
   this is belt-and-suspenders transparency, not a new mechanism. Pinned:
   `TestExitCopyAtThePromptSite` + `TestRailEndToEnd::test_never_mind_declines_and_leaves_it_linked`.
5. **No widening to "disconnect my GitHub"** — `is_unlink_repo_action`'s family has exactly one member
   (`"unlink_repo"`); no pre_classifier/regex touched. Pinned:
   `test_is_unlink_repo_action_is_a_single_member_family`.

**The rail wiring (`intent_service.py`).** A new `elif is_unlink_repo_action(intent.action):` branch
inside `_dispatch_action_rail`'s existing DESTRUCTIVE-tier block (mirroring `delete_todo`'s own `if
is_delete_todo_action(...)` branch — NOT a new `if/elif intent.action in [...]` dispatch site;
`TestPreFloorDispatchSiteRatchet`'s regex only matches that exact shape, which this isn't) calls
`build_unlink_repo_confirmation(intent, self.canonical_handlers, _consent_user)`. A
`passthrough_result` returns the honest copy directly (`on_rail=True`, nothing armed); an `offer` arms
the SAME `workflow_offer_service` session-scoped store every other #1190 confirm uses.

**Testing the gate: `_dispatch_action_rail` directly, not `process_intent` — TRUE AT THE TIME, SUPERSEDED
2026-10-04 (see the section below).** At the time this unit shipped, PORTFOLIO was claimed WHOLE by
`CanonicalHandlers.can_handle()` — true for EVERY PORTFOLIO rail entry then, `link_repo`/
`archive_project` et al. included, not something this unit introduced. A full `process_intent` round
trip for a classified-or-inversion-replaced `unlink_repo` Intent therefore hit `can_handle()`'s
PORTFOLIO claim BEFORE `_dispatch_action_rail` was ever reached (measured directly: the first draft of
this unit's test tried exactly that and got the generic "portfolio_help" copy back, not a confirm). The
architecturally honest boundary was `_dispatch_action_rail` itself — the same directly-callable method
the #1595 multi-intent sibling loop already calls N times per turn
(`test_inversion_multi_intent_unit4_1595.py`) — called directly to arm the REAL session-scoped offer
store; the subsequent "yes"/"no"/"never mind" turn then went through the genuine, unmodified
offer-acceptance seam in `process_intent` (which pops the pending offer BEFORE classification/canonical,
so it was unaffected by PORTFOLIO's whole-category claim). Pinned at the time: `TestRailEndToEnd` (arm
via `_dispatch_action_rail` directly; "yes" executes via a full `process_intent` turn; "no"/"never mind"
both decline via a full `process_intent` turn, link remains).

⚠️ **This paragraph described the PRE-generalization world only.** As of the SAME DAY's later
generalization (the "`can_handle` must decline every rail key" section below), `can_handle()` no longer
claims PORTFOLIO whole — `link_repo`/`list_repos`/`archive_project`/`restore_project`/`add_project`/
`search_projects` all now decline too, so a full `process_intent` round trip for THOSE ops reaches
`_dispatch_action_rail` directly on the unreplaced path (proven, not assumed, by
`test_rail_owns_rail_keys_generalized_1926.py`'s pin (a): a dispatched `list_repos` Intent through a
full `process_intent` turn returns the repo list, not `portfolio_help`). `unlink_repo` itself is
unaffected by the generalization (it was already WORKFLOW) — the testing-boundary choice above for IT
specifically still stands; only the "PORTFOLIO is claimed WHOLE" PREMISE that justified it is now false
for its PORTFOLIO siblings.

**Vocab-coverage decision — exempted, not patched.** `TestExecuteVocabCoverage` requires every
WRITE-or-allowlisted-DESTRUCTIVE rail entry's verb to classify EXECUTE via `_EXECUTE_RE`
(`collaboration_gate.py`). `unlink_repo`'s verb ("unlink") is NOT in `_EXECUTE_RE`'s alternation.
Followed the test's own precedent for `delete_todo` (its sole existing exemption) rather than adding
"unlink" to the regex: `consent_gate.decide_consent`'s matrix returns `CONFIRM` for DESTRUCTIVE in
EVERY framing/mode cell, so `_EXECUTE_RE`'s classification of an unlink_repo message has ZERO effect on
its consent outcome — the contract comment on `_EXECUTE_RE` itself scopes coverage to WRITE-effect
actions, not DESTRUCTIVE. Added `"unlink_repo"` to `EXEMPT_ALLOWLISTED_DESTRUCTIVE` with the identical
reasoning, verified honestly by `test_exemption_list_stays_accurate` (which would fail if "unlink" were
ever added to `_EXECUTE_RE`, catching a stale exemption).

**ACTION_REGISTRY disposition is WORKFLOW** (the `needs_confirm`-only `can_handle` decline landed with
this unit, and — per the section below, "the rail owns every rail key" — this is now ALSO where
`list_repos`/`link_repo`/`archive_project`/`restore_project`/`add_project`/`search_projects`/
`get_current_time`/`get_contextual_guidance`/`explain_suggestion` ended up, 2026-10-04, generalized).
New row: `("PORTFOLIO", "unlink_repo")`, WORKFLOW, with `ACTION_EXAMPLES`/`ACTION_DESCRIPTIONS`/
`ACTION_TO_VERB` entries (one new `Verb` member, `UNLINK`). Load-bearing for the #1920 cross-family
lookup (`registry_category_for("unlink_repo")` → `"PORTFOLIO"`) — pinned in
`test_registry_category_for_unlink_repo` and `test_portfolio_write_releases_an_execution_carrier`
(parametrize list grown to five ops).

**Implementation** (`workflow_entries.py`): `run_unlink_repo_workflow` — the same shape as
`run_link_repo_workflow`, calling `canonical_handlers._handle_unlink_repo(intent, session_id, user_id)`
directly. `unlink_repo_entry` (`effect=EffectClass.DESTRUCTIVE`, `outwardness=PRIVATE`,
`action_triggered=True`, `flip_write_allowlist_key="unlink_repo"`, **no `flip_group`**) registered under
`"unlink_repo"` (no alias family). `workflow_dispatcher.py`: `FLIP_WRITE_ALLOWLIST` gains `unlink_repo`,
with its own three-conditions-plus-the-DESTRUCTIVE-build-condition comment block (all RE-RUN, not cited
from `delete_todo`'s or `link_repo`'s ruling). `MAX_DISPATCH_SITES` unchanged; no new pre_classifier
extraction regexes; `REPO_MANAGEMENT_PATTERNS` NOT touched.

**Tests:** full baseline suite (`tests/unit` + `tests/test_architecture_enforcement.py`) +
`tests/intent/` + the env-stripped intent_service subset all pass (12386 passed, grown from 12362 by
the 24 new pins in this unit's own file plus the denominator/vocab updates to four existing files; one
denominator test — `test_destructive_confirm_1190.py::test_destructive_tier_scope_with_denominator` —
needed its DESTRUCTIVE-tier set widened to include `unlink_repo`, caught and fixed in this unit, not
deferred). New pin file: `tests/unit/services/intent_service/test_inversion_write_allowlist_unlink_repo_1926.py`
(22 tests: entry declaration, constraint 1–5 coverage, resolve-before-arming's five legs, and the
`_dispatch_action_rail`-direct rail end-to-end). Updated: `test_inversion_write_allowlist_1677.py`
(denominator grown to ten named writes), `test_inversion_cross_family_release_1920.py` (new
`test_registry_category_for_unlink_repo`; parametrize list grown to five ops),
`test_destructive_confirm_1190.py` (DESTRUCTIVE-tier denominator), `test_architecture_enforcement.py`
(`EXEMPT_ALLOWLISTED_DESTRUCTIVE` grown by one), `test_repo_management.py` unchanged (zero mock
changes needed — see "The hoist" above).

**Not flipped.** No live-category, flag, or `CURRENT_LIVE_CATEGORIES` change.

## `unlink_repo`'s CLAIM re-pointed, corpus-driven `_EXECUTE_RE` coverage built (2026-10-04, Arch's ruling: `rule-arch-to-lead-cc-cxo-cio-exec-unlink-repoint-claim-connect-corpus-coverage-health-gate-inert-2026-10-04.md`, §1 + §2)

Two gaps closed in the section above's infrastructure, both at surface 1 (`pre_classifier.py`), neither
a live-category/flag change.

**§1 — the claim re-point.** `unlink_repo`'s rail entry (built in the section above) sat unreachable:
surface 1 still claimed every unlink/remove-from/disconnect phrase as `manage_repos`
(`REPO_MANAGEMENT_PATTERNS`), so a live unlink turn never reached the DESTRUCTIVE rail's #1190 confirm
at all — it hit the canonical `manage_repos` branch, which (per the section above's own `_handle_unlink_
repo` hoist) executes directly. Fix: the three unlink literals (`\bunlink\s+(?:(?:my|the|a)\s+)?(?:repo
(?:sitory)?)`, `\bremove\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+from\s+`, `\bdisconnect\s+(?:(?:my|
the|a)\s+)?(?:repo(?:sitory)?)`) moved OUT of `REPO_MANAGEMENT_PATTERNS` into a new class attribute,
`REPO_UNLINK_PATTERNS`, claimed as `(PORTFOLIO, unlink_repo)` — checked BEFORE `REPO_MANAGEMENT_PATTERNS`
in BOTH claim tables (`pre_classify`'s if-chain and `detect_multiple_intents`'s `pattern_groups`). A pure
MOVE: `TestExtractionPatternRatchet`'s `pre-classifier` total ceiling is unchanged at 155 (per-list counts
shift, the sum does not), and the vacuity floor (`MIN_PATTERN_LISTS=30`) still holds with one more list.
No flag change: `_dispatch_action_rail` sends any intent whose action is a registered rail key through
the DESTRUCTIVE block regardless of the live-categories flag (the flag only governs the inversion
consult's authority) — Arch's "neither (a) nor a second arming site... one mechanism, two callers, no new
arming site at all." `disconnect` still requires a `repo`/`repository` token immediately after it, so
CXO's constraint 5 ("disconnect my GitHub" does not match) is unchanged — no pre_classifier regex touched
besides the move itself.

Corpus (`tests/fixtures/inversion_corpus_phase0.yaml`, via `scripts/build_inversion_corpus_phase0.py`'s
`HAND_ROWS`): the three unlink rows' `expected:` re-pointed from `action:manage_repos` to `action:
unlink_repo`, with a `RE-POINTED 2026-10-04` note on each. Residual named by Arch but explicitly NOT
closed in this unit (surface 2 — the LLM classifier's live consult — can still land `manage_repos` for an
unlink phrase the three literals miss, and `_handle_unlink_repo`'s legacy canonical branch would then
execute it unconfirmed; Arch's prescribed fix is a shared resolve+confirm+arm function with two callers,
pending its own N=5 probe) — flag to Lead/Arch before treating it as closed.

**§2 — corpus-driven `_EXECUTE_RE` coverage.** The registry-driven ratchet built for `complete_todo`
(`TestExecuteVocabCoverage`, immediately above in this file's own section — not reproduced here) only
probes ONE synthetic phrase per rail entry (`f"{verb} the item"`), so it cannot see that a REAL corpus
phrase for the SAME operation uses a different verb — "a registry-verb check can't see aliases" (Arch).
Extended `TestExecuteVocabCoverage` with a corpus-driven pass: for every row in
`inversion_corpus_phase0.yaml` whose `expected:` action resolves to a rail entry with `EffectClass.WRITE`
(or allowlisted DESTRUCTIVE), `collaboration_gate.classify_framing(phrase)` must be `EXECUTE`, unless the
entry is DESTRUCTIVE (CONFIRM in every framing cell, same reasoning `EXEMPT_ALLOWLISTED_DESTRUCTIVE`
already documents) or the row is marked `framing: question` (none needed yet; the field is read for the
next one that does). Resolution mirrors `inversion_phase3_deletion_gate.py`'s own alias map
(`derive_routing_grammar().alias_to_canonical` + `get_action_workflows()`), with ONE named exception:
`manage_repos` (not yet re-pointed for link/list — Arch's §1 "don't re-point link or list yet") has no
alias entry at all, so it is resolved via `REPO_MANAGEMENT_PATTERNS`' own "Link operations"/"List
operations" sub-grouping (the 3 trailing literals are list-shaped → `list_repos`, READ, out of scope;
everything else is link-shaped → `link_repo`, WRITE, in scope) — read by identity against the production
list (vacuity-asserted), never a second hand-matched regex.

Denominator: 28 of 498 corpus rows resolve into scope (`test_corpus_scope_denominator_is_known`). Running
the new test against the PRE-fix regex (verified by temporarily restoring the old `_EXECUTE_RE` in a
throwaway interpreter session, not by inspection) failed on exactly four phrases: `"connect my repository
to the project"` / `"connect octocat/hello-world to the project"` (both resolve to `link_repo`, WRITE —
Arch's named prediction, landing from real corpus evidence rather than by hand) and `"don't let me forget
to submit the report"` / `"I need to remember to submit my timesheet"` (both resolve to `create_reminder`,
WRITE — a second gap, NOT anticipated by Arch's memo, discovered building this unit: before the fix, a
confidently-pre-classified `create_reminder` turn phrased this way read AMBIGUOUS in `classify_framing`,
arming an unnecessary COLLABORATE "shall I?" pause for a request the pre-classifier was never unsure
about). Fixed in `_EXECUTE_RE` (`collaboration_gate.py`): added the bare verb `connect` to the existing
alternation, plus two additional anchor branches (not bare verbs — neither idiom is verb-initial) for
the two reminder phrasings. Both additions documented inline with the corpus rows that forced them,
replacing the prior comment that explicitly declined to add `connect` ("add it here only if the test
demands it" — it now does). Regression-checked against the full `collaboration_gate`/`consent_gate`/
`drafted_issue`/reminder test files (971 tests) — all green; no existing test pinned a different framing
for any phrase this regex change touches.

**Not flipped.** No live-category, flag, or `CURRENT_LIVE_CATEGORIES` change; no new `elif intent.action`
dispatch branch.

## `can_handle` generalized: the rail owns EVERY rail key, not just confirm-needing ones (2026-10-04, Arch's ruling, applied by Lead's dispatched unit)

**This is the partial-model trap this doc's own intro warns about, found live.** Every section above
that said a given PORTFOLIO/TEMPORAL/GUIDANCE/PROVENANCE rail entry "STAYS CANONICAL" or is
"unreachable from the unreplaced dispatch path" reasoned from ONE fact that was true until this unit:
`CanonicalHandlers.can_handle()` (`services/intent_service/canonical_handlers.py`) runs BEFORE
`_dispatch_action_rail` in `process_intent`'s real order (`_should_route_to_floor` →
`canonical_handlers.can_handle` → `_dispatch_action_rail`, `intent_service.py` ~2763 before ~2934), and
it claimed its five canonical categories (TEMPORAL, GUIDANCE, PORTFOLIO, CONVERSATION, PROVENANCE)
UNCONDITIONALLY — so the rail entry existed only for `consult_inversion_live`/the Phase 3 deletion
gate's live-match mechanism, never for a live, unreplaced turn. #1926 (two sections above) found the
FIRST crack in that premise for `unlink_repo` specifically (a confirm must never be bypassable), and
fixed it narrowly: decline only when the rail entry's `needs_confirm` is true.

**Arch's finding (2026-10-04): the narrow fix was correct but underscoped.** Confirm isn't the only
rail property a category claim can bypass. Two more:
- **Consent.** WRITE rail entries in PORTFOLIO (`archive_project`, `restore_project`, `add_project`,
  `link_repo`) carry `needs_consent` (`WorkflowEntry.needs_consent`, derived from `EffectClass.WRITE`),
  and the whole-category claim skipped the #1509 consent block (`_dispatch_action_rail`'s
  `evaluate_consent` call) entirely — a classified `archive_project`/`link_repo` turn never reached it.
- **Correct dispatch at all.** The live-consult path (`consult_inversion_live`, `intent_service.py`
  ~2292) dispatches a fully-formed Intent that continues down the SAME function, through the canonical
  claim. So when a future PM token flips the `read_portfolio` wave live, a router-named `list_repos` or
  `search_projects` would land on `_handle_portfolio_query`'s generic help menu (`portfolio_help`) —
  the EXACT outcome #1926's own testing-boundary note (just above) measured for `unlink_repo` before
  ITS decline existed.

**The fix**: `can_handle()` now declines when the intent's action is ANY registered rail key
(`get_action_workflows().get(intent.action) is not None`), not only when that entry's `needs_confirm`
is true. One line change (`services/intent_service/canonical_handlers.py::can_handle`); the
`needs_confirm` incident stays in the comment as what FOUND the gap, not as the scope of the fix.

**Blast radius — every canonical-category rail key, before/after, disposition change:**

| Rail key | Category | Rail entry? | `can_handle()` before | `can_handle()` after | ACTION_REGISTRY disposition |
|---|---|---|---|---|---|
| `get_current_time` | TEMPORAL | yes (`read_temporal`) | True (claimed) | False (declines) | CANONICAL → **WORKFLOW** |
| `get_contextual_guidance` | GUIDANCE | yes (`read_canonical`) | True | False | CANONICAL → **WORKFLOW** |
| `explain_suggestion` | PROVENANCE | yes (`read_canonical`) | True | False | CANONICAL → **WORKFLOW** |
| `list_repos` | PORTFOLIO | yes (`read_portfolio`) | True | False | CANONICAL → **WORKFLOW** |
| `search_projects` | PORTFOLIO | yes (`read_portfolio`) | True | False | CANONICAL → **WORKFLOW** |
| `archive_project` | PORTFOLIO | yes (no flip_group, allowlisted WRITE) | True | False | CANONICAL → **WORKFLOW** |
| `restore_project` | PORTFOLIO | yes (no flip_group, allowlisted WRITE) | True | False | CANONICAL → **WORKFLOW** |
| `add_project` | PORTFOLIO | yes (no flip_group, allowlisted WRITE) | True | False | CANONICAL → **WORKFLOW** |
| `link_repo` | PORTFOLIO | yes (no flip_group, allowlisted WRITE) | True | False | CANONICAL → **WORKFLOW** |
| `unlink_repo` | PORTFOLIO | yes (no flip_group, allowlisted DESTRUCTIVE) | False (#1926) | False (unchanged) | WORKFLOW (unchanged, #1926) |
| `manage_portfolio` | PORTFOLIO | **no** | True | True (unchanged) | CANONICAL (unchanged) |
| `manage_repos` | PORTFOLIO | **no** | True | True (unchanged) | CANONICAL (unchanged) |
| `greeting` | CONVERSATION | **no** | True | True (unchanged) | CANONICAL (unchanged) |

`manage_portfolio`/`manage_repos`/`greeting` are untouched because they are NOT rail keys at all — no
`WorkflowEntry` is registered under those exact names (they were split into the per-effect-class ops
above instead); the generalized predicate only fires when a rail entry actually exists. Every flipped
row's live-runtime resolution (`_true_disposition_for_registry_row`,
`tests/unit/services/intent_service/test_action_registry.py`) now reaches step 3 (the rail,
`normalize_action(action) in get_action_workflows()`), never step 2 (`can_handle`) — proving the
disposition flip is required, not cosmetic: `test_registry_disposition_matches_live_runtime`'s oracle
fails loudly on any row left at CANONICAL.

**What produced each of these intents BEFORE this change, and what path it takes now.** For every
flipped row, the classifier/surface-1/live-consult paths that can PRODUCE the action were already
unchanged by #1926; what changes is only which of `can_handle`/`_dispatch_action_rail` CONSUMES it.
Before: canonical category claim → `CanonicalHandlers.handle()` → the exact same handler method
(`_handle_temporal_query`/`_handle_guidance_query`/`_handle_provenance_query`/`_handle_list_repos`/
`_handle_search_projects`/`_handle_archive_project`/`_handle_restore_project`/`_handle_add_project`/
`_handle_link_repo`), reached ONLY via the whole-category short-circuit — the rail entry wrapping that
SAME method was, until today, reachable only through `consult_inversion_live` (which replaces
`intent.action`/`category` before the normal order resumes) or the Phase 3 deletion gate's live-match
mechanism, never through `_dispatch_action_rail` on the unreplaced path. After: `can_handle` declines,
`_dispatch_action_rail` dispatches via `get_action_workflows()[action]`, whose entry point calls the
IDENTICAL handler method directly — same handler, now reached through the rail's own machinery
(the #1190/#1509 gates included) instead of a bypass. Today's surface-1 PORTFOLIO claims name
`manage_portfolio`/`manage_repos` (not rail keys), so ordinary chat phrasings are unaffected; a
directly-named `list_repos`/`archive_project`/etc. action can currently only arrive via
`consult_inversion_live` (gated behind `CURRENT_LIVE_CATEGORIES`, default-empty) or a direct/LLM
classifier emission naming the op by its newer, split name.

**What's lost — found by verification, not assumed, per m-43/m-44:**
1. **`_is_generic_canonical_response`'s floor-fallback safety net** (`intent_service.py`
   `_is_generic_canonical_response`, consulted only on the canonical branch, lines ~2772 in
   `process_intent`) no longer applies to any flipped row. The ONLY row where this is a live risk today:
   `get_contextual_guidance`'s non-setup synthesis branch can produce the exact
   `_GENERIC_CANONICAL_SIGNATURES` templates ("Based on your current priorities and the time of day:",
   "Focus: Deep work", etc.) this safety net existed to catch and reroute to the floor's richer
   context-aware answer — that reroute no longer happens once the turn is rail-dispatched instead of
   canonical-claimed. TEMPORAL/PROVENANCE/PORTFOLIO's own handler outputs never match those signatures
   (verified by reading each; the signature list is GUIDANCE-specific), so this loss is real but scoped
   to one op's one branch.
2. **`offer_hint` (#852 contextual-continuation tracking)** is dropped by every rail adapter's
   dict→`IntentProcessingResult` conversion (`run_*_workflow`/`_make_read_canonical_entry_point` carry
   only `message`/`intent_data`/`requires_clarification`, never `offer_hint`). Concretely lost for:
   `get_contextual_guidance`'s setup-guidance branches (`_handle_project_setup_request`,
   `_format_integration_setup_guidance`), and the not-found branches of `archive_project`,
   `restore_project`, and `search_projects`. `list_repos`/`link_repo`/`add_project`/`explain_suggestion`
   never set `offer_hint` in the first place (verified by reading each handler), so no loss there.
3. **`multi_intent_greeting`'s "Hi there! " prefix** (canonical-branch-only, `process_intent` ~2801-2811)
   no longer applies when one of these ops is a sibling paired with a detected greeting in one message.
4. **`action_required`/`ftux_interview_offer` registration**: verified NOT applicable to any flipped
   row — `action_required` is set only by STATUS/PRIORITY handlers (already floor-routed, not
   canonical, unaffected) and `ftux_interview_offer` only by the greeting handler (not a rail key,
   unaffected).

**A genuinely separate, more serious finding: the MULTI-INTENT ORCHESTRATOR's sibling-selection logic
also keys off `can_handle`, and this generalization silently defeats its #1763 write-preservation
guarantee.** `IntentService._is_orchestratable_sibling` (`intent_service.py` ~16130) is
`not _should_route_to_floor(i) and canonical_handlers.can_handle(i)` — every flipped row above now
returns False from it, same as a genuinely floor-routed STATUS/PRIORITY sibling. Two consequences,
verified directly (not assumed):
- For TEMPORAL: `"what time is it and what's the status of my projects?"` used to orchestrate both
  siblings (both canonical-handleable); now `get_current_time` is non-orchestratable too, so BOTH
  siblings land in `_floor_routed_siblings`, the fallback picks `_floor_routed_siblings[0]`
  (`intent_service.py` ~2472) — the FIRST sibling in message order, not necessarily the one that was
  floor-routed for a real reason — and if that's the TEMPORAL one, the single-intent fallback routes to
  `_dispatch_action_rail`'s `get_current_time` handler (not the floor), which answers only the time and
  drops the STATUS half of the question. Reproduced directly:
  `tests/unit/services/intent_service/test_multi_intent_floor_sibling_1763.py` —
  `test_temporal_plus_status_never_produces_the_retry_rider` and
  `test_temporal_plus_portfolio_orchestrates` both now fail (the floor is never called /
  `execute_plan` is never called).
- **More serious, for PORTFOLIO WRITEs**: `_side_effecting = [i for i in _orchestratable if
  i.category.value.upper() in _SIDE_EFFECTING_CATEGORIES]` (`intent_service.py` ~2467) filters from
  `_orchestratable`, which no longer contains ANY of `archive_project`/`restore_project`/`add_project`/
  `link_repo` (verified directly: `svc._is_orchestratable_sibling(archive_project_intent)` → `False`).
  So the #1763 protection this exact code was written for — *"A SIDE-EFFECTING sibling... must never be
  dropped in favour of a conversational answer: the user asked for something to HAPPEN"* — no longer
  recognizes these PORTFOLIO writes as side-effecting for selection purposes. In a multi-intent message
  naming BOTH one of these writes and a floor-routed topic, `intent = _floor_routed_siblings[0]` picks
  whichever comes first in message order; if the floor-routed sibling comes first, the WRITE never
  dispatches at all and the user is told the write happened only by the floor's conversational guess,
  not by a real turn ever reaching `archive_project`'s handler. (If the WRITE sibling happens to come
  first instead, it still executes correctly via the single-intent fallback's own rail dispatch — the
  bug is order-dependent, not universal, which is exactly what makes it easy to miss in ad hoc testing.)
  This was NOT anticipated by Arch's ruling (which assessed the single-intent path's risk as low and did
  not examine `_is_orchestratable_sibling`); it is a genuinely separate code path with its own,
  independent dependency on `can_handle`.

  **This is reported, not fixed.** Per the dispatching instructions' own STOP condition ("if a key
  clearly regresses, STOP and report rather than paper over"), the seven now-failing assertions in
  `test_multi_intent_floor_sibling_1763.py` were left failing/visible rather than edited to expect the
  regressed behavior — doing so would have hidden a real, user-facing bug behind a green suite. Fixing
  it needs a design decision outside this unit's scope: either give `_is_orchestratable_sibling` its
  own predicate (e.g. "has ANY deterministic handler, canonical OR rail" rather than reusing
  `can_handle`), or accept the narrower multi-intent behavior with a tracked follow-up issue. Flagged to
  Lead/Arch for that decision.

**The two pins** (`tests/unit/services/intent_service/test_rail_owns_rail_keys_generalized_1926.py`),
both run against the REAL dispatch order, DB layer mocked, never a live LLM/router call (m-43 layer
honesty):
- **(a)** A `list_repos` Intent dispatched via the live-consult seam (`consult_inversion_live`
  monkeypatched to return it directly) through a full `process_intent` turn returns the user's repo
  list — NOT `portfolio_help`'s generic menu, the exact failure this ruling traces for the
  `read_portfolio` flip.
- **(b)** A classified `archive_project` turn, also via the live-consult seam, through a full
  `process_intent` turn actually CALLS `consent_gate.evaluate_consent` with `EffectClass.WRITE` (spied,
  call-through — never mocked out, so the assertion is "this ran", not "this would have run") — proving
  the #1509 consent block is now reached for a PORTFOLIO write, which it structurally could not be
  before this generalization.

**Tests updated for the disposition flip** (each file's own "STAYS CANONICAL" assertion/docstring
corrected to "FLIPPED CANONICAL → WORKFLOW", with the generalization cited): `test_action_registry.py`
is unaffected (it only parametrizes the live registry, no hardcoded expectation);
`test_read_canonical_rail_1595.py` (disposition assertion + the `_read_canonical_entries()` validator's
own expected disposition, which structurally REQUIRED this registry update — the validator raises at
`register_default_workflows()` time if the registry disposition doesn't match what the group's rail
entries assume); `test_read_portfolio_rail_1595.py`; `test_portfolio_search_projects_read_1595.py`;
`test_portfolio_write_split_1595.py`; `test_canonical_handlers_provenance_1030.py` (`can_handle`
unit-fact assertion for `explain_suggestion` flips True → False); `test_multi_intent_floor_sibling_1763.py`
(the direct `can_handle` fact assertion for `get_current_time`, corrected; the seven orchestrator
regression assertions, left failing/documented per the STOP-and-report finding above, NOT edited to
match the regression).

**Not flipped.** No live-category, flag, or `CURRENT_LIVE_CATEGORIES` change — this is purely which of
`can_handle`/`_dispatch_action_rail` consumes an intent whose action was ALREADY a registered rail key;
no new rail entry, no new classifier emission, no PM authority token touched.

## Unparked: the split predicate (a) + adapter parity (b) (2026-10-04, Arch's ruling, `rule-arch-to-lead-cc-cxo-exec-take-a-split-predicate-adapter-parity-lands-with-it-b-uses-0926-sequencing-2026-10-04.md`)

The generalization above was parked on landing: it broke the multi-intent orchestrator (the finding two
sections up). Arch's ruling closed the parking with two required pieces, both now shipped together
(adapter parity gates the unpark — "unflipped, classifier-produced [intents] reach the rail on the next
deploy too").

**(a) Split predicate.** `CanonicalHandlers` now has TWO claim predicates instead of one:
- **`claims_category(intent)`** — category-only, NOT rail-aware. Just checks `intent.category` against
  the five canonical categories, unconditionally (today's semantics, pre-generalization). Used ONLY by
  the multi-intent orchestrator's two `can_handle` callers:
  `IntentService._is_orchestratable_sibling` (`intent_service.py` ~16130) and
  `IntentOrchestrator._execute_single` (`services/intent_service/orchestrator.py` ~196). Both dispatch
  straight to `CanonicalHandlers.handle()` with no rail adapter in between, so a rail-aware decline would
  make every rail-keyed sibling (e.g. a PORTFOLIO write) undispatchable there and dropped to the floor
  mid-multi-intent — exactly the #1763 regression the generalization caused. Switching these two callers
  to `claims_category` restores the pre-generalization multi-intent behavior unchanged — the 7 pins in
  `test_multi_intent_floor_sibling_1763.py` are green again, UNEDITED except the one disposition-fact
  assertion the original #1926/generalization build already corrected (TEMPORAL `get_current_time`
  `can_handle()` → False, a fact about `can_handle` itself, not about multi-intent orchestration) and one
  collateral mock-target fix (`test_predicate_failure_defaults_to_skipping_orchestration` now mocks
  `claims_category`, the predicate `_is_orchestratable_sibling` actually calls, instead of `can_handle`).
- **`can_handle(intent)`** — unchanged behavior (still rail-aware, still declines any rail key), but now
  implemented as `claims_category(intent) and <rail-key check>`. Used by the MAIN single-intent path only
  (`IntentService._process_intent_internal`'s canonical branch, `intent_service.py` ~2763).

**KNOWN COST, not a regression**: because the orchestrator calls `CanonicalHandlers.handle()` directly
(never `_dispatch_action_rail`), a PORTFOLIO write named as a multi-intent sibling still skips the #1509
consent gate the rail enforces on the single-intent path — this is the SAME gap that existed before
today's generalization (archive_project et al. were `can_handle()`-claimable pre-generalization too, so
this was always how the orchestrator reached them). `claims_category` preserves that pre-existing gap
rather than creating a new one. Tracked as item (b)'s own follow-up in Arch's ruling: give the
orchestrator its own rail-aware dispatch, using the 09-26 consent-sequencing rule ("a sibling that arms a
pending action ends the turn and the rest are named, not queued" — a #1509 COLLABORATE hold counts as
arming, same as a destructive confirm).

Every OTHER caller of `can_handle` checked (`git grep -n "can_handle(" -- services web`): no third
caller exists outside these three call sites (the two above switched to `claims_category`, the main path
kept on `can_handle`) — the remaining hits are comments/docstrings referencing the method by name, not
calls.

**(b) Adapter parity.** Every rail adapter in `workflow_entries.py` that wraps a `CanonicalHandlers`
dict-returning method (`get_current_time`, the `read_canonical` pair, `list_repos`, `search_projects`,
`archive_project`, `restore_project`, `add_project`, `link_repo`, `unlink_repo`) now converts its dict
through ONE shared function, `_finalize_canonical_rail_result` (`workflow_entries.py`, just above
`run_get_current_time_workflow`), instead of each adapter building its own
`IntentProcessingResult(...)` inline. That function:
1. Runs `IntentService._is_generic_canonical_response` on the dict FIRST — if the message matches a
   generic template, it resolves the user's formality baseline/trust stage and re-routes through
   `IntentService._handle_floor_with_context`, exactly the fallback item 1 above said was lost. This
   closes it for `get_contextual_guidance`'s non-setup synthesis branch (the only flipped row whose
   output can match `_GENERIC_CANONICAL_SIGNATURES`).
2. Otherwise calls `IntentService._track_offer_hint` (a NEW method, extracted out of the main dispatch
   branch's own inline block — `intent_service.py`, just above `_requires_canonical_handler`) — the
   SAME #852 continuation-tracking side effect the main path runs, now run from the rail adapter too.
   This closes item 2 above for `archive_project`/`restore_project`/`search_projects`'s not-found
   branches and `get_contextual_guidance`'s setup-guidance branches.
`offer_hint` is NOT a field on `IntentProcessingResult` even on the main path — the main path never
carried it on the result object either; it is consumed as a side effect into
`ConversationContext.last_offer`. "Carry it through" means running that same side effect from the
adapter, not adding a field that doesn't exist on the result type. `action_required`/
`ftux_interview_offer`/`multi_intent_greeting` (items 3-4 above) are NOT replicated — confirmed not
applicable to any of these ten ops (verified in the original generalization's own finding, re-checked
here), and `multi_intent_greeting` is multi-intent-aggregation-only, already out of scope for a single
rail-dispatched op and preserved by (a) keeping the orchestrator off `can_handle`.

**Pinned mechanically**:
`tests/unit/services/intent_service/test_rail_adapter_canonical_parity_1926.py` — for each of the ten
canonical-wrapping ops, two independently-computed results (a fresh, standalone mirror of the main
dispatch branch's logic written in the test file itself, vs. the REAL registered rail adapter, driven
with the SAME stubbed canonical-handler-method return value) are asserted equal on message, intent
action, `requires_clarification`, and `offer_hint` tracking outcome — 2 fixtures per op (a "found" case
and a "not found"/clarification case carrying `offer_hint`) = 20 cases, plus one dedicated test for the
generic-response floor reroute (only `get_contextual_guidance` can trigger it) = 21 total. Verified to
actually catch a regression, not just pass vacuously: temporarily deleting the `_track_offer_hint` call
from `_finalize_canonical_rail_result` turned the 10 "not_found" cases red with
`AssertionError: rail adapter did not track offer_hint (#852 parity loss)`; restoring it turned the suite
green again.

## `framing` hint plumbing — flag-gated, unverified provenance (2026-10-10, #1970, ADR-080 D1/D6 step 1)

Arch's design (issue #1970) splits the move off `_EXECUTE_RE` into ordered
steps: *(2)+(3)+(4) behind the existing flag, then the prompt (1) with its
full corpus run, then the ratchet (5) at today's count.* This entry covers
step 1 only — the PLUMBING, with no router prompt change and no LLM call
anywhere in the build or its tests. `_EXECUTE_RE` is untouched; nothing
live-consumes the hint outside tests yet.

**The shape.** `RoutingDecision` (`inversion_router.py`) gains an optional
`framing: Optional[str] = None` — the gate's existing three values
(`collaboration_gate.FRAMING_EXECUTE` / `FRAMING_COMPOSE` /
`FRAMING_AMBIGUOUS`; no new vocabulary), parsed from a top-level `"framing"`
key the parser accepts today (the prompt doesn't ask for it yet, so it is
always absent in practice — the parser is just ready). A plan decision
carries ONE framing value for the whole message, beside `outcome`, never
per `operations[i]` element. Any value other than the three constants (wrong
type, unknown string, missing key) drops to `None` — the single validity
check both the parser and the consent layer use is
`collaboration_gate.is_valid_framing` (guards `isinstance(value, str)`
before the set lookup: an untrusted JSON value can be an unhashable dict or
list, which would otherwise raise instead of reading as invalid).

`inversion_live.py` carries `decision.framing` onto the dispatch Intent's
context exactly like `inversion_args` — `context["inversion_framing"]`,
present only when the router actually emitted a valid value (a missing key,
not a `None`-valued one, when absent). This is the SAME single write site
`inversion_args` already uses (`consult_inversion_live`'s `Intent(...)`
construction); the #1595 unit-4b plan-element Intent construction
(`intent_service.py` ~L15777) does NOT get this treatment in step 1 — plan
elements are their own, separately-scoped follow-up, not silently dropped.

**The flag.** A dedicated token, `inversion_live.FRAMING_HINT_TOKEN =
"framing_hint"`, read through the SAME `live_categories()` parse of
`PIPER_INVERSION_LIVE_CATEGORIES` every other token uses — never a second
env read. `inversion_live.resolve_framing_hint(intent)` is the one function
that checks BOTH conditions (flag token present AND
`context["inversion_framing"]` present) and every consumer reads through it
rather than re-deriving the gate. Token absent (today's deploys): the hint
is parsed and carried on the Intent but ignored everywhere — byte-identical
to pre-#1970 behavior.

**The decision asymmetry (D3), in `consent_gate.evaluate_consent`.** The
function gains `framing_hint: Optional[str] = None` and a logging-only
`action: Optional[str] = None`:
- DESTRUCTIVE — framing is irrelevant either way; `decide_consent` returns
  CONFIRM before ever branching on it, unchanged.
- PRIVATE WRITE — a valid hint is used AS IS, in place of
  `classify_framing(message)` (no DB-touch regression: an EXECUTE-framed
  hint still consults no stored mode, same as the regex path today).
- OUTWARD WRITE — the LESS PERMISSIVE of the hint and the regex read
  (`consent_gate.less_permissive_framing`). The permissiveness order is
  **EXECUTE > AMBIGUOUS > COMPOSE**, derived from `decide_consent`'s own
  WRITE branches (not assumed): AMBIGUOUS ties COMPOSE under the default
  COLLABORATE mode and ties EXECUTE under a declared EXECUTE mode, but is
  never less permissive than COMPOSE in either mode — so AMBIGUOUS sits
  strictly between the other two, never below COMPOSE. (A plausible-sounding
  "execute, then compose, then ambiguous least" order is WRONG: it would let
  an OUTWARD write with hint=compose/regex=ambiguous under a declared
  EXECUTE mode proceed with disclosure instead of collaborating — exactly
  what D3 exists to prevent. Verified mechanically in
  `TestFramingPermissivenessOrder`, `tests/unit/services/intent_service/
  test_consent_framing_hint_1970.py`.)
- No hint, or an invalid value — `classify_framing(message)` alone, today's
  behavior, unchanged.

**Disagreement telemetry.** `consent_gate.log_framing_disagreement_if_any`
logs `consent_framing_disagreement` (action, hint, regex, outward) whenever
a valid hint differs from the regex read — the evidence base for eventually
retiring `_EXECUTE_RE` alternatives (step 5, not this step). Fires from
inside `evaluate_consent` (covers the rail's consent block) and separately
at the `collaboration_gate_held` log line in `_handle_create_issue`
(`intent_service.py` ~L10349) for the legacy create-issue backstop, which
does NOT thread the hint into its own `gate_holds` decision in step 1 — that
log line only ADDS the hint value and the disagreement check alongside the
existing regex-only log, observation without a behavior change. (This
module's logger switched from stdlib `logging` to `structlog` for this —
it was the file's only log call, and stdlib `Logger.info()` does not accept
arbitrary structured kwargs.)

**Three threaded call sites (Arch's list), one honest gap.** (1) The rail's
consent block, `intent_service.py` `_dispatch_action_rail` — the hint
actually changes dispatch here (the only site with a real behavior change
in step 1). (2) The collaboration-gate log line above — logging only. (3)
`drafted_issue.is_command_shaped` gains an optional `framing_hint` parameter
and applies the same OUTWARD less-permissive rule — but this detector runs
BEFORE the current turn's own classification (`handle_drafted_issue_turn`
pops the pending offer and dispatches to it ahead of
`consult_inversion_live`), so there is no `context["inversion_framing"]` for
the CURRENT turn to thread yet. No caller passes a real hint here today;
the parameter and the asymmetry are wired and unit-tested directly, ready
for whichever future change carries pre-classification context this far
forward.

**Tests**: `tests/unit/services/intent_service/test_consent_framing_hint_1970.py` — router parse
(valid x3, invalid, missing, plan-level placement), the shared validity
check, context write (present/absent), the flag gate, the permissiveness
order (mechanically re-derived, plus the specific wrong-order regression
pin), `evaluate_consent`'s full D3 asymmetry including the
hint=execute/regex=ambiguous "ambiguous wins" case, disagreement telemetry
(fires/silent), `is_command_shaped`'s hint parameter, and one rail-level
pair proving the hint reaches `evaluate_consent` through the real rail when
the flag token is on, and is ignored when it's off.

## One writer for the user's message: `Intent.bind_original_message` + a write ratchet at zero (2026-10-12, #1459, Arch's ruling)

The user's message lives on two surfaces, `Intent.original_message` and
`intent.context["original_message"]` (Issue #744's duality; the July 2026
census under #1459 found 39 readers split across three idioms and writers that
filled one side only). #1942 (fe2ab413d4, 2026-10-05) put the mirror in
`Intent.__post_init__`, so every constructor hands handlers both surfaces
equal; that closed the July verdict's two live paths (dict-only writer →
attribute-only reader) at the source. The #1898 passage above — `consult_inversion_live`
"sets `original_message` on the TOP-LEVEL field only" — describes the pre-#1942
shape; since the mirror, a router-served Intent carries both.

#1459 finishes the class (Arch, 2026-10-12, rescoped from the original
38-site read-accessor migration, which buys no correctness once writes have one
authority):

- **One setter.** `Intent.bind_original_message(msg)` writes both surfaces;
  `__post_init__` calls it. A constructor that sets the two to DIFFERENT strings
  is repaired, not pinned: the typed top-level field wins, the dict follows, and
  `intent_original_message_diverged` is logged (never raised — a crashed turn is
  worse for the user than a logged repair). No writer on main produces that
  shape; the model makes it impossible to keep. The former
  `test_both_set_are_left_alone` licence is struck.
- **The two fills.** `intent_service.py`'s multi-intent sibling fill (dict-only
  before) goes through the setter. `classifier.py`'s attribute-only fill after
  `pre_classify_with_pattern_list` is deleted: every one of the pre-classifier's
  37 `Intent(...)` constructions sets the context key and the mirror lifts it
  into the field, so the fill had nothing left to do and was itself a
  divergence route.
- **The ratchet** (`tests/test_architecture_enforcement.py::TestOriginalMessageWriteRatchet1459`,
  AST-based, `services/` + `web/`, `models.py` exempt, receivers named `*intent*`)
  counts four write shapes and holds them at **0**: (a) a single-surface
  assignment of the field or the key; (b) replacing `intent.context` with
  anything but the two exempt idioms (`{}` under an `is None` guard; the copy
  `dict(intent.context or {})`); (c) `update`/`setdefault` carrying the key or
  `setattr` on the field; (d) `pop`/`del` of the key. The denominator is
  asserted before the bound (the scan must still see ≥20 construction sites that
  set the message; 62 on the landing tree over 65 files), and the scanner must
  flag every shape on a synthetic module, so a broken scanner fails rather than
  reporting a clean zero. Negative control at build time: on untouched main the
  scanner found exactly the two fills above and nothing else.

Readers are untouched (7 attribute-only, 15 dict-only, 16 either-or on the
landing tree): with one writer, either surface is the same value. A local copy
such as `context = dict(intent.context or {}); context.setdefault(...)` is
outside the scan by design — it is not the Intent's context.

## Which rail an offer arms: #846 for a write, #852 only for a read (2026-10-15, #2035, Arch's rule + CXO's shape B)

Two one-slot arm stores hold a question Piper asked, and they are not interchangeable:

- **#852 / #1529 `last_offer` (contextual)**: a canonical handler returns an `offer_hint`
  (`continuation_hint` + `offer_text`), `_track_offer_hint` stores it, and an ACCEPT next turn
  passes the hint INTO THE CLASSIFIER as steering (`contextual_continuation_hint`). The binding is
  READ-tier (#1739): whatever the classifier reaches still runs its own gates, so a write reached
  this way gets the #1509 consent check.
- **#846 `WorkflowOfferService` (pending offer)**: a record with `workflow_type`, `question`,
  `pending_action` (`kind`, …) and `decline_message`; an ACCEPT dispatches the registered landing
  for `workflow_type` (`dispatch_workflow`), a decline returns `decline_message`, and kind-specific
  turn handlers run first at the offer seam.
  **Since #2189 (2026-10-29, Arch's direction + condition, CXO's verdicts) the record rides the
  persisted conversation slice.** `ConversationContext.pending_offer` (+ `pending_offer_armed_at`,
  `pending_offer_id`, a uuid4 minted per arm) is the record; `WorkflowOfferService._pending_offers`
  is that instance's cache. `set_pending_offer` / `get_and_clear_pending_offer` write through, and a
  cache miss reads the slice (`peek_pending_offer` included, so the #1753/#1770 no-clobber peek
  sees a re-armed offer). Still session-keyed: the slice lookup spans every principal key the
  registry holds for the session (`contexts_for_session`). `to_persistable_state` /
  `apply_persisted_state` round-trip it beside `last_offer` and the #1784 tombstone, so the #953
  hydrate re-arms it after a restart. Records are JSON-encoded by
  `services/intent_service/pending_offer_slice.py` (the confirm carrier's bound `Intent`, datetimes,
  UUIDs, tuples and three allowlisted enums, `IntentCategory`/`EffectClass`/`Outwardness`, are tagged and rebuilt; **the decoder resolves the enum tag through that in-code allowlist only, with no import and no attribute walk, and the encoder refuses data that already carries a tag key** (Arch 2026-10-29 07:31: router args are model JSON bound into the confirm carrier's Intent, so a persisted tag must never become a call); a record holding anything else
  persists as `None` (logged `pending_offer_not_persistable`) and keeps its in-process lifetime. A
  hydrated offer older than `REMAINDER_MAX_AGE_MINUTES` is dropped; if the next message is
  accept-shaped (`detect_offer_response`, prose override on) CXO's line answers it — "That was a
  while ago, so I let it go. Ask me again and I'll pick it up." — otherwise silence.
  **Early persist (Arch, #2189 22:44Z/23:10Z):** at the pop seam, a popped offer that is
  write-effect (`offer_is_write_effect`: its `workflow_type` entry is WRITE/DESTRUCTIVE, the entry
  is unknown, or the record carries a `pending_action`, because kind-specific seams can write under
  a READ landing, e.g. #1648's reminder-time save) has its cleared slice written BEFORE any branch
  runs the action (`IntentService._persist_slice_before_write_offer` →
  `ConversationManager.persist_context_state`). READ offers ride the end-of-turn write. Both
  writes take `snapshot_session_slice`. If the early write fails, the action still runs, the
  warning `pending_offer_early_persist_failed` (session id, offer id, error type; no user text) is
  logged, and idempotency on the offer id is the backstop: every pop records
  `last_consumed_offer_id` (persisted) and a process-level consumed set, and a hydrated offer with
  a consumed id is dropped. **Residue, stated:** if the early write fails AND the process dies
  before the end-of-turn write, a new process has neither half of the consumed record and re-arms
  the spent offer; the warning is the trace. The Slack path's `IntentService()` shares the slice
  in-process (module-level registry) but is built without a `ConversationManager`, so its offers
  neither hydrate nor persist across a restart. Pins: `test_pending_offer_slice_2189.py`.
  **#2223 (2026-10-30, Arch 10:36, build answers 11:14): an offer is acted on only under the
  principal that armed it.** The store stays session-keyed and `/api/v1/intent` takes optional
  auth, so before this an anonymous turn (cookie expiry) could pop an authenticated user's offer,
  and the generic accept dispatched `confirm_pending_action`, which re-dispatched the stored Intent
  carrying the arming user (Arch's probe: an anonymous "yes" on the #1567 default question
  dispatched `update_issue` under that user). One check now sits at the pop seam in
  `_process_intent_internal`, right after `get_and_clear_pending_offer` and the #2189 early
  persist, before every kind handler and the generic accept/decline
  (`services/intent_service/offer_principal.py`, `drop_offer_on_principal_mismatch`). The
  record's principal is every id it names: `pending_action.user_id` and the stored Intent's
  `context.user_id`. (1) A record naming a principal met by a None or different turn principal is
  dropped. (2) A record naming none was armed anonymously, because the store stamps every signed-in
  arm that carries a `pending_action` (below): a record WITH a `pending_action` naming no principal
  is acted on only by a turn with no principal, whatever its declared effect (Arch 11:47 (B); this
  covers the reminder-time, reminder-task, add-project-name and ftux handlers that write under a
  READ or unregistered landing); a record WITHOUT one is anonymous-only when its workflow is
  registered with a non-READ declared effect (`declared_axes_for_workflow`), and a READ or
  unregistered one (the soft `meeting` offer, the canonical `action_required` offers) is
  unchanged. Deliberately not `offer_is_write_effect`, whose fail-safe counts an unregistered
  workflow as a write and would drop a signed-in user's own `action_required` offer. A drop is logged `pending_offer_dropped_principal_mismatch`
  (reason, offer_user, turn_user, kind, workflow_type), runs no handler of the offer's kind,
  renders nothing (a line, if CXO wants one, is one constant at the drop, never through a
  handler), and the turn routes normally; it still counts as an offer-popped turn for the
  inversion's flip-1 skip, as an off-intent abandon does. Every write-effect arm site records its
  principal: the floor-bound offer (#1855 layer 2) was the one that did not and now stores
  `user_id`, and `WorkflowOfferService.set_pending_offer` stamps the arming `user_id` (in place)
  on any record carrying a `pending_action` that names none, so a signed-in arm is never read as
  an anonymous one (a held Intent built before the host-boundary stamp, e.g. a handler called
  directly); records without a `pending_action` are stored unchanged. The shrink-only exception
  list `UNRECORDED_PRINCIPAL_WRITE_OFFER_KINDS` is empty.
  The per-kind checks (#2199, #2207, #2222, #1532) stay inside their handlers as defence in
  depth; the seam never calls them. The #852/#1977 `last_offer` hint can carry a value (the #1977
  hint is the user's own clause, rendered into the classification prompt), but its store is
  principal-keyed at write, read and hydrate (`_context_key`, `conversation_context.py`; the
  hydrate owner-checks), so the key is its check (Arch 11:47 (C)); one pin holds it. Pins:
  `test_offer_principal_2223.py`. Landed: 2026-10-30, code c1c333bcf5 + b216aba091 + 2178666581, merged to main by Lead after Arch's 10:36, 11:15 and 11:47 rulings

**Rule (Arch, #2035): an offer whose "yes" leads to a WRITE arms the #846 store with its own
landing, never the #852 hint.** The served defect it closes: no projects → `list my projects` →
"…Would you like to add one?" → `yes` → the hint steered the classifier to `add_project`, whose
rail then asked "Quick check before I act…" for a write with no name. The rail behaved as designed;
the offer was on the wrong rail.

The add-project offers (shape B, CXO's copy verbatim):

| Builder (holder) | Question | Continuation it used to steer | Reaches | Rail now |
|---|---|---|---|---|
| `empty_projects_offer` (`files_consciousness`), armed by `IntentService._handle_projects_query` (directly) and the `manage_portfolio` list branch (`write_offer`) | "Would you like to add a project?" (CXO four-calls item 3: self-contained, one source in `empty_projects_message`) | "add a new project" | `manage_portfolio` op `add` → `add_project` (WRITE) | #846 `offer_add_project` |
| `CanonicalHandlers._format_project_setup_guidance` | "Are you ready to set up your first project?" | "add a new project" | `add_project` (WRITE) | #846 `offer_add_project` |
| `CanonicalHandlers._handle_project_setup_request` (warm/balanced) | "Want to add another?" | "add another project" | `add_project` (WRITE) | #846 `offer_add_project` |
| `CanonicalHandlers._format_integration_setup_guidance` | "Would you like guidance on setting up a specific integration?" | "provide guidance on setting up a specific integration" | `get_contextual_guidance` (READ) | #852, unchanged |
| `CanonicalHandlers._handle_portfolio_query` delete-not-found | "Would you like me to list your projects?" | "list all projects" | `list_projects` (READ) | #852, unchanged |

The flow (`services/intent_service/add_project_clarify.py`): the offer record is
`build_add_project_offer(question=…)` (kind `add_project_offer_question`, `workflow_type`
`offer_add_project`, decline "Okay, I'll leave it for now. Say 'add a project' any time.").
`yes` dispatches `run_offer_add_project_workflow` (registered READ, offer-seam only,
`action_triggered=False`): it writes nothing, replies "What would you like to call it?" and arms the
EXISTING #1886 name question (`build_add_project_name_offer`). Only an answered name writes, through
`handle_add_project_name_turn` and `_create_or_report_project`, unchanged. `no` / `not now` decline
through the generic seam; `later` (PASS in the shared vocabulary) is taught at the kind-specific
`handle_add_project_offer_turn`, which also holds the principal check. A `CanonicalHandlers` method has
no offer-store access, so it hands the record back as `"write_offer"`; `IntentService._arm_write_offer`
arms it at BOTH seams a canonical dict reaches (the main canonical dispatch and
`_finalize_canonical_rail_result`), first-arm-wins (#1770: an entry present was armed this turn and is
kept) and stamping the principal. Pins: `tests/unit/services/intent_service/test_write_offers_846_2035.py`
(through `process_intent`, both seams, decline set, name create, first-arm-wins, integration offer
unchanged). Not moved (outside the ruled scope, stated): the #1977 unanswered-half offer
(`_append_unanswered_half`) arms a #852 hint whose continuation is the user's own unanswered clause,
which can be a write.

**`write_offer` reach tripwire (Arch's #2035 rule item 2):**
`TestUnarmedAskSiteRatchet.test_2035_write_offer_reach_tripwire`, the sibling of the #2010 offer_hint
tripwire. (a) The holders that build a `"write_offer"` key are pinned (`_WRITE_OFFER_BUILDERS`: the
two setup-guidance methods and `_handle_portfolio_query`). (b) The external referrers of every method
that reaches one through the in-class call graph are pinned (the `_READ_CANONICAL_MEMBERS` table).
(c) That adapter returns through `_finalize_canonical_rail_result`, which calls `_arm_write_offer`,
which reads `"write_offer"` and calls `set_pending_offer`. (d) The `CanonicalHandlers.handle` dispatch
holders are pinned with what each does with `write_offer`. (e) Every call of a #846 write-offer
factory (`build_add_project_offer`, `empty_projects_offer`) reaches `set_pending_offer` or a
`"write_offer"` value. Check (d) pinned `IntentOrchestrator._execute_single` as a KNOWN GAP ("drops")
until #2041 closed it: it is now pinned "carries" (it puts `write_offer=` on its result, read from the
dispatch result, and every `.execute_plan(` holder passes `armed_write_offer` to `_arm_write_offer`
before its next `_track_offer_hint` and `_apply_soft_offer`). The fed-fake test
`test_2035_write_offer_reach_tripwire_fails_on_fakes` also feeds the REAL orchestrator source with
the carry removed and expects check (d) to fail. See the #2030/#2041 paragraph for the precedence.

## A PORTFOLIO canonical action takes PORTFOLIO whatever category came with it (2026-10-16, #2048)

Served on alpha `6bb955919d`: `list my projects` on a no-projects account got the floor's "I don't have your
projects list in front of me", with `manage_portfolio` in the reply body. Path: surface 1 has not claimed the
phrase since the 2026-10-11 `PORTFOLIO_LIST_PATTERN` deletion; a router decision naming `manage_portfolio`
cannot dispatch live (no rail key, so `not_live_*` / `not_rail_dispatchable`); the LLM classifier decides,
and it emits category and action independently. Its own prompt teaches `"list all projects" → (query,
manage_portfolio)` (`prompts.py`, since 2026-07-09). `QUERY` is not canonical, so the turn went
`_handle_query_intent` → `_handle_generic_query` → `_handle_unknown_intent` (the floor), whose `intent_data`
repeats the classifier's action. Every non-PORTFOLIO category missed the code line the same way (19 of 19,
measured). `IntentCache` (message-text key, 1 h TTL) explains "3 of 3 across two fresh chats". Not a code
regression: the same dispatch at `6f2916d10f` floors `(QUERY, manage_portfolio)` too.

Fix (dispatch layer; no pattern, no catalog or prompt change): `IntentService._adopt_canonical_portfolio_category`,
called right after classification in `_process_intent_internal`, sets PORTFOLIO when the action's only
`ACTION_REGISTRY` CANONICAL rows are PORTFOLIO (`manage_portfolio`, `manage_repos`; read from the registry). The
action is untouched, so `_handle_portfolio_query`'s operation sniff answers (list → `empty_projects_message()`,
armed with `offer_add_project`). The CONVERSATION canonical keys keep their own message-level gate. Open for
Arch: the prompt example's `query` category, and `manage_portfolio`'s catalog example "List my projects"
beside `list_projects`'s bare "projects query" description. Pins:
`tests/unit/services/intent_service/test_manage_portfolio_list_from_code_2048.py`.

**An adopted category runs READ operations only** (Arch, ADR-080 D4, #2048 comment 6219111038; CXO's copy
2026-10-16). `_adopt_canonical_portfolio_category` stamps `intent.context["category_adopted_from"]` (the
classifier's category). With that flag present, `_handle_portfolio_query` does not run a sniffed add,
archive or restore: if the request leads with the write verb (after the handler's courtesy and
intent-prefix strip) and names the project, it answers `Archive the project "Foo"? (yes/no)` and returns
the record as `write_offer` (the #1190 `confirm_pending_action` carrier, kind
`destructive_action_confirmation`, `action` = the rail key `archive_project` / `restore_project` /
`add_project`, holding a copy of the Intent), which the canonical seam arms (`_arm_write_offer`); "yes"
re-dispatches the rail op, "no" gets `Okay, I won't archive "Foo". Nothing has been changed.` Anything else
(a how-to, or no usable name) gets CXO's statement and arms nothing: `To archive a project, say 'archive
project Foo'. You can restore it any time with 'restore project Foo'.`, `To add a project, say 'add project'
and a name.`, `To restore an archived project, say 'restore project Foo'.` (archive and restore have a form
without a name, "say 'archive project' and its name"; a capture made only of determiners, such as "a" from
"archive a project", counts as no name). `_handle_repo_management` gives a statement for an
adopted link/unlink (repo copy not yet CXO-ruled). Reads (list, list_archived, search, the menu), delete's
and edit's non-writing replies, and every classified-PORTFOLIO turn are unchanged (the legacy write
branches' missing consent is the #1595 Phase 3 tail). Copy and builder:
`services/intent_service/adopted_category_reads_only.py`. Scope note: this guard covers only turns the
classifier decides; surface 1's own PORTFOLIO claims are covered by #2057 (next section). CXO's 09:1x
refinements: the add confirm reads `Add a project called "Foo"? (yes/no)` (no: `Okay, I won't add "Foo".
Nothing has been changed.`), a named add how-to echoes the name (`To add a project called Foo, say 'add
project Foo'.`), and the repo statements are `To link a repo, say 'link repo owner/name'.` / `To unlink a
repo, say 'unlink repo owner/name'.` (the repo is echoed when the message named one). Pins:
`tests/unit/services/intent_service/test_adopted_category_reads_only_2048.py`.

## Every portfolio write passes the consent gate; a question never writes (2026-10-16, #2057)

Live on alpha before this: surface 1 claims "how do I archive my project Foo?", "how do I restore project
Foo?", "how would I add a project called Foo?" and "archive project Foo" as PORTFOLIO/`manage_portfolio`;
`_handle_portfolio_query`'s operation sniff then ran archive/add/restore with no consent (and the
`manage_repos` link/unlink branches likewise, unlink with no #1190 confirm). Arch's ruling (issue comment
6219485412; ADR-080 D3/D4), two parts:

1. **Writes go through the rail ops.** The legacy add/archive/restore and link/unlink branches no longer
   write. They return `legacy_write_rail_dispatch(...)` (`adopted_category_reads_only.py`): a record whose
   `rail_dispatch` key names the rail op (`add_project`, `archive_project`, `restore_project`,
   `link_repo`, `unlink_repo`) and whose message is the op's how-to statement. The main canonical seam in
   `IntentService._process_intent_internal` (right after `canonical_handlers.handle`) re-dispatches that
   record through the existing `_dispatch_action_rail` with the rail key, so the #1509/#1510 consent gate
   (WRITE) or the #1190 name-bound confirm (unlink, DESTRUCTIVE) decides, whichever surface claimed the
   turn. No new `intent.action` dispatch site (`MAX_DISPATCH_SITES` stays 0). A caller that cannot reach
   the rail (the multi-intent orchestrator calls `CanonicalHandlers.handle` directly) shows the statement,
   which writes nothing; this narrows the orchestrator's known consent-skip gap toward not writing. The
   list/search/list_archived/menu/delete/edit branches are unchanged. Consequence: an ambiguous legacy
   write ("I would like to archive project Foo") now gets the generic consent check in collaborate mode
   (it archived unasked before) and proceeds in declared execute mode.
2. **A question never writes, in either mode.** `collaboration_gate.classify_framing` gains
   `FRAMING_QUESTION`, evaluated after the anchored `_EXECUTE_RE` check (so "can you archive Foo?" stays
   EXECUTE) and before the compose markers: an interrogative head (`_QUESTION_HEAD_RE`: how; what/why/
   when/where/which followed by an auxiliary; should/can/could/do/would/may/might I; is there / is it
   possible) or a trailing "?". `consent_gate.decide_consent`: WRITE x question = COLLABORATE in both
   modes and both outwardness values (the AMBIGUOUS execute-mode escalation does not apply); READ and
   DESTRUCTIVE cells unchanged. `evaluate_consent` lets a regex QUESTION read beat any router framing hint
   (question ranks below compose in `_FRAMING_PERMISSIVENESS`). In `_dispatch_action_rail`, before the
   consent branches, a question-framed turn on a rail op that has a how-to line
   (`adopted_category_reads_only.question_how_to`: the five portfolio ops) returns that statement and
   arms nothing, before the #1190 confirm too. Other WRITE ops' questions get the gate's generic consent
   check. A permission rule, not a routing pattern: the regex lives in the gate, never in
   `pre_classifier.py`.

Copy is CXO's, one source (`adopted_category_reads_only.py`) for the #2048 guard and these paths. Pins
(surface 1 live, both modes): `tests/unit/services/intent_service/test_portfolio_writes_consent_2057.py`.

## The classification cache holds classification only and hands out fresh objects (2026-10-16, #2054)

`IntentClassifier.cache` (`services/intent_service/cache.py`, `IntentCache`) is one process-global cache keyed
by message text (lowercased, stripped) with a 1 h TTL. A `classify()` call with no `context`, `session` or
`spatial_context` is eligible, which is the production shape (`classify_multiple` and the
`_process_intent_internal` fallbacks pass `context=None`). Both writers, the pre-classifier leg and the LLM leg,
cache `{category, action, confidence, context, entities, learning_signals}` as the classifier produced them.
Until #2054, `set` stored and `get` returned the same objects the returned `Intent` held, so the per-turn state
`IntentService` writes into `intent.context` after classification (the principal `user_id`, `secondary_intents`,
`multi_intent_greeting`, `armed_offer_rail`, `unclaimed_residue`, `declined_claims`, ...) was shared by every
later hit of that text, from any user. Rule (Arch, decisions.log 2026-10-16 08:30; ADR-071 D5, ADR-080 D3):
`IntentCache.set` stores a deep copy and `IntentCache.get` returns a deep copy, so every hit gets its own
`Intent`, `context`, `entities` and `learning_signals`. The principal is stamped from the request on every turn
(`if user_id:` in `_process_intent_internal`) and never comes from the cache. B3 referent resolution sits above
the cache and is unaffected. Pins: `tests/unit/services/intent_service/test_intent_cache_fresh_objects_2054.py`.

## The floor's capability list is in the router grammar's words (2026-11-29, issue 2476)

Arch's rulings (mails 01M8M0M6ZJ, 01M8M2GPD3, 01M8M2J955, 01M8M37C22), CXO's closing
sentence (01M8M2GYX3). The floor's system prompt carries a manifest of what chat can do
(`conversational_floor.capability_manifest_block`, #1517). Until this change its list was
the bare internal names from `wired_chat_actions()` ("add_project, analyze_blockers, …").
Now each wired operation is one line in the text `derive_routing_grammar` gives it (the
rail entry's description or `ACTION_DESCRIPTIONS`, with the `ACTION_EXAMPLES` example where
present); a wired name the grammar has no operation for keeps its bare name. The list
closes with `PLAIN_LIST_CLOSING_SENTENCE`. The static prose around the list is unchanged
and still names no capability. The text is computed once per process
(`capability_manifest_block.cache_clear()` for a test that changes a registry).

Why: measured on the base a tester's account is served (the seeded default, 830
characters), a request to create a milestone, which nothing can do, was answered "I can
create milestones over in GitHub" 10 of 10 with bare names, and "that can't be done from
chat" 10 of 10 with this list; a wired control was never declined
(`dev/2026/11/29/2476-measurement/`, arms H and D). PM's own base (PIPER.md) describes
GitHub's abilities in plain words, which is why floor measurements built on it had not
shown the defect. Cost: about 7,300 more characters in each floor prompt.

**One source, two readers.** The router's catalog and this list render the same
description. A description that reads badly (33 of the 72 wired operations had a handler's
name or three words or fewer on 2026-11-29) is corrected at the registry, and because the
router reads it too, the edit goes through rule 7's screen. It is never corrected by
writing a second line for the floor.

Not changed: the classifier's prompt, the router's prompt, `NEUTRAL_DEFAULT_CONTEXT`.

## A write filed under a floor category reaches its handler, marked, and asks (2026-11-06, #2219 row 3)

Served on alpha `0d4938cf23`: after "show my todos", "complete the second one" was classified
CONVERSATION/`complete_todo`. The Action Gate was category-keyed, so the turn went to the floor, which said
"If you'd like me to mark "high task" as complete, just tell me directly." and wrote nothing. Rule (Arch,
decisions.log 2026-11-06 10:16 and 10:48): `_requires_canonical_handler` returns True when
`normalize_action(intent.action)` is a registered rail key whose declared effect is not READ
(`_names_write_rail_op`), whatever the category; the old category rules are `_category_requires_canonical`,
unchanged. `FLOOR_ROUTED_CATEGORIES` is a class constant. Binding condition: such an emission contradicts
itself, so `_process_intent_internal` MARKS it (`floor_write_ask.FLOOR_WRITE_MARK_KEY`) when the category is a
floor category, the context has no `inversion_args` (a router emission is never marked), and the category rules
alone would have floored it (`_is_floor_category_write`). A TEMPORAL write without a floor keyword, or a
GUIDANCE setup turn, reached its handler before and is unchanged. On a marked turn `_dispatch_action_rail` sets
the consent verdict to CONFIRM for every non-READ op, so each arms its #1190 yes/no (the delete, unlink and
close/reopen builders as before; any other write the generic `build_confirmation_offer`), and "yes" re-dispatches
unmarked (`run_confirm_pending_action_workflow` drops the mark). `complete_todo` is WRITE, so it reaches the
confirm chain only when marked; its builder (since #2304 its entry's `write_ask`, `floor_write_ask.complete_todo_write_ask`, the complete
handler's own extractors and matcher) arms CXO's `Mark "high task" as done? (yes/no)` with the row bound by id
(the yes takes the #1943 confirmed re-entry), or, when it can't name one row, picks over the numbered list just
shown (`delete_todo_pick.arm_complete_pick`, the delete pick's record with verb "complete": the bound answer
completes, or asks one, or all, for a grouped line; several numbers re-ask `I can take one number at a time here. Which one should I complete?` once, then release), or, when the name it extracted matches nothing, says `I couldn't find a todo called "x", so nothing was changed. Say "show my todos" to see them.`, or else `I'm not sure which one you mean. Say its name.` (CXO 11-06 11:2x)
The one passthrough that could write on its first turn, the #1605 clear-family flow, asks on a marked turn
(`reminder_clear._act_on_resolved_targets(ask_only=True)`: a stored "complete" default takes the always-ask
form, the trust-inferences auto-apply reads back). The legacy multi-intent orchestrator has no rail, so
`_is_orchestratable_sibling` keeps a marked shape floor-routed, as before. Not a dispatch site
(`MAX_DISPATCH_SITES` unchanged); no router, catalog or prompt bytes. Pins:
`tests/unit/services/intent_service/test_floor_category_write_2219.py`.

## A write's yes/no names the thing, from the entry (2026-11-06, #2304)

Rule (CXO 11-06 11:28, the body of #2304; Arch 11-06 11:38): every write's question says what "yes" does with the
thing named, in the ordinary confirms' shape, and never shows an op name. The words live on the rail entry:
`WorkflowEntry.write_ask`, an async builder in `services/intent_service/write_confirm_words.py` (complete's is
`floor_write_ask.complete_todo_write_ask`). `write_confirm_words.resolve_write_ask` is the one reader, called by
`_dispatch_action_rail` from both askers: the #1509 consent check (COLLABORATE; `build_consent_check_offer(intent,
words)`) and the #1190 generic confirm (CONFIRM on a marked floor-category write; `build_confirmation_offer(intent,
words)`). A builder fills its line only from what that op's handler acts on (the intent's context slots, router args
through the handler's own readers, or the handler's own named resolver); no new pattern. When the args name nothing,
or the entry has no `write_ask`, the reply is `I'm not sure what you want changed, so I haven't done anything. Tell me
what to change.` and nothing is armed. add_project with no name asks `What should I call the project? Say its name,
for example "add project Mobile Redesign".` on the #2080 name carrier with `consent_owed` (the rail's #2082
entry-identity branch moved into that builder). Rows filled today: create_todo (one title), create_reminder (task and
a said time), archive/restore/add_project, create_issue (title and a named repo), update_issue (number, repo, field),
complete_todo. Rows that never name the thing: update_document and comment_issue (the handler finds its target
with an LLM call), link_repo, set_default_repo, set_timezone (the handler parses inline). CXO 11-06: these say how to
go ahead, `I'm not sure exactly what you want changed, so I haven't done anything. Say it as a direct request, like
{example}.` (set_default_repo, set_timezone, link_repo; each example evidenced in #2304), the no-example form for
update_document, and comment_issue keeps the plain line (its example had no routed row of that shape). The consent
check puts the #1510 teaching line first and the yes/no question last. The #2219 seam's
`elif _floor_write and _rail_entry is ...complete_todo` is deleted. The DESTRUCTIVE builders (delete_todo,
unlink_repo, close/reopen) are unchanged. The TRUST-mode outward disclosure (`build_outward_disclosure`) still says
`_summary_for`'s op words (filed: 2307). Binding (Arch 11-06 13:23): a builder that reuses its handler's resolver binds what it named into the armed
Intent (`write_confirm_words.WRITE_ASK_BOUND_KEY`, tagged with the op), and the handler writes those values on the
confirmed turn, never a re-extraction (create_todo text; create_reminder text, label and instant; archive/restore/add
name; create_issue title and repo, unstripped again; update_issue number, repo and field values). Pins:
`test_write_ask_binding_2304.py`. Pins: `tests/unit/services/intent_service/test_write_confirm_words_2304.py`.

**A GitHub App connection: a write to a repository the App isn't on is answered in place of the confirm (#2379, Arch
2026-11-15 15:49).** On an App grant, `create_issue_write_ask`, `update_issue_write_ask` and
`build_close_reopen_confirmation` call `github_adapter.github_app_write_refusal_line(user, owner/name)` once the
repository is known and before anything is armed or bound. Not installed on that repository: the reply is
`GITHUB_APP_NOT_ON_REPOSITORY_WRITE_REPLY` (CXO's yes, 2026-11-16 16:08). Installed nowhere: the install
step's line. A failed installation read: the honest failure. If the check itself breaks (the credential resolver
raising), the four confirm builders say `GITHUB_APP_WRITE_CHECK_FAILED_REPLY` (CXO 2026-11-16 17:27) and arm nothing (Arch 2026-11-16 16:45: the write uses
the same resolver, so a confirm would be a yes to a write that can't succeed); the draft step goes ahead instead,
since a draft arms no write. Otherwise the confirm is offered as before. The close/reopen passthrough carries the
not-performed marker for these refusals, as create and update do (and, since #2399, `success=False`). The adapter's
`_verified_write` makes the same check as the choke point, so a write with no confirm (a comment, a create to the
default repository) is never fired either; it returns `refused` (not "never fired", which would send the router to the
native-token path) and the reply is the same line. The create draft step in `_handle_create_issue` makes the check
too, on the named repository or the default a write would use, before a draft is offered or armed (CXO 16:08: the
line replaces the draft offer entirely); with no App grant it reads nothing and drafts as before. The repo-scoped reads (branches, releases, one issue, the
close/reopen probe, the duplicate-title read) make the check before any client call. The installation read runs once
per HTTP request (`installation_read_scope`, opened by `web/middleware/installation_read_scope.py`) and is never held
across requests: the holder is closed on exit, so a task started inside the request reads again after it. The personal-token leg and classic grants make no installation read. Pins:
`tests/unit/services/mcp/consumer/test_github_adapter_repo_scoped_installed_2379.py`.

**#2399 said-instead replies record that nothing was performed (Arch 2026-11-24 07:10, decisions.log).** Three shared reply
paths answer `success=False` with the #2188 marker; no reply text changed. `IntentService._rail_write_ask_reply` keys on
`ask.armed`, never on the text: an armed question (add_project's name, complete's pick, link_repo's which-repository) stays
`success=True` with `requires_clarification` and no marker; an unarmed reply is `success=False` with the kind the builder
set (2379's App line: `DEGRADED`) or else `REFUSED_BEFORE_WRITE`. The close/reopen passthrough reads the kind each
`build_close_reopen_confirmation` leg sets on its own branch: not found `NOT_FOUND`, already closed/open the new
`ALREADY_IN_STATE`, the App refusal `DEGRADED`. `_unverified_write_result`'s `GitHubWriteRefused` branch is `success=False`
with `REFUSED_BEFORE_WRITE`. Each of the three paths also sets the said-instead flag beside the kind, only through the one setter
`not_performed.mark_said_instead(intent_data, kind)` (Arch 2026-11-25 07:19: a narrowing of the marker, never a second
marker; no other module names the key, pinned); an armed question sets neither. Readers that acted on `success` key on `was_said_instead` (the flag
plus a known kind) and treat a flagged reply as they treated `success=True`: `_apply_soft_offer` (the soft offer),
`_append_unanswered_half` (the "Want me to?"), and the Slack events path
(`SlackResponseHandler._process_through_orchestration`, which still sends it). Any other marked or failed result
(2188, 2280) behaves as before: no soft offer, no question, no Slack reply (one later exception: a turn stopped by the
spending limit, issue 2547, below). The flag rides `intent_data`, which the
chat route returns as `intent`; no page script reads that field. Pins: `tests/unit/services/intent_service/test_said_instead_not_performed_2399.py`.

**Issue 2547: the spending-limit lines are recorded on the result, and Slack shows them to the sender only (2026-12-19;
Arch 01MA8ETT3B8RA9XKQ9WJ6TBXR6, HOST 01MA8EZC1J1D8AWMJE5814F232, CXO 01MA8FA080QTT78PHA7CSP0HM0).**
`process_intent` puts a spending-limit line into a reply in three places: the refusal that escaped the turn (the line is the
whole reply), a turn that ended with no reply (`account_spend_words.give_no_reply_line`), and the tail that appends lines last
(`account_spend_words.append_lines_for_turn`). Each now records what it put there on `IntentProcessingResult.spend_lines`
(`spend_lines_whole` is True when the one line is the whole reply). `message`, the web reply and the stored turn are unchanged.
A handler that answers with a line the words module handed it whole (the file summary's refusal) is recorded by the tail from
`TurnSpend.said_line`. The recording code lives in `services/llm/account_spend_words.py`, not in the chat module (its line
ceiling).
The Slack events path (`SlackResponseHandler`) reads those fields and nothing else: it never recognises a line by its words.
Outside a direct message (channel id not starting `D`), `_send_slack_response` removes exactly the recorded suffix, posts the
rest in the channel and shows the lines to the sender with `chat.postEphemeral` (`_send_to_sender_only`, site
`slack.response.sender_only`, hidden from "what changed"). A line that is the whole reply posts nothing in the channel. A
recorded line found elsewhere in the text sends the whole reply to the sender only. Recorded lines not in the text at all: the
reply is posted as it is and nothing is sent privately. A failed sender-only send is logged and never falls back to the channel.
The split happens before the text is logged or buffered; the audit row holds the channel and the sender's Slack member id,
never the text. A direct message is unchanged. `_process_through_orchestration` now passes on one more unsuccessful result:
`error_type == "spend_limit"` with a recorded whole-reply line (before, that turn was dropped and the sender read nothing).
The precheck at Slack's entry marks its own line the same way. The Socket Mode runner binds no account, so no line arises there.
Pins: `tests/unit/services/integrations/slack/test_slack_spend_lines_sender_only_2547.py`, `test_slack_spend_precheck_2547.py`.

**Issue 2437: a degraded probe answers its line and arms no close/reopen confirm (Arch, decisions.log 2026-11-25 08:54 to 09:06; CXO's words).**
`probe_issue_connector` has a fourth status, `"degraded"`. Its third element is the `DegradationResponse` the probe already held, from one of four places:
- the resolver's degrade;
- the binding's degrade;
- the App check's degrade (`_app_repository_degrade`);
- `_degrade_for_exc` for a non-404 exception, which keeps 2029's stale mark and 2342's replaced-token check.

`"unknown"` now means only that GitHub served a degenerate or unparseable body.

On `"degraded"`, `build_close_reopen_confirmation` returns a passthrough with `github_adapter.close_reopen_degrade_line(degradation, verb)`. The intent data carries `NOT_PERFORMED_KEY: DEGRADED` and `repository`. The passthrough branch above adds the said-instead flag, and nothing is armed. The chooser picks by `detail`, then `reason`, and every return is an UPPER constant:
- App details: the App lines the 2379 write check already says.
- STALE_TOKEN: `GITHUB_CLOSE_STALE_REPLY` or `GITHUB_REOPEN_STALE_REPLY`.
- CONNECT_REQUIRED: `GITHUB_CLOSE_NOT_CONNECTED_REPLY` or `GITHUB_REOPEN_NOT_CONNECTED_REPLY`.
- NOT_CONFIGURED, UNREACHABLE, MISCONFIGURED, REPO_UNRESOLVED and RESOURCE_NOT_FOUND: `GITHUB_ISSUE_COULD_NOT_CHECK_REPLY`. It is never a not-found claim.

`"unknown"` and the gate's pre-probe fallbacks keep the generic confirm.

After a `yes`, `IntentService._github_gate_failed` returns the same stale constants for `close_issue` and `reopen_issue` (`_GATE_FAILED_STALE_BY_ACTION`). Every other action keeps its line built from its verb, byte for byte. Every reply from `_github_gate_failed` (nine actions) now carries `mark_not_performed(..., DEGRADED)` and no said-instead flag. Its text and `success=False` are unchanged, and the learning handler skips it.

Pins:
- `tests/unit/services/intent_service/test_close_reopen_degraded_2437.py`
- `tests/unit/services/intent_service/test_gate_failed_text_pinned_2437.py`

**Issue 2446: close and reopen answer the connection before asking the repository (Arch, on the issue, 2026-11-26).**
`build_close_reopen_confirmation` calls `GitHubMCPSpatialAdapter().resolve_credential(user)` right after the principal is known, before the repository slot-fill, the natural-name resolution, `get_user_write_target` and `_repository_first_offer`. A `DegradationResponse` is a passthrough and nothing is armed:
- CONNECT_REQUIRED: `GITHUB_CLOSE_NOT_CONNECTED_REPLY` or `GITHUB_REOPEN_NOT_CONNECTED_REPLY`, `NOT_PERFORMED_KEY: NOT_CONNECTED`.
- Any other degrade: `close_reopen_degrade_line(degradation, verb)`, `NOT_PERFORMED_KEY: DEGRADED`. No `repository` key, since none is resolved yet.

With a credential, the repository question, the 2379 App check and the probe run as before (the probe asks the resolver again). The handlers' own not-connected lines ("... and I can close its issues for you.") are unchanged and reached only when the gate passes through (no issue number, or no principal).

Pins: `tests/unit/services/intent_service/test_close_reopen_connection_first_2446.py`. Files that drive the gate as a connected account get a connected resolver from `_github_is_connected_for_the_close_reopen_gate_2446` in that directory's `conftest.py`.

**Issue 2448: when the close/reopen gate cannot check, it says so and arms nothing (Arch, on the issue and mail 01M8CXG89D, 2026-11-26).** The gate (`build_close_reopen_confirmation`) has five awaited reads. Each sits in its own `try`, and a read that raises returns a passthrough marked `DEGRADED` with nothing armed; the line is chosen by which read failed, never by matching on the exception. `resolve_credential` raising says `GITHUB_CONNECTION_COULD_NOT_CHECK_REPLY`. `get_user_write_target` raising (Piper's own record of the default repository) says `GITHUB_DEFAULT_REPOSITORY_COULD_NOT_LOOK_UP_REPLY`. `resolve_repo_name`, `github_app_write_refusal_line` and `probe_issue_connector` raising say `GITHUB_ISSUE_COULD_NOT_CHECK_REPLY`. The words are CXO's (mails 01M8CVRV9K, 01M8CX1FXS). The outer catch-all stays as a last resort and still arms the generic confirm, but no `await` can reach it (pinned by a test that reads the source). Unchanged, because they are answers and not exceptions: a repository name that resolved to nothing, a malformed repository string, an unparseable probe, and no principal on the intent (the last is issue 2450). Pins: `tests/unit/services/intent_service/test_close_reopen_could_not_check_2448.py`.

**#2301 a status ask that names one project shows that project's open todos, by code (2026-11-20, Arch's six conditions; floor change 2026-11-22, Arch 01M8270WE5, CXO's agreement).** No catalog, router, classifier or pre-classifier text changed. On the STATUS floor path (`_handle_floor_with_context`), when the action is `get_project_status`, `project_status_todos.status_todos_block` takes the project from the router's `project` arg through 2297's reader and lookup, never from the person's words. Exactly one match yields a block under CXO's header in the main list's render; anything else yields nothing and the reply is today's. The block is resolved BEFORE the floor is called and joined to the floor's message after it; the floor never receives the list. When the block is non-empty (a list, the no-open-todos line, or the couldn't-check line), the person's todo keys (`project_status_todos.FLOOR_TODO_KEYS`) are REMOVED from the floor's `domain_context` and its provenance map, so the floor has no todo to name above the block. Removed, not emptied: an empty list reads to the floor as a verified zero. Due reminders stay. A resolved #2197 milestone still returns first. Not yet done: the prompt line that stops the floor offering todos on these turns (part 2, measured on real replies). Pins: `tests/unit/services/intent_service/test_project_status_todos_2301.py`.

**#2413 "show me the todos in the Launch project" asks which project, then shows it (2026-11-22, Arch 01M82907VE and 01M82A8RX0, CXO 01M829VZ5X and 01M82AGXFK, PPM 01M82986YX).** No catalog, router, classifier or pre-classifier text changed. The legacy classifier's `list_project_todos` and `list_todos_by_project` land on one READ entry with `router_visible=False` (the #2132 (b) mechanism), so `derive_routing_grammar` skips it and `router_none_stands` leaves the landing standing. No model supplies a project on these turns, so `project_todos_read.run_list_project_todos_workflow` never reads a name from the person's words: it reads the person's active projects and arms CXO's which-project question with every one bound (five listed), or says there are none, or that the read failed; with no session or store it shows no question. The answer is taken at the pop seam (`handle_project_todos_pick_turn`, beside 2297's) by 2297's lookup over the bound names (exact, ignoring case, one trailing "project"); one match is re-checked by id under the principal and shown by 2301's render (`todo_handlers.project_status_todos`); two bound projects with one name get a numbered question; no match returns `None` and the message routes as new; a decline or bare yes goes to the generic seam (decline line, or the `clarify_project_todos_pick` landing re-asks). Nothing is written. Pins: `tests/unit/services/intent_service/test_project_todos_read_2413.py`, including the router's request and the classifier's request by sha256. It is the fourth router-hidden entry, by Arch's amendment of his own 11-08 cap (01M82F5PKR, decisions.log 2026-11-22 12:30): there is no fifth, and #2149 is the exit.

**2415/2416 on a status turn with nothing for the floor to say, the reply is all code (2026-11-23, Arch 01M84SB40Q and 01M84SMP0J, CXO 01M84S7E7T, PPM 01M84SKC86).** No catalog, router, classifier, floor-prompt or `unarmed_offer` text changed. On 2301's block path only (`project_status_todos.status_todos_for_project` returned a non-empty block for exactly one project, and no #2197 milestone line went first), `status_all_code.status_all_code_result` decides from state whether the floor runs; it reads neither the person's words nor the floor's. The switch is a key set: after `without_todo_keys`, every key left in the floor's context must be on `KEY_CLASSIFICATION.status_or_own_record` (the clock, GitHub's status flags and failed GitHub reads, the person's projects, priorities and organization). Any content key (a calendar meeting, a due reminder, blocked items, milestones, recent activity, issues, a session rider), or any key the classification does not know, keeps the floor running as today; three keys the high-priority gatherer emits even when empty count only with a value. A guard (`test_status_all_code_2415.py::TestTheKeyGuard`) parses `context_assembler.py` with `ast` and fails when a STATUS gatherer emits a literal key the classification lacks. B also needs one of three GitHub states, in order: could not check (`integrations_source_failed`), needs reconnecting, never connected (`github_connected` present and false). Then the floor is not called and no floor instrumentation is written: the reply is CXO's GitHub line for that state, a blank line, and the block as built (`intent_data["status_all_code"]` names the state, `floor_hit` is False). GitHub connected and healthy, no GitHub flags, a named milestone absent or tied, no project arg, no match, several matches: the floor's reply as before. Pins: `tests/unit/services/intent_service/test_status_all_code_2415.py`.

**2467: on that all-code reply the todos lead, and the GitHub line is true for the project (2026-12-04, CXO's words on the issue).** The reply is now the block, a blank line, then one GitHub line (it was the GitHub line first). When the one project has no repo linked, the line is `status_all_code.NO_REPO_LINE` ("{project} has no GitHub repo linked. To add one, say: link [owner/repo] to {project}.") whatever the GitHub state, so a project with no repo is never told that connecting GitHub is the step. The repo read (`project_status_todos.has_repo`, the project's rows in the repository link table) is made only when `all_code_kind` says the all-code reply will be said; a turn the floor answers makes no extra read. A failed repo read is unknown, and the GitHub state's own line is said. Nothing reads the person's words. Pins: `test_status_all_code_2415.py`.

**#2424 the router's `list_todos_query` uses its `project` arg (built 2026-11-23, Arch 01M84VG8MN; landed 2026-12-17 on router evidence, Arch 01MA29DFR6).** No catalog, router, classifier or pre-classifier text changed. The router can send "can you show me the tasks in the Launch project?" to `list_todos_query` with `project="Launch"`; before this the arg was dropped and the person saw every todo. `run_todo_query_workflow` (still the entry point of the one three-key entry, so the grammar and the Phase-0 scorer see what they saw) first calls `project_todos_read.list_todos_for_router_project`, which acts on `list_todos_query` only (not `list_completed_todos` or `next_todo_query`). It takes the project from the router's arg through 2297's `resolve` (the word-set guard, then the lookup), never from the person's words. Exactly one match: that project's open todos by 2413's `show_project_todos` (2301's render under `Open todos in {stored name}:`, or "{project} has no open todos.", or 2301's couldn't-check line). Several matches, none, or no projects: 2413's `ask_which_project` with the projects already read (the armed which-project question, answered at 2413's pop seam, or the no-projects line); a failed project read: 2413's could-not-check line. No arg, or one the guard refuses: `None`, and `_handle_execution_intent` runs exactly as before. Nothing is written. Pins: `tests/unit/services/intent_service/test_list_todos_project_arg_2424.py`; the 2297, 2301 and 2413 request pins are unchanged.

## Linking a repository: each missing half has an armed question (2026-12-05, issues 2526 and 2539)

`_handle_link_repo` needs an owner/name and an existing project. Each missing half now has a
question with a listener (`services/intent_service/link_repo_ask.py`), and nothing is written
before the bound `Link {repo} to {project}? (yes/no)` gets its yes.

- **Project named, repository missing** (2526): `arm_which_repository` asks `Which repository
  should I link to {project}? Say it as owner/name.` The answer is read with the handler's own
  parse.
- **Repository named, project missing** (2539): `arm_which_project` asks `Which project should I
  link {repo} to? Say its name.`, with the repository bound as typed. The answer is compared with
  the person's own project names (`find_link_project`); no meaning is read from it. Found: the
  bound yes/no. Not found: the not-found line, nothing armed. Arch first ruled a statement here
  and reversed it the same day: with nothing listening, a bare project name went to the floor,
  which on OpenAI said GitHub must be connected (2 of 3 locally).
- **Nowhere to arm** (no session or offer service): a statement, never a question
  (`NOT_SURE_STATEMENT`, or `LINK_REPO_NEEDS_PROJECT_LINE` for the missing project).
- Both kinds are handled at the pop seam in `services/intent/intent_service.py`, each has a READ
  landing that re-asks on a bare "yes" (`clarify_link_repo_repository`,
  `clarify_link_repo_project`), and each is in the release table.
- **Answer or new request** on the which-project turn is the shared armed-turn consult's call
  (`classify_armed_reply`, `answering_operations = {link_repo}`; Arch's 10-07 rule). RELEASE
  routes the turn normally (`show my projects` shows the projects). BIND and CONFIRM both look the
  name up among the person's own projects: the text as typed, or on a BIND the router's `project`
  or `name` arg when it read the turn as `link_repo`. CONFIRM looks up too because, measured
  locally on 2026-12-05, the stateless router on Anthropic answers `clarify` to every bare project
  name; the bound yes/no is the confirm (it shows the value; only yes writes).
- **A released turn carries the decision forward** (issue 2543, Arch 2026-12-05). On a RELEASE
  the which-project carrier returns the router's decision (`FORWARD_RELEASE_KEY`), the pop seam
  passes it to `consult_inversion_live(forwarded_decision=…)`, and the live consult uses it in
  place of a second router call. Only the popped-offer guard is skipped; the split guard, the
  snapshot guard, the live set, the threshold and every dispatch condition apply as to a fresh
  decision, and the consent and confirm gates downstream see the same Intent. Before this a
  released turn went to the legacy chain, where `show my projects` was measured taking three
  routes and, on OpenAI, being answered by the floor. Opt-in per carrier: the which-repository
  carrier does not use the consult and forwards nothing.
- **A name that is not a project** gets `I couldn't find a project called '…'. Which project
  should I link {repo} to? Say its name.`, re-armed for the same repository, for the first two
  misses; the third gets the whole not-found line, disarmed (Arch and CXO, 2026-12-05). One final
  full stop is dropped for the lookup's second try and from the quoted word; nothing else is.
- The which-repository carrier still has its older one-word release; converting it is a row on
  2539.
- **Aliases** of `link_repo`'s entry, each a legacy-classifier spelling: `link_repository`,
  `link_repository_to_project`, `link_repo_to_project`, `link_github_repo` (2539). The corpus row
  `link pipermorgan/piper-test` measures the router's own miss on that sentence.

## A to-do list line is one title and one due date, in the person's day (2026-12-24, issue 2794)

Arch's rulings (mails 01MAMP7NZ2, 01MAMRQ2AT, 01MAMSH1CX, 01MAMTQ8XW, 01MAMY9PF8); CXO's words
(01MAMPKA3Q, 01MAMTR5S9, 01MAMYHAPA).

- **One grouping everywhere.** `todo_consciousness.group_todo_lines` keys a line by title, done
  state and `due_day` (the due date as the line shows it, in the person's zone). The list, every
  pick, the recorded binding and the project page's rows all call it. A surface that renders the
  grouping shows the date (`due_tag`), so no two rendered lines are equal.
- **The person's day is per turn.** `PersonDayTodoService` (`services/intent_service/
  person_day_todos.py`) wraps the to-do service in the intent layer: a turn's first `list_todos`
  resolves the person's today and zone once and holds them in a `ContextVar`
  (`todo_consciousness.set_turn_day`); `IntentService.process_intent` carries `@resets_turn_day`,
  which clears it at the top and in a `finally`. A dated row read with no day set uses UTC and logs
  `todo_list_turn_day_unset` with the code site only. An enforcement census
  (`TestIntentLayerLoadsTodosThroughThePersonDayWrapper2794`) fails on a `TodoManagementService()`
  built in `services/intent_service/` outside the wrapper.
- **A number binds recorded ids.** An answer to a shown list or pick reads the line's recorded ids
  (`_shown_lines`); it never regroups, so the grouping of the answering turn cannot move a number.
- **What retired:** issue 2735's form 2 (a pick over one line's mixed-date copies), and issue
  2743's two forms over a line's mixed-date copies (one overdue copy among them; overdue copies on
  different days). The same title overdue on two days is two lines, and "the overdue one" takes
  issue 2729's pick over lines. 2735's forms 1 and 3 stand. Issue 2807 removed the code paths
  (`overdue_copy_narrowing._arm_copy_pick` and the `pick_due_words` record key it wrote, the
  date words `grouped_confirm_ordinal` added for a group whose copies differ, and the two forms
  in `todo_line_pick._overdue_answer`).
- **A recorded line whose copies no longer fall on one due day** (issue 2807, Arch's ruling on
  the issue and mail 01MASEACB6TXX00FPWRYP1TYHV). Nothing edits a to-do's due date, so the one
  case found is a change of the person's zone between the list and the answer. It gets the
  list-changed reply (`LIST_CHANGED_OPENING`, the list as it stands, a pick armed over it) and
  nothing is written. `line_day_check.copies_share_one_day` is the check, with `due_day_of` in
  the zone `answer_day` gives, as the grouping reads it. When the person said "reminder", `answer_day` gives no zone, and the check reads the turn's zone (`line_day_check.zone_in_force`), which is what the to-do list grouped the line in; the reminders list is one row a line. It runs at the three places that used
  to branch on a line's days: `narrow_overdue_copies`, `todo_line_pick._overdue_answer` and the
  ordinal on a grouped delete confirm. No day is recorded with a line, so a zone change that
  moves every copy of a line to the same new day keeps the line. The three places that rebuild
  shown lines from the recorded ids (`_shown_lines`, `_shown_line_numbering`, `_ordinal_pool`)
  are not checked: they bind and write by id.
- **Stored date words are not repeated** (issue 2807, CXO's condition, mail
  01MASE8X0V35HA8X0P9F5P2TCT). The one-or-all question's `line_tag` is computed again on its
  answer turn (`todo_line_pick._with_fresh_line_tag`). A grouped delete confirm whose stored
  `line_due` is no longer the line's day is not said again on a past-size ordinal: the
  list-changed reply instead (`grouped_confirm_ordinal._stored_line_due_still_true`).
- **A number, with a reminder due, reads every open to-do** (issue 2867; CXO's rule, mail
  01MAW1V761CZDYVQ0P6RC6E481). `TodoIntentHandlers._name_pools` chooses the rows a router-named
  complete, delete or clear ask reads, and it gave the due reminders to every ask that was not a
  name. So `complete 2` with no list shown listed one due reminder under "Here are your to-dos",
  a number on a shown list missed any line that was not due, and a delete range dropped such a
  line without a word. Now the due reminders are the pool only when a reminder is due and the
  ask says `all` (CXO 2026-10-06) or names nothing (the clear ask's own list). A position, a
  range or a name reads every open to-do (`_reads_the_due_reminders`). Complete, delete and
  clear still read the one function. Pinned in `test_number_reads_every_open_todo_2867.py`.
- **The clear ask that names nothing says "due reminders"** (issue 2872; CXO's words, mail
  01MAWAQY6V8YCEDEWSEX6DWR1N). With a reminder due, a `clear` naming nothing lists the due
  reminders, and its opening is `clear_todos.DUE_REMINDERS_OPENING` ("Here are your due
  reminders:"); the standing no-list opening said "your reminders" over a list that left the
  upcoming ones out. The list is unchanged. A numbered ask (`clear 2`) lists every reminder under
  the standing opening, and a to-do ask keeps issue 2768's. Chosen in
  `clear_todos._no_targets_opening`. Pinned in `test_due_reminders_heading_2872.py`.
- **A fresh "complete the overdue one" describes a row, never a title** (issue 2864 change A;
  Arch's ruling, mail 01MATWJBW0AD6ECNGKARFNFRZG; CXO's words, mail 01MATWFYA3KA9VKA82E7ZDBXG6).
  With no pick armed the words used to be read as the name `overdue one` and matched a title
  holding "one". `overdue_reference.asks_for_overdue_row` applies the pick's own test
  (`reminder_clear._asks_for_overdue`, no new pattern) to the whole message and to the router's
  one `name:` target; a complete that passes is never name-matched. It is called on the three
  complete roads: the router's targets (`handle_complete_todo_targets`), the classifier's handler
  (`handle_complete_todo`) and the floor's ask (`floor_write_ask.complete_todo_write_ask`).
  `overdue_lines` counts the list's own lines whose due day is before the person's today
  (`due_day`, `group_todo_lines`, the day from `reminder_clear.answer_day`). None: `None of your
  to-dos is overdue.` Exactly one row: the one-item confirm bound by id (the 2506 and 2854
  record). Several: the armed no-list pick over the overdue lines only, opened with the count.
  A re-entry that carries bound ids (a confirm's yes, a clear ask's set) is not read this way.
  Pinned in `test_overdue_reference_2864.py`.
- **The fresh overdue ask also reads a completion tail and a bare router name** (issue 2870;
  Arch, mail 01MAWAGGXGXSAFN5NX2K5BD8H1, option 2). "mark the overdue one as done" asked about a
  to-do titled "file the overdue report". On the fresh ask only
  (`overdue_reference.asks_for_overdue_row`), the message is read once more with one closing tail
  removed, from a closed tuple of literal endings (`COMPLETION_TAILS`: "as done", "as complete",
  "as completed", "as finished", "done"), and the router's one name once more with "the" in front
  when it starts with "overdue" and holds no article. `reminder_clear._asks_for_overdue` still
  decides and is unchanged, so no armed pick's answer moves: said to an armed delete pick, the
  phrasing is still not an answer. "complete the overdue report" and "mark file the overdue report
  as done" stay names. Pinned in `test_overdue_ask_tail_2870.py`.
- **"The overdue one" on a line with none overdue offers the overdue line** (issue 2808; Arch's
  mechanics, mail 01MASFVHSX6KZ5M3B8CDYP15WS; CXO's words, mail 01MASG22QS9JRPX046JTAMFVQM).
  Complete only. In `todo_line_pick._overdue_answer`, when no copy of the asked line is overdue,
  the line has a tag (another line shares its title) and exactly one other open line of the title
  is overdue, `overdue_line_offer` asks a yes/no after 2794's sentence and records that line's
  open ids (kind `todo_overdue_line_offer`, answered through
  `grouped_confirm_ordinal.handle_group_answer_turn`). Yes on a one-copy offer completes that id;
  yes on a several-copy offer arms the one-or-all question over those ids and completes nothing.
  The yes is checked as 2807 checks a line (a copy closed since, or copies no longer on one day:
  the list-changed reply). No re-arms the first line's recorded one-or-all question. Neither is
  asked once more, then closed in code with the existing release line. No date word or line
  number is stored: both are worked out on the turn that says them, and the line is named by
  number only while the last numbered list shown still holds it (`shown_line_number`).
  After the offer's yes, the one-or-all question names the line in the list's own words
  (`overdue, was due Mon, Dec 21`; `todo_line_pick.listed_line_tag`, CXO's mail
  01MASQG8KHEE7XQ5CZCX43DPZG) and its record carries `line_tag_as_listed`, so a later turn says
  the same words. This is for the offer's path only: `shared_title_line_tag` still gives the date
  and never the word "overdue" (2794), on the lone-ordinal complete and the delete questions. The
  "no" reply arms the question it says (`_decline` stores that sentence, issue 1665's rule).
- **Words that depend on a shared title** (`todo_handlers.shared_title_due`,
  `shared_title_one_row_due`, `shared_title_line_tag`, `delete_todo_pick.same_title_tail`): a
  confirm and its decline say the line's date, the result after a delete counts the title, a pick
  whose lines all have one title offers the number only, and the one-or-all question names its
  line (`"review prs" (no due date) is on your list 2 times. …`). "The overdue one" on a named
  line with no overdue copy says so of that line (`todo_line_pick.none_overdue_on_named_line`),
  never of the title. An answer never binds a row outside the line the question offered (Arch).
- **One year rule** (`reminder_copy.due_short`): a to-do date a person reads has no year in the
  person's current year and the year otherwise.

Regression: `tests/unit/services/consciousness/test_todo_list_due_dates_2794.py`,
`tests/unit/services/intent_service/test_person_day_todos_2794.py`,
`tests/unit/services/intent_service/test_pick_lines_and_shared_titles_2794.py`, the rebuilt
`test_overdue_copy_*_2735.py` and `test_named_complete_overdue_2743.py` files,
`tests/unit/web/api/routes/test_project_todos_route_2455.py`.

## A person's own text is escaped where a reply is written (2026-12-28, issues 2885 and 2886)

The chat page renders a reply as Markdown, so a title such as `*urgent* call` or
`see [notes](https://x.test)` would show as emphasis or a link. Arch's rule (decisions.log,
2026-12-28): the text is escaped **at the line that writes the reply**, with
`reminder_copy.markdown_literal`, and never where it is stored, compared or matched.

- **Covered:** the list helper `reminder_copy.listed` (2885); the sentence form
  (`todo_handlers._title_phrase`, so the complete and clear confirms and the leaving
  line); the numbered lists (`reminder_copy.no_list_reply`, which also builds the clear
  path's pick list; `delete_cap.capped_delete_reply`; two lists in `reminder_clear`).
- **Not yet covered:** every other reply that puts a value between quotation marks. They
  are counted by `scripts/check_unescaped_quoted_values.py`, a syntax-tree census over
  `services/` and `web/` (double and single quotation marks; a single-quoted value in
  an argument to a logger call is left out, issue 2894), and frozen as
  `unescaped_quoted_values` in
  `scripts/ratchet_ceilings.json`. The count may only fall; a new unescaped quoted value
  fails `tests/test_completion_ratchets.py`. Values that are not a person's text in a
  Markdown reply (a model prompt, a metric line, a header, HTML, code's own example
  phrasings) are in the script's allow-list, each with its reason. Issues 2894 (the
  person's own text) and 2893 (GitHub and calendar titles) lower the count.
- **Templates and stored summaries (2026-12-29, issue 2894; Arch, mail
  01MAZVHE2BKC88P8RG1CVPN78T).** Two kinds of site are escaped somewhere the walk
  cannot see, and the script checks each itself before leaving it off the count:
  - a worded constant (`'Delete the {noun} "{title}"?'`) is escaped where it is
    filled. `ESCAPED_AT_FORMAT` names each such constant and the files that fill it; it
    leaves the count only while every `.format` call on it, in any file, passes each
    quoted field as `markdown_literal(...)` and nothing else reads the constant
    (`tests/unit/services/intent_service/test_template_format_calls_2894.py`). A
    template handed to another function and filled there is in `ESCAPED_BY_PARAMETER`.
  - a confirm's summary ("delete the to-do "x"") is stored raw, because the router
    reads it as plain text, and is escaped whole at each line that echoes it into a
    reply: the decline sentence, the close and reopen question, the "Heads up" line.
    The builders are allow-listed as `STORED_SUMMARY`;
    `tests/unit/services/intent_service/test_summary_echo_2894.py` pins that every echo
    goes through `markdown_literal` and that code's own words in a summary hold no
    `_`, `*`, `[` or backtick, so the escape changes only the person's text.
- **GitHub and calendar titles (2026-12-29, issue 2893).** A title that comes from
  GitHub or the calendar is escaped the same way where a reply quotes it (the
  duplicate-issue question, the created-issue line, the meeting note, the list header's
  milestone and label, the first-contact list, document and project names in the
  not-found lines). The same titles also reach the model through the floor's context
  block (`conversational_floor._format_domain_context`); that is a prompt, so it is
  not escaped, and its sites are on the census allow-list as prompt text
  (`tests/unit/services/intent_service/test_outside_titles_2893.py` pins both).
- **List items (2026-12-29, issue 2894; Arch, mail 01MB16D5Z5V8AJM1KJP9PEKC95).** A
  title written as a list item has no quotation marks (`f"{n}. {title}"`,
  `f"- {name}"`), so the count above cannot see it; Web found the to-do list reply
  doing so on beta. The same script walks that shape too (`--count-list-items`:
  numbered and bulleted lines, behind spacing and Markdown markers) under its own
  key, `unescaped_list_item_values`, which may only fall. Its allow-list
  (`NOT_A_PERSONS_LIST_ITEM`) starts empty. Escaped so far: the to-do list reply,
  the three not-found lists and three filename lists. A stored list is read back by
  row ids (`floor_shown_list.build_shown_list_view`), never by parsing the reply, so
  no reader needed `plain_text` for this.
- **A name bare inside a sentence (2026-12-29, issue 2894; Arch, mail
  01MB1D58Z0EVW292XH96129YKE).** `f"Welcome back, {project.name}!"` has no quotation
  marks and no list marker, and no shape separates a person's text from code's values
  there. The script's third walk (`--count-bare-names`) keys on the value's name: a
  bare name or attribute called `title`, `name`, `project_name` and the rest of
  `PERSON_NAMED`, not already counted by the other two walks. Its key is
  `bare_person_named_values`; its allow-list (`NOT_A_PERSONS_BARE_NAME`) starts
  empty. It is a proxy: it misses a person's text held under another name, and it
  counts code's values that share one (a repository in a URL, a search query). The
  reply builders inside it are found by reading, escaped, and pinned by behaviour
  (`tests/unit/services/intent_service/test_bare_names_2894.py`).
- **Slack:** `services/integrations/slack/mrkdwn.py` is the one seam for Slack text. It
  writes each escaped character back as typed, since Slack has no backslash escape.
  Known limit, ruled by Arch, CXO, PPM and HOST: a title wrapped in paired `*`, `_`, `~`
  or backticks is formatted by Slack. The converter is run once per message; it is not
  idempotent.
- `markdown_literal` joins runs of whitespace into one space, as the page would show
  them. The stored title is untouched.
- **Readers (2026-12-28, issue 2896; Arch, mail 01MAZWGE7AMCDXYRYT0ZBT3P1S).** The
  escape is in the reply's text, and the reply is stored that way because the chat page
  renders the stored turn. Every reader that does not render Markdown takes the escapes
  off first with `reminder_copy.plain_text`: the shared history builder
  (`conversation_context.build_recent_history`, so the floor's and the slot extractor's
  prompts), the router's view of a pending question (`snapshot_assembly.py`), the
  dropped-confirm title recovery (`dropped_confirm.note_from_ask`), a saved reply
  (`web/api/routes/artifacts.py`) and the document prompts. Slack's slash commands go
  through the converter like every other Slack path. `plain_text` resolves backslash
  escapes as a Markdown renderer does, outside code spans and fenced blocks; it is not
  a Markdown-to-text converter. A census in
  `tests/unit/services/intent_service/test_plain_readers_2896.py` lists every read of
  a stored reply or stored question under `services/` and `web/`; a new read fails
  there until it says which form it wants.

## Pointers

- Probe report + recalibration trace: `dev/2026/07/08/routing-probe-1283-run1.md`
- Dispatch-site ratchet (the no-new-elif rule): `tests/test_architecture_enforcement.py::TestPreFloorDispatchSiteRatchet` + CLAUDE.md §"Intent dispatch"
- Message write ratchet (one setter for `original_message`, #1459): `tests/test_architecture_enforcement.py::TestOriginalMessageWriteRatchet1459`
- Migration roadmap off the legacy chains: `docs/internal/architecture/current/pre-floor-handler-migration-roadmap-1124.md`
- **ADR-080** (2026-10-06): the meaning / resolution / permission division and its five-question review checklist: `docs/internal/architecture/adrs/adr-080-llm-decides-meaning-code-decides-permission.md`; epic-0 standing rules: `dev/2026/09/25/inversion-epic0-remaining-scope-2026-09-25.md` §"Deletion and rail procedure"
