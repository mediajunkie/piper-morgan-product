"""Issue 2572: the words of the admin Usage page, written by code.

Concept: every sentence the Usage page shows lives here, so the page and its tests
read one source. CXO's words (mails 01M98SZC0X and 01M98TNF6M). Nothing here is model
text and nothing here decides anything.
"""

from datetime import timezone

PAGE_PATH = "/settings/usage"
PAGE_TITLE = "Usage"

LOAD_FAILED_LINE = "I couldn't read the usage figures just now. Please try again in a little while."
NO_ACCOUNTS_LINE = "There are no accounts to show."

# One block under the headline. "Day used" is said once, here. CXO's words, whole
# (mail 01M98W50YD). The test-account sentence says what the rule is and that the list
# may be incomplete (HOST: it is a floor); it goes when issue 2573's second slice lands.
DEFINITIONS = (
    "A day used is a day (UTC) on which the account sent at least one message. "
    "All dates are UTC. "
    'Seat, test and admin accounts are marked "seat", "test" or "admin" and left out of '
    "the three numbers above. "
    "A seat account is one whose name starts with seat-. "
    "A test account is one named on a short list kept for that purpose, which may not yet "
    "name every one. "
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
# The heading over each group of rows. Lead's drafts, sent to CXO for her words (xian
# asked for the grouping, Exec's mail 01M99142CG).
GROUP_HEADINGS = {
    "person": "Counted in the numbers above",
    "seat": "Seat accounts",
    "test": "Test accounts",
    "admin": "Admin accounts",
}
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
    """The mark shown beside an account's name: ``seat``, ``test``, ``admin`` or nothing."""
    return {"seat": "seat", "test": "test", "admin": "admin", "person": ""}[kind]


def date_or_none_recorded(value) -> str:
    """A date as YYYY-MM-DD in UTC, or "None recorded": never a blank, never a date
    the page doesn't have."""
    if value is None:
        return NONE_RECORDED
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d")
