"""The neutral default personalization context: a leaf module (issue 2410).

Arch's placement (2026-12-01, mail 01M8SRXDX6): the config loader and the
personalization service both need this constant. The service imports the
personalization repository (the database layer) at module top, so the loader must not
import the service to get it. This module imports nothing but typing, and both import
it from here. ``personalization_service`` re-exports the name.

One source (CXO 2026-12-01, mail 01M8SRMNMC): it is the seeded default for an account
that has never edited its settings, the reply's base when a principal's row cannot be
read, and the stand-in when ``config/PIPER.md`` is missing or does not parse. Since
issue 2410 it reaches replies only: the classifier's prompt is frozen text of its own
(``piper_config_loader.CLASSIFIER_SYSTEM_PROMPT``), so these words can be edited
without a routing screen.
"""

from typing import Dict

# ADR-075 OQ-3 (CXO UX direction, 2026-07-06): the seeded neutral-default
# persona — a genuinely capable professional PM assistant, NOT PM's own
# portfolio/priorities/repos, NOT a generic chatbot, NOT blank. Keyed with the
# SAME section names `PiperConfigLoader._format_system_prompt()` already
# parses from PIPER.user.md, so both sources render through one formatter.
NEUTRAL_DEFAULT_CONTEXT: Dict[str, str] = {
    "User Context": (
        "You're speaking with a product manager. Communicate in a direct, "
        "concise, colleague register — like a sharp product-minded peer, "
        "not a formal assistant. No portfolio or standing priorities are "
        "on file for this account yet; work from what's in the conversation "
        "itself rather than assuming context you don't have."
    ),
    "Standing Priorities": (
        "Product development and team coordination — help with whatever "
        "the immediate need is, without assuming a specific existing "
        "portfolio or project history."
    ),
}
