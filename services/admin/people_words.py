"""Issue 2573: the words of the admin People page, written by code.

Concept: every sentence and label the People page shows, and every fixed line its routes
answer with, lives here, so the page, the routes and their tests read one source. DRAFT
words, for the CXO to read: plain and literal. Nothing here is model text, nothing here
decides anything, and nothing here is built from what a person typed: an error line never
carries the address, name or note that was refused.
"""

PAGE_PATH = "/settings/people"
PAGE_TITLE = "People"

CARD_TITLE = "People"
CARD_DESCRIPTION = (
    "Keep the list of people you have invited or may invite, and see who has made an account"
)

# --- fixed lines the routes and the page answer with ---
LOAD_FAILED_LINE = "I couldn't read the people list just now. Please try again in a little while."
NO_PEOPLE_LINE = "There is no one on the list yet."
# 400: the input was not usable. One sentence for every kind of bad input, so the answer
# never says more about the input than "it was not usable".
BAD_INPUT_LINE = (
    "I couldn't use that. Check the address, name, status and note, and try again. "
    "Nothing was changed."
)
# 409: the address is already on the list.
ALREADY_ON_THE_LIST_LINE = "That address is already on the list. Nothing was changed."
# 503: a write or a read that failed.
COULD_NOT_SAVE_LINE = (
    "I couldn't save that just now. Nothing was changed. Please try again in a little while."
)
# What the page shows when a call fails and the server sent no sentence of its own.
NO_ANSWER_LINE = "I didn't get an answer. Nothing may have been changed. Reload the page to check."

# --- the page ---
# CXO (mail 01M99HY68S): "for good" over-claimed. A hosting backup keeps a deleted entry
# for about five days (HOST's custody record); the privacy page says the same sentence.
REMOVAL_NOTE = (
    "Removing a person deletes their entry. A hosting backup can keep it for about five "
    "days. A person who asks to be forgotten is removed here."
)
REMOVAL_NO_ACCOUNT_NOTE = (
    "A person who has no account, such as someone on the waitlist, is removed only here, "
    "by you. A person who has an account is also removed when their account is erased."
)
# CXO (mail 01M99HY68S): a person can fit several definitions; the table shows one.
# The order is the code's own: ``people_store.shown_status``.
FURTHEST_STATUS_NOTE = (
    "A person shows the furthest of these: Waitlisted, then Invited, then Account made, "
    "then Has used Piper."
)
DEFINITIONS_HEADING = "What each status means"
DEFINITIONS = (
    ("Waitlisted", "You have the address and have not invited the person yet. You set this."),
    ("Invited", "You have invited the person and they have not made an account. You set this."),
    (
        "Account made",
        "The person has made an account: their invite code was used for one, or an account "
        "has the same address. Piper works this out.",
    ),
    (
        "Has used Piper",
        "The linked account has sent a message on at least one day (UTC). Piper works this out.",
    ),
    (
        "Days used",
        "The number of days (UTC) on which the linked account sent a message. "
        "It is the same count as on the Usage page.",
    ),
)

ADD_HEADING = "Add a person"
EDIT_HEADING = "Change this person"
PASTE_HEADING = "Add a list"
PASTE_HELP = (
    "Write one person on each line: an address, or Name <address>. "
    "Everyone added here gets the source and status chosen here."
)
LABEL_ADDRESS = "Address"
LABEL_NAME = "Name (optional)"
LABEL_SOURCE = "Source"
LABEL_STATUS = "Status"
LABEL_INVITED_ON = "Invited on (optional, YYYY-MM-DD)"
LABEL_CODE = "Invite code (optional)"
LABEL_CODE_EDIT_HINT = "Leave the code empty to keep the one on the list."
LABEL_NOTE = "Note (optional)"
LABEL_LIST = "The list"
BUTTON_ADD = "Add"
BUTTON_PASTE = "Add these"
BUTTON_SAVE = "Save"
BUTTON_CANCEL = "Cancel"
BUTTON_EDIT = "Edit"
BUTTON_REMOVE = "Remove"
BUTTON_COPY = "Copy addresses"
CONFIRM_REMOVE_TITLE = "Remove this person from the list"
CONFIRM_REMOVE = (
    "This removes the person from the list and deletes their entry. A hosting backup can "
    "keep it for about five days."
)
COPIED_LINE = "Copied."
NOTHING_TO_COPY_LINE = "There are no addresses to copy."
COPY_FAILED_LINE = "I couldn't copy them. Select the addresses in the table and copy them yourself."
FILTER_STATUS_LABEL = "Show status"
FILTER_SOURCE_LABEL = "Show source"
FILTER_ALL = "All"
NONE_RECORDED = "None recorded"

COLUMNS = (
    "Address",
    "Name",
    "Source",
    "Status",
    "Invited on",
    "Invite code",
    "Days used",
    "Note",
    "",
)

SOURCES = (
    ("waitlist", "Waitlist"),
    ("inner_circle", "Inner circle"),
    ("alpha", "Alpha"),
    ("other", "Other"),
)
# What xian sets by hand.
SETTABLE_STATUSES = (("waitlisted", "Waitlisted"), ("invited", "Invited"))
# What the table can show: the two above and the two Piper works out from the account.
SHOWN_STATUSES = SETTABLE_STATUSES + (
    ("account_made", "Account made"),
    ("has_used_piper", "Has used Piper"),
)

SOURCE_LABELS = dict(SOURCES)
STATUS_LABELS = dict(SHOWN_STATUSES)


def counts_line(counts) -> str:
    """One line of counts by shown status. ``counts`` has ``total`` and ``by_status``."""
    total = counts["total"]
    noun = "person" if total == 1 else "people"
    # CXO (mail 01M9BN1QP0), after xian's first look on beta read "0 has used piper":
    # the label first, as the page shows it everywhere else, and the count after a colon.
    # A label is a status name, so no count can make it read wrong, and "Piper" keeps
    # its capital.
    parts = ". ".join(
        f"{label}: {counts['by_status'].get(key, 0)}" for key, label in SHOWN_STATUSES
    )
    return f"{total} {noun}. {parts}."


# The answer to a pasted list: counts only. The page fills the three numbers in.
PASTE_RESULT_TEMPLATE = (
    "Added {added}. {already} already on the list and left as they were. "
    "{not_understood} not understood."
)


def paste_result_line(added: int, already_present: int, not_understood: int) -> str:
    """The answer to a pasted list: counts only, never a line of it."""
    return PASTE_RESULT_TEMPLATE.format(
        added=added, already=already_present, not_understood=not_understood
    )


def date_or_none_recorded(value) -> str:
    """A date as YYYY-MM-DD, or "None recorded": never a blank."""
    return NONE_RECORDED if value is None else value.strftime("%Y-%m-%d")


def source_label(key: str) -> str:
    return SOURCE_LABELS.get(key, key)


def status_label(key: str) -> str:
    return STATUS_LABELS.get(key, key)
