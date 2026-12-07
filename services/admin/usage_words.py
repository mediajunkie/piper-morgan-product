"""Issue 2572: the words of the admin Usage page, written by code.

Concept: every sentence the Usage page shows lives here, so the page and its tests
read one source. CXO's words (mail 01M98SZC0X), with the definitions block adjusted
for PPM's ruling that admin accounts are left out of the headline (mail 01M98T6WTA)
and HOST's condition that the seat rule is stated on the page (mail 01M98SV4T1); that
one block awaits CXO's pass. Nothing here is model text and nothing decides anything.
"""

from datetime import timezone

PAGE_PATH = "/settings/usage"
PAGE_TITLE = "Usage"

LOAD_FAILED_LINE = "I couldn't read the usage figures just now. Please try again in a little while."
NO_ACCOUNTS_LINE = "There are no accounts to show."

# One block under the headline. "Day used" is said once, here.
DEFINITIONS = (
    "A day used is a day (UTC) on which the account sent at least one message. "
    'Accounts whose name starts with seat- are marked "seat", and admin accounts are '
    'marked "admin"; both are left out of the three numbers above. '
    "Piper's replies don't count as use."
)

COLUMNS = (
    "Account",
    "Created",
    "Last sign-in",
    "From an invite",
    "Conversations",
    "Days used",
    "Messages, last 7 days",
    "Messages, last 30 days",
)
YES = "Yes"
NO = "No"
NONE_RECORDED = "None recorded"

CARD_TITLE = "Usage"
CARD_DESCRIPTION = "See how many accounts there are and how often each has been used"


def headline(accounts: int, more_than_one_day: int, sent_in_7_days: int) -> str:
    noun = "account" if accounts == 1 else "accounts"
    has = "has" if more_than_one_day == 1 else "have"
    return (
        f"{accounts} {noun}. {more_than_one_day} {has} used Piper on more than one day. "
        f"{sent_in_7_days} sent a message in the last 7 days."
    )


def mark(kind: str) -> str:
    """The mark shown beside an account's name: ``seat``, ``admin`` or nothing."""
    return {"seat": "seat", "admin": "admin", "person": ""}[kind]


def date_or_none_recorded(value) -> str:
    """A date as YYYY-MM-DD in UTC, or "None recorded": never a blank, never a date
    the page doesn't have."""
    if value is None:
        return NONE_RECORDED
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d")
