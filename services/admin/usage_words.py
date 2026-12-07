"""Issue 2572: the words of the admin Usage page, written by code.

Concept: every sentence the Usage page shows lives here, so the page and its tests
read one source. These are DRAFT words for the CXO to read. Nothing here is model
text and nothing here decides anything.
"""

from datetime import timezone

PAGE_PATH = "/settings/usage"
PAGE_TITLE = "Usage"
PAGE_INTRO = "Counts and dates for each account, so you can see who has come back."
COUNTS_ONLY_LINE = "This page shows counts and dates only. It never shows what anyone wrote."

LOAD_FAILED_LINE = "I couldn't read the usage counts just now. Please try again in a little while."

DEFINITION_SESSION = "Session: a day, in UTC, on which the account sent at least one message."
DEFINITION_MORE_THAN_ONE = "More than one session: two or more such days."
DEFINITION_ACTIVE_7D = "Active in the last 7 days: at least one message in the last 7 days."
SEAT_AND_ADMIN_LINE = (
    "Seat marks an account whose name starts with seat-. Admin marks an admin account. "
    "Seat accounts are left out of the headline numbers."
)
NEVER = "never"

COLUMNS = (
    "Account",
    "Kind",
    "Created",
    "Last sign-in",
    "From an invite",
    "Conversations",
    "Sessions",
    "Messages, 7 days",
    "Messages, 30 days",
    "Last message",
)
YES = "Yes"
NO = "No"

CARD_TITLE = "Usage"
CARD_DESCRIPTION = "See how many accounts have come back, and how recently each was active."
CARD_META = ("Admin only", "Counts and dates only")


def headline(accounts: int, more_than_one_session: int, active_7d: int) -> str:
    noun = "account" if accounts == 1 else "accounts"
    return (
        f"{accounts} {noun}: {more_than_one_session} with more than one session, "
        f"{active_7d} active in the last 7 days."
    )


def kind_label(kind: str) -> str:
    return {"seat": "Seat", "admin": "Admin", "person": "Person"}[kind]


def date_or_never(value) -> str:
    """A date as YYYY-MM-DD in UTC, or the word 'never'."""
    if value is None:
        return NEVER
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d")
