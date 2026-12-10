"""
Document Analysis REST API Endpoints for Issue #290.

These routes provide direct API access to document operations,
following the pattern from files.py (#282).

All endpoints:
- Require JWT authentication
- Enforce user isolation
- Return structured JSON responses
- Handle errors gracefully
"""

from typing import List, Optional

import structlog
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel

from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims
from services.intent_service.document_handlers import (
    handle_analyze_document,
    handle_compare_documents,
    handle_question_document,
    handle_reference_in_conversation,
    handle_search_documents,
    handle_summarize_document,
)
from services.llm.request_key import (  # #1185: per-user LLM key rail
    LLMKeyRequiredError,
    UserLLMKeyRequiredError,
    request_api_key,
)
from services.llm.spend_cap import SpendCapReached, SpendCapUncounted
from web.utils.llm_key import (  # #1185; #1819/#1823 (any-provider binding + openai resolver)
    resolve_user_llm_binding,
    resolve_user_openai_key,
)

# Issue 2432 (CXO, mail 01M87HSM8A): a file path must never reach the page.
DOCUMENT_NOT_FOUND_MESSAGE = "I couldn't find that document."

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])
logger = structlog.get_logger(__name__)

# #1807: what a signed-in caller with no LLM key of their own is told. Same substance
# as the /intent refusal (`_create_user_key_required_response`), phrased for a REST
# surface. 403 follows `require_admin` (#1485/#1598) — the established in-codebase
# answer for "you are authenticated, but this action needs something you don't have" —
# and carries the same "nothing was changed" reassurance.
# #1823: provider-neutral (CXO's ruled convention — the policy is ownership, not a
# vendor; one stored key of ANY spendable provider passes the gate now).
# Issue 2432 (CXO, mail 01M87NVGEW): reworded to the search line's twin, marked.
USER_KEY_REQUIRED_DETAIL = (
    "This needs an OpenAI or Anthropic API key of your own. "
    "Add one in Settings → LLM API Keys, then try again. Nothing was charged."
)

# Issue 2432 (CXO, comment 7144095698): the compare route's limits, reworded, marked.
TOO_FEW_TO_COMPARE_LINE = "Pick at least two documents to compare."
TOO_MANY_TO_COMPARE_LINE = "You can compare up to five documents at a time."

# #1819: document search embeds the query via OpenAI, so the key it needs is an
# OPENAI key — same principle as above, honest about which key.
SEARCH_KEY_REQUIRED_DETAIL = (
    "Document search needs an OpenAI API key of your own. "
    "Add one in Settings → LLM API Keys, then try again. Nothing was charged."
)


def _spend_refusal_http(refusal: Exception, account_id: str) -> UserFacingHTTPException:
    """Issue 2547: a document request stopped by the person's spending limit, or by a
    count that can't be read. One request, so the whole-turn form of CXO's line."""
    from services.llm.account_spend_words import CAP_FIRST_LINE, UNREADABLE_FIRST_LINE

    if isinstance(refusal, SpendCapReached):
        logger.warning("documents_spend_refusal_2547", user_id=account_id, kind="cap")
        return UserFacingHTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=CAP_FIRST_LINE)
    logger.warning("documents_spend_refusal_2547", user_id=account_id, kind="unreadable")
    return UserFacingHTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=UNREADABLE_FIRST_LINE
    )


async def _resolve_key_or_refuse(user_id: str):
    """Resolve the caller's LLM key binding, converting the #1807 refusal into an
    honest 403.

    Kept as one helper so all five LLM-calling document routes refuse identically and
    none of them can drift back into the silent server-key fallback. #1819: the
    resolved Anthropic key is expanded to the provider-keyed binding (their stored
    OpenAI key rides along) — expansion runs AFTER the refusal rungs and never widens
    a refusal into a grant.
    """
    try:
        # #1823 branch one: one stored key of ANY spendable provider is enough —
        # the same widened gate /intent uses (resolver mirrors #1822's Slack arm).
        return await resolve_user_llm_binding(None, user_id)
    except UserLLMKeyRequiredError:
        logger.warning("documents_user_key_required_1807", user_id=user_id)
        raise UserFacingHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=USER_KEY_REQUIRED_DETAIL,
        )


# Request models
class ReferenceRequest(BaseModel):
    """Request body for conversational reference (Test 21)"""

    message: str
    file_id: Optional[str] = None
    conversation_history: Optional[List[dict]] = None


@router.post("/{file_id}/analyze")
async def analyze_document(
    file_id: str,
    current_user: JWTClaims = Depends(get_current_user),
) -> dict:
    """
    Test 19: Analyze uploaded document.

    Calls DocumentAnalyzer to extract summary and key findings.

    Args:
        file_id: UUID of uploaded file
        current_user: Current authenticated user (from JWT token)

    Returns:
        JSON with summary and key_findings

    Raises:
        HTTPException 404: Document not found or access denied
        HTTPException 500: Server error during analysis

    Issue #290: CORE-ALPHA-DOC-PROCESSING (Test 19)
    """
    try:
        # #1185: bind the caller's stored Anthropic key for this request (header > stored
        # > server); else document analysis would silently use the server key, not theirs.
        resolved_key = await _resolve_key_or_refuse(current_user.sub)
        with request_api_key(resolved_key, account_id=current_user.sub):
            result = await handle_analyze_document(file_id=file_id, user_id=current_user.user_id)
        logger.info(
            "Document analyzed",
            file_id=file_id,
            user_id=current_user.user_id,
        )
        return result

    except FileNotFoundError as e:
        logger.warning(
            "Document not found",
            file_id=file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND_MESSAGE,  # issue 2432: never the exception's text
        )

    except (SpendCapReached, SpendCapUncounted) as spend_refusal:
        # Issue 2547: the person's own spending limit (or its count) stopped this. It
        # gets CXO's line, never the 500 below and never the exception's text.
        raise _spend_refusal_http(spend_refusal, current_user.sub)

    except HTTPException:
        # #1807: a deliberate HTTP refusal (the key-required 403, or a validation
        # 400) must reach the client as-is. Without this, the broad handler below
        # relabels it a 500 "<operation> failed" — which both hides the real
        # remediation and blames the server for the caller's missing key.
        raise

    except Exception as e:
        logger.error(
            "Analysis failed",
            file_id=file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}",
        )


@router.post("/{file_id}/question")
async def ask_question_about_document(
    file_id: str,
    question: str = Query(..., description="Question about the document"),
    current_user: JWTClaims = Depends(get_current_user),
) -> dict:
    """
    Test 20: Ask question about document content.

    Uses LLM Q&A with document context.

    Args:
        file_id: UUID of uploaded file
        question: User's question
        current_user: Current authenticated user (from JWT token)

    Returns:
        JSON with answer and question

    Raises:
        HTTPException 404: Document not found or access denied
        HTTPException 500: Server error during Q&A

    Issue #290: CORE-ALPHA-DOC-PROCESSING (Test 20)
    """
    try:
        # #1185: bind the caller's stored Anthropic key for this request.
        resolved_key = await _resolve_key_or_refuse(current_user.sub)
        with request_api_key(resolved_key, account_id=current_user.sub):
            result = await handle_question_document(
                file_id=file_id, question=question, user_id=current_user.user_id
            )
        logger.info(
            "Question answered",
            file_id=file_id,
            user_id=current_user.user_id,
        )
        return result

    except FileNotFoundError as e:
        logger.warning(
            "Document not found",
            file_id=file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND_MESSAGE,  # issue 2432: never the exception's text
        )

    except (SpendCapReached, SpendCapUncounted) as spend_refusal:
        # Issue 2547: the person's own spending limit (or its count) stopped this. It
        # gets CXO's line, never the 500 below and never the exception's text.
        raise _spend_refusal_http(spend_refusal, current_user.sub)

    except HTTPException:
        # #1807: a deliberate HTTP refusal (the key-required 403, or a validation
        # 400) must reach the client as-is. Without this, the broad handler below
        # relabels it a 500 "<operation> failed" — which both hides the real
        # remediation and blames the server for the caller's missing key.
        raise

    except Exception as e:
        logger.error(
            "Question answering failed",
            file_id=file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Question answering failed: {str(e)}",
        )


@router.post("/{file_id}/summarize")
async def summarize_document(
    file_id: str,
    format: str = Query("bullet", pattern="^(bullet|paragraph|detailed)$"),
    current_user: JWTClaims = Depends(get_current_user),
) -> dict:
    """
    Test 22: Summarize document in requested format.

    Args:
        file_id: UUID of uploaded file
        format: Output format (bullet, paragraph, detailed)
        current_user: Current authenticated user (from JWT token)

    Returns:
        JSON with summary in requested format

    Raises:
        HTTPException 404: Document not found or access denied
        HTTPException 500: Server error during summarization

    Issue #290: CORE-ALPHA-DOC-PROCESSING (Test 22)
    """
    try:
        # #1185: bind the caller's stored Anthropic key for this request.
        resolved_key = await _resolve_key_or_refuse(current_user.sub)
        with request_api_key(resolved_key, account_id=current_user.sub):
            result = await handle_summarize_document(
                file_id=file_id, format=format, user_id=current_user.user_id
            )
        logger.info(
            "Document summarized",
            file_id=file_id,
            format=format,
            user_id=current_user.user_id,
        )
        return result

    except FileNotFoundError as e:
        logger.warning(
            "Document not found",
            file_id=file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND_MESSAGE,  # issue 2432: never the exception's text
        )

    except (SpendCapReached, SpendCapUncounted) as spend_refusal:
        # Issue 2547: the person's own spending limit (or its count) stopped this. It
        # gets CXO's line, never the 500 below and never the exception's text.
        raise _spend_refusal_http(spend_refusal, current_user.sub)

    except HTTPException:
        # #1807: a deliberate HTTP refusal (the key-required 403, or a validation
        # 400) must reach the client as-is. Without this, the broad handler below
        # relabels it a 500 "<operation> failed" — which both hides the real
        # remediation and blames the server for the caller's missing key.
        raise

    except Exception as e:
        logger.error(
            "Summarization failed",
            file_id=file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Summarization failed: {str(e)}",
        )


@router.post("/compare")
async def compare_documents(
    file_ids: List[str] = Query(..., description="File IDs to compare (2-5)"),
    current_user: JWTClaims = Depends(get_current_user),
) -> dict:
    """
    Test 23: Compare multiple documents.

    Args:
        file_ids: List of file UUIDs (2-5 documents)
        current_user: Current authenticated user (from JWT token)

    Returns:
        JSON with comparison results

    Raises:
        HTTPException 400: Invalid number of files
        HTTPException 404: One or more documents not found
        HTTPException 500: Server error during comparison

    Issue #290: CORE-ALPHA-DOC-PROCESSING (Test 23)
    """
    try:
        if len(file_ids) < 2:
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=TOO_FEW_TO_COMPARE_LINE
            )

        if len(file_ids) > 5:
            raise UserFacingHTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=TOO_MANY_TO_COMPARE_LINE
            )

        # #1185: bind the caller's stored Anthropic key for this request.
        resolved_key = await _resolve_key_or_refuse(current_user.sub)
        with request_api_key(resolved_key, account_id=current_user.sub):
            result = await handle_compare_documents(file_ids=file_ids, user_id=current_user.user_id)
        logger.info(
            "Documents compared",
            file_count=len(file_ids),
            user_id=current_user.user_id,
        )
        return result

    except FileNotFoundError as e:
        logger.warning(
            "Document not found during comparison",
            file_ids=file_ids,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND_MESSAGE,  # issue 2432: never the exception's text
        )

    except (SpendCapReached, SpendCapUncounted) as spend_refusal:
        # Issue 2547: the person's own spending limit (or its count) stopped this. It
        # gets CXO's line, never the 500 below and never the exception's text.
        raise _spend_refusal_http(spend_refusal, current_user.sub)

    except HTTPException:
        # Re-raise HTTP exceptions
        raise

    except Exception as e:
        logger.error(
            "Comparison failed",
            file_ids=file_ids,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comparison failed: {str(e)}",
        )


@router.post("/reference")
async def reference_in_conversation(
    request: ReferenceRequest,
    current_user: JWTClaims = Depends(get_current_user),
) -> dict:
    """
    Test 21: Reference document in conversation.

    Synthesizes document content with conversation history.

    Request Body:
        message: User's message referencing document
        file_id: File UUID (optional, auto-detects most recent)
        conversation_history: Recent messages (optional)

    Args:
        request: Reference request with message and optional context
        current_user: Current authenticated user (from JWT token)

    Returns:
        JSON with synthesized response

    Raises:
        HTTPException 404: Document not found
        HTTPException 500: Server error during synthesis

    Issue #290: CORE-ALPHA-DOC-PROCESSING (Test 21)
    """
    try:
        # #1185: bind the caller's stored Anthropic key for this request.
        resolved_key = await _resolve_key_or_refuse(current_user.sub)
        with request_api_key(resolved_key, account_id=current_user.sub):
            result = await handle_reference_in_conversation(
                message=request.message,
                file_id=request.file_id,
                user_id=current_user.user_id,
                conversation_history=request.conversation_history,
            )
        logger.info(
            "Conversational reference processed",
            file_id=request.file_id,
            user_id=current_user.user_id,
        )
        return result

    except FileNotFoundError as e:
        logger.warning(
            "Document not found for reference",
            file_id=request.file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=DOCUMENT_NOT_FOUND_MESSAGE,  # issue 2432: never the exception's text
        )

    except (SpendCapReached, SpendCapUncounted) as spend_refusal:
        # Issue 2547: the person's own spending limit (or its count) stopped this. It
        # gets CXO's line, never the 500 below and never the exception's text.
        raise _spend_refusal_http(spend_refusal, current_user.sub)

    except HTTPException:
        # #1807: a deliberate HTTP refusal (the key-required 403, or a validation
        # 400) must reach the client as-is. Without this, the broad handler below
        # relabels it a 500 "<operation> failed" — which both hides the real
        # remediation and blames the server for the caller's missing key.
        raise

    except Exception as e:
        logger.error(
            "Conversational reference failed",
            file_id=request.file_id,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reference processing failed: {str(e)}",
        )


@router.get("/search")
async def search_documents(
    q: str = Query(..., description="Search query", min_length=1),
    current_user: JWTClaims = Depends(get_current_user),
) -> dict:
    """
    Test 24: Search across user's documents.

    Uses ChromaDB semantic search.

    Args:
        q: Search query
        current_user: Current authenticated user (from JWT token)

    Returns:
        JSON with search results

    Raises:
        HTTPException 500: Server error during search

    Issue #290: CORE-ALPHA-DOC-PROCESSING (Test 24)

    #1819: semantic search EMBEDS the query via OpenAI — a billable spend this route
    used to make on a server-owned keychain key, bypassing the #1809 chokepoint. It
    now binds the caller's own stored OpenAI key and refuses honestly otherwise
    (#1812 step 5: the designated-operator authorization is gone), same shape as
    the five LLM-calling routes above.
    """
    try:
        embed_key = await resolve_user_openai_key(current_user.sub)
    except UserLLMKeyRequiredError:
        logger.warning("documents_search_openai_key_required_1819", user_id=current_user.sub)
        raise UserFacingHTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=SEARCH_KEY_REQUIRED_DETAIL,
        )
    # #1812 step 5: the resolver never returns None any more (the operator form is
    # deleted) — the binding is always the caller's own OpenAI key.
    try:
        with request_api_key({"openai": embed_key}, account_id=current_user.sub):
            result = await handle_search_documents(query=q, user_id=current_user.user_id)
        logger.info(
            "Documents searched",
            query=q,
            result_count=result.get("count", 0),
            user_id=current_user.user_id,
        )
        return result

    except (SpendCapReached, SpendCapUncounted) as spend_refusal:
        # Issue 2547: the person's own spending limit (or its count) stopped this. It
        # gets CXO's line, never the 500 below and never the exception's text.
        raise _spend_refusal_http(spend_refusal, current_user.sub)

    except LLMKeyRequiredError as e:
        # A spend refusal that surfaced from the embedding layer itself (#1819) —
        # e.g. the operator binding without gate 1. Honest 403, never a 500.
        logger.warning("documents_search_key_refusal_1819", user_id=current_user.sub)
        # Issue 2432: the refusal's own text is developer wording (it cites issue
        # numbers), so the person gets the search route's vetted key line instead.
        raise UserFacingHTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=SEARCH_KEY_REQUIRED_DETAIL
        )
    except Exception as e:
        logger.error(
            "Search failed",
            query=q,
            user_id=current_user.user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )
