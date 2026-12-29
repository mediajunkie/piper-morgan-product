"""Document handlers for chat (issue 2580, step 2).

Moved out of ``services/intent/intent_service.py`` without a change to any body: each function here
was an ``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.
"""

from __future__ import annotations

import string
from typing import TYPE_CHECKING, Any, Dict, Optional

from services.consciousness.search_consciousness import (
    format_no_results_conscious,
    format_search_error_conscious,
    format_search_results_conscious,
)
from services.domain.models import Intent
from services.intent.intent_service import (
    _MAX_DOCUMENT_TITLE_CHARS,
    _MAX_DOCUMENT_TITLE_WORDS,
    _NOT_A_DOCUMENT_NAME_WORDS,
    IntentProcessingResult,
)
from services.intent_service.chat_helpers import (
    _clarification_truncation_tail,
    _principal_from_intent,
)
from services.intent_service.conversation_context import build_recent_history
from services.intent_service.reminder_copy import markdown_literal

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


def _router_document_title(intent) -> Optional[str]:
    """#2132: the live router's ``title`` arg for a document op, or None.

    Read from ``context["inversion_args"]`` (namespaced router args, consumed
    the #1943/#1976/#2069 way: the router decides meaning, the handler only
    checks the value). Guards, in the add_project ``name`` precedent's order:
    a non-empty string; every word of it occurs in the user's message
    (``user_said_every_word``, the #1976 honesty guard, so an LLM-written arg
    never searches for words the user did not say); bounded length; and not
    made only of words that name no document (``this document``, ``it``).
    """
    args = (intent.context or {}).get("inversion_args")
    if not isinstance(args, dict):
        return None
    raw = args.get("title")
    if not isinstance(raw, str) or not raw.strip():
        return None
    if len(raw) > _MAX_DOCUMENT_TITLE_CHARS:
        return None
    from services.onboarding.portfolio_service import user_said_every_word

    message = getattr(intent, "original_message", None) or (intent.context or {}).get(
        "original_message"
    )
    title = user_said_every_word(raw, message)
    if title is None or len(title.split()) > _MAX_DOCUMENT_TITLE_WORDS:
        return None
    words = {w.strip(string.punctuation).lower() for w in title.split()}
    words.discard("")
    if not words or words <= _NOT_A_DOCUMENT_NAME_WORDS:
        return None
    return title


async def handle_search_documents_notion(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: str
) -> IntentProcessingResult:
    """
    Handle document search via Notion integration.

    Issue #516: Canonical Query #20 - "Search for X in our documents"
    Uses NotionIntegrationRouter.search_notion() to search workspace.

    Args:
        intent: The classified intent with search query in context
        workflow_id: Current workflow ID
        session_id: User session ID

    Returns:
        IntentProcessingResult with search results or graceful fallback
    """
    svc.logger.info(f"Processing document search via Notion: {intent.action}")

    try:
        # Import NotionIntegrationRouter
        from services.integrations.notion.notion_integration_router import (
            NotionIntegrationRouter,
        )

        # Initialize router
        notion_router = NotionIntegrationRouter()

        # #1383: gate on the REQUESTING USER's config (UI-saved key included),
        # not the global no-user check that #781 documents as always-False
        # until a user context exists. Same shape as the GitHub #1220 fix.
        _user_id = _principal_from_intent(intent)
        # Issue 2517 (Arch, 2026-12-04): the offered set comes first. On a host that
        # does not offer Notion (beta), a key saved before the connector was hidden
        # is not read: the reply is the not-connected line, whatever is stored.
        from services.integrations.integration_status_service import connector_offered

        if not connector_offered("notion") or not await notion_router.ais_available(
            _user_id
        ):  # #2238: the one read path
            return IntentProcessingResult(
                success=True,
                # #2122 (CXO's words, 2026-10-20): no env var, no workspace promise;
                # chat cannot search uploads either, so say both and offer the paste.
                message=(
                    "I can't search your documents from chat yet, and I can't read your "
                    "Notion pages in chat yet. If you paste the text here, I can work with it."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Extract search query from intent context
        search_query = intent.context.get("search_query") or intent.context.get(
            "original_message", ""
        )

        # Connect and search
        await notion_router.connect_for_user(_user_id)
        results = await notion_router.search_notion(
            query=search_query,
            filter_type="page",  # Search pages (documents)
            page_size=10,
        )

        # Format results
        if not results:
            return IntentProcessingResult(
                success=True,
                message=format_no_results_conscious(search_query, notion_only=True),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "search_query": search_query,
                    "result_count": 0,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )

        # Build response with result summaries
        result_summaries = []
        for item in results[:5]:  # Top 5 results
            title = "Untitled"
            if "properties" in item:
                title_prop = item["properties"].get("title", {})
                if "title" in title_prop and len(title_prop["title"]) > 0:
                    title = title_prop["title"][0].get("text", {}).get("content", "Untitled")
                elif "Name" in item["properties"]:
                    name_prop = item["properties"]["Name"]
                    if "title" in name_prop and len(name_prop["title"]) > 0:
                        title = name_prop["title"][0].get("text", {}).get("content", "Untitled")

            result_summaries.append(
                {
                    "title": title,
                    "id": item.get("id", ""),
                    "url": item.get("url", ""),
                    "last_edited": item.get("last_edited_time", ""),
                }
            )

        # Format message with consciousness wrapper (Issue #634)
        return IntentProcessingResult(
            success=True,
            message=format_search_results_conscious(
                search_query, result_summaries, "your Notion workspace", notion_only=True
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "search_query": search_query,
                "result_count": len(results),
                "results": result_summaries,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Notion document search error: {e}")
        return IntentProcessingResult(
            success=False,
            message=format_search_error_conscious(str(e)),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
            },
            workflow_id=workflow_id,
            error=str(e),
            error_type="NotionSearchError",
        )


async def handle_analyze_document_notion(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: str
) -> IntentProcessingResult:
    """
    Handle document analysis via Notion integration.

    Issue #515: Canonical Query #17 - "Analyze this document"
    Uses NotionIntegrationRouter to fetch and analyze Notion page content.

    Args:
        intent: The classified intent with document reference in context
        workflow_id: Current workflow ID
        session_id: User session ID

    Returns:
        IntentProcessingResult with analysis or graceful fallback
    """
    svc.logger.info(f"Processing document analysis via Notion: {intent.action}")

    try:
        # #2132 (Arch 15:05, step 1 of the referent order): a file of the
        # user's that this turn binds comes before any Notion step. Binding
        # is the summarize rail's FileResolver under its own contract (Arch
        # 18:28, no extra cutoff): a filename named in the message, "the
        # file I uploaded" with one file, or, for an unnamed "this
        # document", the resolver's recency pick, which the reply names
        # (Arch 10-23 validation: the pick binds; an unnamed ask does not
        # fall through). A Notion title only wins once the router's title
        # arg is asked for (the screened step-2 change).
        held_result = await svc._analyze_bound_held_file(intent, workflow_id)
        if held_result is not None:
            return held_result

        # Import NotionIntegrationRouter
        from services.integrations.notion.notion_integration_router import (
            NotionIntegrationRouter,
        )

        # Initialize router
        notion_router = NotionIntegrationRouter()

        # #1383: gate on the REQUESTING USER's config (UI-saved key included),
        # not the global no-user check that #781 documents as always-False
        # until a user context exists. Same shape as the GitHub #1220 fix.
        _user_id = _principal_from_intent(intent)
        if not await notion_router.ais_available(_user_id):  # #2238: the one read path
            return IntentProcessingResult(
                success=True,
                # #2138 (CXO and Arch, 2026-10-22, served fc183c41bc): this branch
                # runs only after no held file bound, so "I can't analyze your
                # documents from chat yet" is false (step 1 can), and naming Notion
                # to an account without it is a second false claim. Arch's 18:4x
                # ruling, step 3: no Notion named, no can't-analyze claim.
                message=(
                    "I don't see that document among the ones you've uploaded. "
                    "Paste the text here and I'll work with it."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Extract document reference from intent context
        document_id = intent.context.get("document_id") or intent.context.get("page_id")
        # #2132 (Lead, served alpha fc183c41bc: "Analyze the document called
        # PRD Writing Guidelines" got the no-title line): nothing sets
        # document_title on a served turn; the live router's extracted
        # ``title`` arg (context["inversion_args"], the #1943/#2069 family)
        # is the title, honesty-guarded. The classifier slots stay the
        # fallback.
        document_title = (
            _router_document_title(intent)
            or intent.context.get("document_title")
            or intent.context.get("filename")
        )

        # #2132 (Arch 15:05, CXO 15:25): a deictic ask ("analyze this
        # document") resolves only to a BOUND referent. Searching Notion with
        # the whole message and presenting the top hit as "the document"
        # claims a referent the product guessed. Search only for a title the
        # classifier extracted, and name the page read; with no title, say so.
        if not document_id and not document_title:
            return IntentProcessingResult(
                success=True,
                # #2138 (CXO 18:5x): names only what was checked (uploads and
                # Notion), as an imperative; replaces "in this chat", which stopped
                # being exact once chat turns were shown to reach uploads.
                message=(
                    "I couldn't tell which document you mean. Name a document you've uploaded "
                    "or a Notion page, or paste the text here and I'll work with it."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,
            )

        if not document_id:
            search_query = str(document_title)
            await notion_router.connect_for_user(_user_id)
            results = await notion_router.search_notion(query=search_query, page_size=1)

            if results:
                document_id = results[0].get("id")
                # Extract title from search result
                if "properties" in results[0]:
                    title_prop = results[0]["properties"].get("title", {})
                    if "title" in title_prop and len(title_prop["title"]) > 0:
                        document_title = (
                            title_prop["title"][0].get("text", {}).get("content", "Untitled")
                        )
            else:
                return IntentProcessingResult(
                    success=True,
                    message=(
                        "I couldn't find a specific document to analyze. Please specify which "
                        "document you'd like me to analyze, or try searching with 'search for X "
                        "in documents' first."
                    ),
                    intent_data={
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=True,
                    clarification_type="document_selection",
                )

        # Fetch document content
        await notion_router.connect_for_user(_user_id)
        page_data = await notion_router.get_page(document_id)
        blocks = await notion_router.get_page_blocks(document_id)

        if not page_data:
            return IntentProcessingResult(
                success=False,
                message=f"Unable to retrieve document '{markdown_literal(str(document_title or document_id))}'",
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                error="Document not found",
                error_type="NotionDocumentError",
            )

        # Extract text content from blocks
        text_content = []
        for block in blocks:
            block_type = block.get("type", "")
            if block_type in [
                "paragraph",
                "heading_1",
                "heading_2",
                "heading_3",
                "bulleted_list_item",
                "numbered_list_item",
            ]:
                rich_text = block.get(block_type, {}).get("rich_text", [])
                for text_obj in rich_text:
                    text_content.append(text_obj.get("plain_text", ""))

        full_content = "\n".join(text_content)

        # Simple analysis summary
        word_count = len(full_content.split())
        char_count = len(full_content)
        paragraph_count = len([p for p in text_content if p.strip()])

        # Build analysis response
        title = page_data.get("title", document_title or "Untitled")
        last_edited = page_data.get("last_edited_time", "Unknown")

        # #2132: name the page that was read, so the user can see what
        # "this document" resolved to.
        message = f"""I read '{markdown_literal(title)}' in Notion.

**Document Analysis: {markdown_literal(title)}**

**Overview:**
- Word count: {word_count:,}
- Character count: {char_count:,}
- Sections: {paragraph_count}
- Last edited: {last_edited}

**Content Preview:**
{full_content[:500]}{'...' if len(full_content) > 500 else ''}

**URL:** {page_data.get('url', 'N/A')}
"""

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "document_id": document_id,
                "document_title": title,
                "word_count": word_count,
                "paragraph_count": paragraph_count,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Notion document analysis error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="analyzing that document",
            error_type="NotionAnalysisError",
        )


async def _analyze_bound_held_file(
    svc: "IntentService", intent: Intent, workflow_id: str
) -> Optional[IntentProcessingResult]:
    """#2132 step 1: analyze the user's file this turn names, else None.

    Resolution is the SAME FileResolver the summarize rail uses
    (``document_handlers.resolve_held_files``): a stored filename named in
    the message, or "the file I uploaded" with exactly one file. It runs
    before every Notion step, the availability check included (Web, alpha
    fc183c41bc: "Analyze launch-notes-2131.txt" after an upload got the
    Notion-not-connected line). A Notion page id (``document_id`` /
    ``page_id``) means the turn bound a Notion page, so no file is looked
    up. Several files bearing the named name → listed, none picked.
    """
    ctx = intent.context or {}
    if ctx.get("document_id") or ctx.get("page_id"):
        return None
    user_id = _principal_from_intent(intent)
    message = getattr(intent, "original_message", None) or ctx.get("original_message") or ""
    if not user_id or not message:
        return None

    from services.intent_service.document_handlers import (
        handle_analyze_document,
        resolve_held_files,
    )

    bound = await resolve_held_files(message, user_id, "analyze_document")
    if not bound:
        return None

    intent_data = {
        "category": intent.category.value,
        "action": intent.action,
        "confidence": intent.confidence,
    }
    if len(bound) > 1:
        listing = "\n".join(f"- {markdown_literal(f['filename'])}" for f in bound)
        return IntentProcessingResult(
            success=True,
            # Stated, not asked (the #1730 rule: an ask arms the #846
            # store or isn't made); the user answers with the exact name.
            message=(
                "You've uploaded a few documents and I'm not sure which one you mean:\n"
                f"{listing}\nTell me the exact name, or paste the text here."
            ),
            intent_data={**intent_data, "candidates": [f["filename"] for f in bound]},
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    held = bound[0]
    # Issue 2541 (Arch 2026-12-05, ADR-085 section 2 extended): one file of the
    # person's is bound, so ask one small question of the model: does this turn
    # want a fact from the file, or the file as a whole? Only "fact" changes
    # anything; "whole", a failure or an unreadable reply render the analysis below.
    from services.intent_service.document_mode_resolve import resolve_document_mode

    mode = await resolve_document_mode(
        message,
        llm_service=svc._document_mode_llm(),
        user_id=str(user_id),
    )
    if mode.is_fact:
        return await svc._answer_question_about_held_file(
            intent, workflow_id, held, message, str(user_id)
        )
    try:
        analysis = await handle_analyze_document(held["file_id"], user_id)
    except FileNotFoundError:
        return IntentProcessingResult(
            success=False,
            message=(
                f"I found '{markdown_literal(held['filename'] or '') or 'that document'}' in your documents but couldn't "
                "read its content. It may have been removed. Try uploading it again."
            ),
            intent_data={**intent_data, "file_id": held["file_id"]},
            workflow_id=workflow_id,
            error="Held file content missing",
            error_type="DocumentNotFound",
        )

    if analysis.get("refusal"):
        # Issue 2443: the file was not read. Its one sentence, and nothing that
        # says "I read" it.
        return IntentProcessingResult(
            success=False,
            message=analysis["summary"],
            intent_data={**intent_data, "file_id": held["file_id"]},
            workflow_id=workflow_id,
            error="Document not readable",
            error_type="DocumentNotReadable",
        )

    from services.intent_service.document_handlers import findings_not_already_in

    parts = [f"I read '{markdown_literal(analysis['filename'])}' from your documents."]
    if analysis.get("coverage"):
        parts.append(analysis["coverage"])  # issue 2444: said before the summary
    if analysis.get("summary"):
        parts.append(f"**Summary:**\n{analysis['summary']}")
    # Issue 2444: the summary's own markdown already lists its key findings.
    findings = findings_not_already_in(
        analysis.get("summary") or "", analysis.get("key_findings") or []
    )
    if findings:
        parts.append("**Key findings:**\n" + "\n".join(f"- {k}" for k in findings))
    recommendations = analysis.get("recommendations") or []
    if recommendations:
        parts.append("\n".join(f"- {r}" for r in recommendations))
    return IntentProcessingResult(
        success=True,
        message="\n\n".join(parts),
        intent_data={
            **intent_data,
            "file_id": analysis["file_id"],
            "filename": analysis["filename"],
        },
        workflow_id=workflow_id,
        requires_clarification=False,
    )


def _document_mode_llm(svc: "IntentService") -> Any:
    """The model client for the op-local mode call: the classifier's injected client
    (the one the router consult uses), or None, which means "whole"."""
    return getattr(svc.intent_classifier, "_llm", None)


async def _answer_question_about_held_file(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    held: Dict[str, Any],
    message: str,
    user_id: str,
) -> IntentProcessingResult:
    """Issue 2541: answer a fact question from the one file the analyze turn bound.

    Served on beta 2026-12-05, "how many bags did section 2 collect in
    harbor-report.pdf?" reached ``analyze_document`` and got the file's whole
    summary. Now, when the op-local mode call says ``fact``, the person's whole
    message goes to ``handle_question_document`` unchanged (no extraction: the model
    reads the question with the file), and the reply's first line is written by code
    (CXO's shape). The file was resolved by the owner-scoped resolver, and the
    handler fetches it owner-scoped again.
    """
    from services.analysis.document_analyzer import UnsupportedDocumentTypeError
    from services.intent_service.document_handlers import (
        QUESTION_UNFINISHED_LINE,
        QuestionReplyUnreadable,
        handle_question_document,
        question_reply,
    )

    intent_data = {
        "category": intent.category.value,
        "action": intent.action,
        "confidence": intent.confidence,
        "mode": "fact",
    }

    def _said(text: str, *, success: bool = True, **extra: Any) -> IntentProcessingResult:
        return IntentProcessingResult(
            success=success,
            message=text,
            intent_data={**intent_data, **extra},
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    try:
        result = await handle_question_document(held["file_id"], message, user_id)
    except FileNotFoundError:
        return _said(
            f"I found '{markdown_literal(held['filename'] or '') or 'that document'}' in your documents but couldn't "
            "read its content. It may have been removed. Try uploading it again.",
            success=False,
            file_id=held["file_id"],
        )
    except UnsupportedDocumentTypeError as e:
        return _said(str(e), success=False, file_id=held["file_id"])
    except QuestionReplyUnreadable:
        return _said(QUESTION_UNFINISHED_LINE, success=False, file_id=held["file_id"])
    return _said(
        question_reply(result),
        file_id=result["file_id"],
        filename=result["filename"],
        found=result.get("found"),
    )


async def handle_update_document_notion(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: str
) -> IntentProcessingResult:
    """
    Handle document update via Notion integration.

    Issue #522: Canonical Query #40 - "Update the X document"
    Uses NotionIntegrationRouter.search_notion() to find document by name,
    then update_page() to modify it.

    Flow:
    1. Extract document name and update content from query
    2. Search for document by name
    3. Handle ambiguity (0 matches, 1 match, multiple matches)
    4. Update document properties
    5. Return confirmation

    Args:
        intent: The classified intent with document name in context
        workflow_id: Current workflow ID
        session_id: User session ID

    Returns:
        IntentProcessingResult with update confirmation or clarification request
    """
    svc.logger.info(f"Processing document update via Notion: {intent.action}")

    try:
        # Import NotionIntegrationRouter
        from services.integrations.notion.notion_integration_router import (
            NotionIntegrationRouter,
        )

        # Initialize router
        notion_router = NotionIntegrationRouter()

        # #1383: gate on the REQUESTING USER's config (UI-saved key included),
        # not the global no-user check that #781 documents as always-False
        # until a user context exists. Same shape as the GitHub #1220 fix.
        _user_id = _principal_from_intent(intent)
        if not await notion_router.ais_available(_user_id):  # #2238: the one read path
            return IntentProcessingResult(
                success=True,
                # #2100/#2122 (CXO's words, 2026-10-20): no promise of a Notion write.
                message=(
                    "I can't update documents from chat yet. Tell me what you want changed "
                    "and I'll draft the text for you to paste."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Issue #1121 MIGRATE-UPDATE-DOCUMENT-TO-SLOT-FILLING (2026-05-27):
        # Use LLM-driven slot extraction (extract_slots) instead of the
        # legacy regex-based _parse_document_update_query. The regex hit
        # Pattern-045 — narrow canonical phrasings worked, natural language
        # flunked. The LLM extractor uses DOCUMENT_UPDATE_TEMPLATE's
        # extraction_hints to recover doc_name + content from arbitrary
        # phrasings (with/without parens, colons, antecedents, etc.).
        original_message = intent.context.get("original_message", "")

        # Lazy-init LLM client (same pattern used elsewhere in this file
        # for test-mockability)
        if not hasattr(svc, "llm_client") or svc.llm_client is None:
            from services.llm.clients import LLMClient

            svc.llm_client = LLMClient()

        from services.slot_filling.slot_extractor import extract_slots
        from services.slot_filling.slot_template import DOCUMENT_UPDATE_TEMPLATE

        # #1122 option B: pass conversation history so the extractor can
        # resolve antecedent phrases ("the doc", "that one") against
        # entities from prior turns. Shared builder (#1122 floor fix):
        # the in-flight turn is excluded by response-is-None, not list
        # position — the old `turns[:-1]` here dropped the latest PRIOR
        # turn whenever the current turn wasn't yet recorded, which was
        # every time on this path before the outer-seam recording.
        # session_id comes from the HANDLER PARAMETER — intent.context
        # never carried a session_id, so the original option-B lookup
        # (`intent.context.get("session_id")`) was always None and the
        # extractor never saw history on the live path.
        _ictx = intent.context or {}
        conversation_history = build_recent_history(
            session_id,
            _ictx.get("user_id"),
            max_turns=8,
        )

        extracted = await extract_slots(
            message=original_message,
            template=DOCUMENT_UPDATE_TEMPLATE,
            llm_service=svc.llm_client,
            conversation_history=conversation_history or None,
            user_id=_principal_from_intent(intent),  # #2131
        )
        doc_name = extracted.get("doc_name")
        update_content = extracted.get("content")

        if not doc_name:
            return IntentProcessingResult(
                success=True,
                message=(
                    "I need to know which document to update. Please specify the document name, "
                    "for example: 'Update the Project Plan document with the new deadline'"
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="document_name",
            )

        # Connect and search for the document
        await notion_router.connect_for_user(_user_id)
        results = await notion_router.search_notion(
            query=doc_name,
            filter_type="page",
            page_size=5,
        )

        # Handle search results
        if not results:
            return IntentProcessingResult(
                success=True,
                message=(
                    f"No document found matching '{markdown_literal(doc_name)}'. Please try a different name or "
                    f"use 'search for X in documents' to find the right document."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "search_query": doc_name,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="document_not_found",
            )

        # Extract matching document(s)
        matches = []
        for item in results:
            title = "Untitled"
            if "properties" in item:
                title_prop = item["properties"].get("title", {})
                if "title" in title_prop and len(title_prop["title"]) > 0:
                    title = title_prop["title"][0].get("text", {}).get("content", "Untitled")
                elif "Name" in item["properties"]:
                    name_prop = item["properties"]["Name"]
                    if "title" in name_prop and len(name_prop["title"]) > 0:
                        title = name_prop["title"][0].get("text", {}).get("content", "Untitled")

            matches.append(
                {
                    "id": item.get("id", ""),
                    "title": title,
                    "url": item.get("url", ""),
                }
            )

        # If multiple matches, ask for clarification
        if len(matches) > 1:
            # #1880 render-whole (display half): the turn's whole purpose
            # is the user picking one — a truncated display without a
            # signal means the user can't pick what isn't shown. Metadata
            # below already carries the FULL `matches` list uncapped.
            match_list = "\n".join([f"{i+1}. **{m['title']}**" for i, m in enumerate(matches[:5])])
            _tail = _clarification_truncation_tail(len(matches), 5)
            return IntentProcessingResult(
                success=True,
                message=(
                    f"Found {len(matches)} documents matching '{markdown_literal(doc_name)}':\n\n{match_list}"
                    f"{_tail}\n\n"
                    f"Please specify which one you want to update."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "search_query": doc_name,
                    "matches": matches,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                clarification_type="multiple_matches",
            )

        # Single match - proceed with update
        target_doc = matches[0]
        page_id = target_doc["id"]
        doc_title = target_doc["title"]

        # Build update properties
        # Note: Notion property update format depends on page schema
        # For now, we'll update a "Description" or "Notes" property if it exists
        # or create a simple update confirmation

        if update_content:
            try:
                # Issue #1080: Build a paragraph block from update_content and
                # append to the page. Previously this called update_page with
                # empty properties (a no-op) and asserted success — Pattern-073
                # Instance 12 at the user-facing handler layer. Now uses
                # append_blocks for actual "update doc with new content"
                # semantics per Notion's data model (page = properties +
                # child content blocks).
                paragraph_block = {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [
                            {
                                "type": "text",
                                "text": {"content": update_content},
                            }
                        ]
                    },
                }
                # #2262 (#1680): the consequential row is written right after the
                # call, on every outcome; credits_spent=True (this body's
                # extract_slots made an LLM call before the write).
                from services.security.audit_logger import audit_logger
                from services.security.consequential_outcomes import (
                    notion_write_outcome,
                    notion_write_result_outcome,
                )

                _audit_kwargs: Dict[str, Any] = {
                    "site": "notion.chat.append_blocks",
                    "user_id": _user_id,
                    "resource_type": "notion_page",
                    "resource_id": page_id,
                    "message": "Appended a paragraph to a Notion page",
                    "credits_spent": True,
                }
                try:
                    append_result = await notion_router.append_blocks(
                        page_id=page_id, blocks=[paragraph_block]
                    )
                except Exception as _write_err:
                    _a_status, _a_details = notion_write_outcome(_write_err)
                    await audit_logger.log_consequential_action(
                        status=_a_status, details=_a_details, **_audit_kwargs
                    )
                    raise
                _a_status, _a_details = notion_write_result_outcome(append_result)
                await audit_logger.log_consequential_action(
                    status=_a_status, details=_a_details, **_audit_kwargs
                )

                if append_result is None:
                    # Append failed — report honestly rather than claiming success
                    return IntentProcessingResult(
                        success=False,
                        message=(
                            f"I found **{doc_title}** but couldn't append the "
                            f"content. The Notion API call returned no result — "
                            f"the integration may not have write access to this "
                            f"specific page, or there may be a transient API issue. "
                            f"You can try again, or open the document directly: "
                            f"[View in Notion]({target_doc['url']})"
                        ),
                        intent_data={
                            "category": intent.category.value,
                            "action": intent.action,
                            "confidence": intent.confidence,
                            "document_id": page_id,
                            "document_title": doc_title,
                            "update_content": update_content,
                            "error": "append_blocks_returned_none",
                        },
                        workflow_id=workflow_id,
                        requires_clarification=False,
                        clarification_type=None,
                    )

                return IntentProcessingResult(
                    success=True,
                    message=(
                        f"✓ Appended to **{doc_title}**\n\n"
                        f"Added paragraph: {update_content[:100]}{'...' if len(update_content) > 100 else ''}\n\n"
                        f"[View in Notion]({target_doc['url']})"
                    ),
                    intent_data={
                        "category": intent.category.value,
                        "action": intent.action,
                        "confidence": intent.confidence,
                        "document_id": page_id,
                        "document_title": doc_title,
                        "update_content": update_content,
                    },
                    workflow_id=workflow_id,
                    requires_clarification=False,
                )

            except Exception as update_error:
                svc.logger.warning(f"Update failed: {update_error}")
                # Fall through to confirmation without actual update
                pass

        # Return confirmation (document found but update content may be incomplete)
        return IntentProcessingResult(
            success=True,
            message=(
                f"Found **{doc_title}** ready for update.\n\n"
                f"[View in Notion]({target_doc['url']})\n\n"
                f"To update, please specify what you'd like to change, e.g.:\n"
                f"'Update {doc_title} with the new deadline of January 15'"
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "document_id": page_id,
                "document_title": doc_title,
            },
            workflow_id=workflow_id,
            requires_clarification=update_content is None,
            clarification_type="update_content" if update_content is None else None,
        )

    except Exception as e:
        svc.logger.error(f"Notion document update error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="updating that document",
            error_type="NotionUpdateError",
        )
