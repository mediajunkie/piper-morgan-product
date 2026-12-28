"""
Personality package.

What is live here: the personality profile entity (``personality_profile``), preference
detection from conversation (``preference_detection``, ``conversation_analyzer``) and
the formality labels (``formality``). Callers import those modules directly.

Issue 2887 (2026-12-28) removed the response enhancer, its transformations, cache,
repository and exceptions, and the three grammar modules: nothing outside the package
imported any of them. The ``personality_profiles`` table they read and wrote is left
as it is (issue 2891 owns dropping it); the design reasoning for the grammar modules
is in ``pattern-052-personality-bridge.md`` and decisions.log, 2026-12-28.
"""

from .personality_profile import EnhancedResponse, PersonalityProfile, ResponseContext

__all__ = [
    "PersonalityProfile",
    "ResponseContext",
    "EnhancedResponse",
]
