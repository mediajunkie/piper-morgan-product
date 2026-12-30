"""
Consciousness Wrapper for Files and Projects

Transforms file/project listings into conscious narrative expression.
Issue: #635 CONSCIOUSNESS-TRANSFORM: Files/Projects
ADR: ADR-056 Consciousness Expression Patterns
"""

from typing import Any, Dict, List, Optional

from services.consciousness.validation import validate_mvc


def _fix_mvc_gaps(narrative: str, mvc_result, skip_invitation: bool = False) -> str:
    """Fix MVC compliance gaps in narrative.

    ``skip_invitation`` (#2010): the project list deliberately carries no
    closing question (nothing is armed to keep it), so the generic
    "Want me to tell you more..." filler must not be re-added.
    """
    sections = [narrative]

    if "identity" in mvc_result.missing:
        # Prepend identity statement
        sections.insert(0, "I looked at your projects.")

    if "invitation" in mvc_result.missing and not skip_invitation:
        # Append invitation
        sections.append("\nWant me to tell you more about any of these?")

    if "uncertainty" in mvc_result.missing:
        # Add uncertainty marker
        first = sections[0]
        # Keep the pronoun "I" / "I'm" capitalised ("I think I'm", not "i'm").
        if not (first.startswith("I ") or first.startswith("I'")):
            first = first[0].lower() + first[1:]
        sections[0] = "I think " + first

    return "\n".join(sections)


# #2010: the ONE empty-state message and offer for "list my projects",
# shared by both renderers so they cannot drift apart:
# IntentService._handle_projects_query (arms the offer directly via
# set_pending_offer) and the manage_portfolio list branch in
# services/intent_service/canonical_handlers.py (hands it back as the
# result's "write_offer", armed at the canonical seam).
# #2035 (Arch's rule, CXO's shape B, 2026-10-15): the offer's "yes" leads to
# a WRITE, so it is a #846 one-slot store record with its own accept landing
# (add_project_clarify.offer_add_project: "yes" asks the name), never the
# #852 contextual hint it was.
#
# Functions, not module constants (Arch 2026-10-15): the unarmed-ask census
# (tests/test_architecture_enforcement.py TestUnarmedAskSiteRatchet) credits a
# module-level function through its callers (one hop) when every caller arms;
# a constant holder cannot be credited that way. Call these ONLY from a holder
# that arms the offer in the same turn.
# ONE source (CXO's four-calls memo item 3, 2026-10-15): the question is
# written once, in empty_projects_message(); empty_projects_offer() takes its
# stored question from that message, so the rendered and the stored question
# cannot drift. It is self-contained ("add a project", not "add one") because
# in a composed reply the armed question can sit apart from the sentence that
# names projects. tests/unit/services/intent/test_list_projects_offers_2010.py
# pins that the message's question IS the offer's stored question.
_EMPTY_PROJECTS_LEAD = "You don't have any active projects yet. "


def empty_projects_message() -> str:
    """The empty-projects reply; its question is armed by the caller (#2010)."""
    return _EMPTY_PROJECTS_LEAD + "Would you like to add a project?"


def empty_projects_offer(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Fresh #846 pending-offer record for the empty-projects question
    (#2010 / #2035): "yes" lands on offer_add_project, which asks the name.
    The stored question is the message's own question (one source)."""
    from services.intent_service.add_project_clarify import build_add_project_offer

    question = empty_projects_message().removeprefix(_EMPTY_PROJECTS_LEAD)
    return build_add_project_offer(question=question, user_id=user_id)


# Issue 2545 (CXO's words and bar, 2026-12-05). The count comes straight from the
# person's own data, so it is stated, never hedged. This was "I'm tracking N projects for
# you." with "I think " put in front by the MVC gap-fixer, because the sentence had no
# uncertainty marker: an exact count read as if Piper were unsure of its own list. The
# other route for the same question (the manage_portfolio list) already said "You have N
# active projects:"; both now give the same answer for the same data.
NO_ACTIVE_PROJECTS_LINE = "You have no active projects."


def project_count_line(active_count: int) -> str:
    """``You have 1 active project:`` / ``You have 3 active projects:`` / none."""
    if active_count <= 0:
        return NO_ACTIVE_PROJECTS_LINE
    return f"You have {active_count} active project{'s' if active_count != 1 else ''}:"


def format_projects_conscious(projects: List[Dict[str, Any]]) -> str:
    """The project list, as one plain statement of fact (issue 2545).

    ``You have N active project(s):`` then one ``- name`` line per project, the same
    shape the manage_portfolio list branch renders. A project that is not active is
    listed after the active ones with ``(inactive)`` and is not counted. No "I think",
    no closing question (#2010: nothing would be armed to keep it).

    The empty state with its offer is NOT rendered here (#2010): callers render
    ``empty_projects_message()`` and arm ``empty_projects_offer()`` themselves. Given
    an empty list, this returns the plain line that asks nothing.

    Args:
        projects: List of project dicts with 'name' and optional 'active' keys
    """
    from services.intent_service.reminder_copy import markdown_literal

    active = [p for p in projects if p.get("active", True)]
    inactive = [p for p in projects if not p.get("active", True)]
    lines = [f"- {markdown_literal(p.get('name', 'Untitled'))}" for p in active]
    lines += [f"- {markdown_literal(p.get('name', 'Untitled'))} (inactive)" for p in inactive]
    header = project_count_line(len(active))
    if not lines:
        return header
    return header + "\n\n" + "\n".join(lines)
