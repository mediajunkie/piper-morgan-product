"""
Preference Detection Handler

Holds the preference analyzer for the chat hook, keeps a turn's suggested hints
for the session, and stores a preference when the person accepts a suggestion.

Flow:
1. After intent classification, the hook (intent_hooks.py) runs the analyzer on
   the message and keeps any suggested hints here for 30 minutes.
2. When the person accepts a suggestion, confirm_preference stores it through
   the user-scoped UserPreferenceManager. Dismissing stores nothing.

Issue 2909: nothing here writes a person's setting without their act. The
auto-apply write (apply_auto_preferences) was removed, with four methods that
nothing called (handle_message_analysis, handle_response_analysis,
suggest_preferences and its explanation helper).

1613: confirmed preferences are stored ONLY through the user-scoped
UserPreferenceManager. The former hand-off to the cross-user pooled learning
store (QueryLearningLoop) was severed per PM ruling 2026-08-31 — pooling by
source_feature contradicted published privacy claims.
"""

import logging
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from services.domain.user_preference_manager import UserPreferenceManager
from services.personality.conversation_analyzer import ConversationAnalyzer
from services.personality.preference_detection import PreferenceDimension, PreferenceHint

logger = logging.getLogger(__name__)

# Session-based storage for temporary hints (30-minute TTL)
# Maps: session_id -> {hint_id -> PreferenceHint}
_SESSION_HINTS: Dict[str, Dict[str, dict]] = {}


class PreferenceDetectionHandler:
    """
    The analyzer the chat hook runs, the session's suggested hints, and the
    store of a preference the person accepted (confirm_preference).
    """

    def __init__(self):
        """Initialize handler with dependencies"""
        self.analyzer = ConversationAnalyzer()
        self.preference_manager = UserPreferenceManager()

    async def confirm_preference(
        self,
        user_id: str,
        session_id: Optional[str],
        hint_id: str,
        accepted: bool,
    ) -> Dict[str, Any]:
        """
        Handle user's acceptance/rejection of preference suggestion.

        Called when user interacts with suggestion UI (Phase 2.2).

        Args:
            user_id: User ID
            session_id: Current session ID (optional)
            hint_id: ID of the hint being confirmed
            accepted: True if user accepted, False if rejected

        Returns:
            Dict with confirmation result and updated preference info
        """
        # Handle rejection (no storage needed)
        if not accepted:
            logger.info(f"User {user_id} rejected preference hint {hint_id}")
            # In future phases: log rejection to learning system for refinement
            return {
                "success": True,
                "action": "rejected",
                "hint_id": hint_id,
            }

        try:
            # Retrieve hint from session storage
            hint_dict = await self._retrieve_hint_from_session(session_id, hint_id)
            if not hint_dict:
                logger.warning(
                    f"Preference hint {hint_id} not found in session {session_id} for user {user_id}"
                )
                return {
                    "success": False,
                    "error": "Preference suggestion not found or expired",
                    "hint_id": hint_id,
                }

            # Reconstruct hint data
            # hint_dict["dimension"] contains enum value like "warmth_level"
            # We need to find the enum member with that value
            dimension_value = hint_dict["dimension"]
            dimension = None
            for dim in PreferenceDimension:
                if dim.value == dimension_value:
                    dimension = dim
                    break
            if not dimension:
                raise ValueError(f"Unknown preference dimension: {dimension_value}")
            current_value = hint_dict["current_value"]
            detected_value = hint_dict["detected_value"]

            # Store preference in UserPreferenceManager (persistent)
            pref_key = f"personality_{dimension.value}"
            await self.preference_manager.set_preference(
                key=pref_key,
                value=str(detected_value),
                user_id=UUID(user_id) if user_id != "user_id" else None,
                scope="user" if user_id else "global",
            )

            logger.info(
                f"User {user_id} accepted and applied preference: "
                f"{dimension.value} = {detected_value}"
            )

            return {
                "success": True,
                "action": "accepted",
                "hint_id": hint_id,
                "dimension": dimension.value,
                "previous_value": str(current_value),
                "new_value": str(detected_value),
                "message": f"Preference updated! Your {dimension.value} setting is now {detected_value}",
            }

        except Exception as e:
            logger.error(f"Error confirming preference for {user_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "hint_id": hint_id,
            }

    # Private helper methods

    async def _store_hints_in_session(self, session_id: str, hints: list[PreferenceHint]) -> None:
        """
        Store preference hints in session context for later retrieval.

        Hints are stored temporarily with 30-minute TTL for use by confirm_preference().

        Args:
            session_id: Current session ID
            hints: List of PreferenceHint objects to store
        """
        if not session_id or not hints:
            return

        try:
            # Initialize session storage if needed
            if session_id not in _SESSION_HINTS:
                _SESSION_HINTS[session_id] = {}

            # Store each hint as dict for JSON serialization
            for hint in hints:
                _SESSION_HINTS[session_id][hint.id] = {
                    "id": hint.id,
                    "dimension": hint.dimension.value,
                    "current_value": str(hint.current_value),
                    "detected_value": str(hint.detected_value),
                    "confidence_score": hint.confidence_score,
                    "detection_method": hint.detection_method.value,
                    "stored_at": datetime.now().isoformat(),
                    "ttl_minutes": 30,
                }

            logger.debug(f"Stored {len(hints)} preference hints in session {session_id}")

        except Exception as e:
            logger.error(f"Error storing hints in session {session_id}: {e}")

    async def _retrieve_hint_from_session(
        self, session_id: Optional[str], hint_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieve a preference hint from session storage.

        Checks expiration (30-minute TTL) and removes expired hints.

        Args:
            session_id: Current session ID (required to find hint)
            hint_id: ID of the hint to retrieve

        Returns:
            Hint dict if found and not expired, None otherwise
        """
        if not session_id or session_id not in _SESSION_HINTS:
            return None

        if hint_id not in _SESSION_HINTS[session_id]:
            return None

        try:
            hint_dict = _SESSION_HINTS[session_id][hint_id]

            # Check expiration (30-minute TTL)
            stored_at = datetime.fromisoformat(hint_dict["stored_at"])
            age_minutes = (datetime.now() - stored_at).total_seconds() / 60
            if age_minutes > 30:
                # Expired - remove it
                del _SESSION_HINTS[session_id][hint_id]
                logger.debug(f"Preference hint {hint_id} expired (age: {age_minutes:.1f} min)")
                return None

            return hint_dict

        except Exception as e:
            logger.error(f"Error retrieving hint {hint_id} from session {session_id}: {e}")
            return None
