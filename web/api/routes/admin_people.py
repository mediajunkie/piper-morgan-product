"""Admin People API (issue 2573): the people list, from the signed-in admin's browser.

Every route requires ``require_admin`` (``users.is_admin``, live read, fail closed).
These are outside people's details, so:

- The four write routes read the JSON body themselves and validate through the store's
  ``checked_*`` functions. They use no pydantic request model, because FastAPI's own 422
  body repeats the offending value and that would put an address in a response and a log.
  Any bad input is the same fixed 400 sentence from ``people_words``; it never carries
  any of the input.
- No route accepts or returns an account id. An unknown key in a body (an account id
  among them) is a bad input.
- Nothing here logs an address, a name or a note: a line carries a row's id and an
  exception's class name only.
- The API has the four write routes only: no route under it answers a GET with people data
  or counts (HOST). Counts are a section of the admin page, rendered server-side.

This module and the People page route in ``web/api/routes/ui.py`` are the only callers of
``services.admin.people_store`` (pinned in ``tests/unit/web/test_people_page_2573.py``).
"""

from __future__ import annotations

import uuid
from typing import Any, Dict

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from services.admin import people_store
from services.admin.people_words import (
    ALREADY_ON_THE_LIST_LINE,
    BAD_INPUT_LINE,
    COULD_NOT_SAVE_LINE,
)
from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import require_admin
from services.auth.jwt_service import JWTClaims

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/v1/admin/people", tags=["admin-people"])

ADD_KEYS = {"address", "name", "source", "status", "invited_on", "invite_code", "note"}
EDIT_KEYS = ADD_KEYS
PASTE_KEYS = {"lines", "source", "status"}
MAX_PASTE_CHARS = 200_000


# HOST (mail 01M99J0HB1): a successful response here carries an address, so a browser or
# a shared machine must not keep it. The refusals (400, 404, 409, 503) are fixed sentences
# that carry no address, and the app's error handler writes its own headers for them.
NO_STORE = {"Cache-Control": "no-store"}


def _checked_id(person_id: str) -> str:
    """The id from the URL, as a UUID's text, or a bare 404. It is checked HERE, before
    any log line can carry it: an address typed into the path is never logged."""
    try:
        return str(uuid.UUID(person_id))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=404) from None


def _bad_input() -> UserFacingHTTPException:
    return UserFacingHTTPException(status_code=400, detail=BAD_INPUT_LINE)


def _already() -> UserFacingHTTPException:
    return UserFacingHTTPException(status_code=409, detail=ALREADY_ON_THE_LIST_LINE)


def _not_saved() -> UserFacingHTTPException:
    return UserFacingHTTPException(status_code=503, detail=COULD_NOT_SAVE_LINE)


async def _body(request: Request, allowed: set) -> Dict[str, Any]:
    """The JSON object in the request, with only keys from ``allowed``. Anything else
    is the fixed 400; nothing of it is echoed."""
    try:
        body = await request.json()
    except Exception:
        raise _bad_input() from None
    if not isinstance(body, dict) or not set(body) <= allowed:
        raise _bad_input()
    return body


def _shown(person_id: str) -> Dict[str, Any]:
    return {"id": person_id}


async def _row(person_id: str) -> Dict[str, Any]:
    """The row's id and shown fields, read back after a write."""
    rows = await people_store.list_people()
    row = next(r for r in rows if r.id == person_id)
    return {
        "id": row.id,
        "address": row.address,
        "name": row.name,
        "source": row.source,
        "status": row.status,
        "shown_status": row.shown_status,
        "invited_on": row.invited_on.isoformat() if row.invited_on else None,
        "invite_code": row.invite_code_masked,
        "days_used": row.days_used,
        "note": row.note,
    }


@router.post("")
async def add_person(
    request: Request, response: Response, admin: JWTClaims = Depends(require_admin)
):
    response.headers.update(NO_STORE)
    body = await _body(request, ADD_KEYS)
    try:
        person_id = await people_store.add_person(
            body.get("address"),
            body.get("name"),
            body.get("source"),
            body.get("status"),
            body.get("invited_on"),
            body.get("invite_code"),
            body.get("note"),
        )
    except people_store.AlreadyPresent:
        raise _already() from None
    except ValueError:
        raise _bad_input() from None
    except Exception as e:
        logger.error("people_add_failed", error=type(e).__name__)
        raise _not_saved() from None
    try:
        return await _row(person_id)
    except Exception as e:
        logger.error("people_read_back_failed", person_id=person_id, error=type(e).__name__)
        return _shown(person_id)


@router.post("/paste")
async def paste_people(
    request: Request, response: Response, admin: JWTClaims = Depends(require_admin)
):
    response.headers.update(NO_STORE)
    body = await _body(request, PASTE_KEYS)
    lines = body.get("lines")
    if not isinstance(lines, str) or len(lines) > MAX_PASTE_CHARS:
        raise _bad_input()
    try:
        got = await people_store.add_many(lines, body.get("source"), body.get("status"))
    except ValueError:
        raise _bad_input() from None
    except Exception as e:
        logger.error("people_paste_failed", error=type(e).__name__)
        raise _not_saved() from None
    logger.info(
        "people_pasted",
        added=got.added,
        already_present=got.already_present,
        not_understood=got.not_understood,
    )
    return {
        "added": got.added,
        "already_present": got.already_present,
        "not_understood": got.not_understood,
    }


@router.put("/{person_id}")
async def edit_person(
    person_id: str,
    request: Request,
    response: Response,
    admin: JWTClaims = Depends(require_admin),
):
    response.headers.update(NO_STORE)
    person_id = _checked_id(person_id)
    body = await _body(request, EDIT_KEYS)
    try:
        pid = await people_store.update_person(person_id, **body)
    except people_store.PersonNotFound:
        raise HTTPException(status_code=404) from None
    except people_store.AlreadyPresent:
        raise _already() from None
    except ValueError:
        raise _bad_input() from None
    except Exception as e:
        logger.error("people_edit_failed", person_id=person_id, error=type(e).__name__)
        raise _not_saved() from None
    try:
        return await _row(pid)
    except Exception as e:
        logger.error("people_read_back_failed", person_id=pid, error=type(e).__name__)
        return _shown(pid)


@router.delete("/{person_id}")
async def remove_person(
    person_id: str, response: Response, admin: JWTClaims = Depends(require_admin)
):
    response.headers.update(NO_STORE)
    person_id = _checked_id(person_id)
    try:
        await people_store.delete_person(person_id)
    except people_store.PersonNotFound:
        raise HTTPException(status_code=404) from None
    except Exception as e:
        logger.error("people_delete_failed", person_id=person_id, error=type(e).__name__)
        raise _not_saved() from None
    return {"id": person_id, "removed": True}
