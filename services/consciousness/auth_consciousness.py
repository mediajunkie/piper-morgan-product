"""
Consciousness Wrapper for Authentication and Settings

Transforms auth/settings messages into warm, helpful expression.
Issue: #637 CONSCIOUSNESS-TRANSFORM: Settings/Auth
ADR: ADR-056 Consciousness Expression Patterns

These transformations apply the MVC (Me-Voice-Curiosity) principles:
- Me: Identity presence ("I've", "I'll")
- Voice: Warm, conversational tone
- Curiosity: Offer next steps, invite dialogue
"""


def format_logout_success_conscious() -> str:
    """
    Format logout success with acknowledgment.

    Transforms from:
        "Logged out successfully"

    To:
        "You're logged out. See you next time!"

    Returns:
        Friendly farewell with acknowledgment
    """
    return "You're logged out. See you next time!"


def format_password_changed_conscious() -> str:
    """
    Format password change success.

    Transforms from:
        "Password changed successfully. Please log in with your new password."

    To:
        "Your password has been updated. You're all set!"

    Returns:
        Confirmation with positive closure
    """
    return "Your password has been updated. You're all set!"
