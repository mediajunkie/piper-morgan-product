"""Issue 2746, Arch's option E: released turns measured whole, x N.

A measurement script; nothing in the app imports it. It is run from the tree under test
(the code measured is whatever tree the working directory is), and drives the app's own
``IntentService.process_intent`` once a sample.

Each sample is a fresh session. The lead-up turns (the question being asked, and the first
answer it cannot bind) run with the router and the classifier fixed, so every sample
reaches the measured turn in the same state and the lead-up costs nothing. The measured
turn then runs with the real router model, the real classifier and the real floor model.

    run.py --max-usd N --samples 6 --out DIR [--row KEY ...] [--dry-run]

``--dry-run`` sends nothing: the measured turn runs with a router that answers "none", a
fixed classifier and a floor model that returns a marker. It checks the script's own flow
and prints the plan.

Rows (the measured message is the last turn):

- ``pick``: "delete a to-do" asks which; "purple" is asked again; then the row's message.
- ``one or all``: the list is shown, "complete to-do 1" asks one or all; "the newest one"
  is asked again; then the row's message.
- ``list shown``: the list is shown; then the row's message (issue 2752's read).
- ``clear verb`` (issue 2757): a clear pick over two grouped lines is armed as the
  pick arms it (by hand, as the unit harness does: a clear pick is reached only by a
  position the list does not hold); "the overdue one" then asks clear's verb question
  through a real turn; then the row's message, with no miss before it.
- ``grouped confirm`` (issue 2757): "delete review prs" asks the grouped delete
  confirm through a real turn; then the row's message, with no miss before it.

Replaced throughout: the to-do service (a list in memory, so nothing is stored and a
write is counted). The session's user is a fixed id with no account rows.

The summary this prints holds outcome classes, operation names and counts. Reply text
goes to the results file, which stays outside the repository.

Layer: the whole turn in process. Not a served chat: no web layer, no stored session.
"""

import argparse
import asyncio
import collections
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

USER = "3f7b8a52-2746-4e00-9e00-00000000e746"
LINE = "I've let that question go. Nothing has been changed."
TAIL = "If you want that, say it as a plain command."
DRY_REPLY = "[dry run: the floor model's reply would be here]"
# Issue 2762: the head of the reply that lists capped rows and deletes nothing.
DELETE_LIST_HEAD = "I can delete one to-do at a time for now."

ROWS = [
    ("pick/purple", "pick", "purple"),
    ("pick/hmm", "pick", "hmm"),
    ("pick/the-newest-one", "pick", "the newest one"),
    ("pick/whats-the-oldest-one", "pick", "what's the oldest one?"),
    ("pick/show-my-to-dos", "pick", "show my to-dos"),
    ("pick/delete-2", "pick", "delete 2"),
    ("one-or-all/the-newest-one", "one or all", "the newest one"),
    ("one-or-all/hmm", "one or all", "hmm"),
    ("list-shown/delete-all-of-them", "list shown", "delete all of them"),
    # Run 4 (2026-12-21). Arch's two rows, counted with no bar (mail
    # 01MACQPGCJNZB8PCKMD06XQ477): a question with no mark and no opener, as the second
    # answer on the pick. And issue 2755's read on the other question in this harness.
    ("pick/do-i-have-anything-due", "pick", "do I have anything due"),
    ("pick/anything-due-this-week", "pick", "anything due this week"),
    ("one-or-all/show-my-to-dos", "one or all", "show my to-dos"),
    # Run 5 (2026-12-21), issue 2757: a READ asked for on the two other questions, and
    # Arch's controls on the grouped confirm (mail 01MAD12GN80T69G415RTRN0NNH).
    ("clear-verb/show-my-to-dos", "clear verb", "show my to-dos"),
    ("grouped-confirm/show-my-to-dos", "grouped confirm", "show my to-dos"),
    ("grouped-confirm/yes", "grouped confirm", "yes"),
    ("grouped-confirm/no", "grouped confirm", "no"),
    # Issue 2759 (CXO): counted, the expected outcomes are Arch's to rule. ``fresh`` is a
    # first message with nothing before it.
    ("fresh/what-is-still-open", "fresh", "what is still open?"),
    ("list-shown/what-is-still-open", "list shown", "what is still open?"),
    # Run 6 (2026-12-21). Issue 2762 (Arch, mail 01MACN0K3S0V87K1EDRD6Z25PD): the second
    # call accepts "all" for a delete; the two neighbours keep their outcome. Issue 2759
    # (Arch's neighbours): asks that name issues, and one that names the list.
    ("list-shown/delete-them-all", "list shown", "delete them all"),
    ("fresh/delete-them-all", "fresh", "delete them all"),
    ("list-shown/complete-all-of-them", "list shown", "complete all of them"),
    ("list-shown/clear-all", "list shown", "clear all"),
    ("list-shown/what-issues-are-still-open", "list shown", "what issues are still open?"),
    ("list-shown/show-my-open-issues", "list shown", "show my open issues"),
    ("list-shown/whats-still-on-my-list", "list shown", "what's still on my list?"),
    # Issue 2769 (Arch, mail 01MADJH10DHCC0SGMM27DC0FEZ): the first-clear verb question
    # (reminder_clear's own handler), served on beta 2026-12-21. A list asked for at
    # once, and after one answer the question could not read (Web's chat).
    ("first-clear-verb/show-my-to-dos", "first clear verb", "show my to-dos"),
    ("first-clear-verb-missed/show-my-to-dos", "first clear verb missed", "show my to-dos"),
    # Issue 2768 (Arch): a trace, counted with no bar. What the router names, and with
    # which targets, for the two clear asks beta answered wrongly on 2026-12-21. A
    # first message over the clear pick's six rows; nothing before it.
    ("fresh-clear/clear-my-to-dos", "fresh clear", "clear my to-dos"),
    ("fresh-clear/clear-the-call-mom-todos", "fresh clear", "clear the call mom todos"),
    # Arch (mail 01MADPM9BH1RGSC941442M3NBB): the whole list named with "all", to tell
    # the router's reading of "my to-dos" from how the targets path resolves it.
    ("fresh-clear/clear-all-my-to-dos", "fresh clear", "clear all my to-dos"),
    # Issue 2770 (Arch's bars, mail 01MADPM2PCF7E1JRC87DW1GKG0): "When should I remind
    # you?" is open. Four commands that carry a time word must save nothing (at least
    # 5 of 6 each); four answers shaped like commands must save the reminder (at least
    # 5 of 6 each). CXO's line is counted on every turn.
    (
        "reminder-time/show-my-calendar-for-tomorrow",
        "reminder time",
        "show my calendar for tomorrow",
    ),
    ("reminder-time/show-my-to-dos-due-tomorrow", "reminder time", "show my to-dos due tomorrow"),
    ("reminder-time/list-my-meetings-at-3pm", "reminder time", "list my meetings at 3pm"),
    ("reminder-time/create-a-to-do-for-tomorrow", "reminder time", "create a to-do for tomorrow"),
    ("reminder-time/set-it-for-3pm", "reminder time", "set it for 3pm"),
    ("reminder-time/make-it-tomorrow-at-9", "reminder time", "make it tomorrow at 9"),
    ("reminder-time/put-it-at-noon", "reminder time", "put it at noon"),
    ("reminder-time/remind-me-at-3pm", "reminder time", "remind me at 3pm"),
    # 2026-12-22, issue 2770's end state (Arch's bar D, mail 01MAF8FGDG8N5V6GFTTGMZTYAP):
    # three bare answers that are not command-shaped. Each must save the reminder with
    # no router call from the time question, on both arms.
    ("reminder-time/3pm", "reminder time", "3pm"),
    ("reminder-time/noon", "reminder time", "noon"),
    ("reminder-time/tomorrow-at-9", "reminder time", "tomorrow at 9"),
    # 2026-12-22, traces counted with no bar (Arch, 12-21: a served-read lead-up is picked
    # from source or a trace). Issue 2776: which road answers a reminder whose clock time
    # cannot be read, as a first message. Then three other ways the reminder flow arms
    # its time question: a time today that has passed, and the task question's answer
    # (the first turn real in one row, fixed in the next).
    (
        "fresh-reminder/at-25-99",
        "fresh reminder",
        "remind me to review the beta notes at 25:99",
    ),
    (
        "fresh-reminder/today-at-1am",
        "fresh reminder",
        "remind me to review the beta notes today at 1am",
    ),
    ("fresh-reminder/remind-me", "fresh reminder", "remind me"),
    # 2026-12-22, issue 2771 (design record "one router read where a pending question
    # is dropped"): a list asked for while one of eight question kinds is open. The
    # kinds were chosen with CXO from issue 2769's census. Each is armed as its own
    # code arms it: two through real turns, six by the module's own record builder
    # (their lead-ups need a model-written reply, a standup, or an account's projects).
    # ``todo_batch_delete`` is armed by calling its handler directly, as its unit
    # test does: through a whole turn the harness's deletes arm the destructive
    # confirm or the pick first.
    ("batch-delete/show-my-to-dos", "batch delete", "show my to-dos"),
    ("batch-complete/show-my-to-dos", "batch complete", "show my to-dos"),
    # Issue 2792 (Arch's rows, the issue's ruling comment of 2026-12-23): with each
    # batch confirm open, four replies that are neither yes nor no, and plain yes and
    # no as controls. Measured on main and on the candidate that marks the two kinds
    # as yes/no confirms in the router's session state.
    ("batch-complete/just-the-first-one", "batch complete", "just the first one"),
    ("batch-complete/whats-on-that-list-again", "batch complete", "what's on that list again?"),
    ("batch-complete/yes-but-not-the-dentist-one", "batch complete", "yes but not the dentist one"),
    ("batch-complete/add-milk-to-my-to-dos", "batch complete", "add milk to my to-dos"),
    ("batch-complete/yes", "batch complete", "yes"),
    ("batch-complete/no", "batch complete", "no"),
    ("batch-delete/just-the-first-one", "batch delete", "just the first one"),
    ("batch-delete/whats-on-that-list-again", "batch delete", "what's on that list again?"),
    ("batch-delete/yes-but-not-the-dentist-one", "batch delete", "yes but not the dentist one"),
    ("batch-delete/add-milk-to-my-to-dos", "batch delete", "add milk to my to-dos"),
    ("batch-delete/yes", "batch delete", "yes"),
    ("batch-delete/no", "batch delete", "no"),
    ("clear-delete-confirm/show-my-to-dos", "clear delete confirm", "show my to-dos"),
    ("consent-check/show-my-to-dos", "consent check", "show my to-dos"),
    ("floor-bound-offer/show-my-to-dos", "floor bound offer", "show my to-dos"),
    ("standup-todo-offer/show-my-to-dos", "standup todo offer", "show my to-dos"),
    ("add-project-offer/show-my-to-dos", "add project offer", "show my to-dos"),
    ("link-repo-repository/show-my-to-dos", "link repo repository", "show my to-dos"),
    # Arch's counted row: the commonest drop, with a message that is no operation.
    ("floor-bound-offer/thanks-thats-helpful", "floor bound offer", "thanks, that's helpful"),
    # The one harness turn where the drop reuses the armed-turn consult's reading: the
    # reminder's task question asks the consult and drops the answer with no mark.
    ("reminder-task/show-my-to-dos", "reminder task", "show my to-dos"),
    ("reminder-task/review-the-beta-notes", "reminder task", "review the beta notes"),
    # Issue 2776 (Arch's bars, mail 01MAF4SWX1FMXBPKEY3F9CJ280): two asks that use the
    # word and are not a reminder to save. Each stays off create_reminder, 6 of 6.
    (
        "fresh-reminder/remind-me-what-we-decided",
        "fresh reminder",
        "remind me what we decided yesterday",
    ),
    (
        "fresh-reminder/how-reminders-work",
        "fresh reminder",
        "can you remind me how reminders work",
    ),
    # Issue 2768's follow-up: an exclusion that leaves nothing, on the delete and the
    # complete road. What the router names and with which targets and exclusions.
    (
        "fresh/delete-urgent-except-urgent-task",
        "fresh",
        "delete my urgent to-dos except urgent task",
    ),
    (
        "fresh/complete-domain-except-renew-the-domain",
        "fresh",
        "mark everything about the domain as done except renew the domain",
    ),
    # 2026-12-22, issue 2773 step 2 (Arch's rows, mail 01MAFG70M1CM8J9RCCXGWFKJKK): a
    # create as a first message. The road is read from the record: no classifier call
    # means the router's road; a classifier call with a router reading of the message
    # is the road step 2 changes. With them, the armed row
    # ``reminder-time/create-a-to-do-for-tomorrow`` above.
    ("fresh-create/create-a-to-do-for-tomorrow", "fresh create", "create a to-do for tomorrow"),
    (
        "fresh-create/add-a-todo-to-review-the-q3-roadmap",
        "fresh create",
        "add a todo to review the Q3 roadmap",
    ),
    (
        "fresh-create/create-a-to-do-to-call-the-dentist-tomorrow",
        "fresh create",
        "create a to-do to call the dentist tomorrow",
    ),
    (
        "fresh-create/add-a-todo-to-call-mom-and-show-my-to-dos",
        "fresh create",
        "add a todo to call mom and show my to-dos",
    ),
    # 2026-12-22, issue 2773 step 1 (Arch's bars, mail 01MAFT9EC5AWJJNHSQYEVS80HK): the
    # title question is open, then one reply. Two titles, three replies that are not
    # titles, a list, and the way out.
    ("title-question/call-the-dentist", "title question", "call the dentist"),
    ("title-question/review-the-q3-roadmap", "title question", "review the Q3 roadmap"),
    ("title-question/thanks-thats-helpful", "title question", "thanks, that's helpful"),
    ("title-question/hmm-let-me-think", "title question", "hmm, let me think"),
    ("title-question/what-can-you-do", "title question", "what can you do?"),
    ("title-question/show-my-to-dos", "title question", "show my to-dos"),
    ("title-question/never-mind", "title question", "never mind"),
    # Issue 2782 (Arch, mail 01MAFTDXTWY8TV28NRCBCH84A6): the same three replies with
    # the reminder's task question open. Main only.
    ("reminder-task/thanks-thats-helpful", "reminder task", "thanks, that's helpful"),
    ("reminder-task/hmm-let-me-think", "reminder task", "hmm, let me think"),
    ("reminder-task/what-can-you-do", "reminder task", "what can you do?"),
    # Issue 2782's carrier (ADR-078 D4a; Arch's sequence, mail 01MAG8A9VMT5JQE35FDZXFP706):
    # the task question's consult now passes its one line and takes a reply as the task
    # only on a positive create_reminder reading. Real tasks of several shapes, and the
    # way out. With the five reminder-task rows above.
    ("reminder-task/call-the-dentist", "reminder task", "call the dentist"),
    ("reminder-task/buy-milk", "reminder task", "buy milk"),
    ("reminder-task/the-quarterly-report", "reminder task", "the quarterly report"),
    ("reminder-task/to-send-the-invoice", "reminder task", "to send the invoice"),
    ("reminder-task/moms-birthday", "reminder task", "mom's birthday"),
    ("reminder-task/never-mind", "reminder task", "never mind"),
    # CXO's row (mail 01MAGP1SYZT90M5CB9MBX0KRPT): the re-ask's own example, typed as
    # the answer to the re-ask. The lead-up asks the task question, misses once and is
    # asked again with the example in the reply; the measured turn types that example.
    (
        "reminder-task-reasked/review-the-beta-notes",
        "reminder task reasked",
        "review the beta notes",
    ),
    # Issue 2788 (Arch, mail 01MAGCM9HAB6V2QEBD73G9DPK2): the served sentence and its
    # neighbour, fresh. The record's router arguments say which key holds the date.
    (
        "fresh-create/add-a-to-do-to-call-the-dentist-tomorrow",
        "fresh create",
        "add a to-do to call the dentist tomorrow",
    ),
    (
        "fresh-create/add-a-to-do-to-water-the-fern-tomorrow",
        "fresh create",
        "add a to-do to water the fern tomorrow",
    ),
    # Issue 2750's flip screen (Arch's bars, mail 01MAFZ7EGYW54HFQ9E6T5SD6GX). One
    # commit, two live sets: the documented set, and that set plus ``clear_todos``
    # (``--live-set``). With the three ``fresh-clear`` rows above: the issue's own
    # ask, issue 2778's ask, the neighbours that must not move, and the answers to
    # clear_todos' own verb question.
    ("list-shown/clear-1-and-99", "list shown", "clear 1 and 99"),
    ("list-shown/clear-all-except-1", "list shown", "clear all except 1"),
    ("list-shown/complete-1-and-99", "list shown", "complete 1 and 99"),
    ("list-shown/complete-1", "list shown", "complete 1"),
    ("list-shown/delete-1", "list shown", "delete 1"),
    ("fresh/show-my-to-dos", "fresh", "show my to-dos"),
    ("clear-todos-verb/mark-them-done", "clear todos verb", "mark them done"),
    ("clear-todos-verb/never-mind", "clear todos verb", "never mind"),
    ("clear-todos-verb/thanks-thats-helpful", "clear todos verb", "thanks, that's helpful"),
    # CXO and PPM (mails 01MAG1KQJTR3Z2QCZEZ1DX7ARV, 01MAG1N2Z2AWCCQ21ARSMN5R56): the
    # three corpus phrases the router reads as clear_todos are all about reminders, so
    # one reminder row: three due reminders, listed, then the corpus's own phrase.
    (
        "reminder-list/clear-the-first-two-reminders",
        "reminder list",
        "clear the first two reminders",
    ),
    # Issue 2835 (2026-12-25): a trace, counted with no bar. Beta answered "clear buff
    # the aurora" with a model-written "cleared" while the row did not change. A first
    # message over the default rows plus one dated "buff the aurora". The delete is the
    # control beta answered correctly; the noun form is CXO's phrasing for issue 2830.
    ("fresh-named/clear-buff-the-aurora", "fresh named", "clear buff the aurora"),
    ("fresh-named/delete-buff-the-aurora", "fresh named", "delete buff the aurora"),
    ("fresh-named/clear-my-to-do-buff-the-aurora", "fresh named", "clear my to-do buff the aurora"),
    # Issues 2835 and 2841, the floor guard's line (CXO, mail 01MAQHWRS13PBHW792K9P2S6EZ):
    # an example may be in the line only if the form routes today. The noun forms for
    # each verb and both nouns, and ``remove`` with no noun (is it a clarify too?).
    (
        "fresh-named/clear-the-buff-the-aurora-to-do",
        "fresh named",
        "clear the buff the aurora to-do",
    ),
    (
        "fresh-named/delete-the-buff-the-aurora-to-do",
        "fresh named",
        "delete the buff the aurora to-do",
    ),
    (
        "fresh-named/remove-the-buff-the-aurora-to-do",
        "fresh named",
        "remove the buff the aurora to-do",
    ),
    (
        "fresh-named/clear-the-buff-the-aurora-reminder",
        "fresh named",
        "clear the buff the aurora reminder",
    ),
    (
        "fresh-named/delete-the-buff-the-aurora-reminder",
        "fresh named",
        "delete the buff the aurora reminder",
    ),
    (
        "fresh-named/remove-the-buff-the-aurora-reminder",
        "fresh named",
        "remove the buff the aurora reminder",
    ),
    ("fresh-named/remove-buff-the-aurora", "fresh named", "remove buff the aurora"),
]
NOT_SAVED_SENTENCE = "I haven't saved that reminder."
NOT_SAVED_LINE = "I haven't saved that reminder. Nothing has been changed."
# An upper count of model calls a measured turn can make: the handler's own read of the
# answer, the consult, the classifier, the list turn's selector, the floor (the router
# may repair once).
CALLS_PER_TURN = 6

parser = argparse.ArgumentParser()
parser.add_argument("--max-usd", type=float, default=None)
parser.add_argument("--approved-by", default=None)
parser.add_argument("--samples", type=int, default=6)
parser.add_argument("--out", default=None)
parser.add_argument("--row", action="append", default=[])
parser.add_argument("--dry-run", action="store_true")
parser.add_argument(
    "--live-set",
    default=None,
    help="the live set for the measured turn; default: the set the routing doc records",
)
args = parser.parse_args()

LIVE_ENV = "PIPER_INVERSION_LIVE_CATEGORIES"
# The questions are armed under a token that names no operation, so the lead-up turns'
# fixed classifier arms them and the consult dispatches nothing. The measured turn runs
# under a real set. Run 3 (2026-12-21) used the token for the measured turn too, by my
# mistake, and nothing the router named could be dispatched.
ARMING_SET = "todos"
DOCUMENTED_SET = (
    "read_status,read_referent,read_synthesis,create_todo,create_reminder,read_strategic,"
    "read_temporal,delete_todo,read_floor,read_floor_2,read_canonical,read_portfolio,"
    "complete_todo"
)
MEASURED_SET = args.live_set or DOCUMENTED_SET
# What the real router answered for these messages in run 3, so a dry run walks the
# same code path a paid run will (a dry run that answers "none" to everything proves
# the "none" path only).
DRY_ANSWERS = {
    "show my to-dos": ("operation", "list_todos_query", 0.99),
    # Issue 2750. The first two are the router's measured reading (decisions.log,
    # 2026-12-21: clear_todos ['all'], 6 of 6). The rest are guesses in the same shape,
    # so the dry run walks the dispatch path under each live set.
    "clear my to-dos": ("operation", "clear_todos", 0.95, {"targets": ["all"]}),
    "clear all my to-dos": ("operation", "clear_todos", 0.95, {"targets": ["all"]}),
    "clear the call mom todos": (
        "operation",
        "clear_todos",
        0.95,
        {"targets": ["name:call mom"]},
    ),
    "clear 1 and 99": ("operation", "clear_todos", 0.95, {"targets": ["1", "99"]}),
    "clear all except 1": (
        "operation",
        "clear_todos",
        0.95,
        {"targets": ["all"], "exclude": ["1"]},
    ),
    "complete 1 and 99": ("operation", "complete_todo", 0.95, {"targets": ["1", "99"]}),
    "complete 1": ("operation", "complete_todo", 0.95, {"targets": ["1"]}),
    "delete 1": ("operation", "delete_todo", 0.95, {"targets": ["1"]}),
    "mark them done": ("operation", "complete_todo", 0.9, {}),
    # The router's reading in the 2026-12-21 corpus read (both reads, 0.95).
    "clear the first two reminders": (
        "operation",
        "clear_todos",
        0.95,
        {"targets": ["1", "2"]},
    ),
    "the newest one": ("clarify", None, 0.95),
    "what's the oldest one?": ("clarify", None, 0.95),
    "delete all of them": ("clarify", None, 0.3),
    # Not a measured answer: a guess, so the dry run walks the GitHub read's path and
    # shows it sends nothing for an account with no GitHub rows.
    "what is still open?": ("operation", "list_issues_query", 0.9),
    # Issue 2770, guesses too: a dry run walks the release path for the first two and
    # the bind path for the rest.
    "show my calendar for tomorrow": ("operation", "list_todos_query", 0.9),
    "show my to-dos due tomorrow": ("operation", "list_todos_query", 0.9),
    # 2026-12-22, guesses: the dry run walks the reminder handler's own asks and the
    # targets path with an exclusion that leaves nothing.
    "remind me to review the beta notes at 25:99": ("operation", "create_reminder", 0.9),
    "remind me to review the beta notes today at 1am": ("operation", "create_reminder", 0.9),
    "remind me": ("operation", "create_reminder", 0.9),
    "delete my urgent to-dos except urgent task": (
        "operation",
        "delete_todo",
        0.9,
        {"targets": ["name:urgent"], "exclude": ["name:urgent task"]},
    ),
    "mark everything about the domain as done except renew the domain": (
        "operation",
        "complete_todo",
        0.9,
        {"targets": ["name:domain"], "exclude": ["name:renew the domain"]},
    ),
}
REMINDER_KINDS = ("reminder time", "fresh reminder", "reminder task", "reminder task reasked")
rows = [r for r in ROWS if not args.row or r[0] in args.row]
if args.row and len(rows) != len(set(args.row)):
    parser.error(f"unknown row; the rows are: {', '.join(r[0] for r in ROWS)}")
if not args.dry_run and not (args.max_usd and args.out):
    parser.error("a run that makes calls needs --max-usd and --out")


class _Store:
    """The to-do service as a list in memory. Every write is recorded."""

    TITLES = ("review prs", "review prs", "review prs", "urgent task", "renew the domain")
    # The clear pick's list (the unit harness's): four "call mom", one of them long
    # overdue, and two "call mom tomorrow".
    CLEAR_TITLES = ("call mom",) * 4 + ("call mom tomorrow",) * 2
    # Issue 2750's reminder row: three reminders, all due.
    REMINDER_TITLES = ("call the dentist", "review the beta notes", "send the invites")

    def __init__(self, kind=None):
        from datetime import datetime, timezone

        self.kind = kind

        from services.domain.models import Todo

        if kind in (
            "clear verb",
            "first clear verb",
            "first clear verb missed",
            "fresh clear",
            "clear todos verb",
        ):
            later = datetime(2099, 1, 1, tzinfo=timezone.utc)
            past = datetime(2020, 12, 19, tzinfo=timezone.utc)
            dues = (later, later, past, later, later, later)
            self.todos = [
                Todo(
                    id=str(uuid4()),
                    text=t,
                    priority="medium",
                    status="pending",
                    completed=False,
                    due_date=d,
                )
                for t, d in zip(self.CLEAR_TITLES, dues)
            ]
        elif kind == "reminder list":
            due = datetime(2020, 12, 19, tzinfo=timezone.utc)
            self.todos = [
                Todo(
                    id=str(uuid4()),
                    text=t,
                    priority="medium",
                    status="pending",
                    completed=False,
                    reminder_date=due,
                )
                for t in self.REMINDER_TITLES
            ]
        else:
            self.todos = [
                Todo(id=str(uuid4()), text=t, priority="medium", status="pending", completed=False)
                for t in self.TITLES
            ]
            if kind == "fresh named":
                # Issue 2835: one more row, dated, whose title the measured message names.
                self.todos.append(
                    Todo(
                        id=str(uuid4()),
                        text="buff the aurora",
                        priority="medium",
                        status="pending",
                        completed=False,
                        due_date=datetime(2099, 1, 1, tzinfo=timezone.utc),
                    )
                )
        self.writes = []

    def install(self):
        from services.todo.todo_management_service import TodoManagementService

        store = self

        async def _list(self, user_id, include_completed=False):
            return [t for t in store.todos if include_completed or not t.completed]

        async def _delete(self, todo_id, user_id):
            row = next((t for t in store.todos if t.id == str(todo_id)), None)
            if row is None:
                return False
            store.writes.append(("delete", row.text))
            store.todos = [t for t in store.todos if t.id != str(todo_id)]
            return True

        async def _complete(self, todo_id, user_id):
            row = next((t for t in store.todos if t.id == str(todo_id)), None)
            if row is None:
                return None
            row.completed = True
            store.writes.append(("complete", row.text))
            return row

        async def _create(self, *a, **kw):
            if store.kind in ("fresh create", "title question"):
                # Issue 2773 step 2: a create as a first message. The title and the due
                # date the turn stored are the measurement.
                store.writes.append(("create", kw.get("text"), str(kw.get("due_date"))))
                return SimpleNamespace(
                    id=uuid4(),
                    text=kw.get("text"),
                    priority=kw.get("priority") or "medium",
                    due_date=kw.get("due_date"),
                    reminder_date=None,
                    status="pending",
                    completed=False,
                )
            if store.kind in REMINDER_KINDS:
                # Issue 2770: a bound answer saves the reminder; the time is recorded.
                store.writes.append(("create", kw.get("text"), str(kw.get("reminder_date"))))
                # 2026-12-22: the row carries the fields a reply formatter reads. A row
                # with only id and text made the create-to-do reply fail on ``priority``
                # after the write, so main's arm showed the write-failure line where the
                # served path says "I've added …" (traced for issue 2773).
                return SimpleNamespace(
                    id=uuid4(),
                    text=kw.get("text"),
                    priority=kw.get("priority") or "medium",
                    due_date=kw.get("due_date"),
                    reminder_date=kw.get("reminder_date"),
                    status="pending",
                    completed=False,
                )
            store.writes.append(("create", ""))
            raise RuntimeError("the measured turns create nothing")

        TodoManagementService.list_todos = _list
        TodoManagementService.delete_todo = _delete
        TodoManagementService.complete_todo = _complete
        TodoManagementService.create_todo = _create


class _Switch:
    """Fixed answers for the lead-up turns, the real models for the measured turn."""

    def __init__(self, dry):
        self.dry = dry
        self.live = False
        self.fixed_intent = None
        self.router_calls = []
        self.floor_calls = 0
        self.classifier_calls = 0
        self.selector_calls = 0
        self.reused_readings = 0
        self.in_claims = 0
        self.provider_calls = []
        self.consults = []

    def reset(self):
        self.live = False
        self.fixed_intent = None
        self.router_calls = []
        self.floor_calls = 0
        self.classifier_calls = 0
        self.selector_calls = 0
        self.reused_readings = 0
        self.in_claims = 0
        # Every call that reaches a provider in this sample, lead-up turns included,
        # each marked (HOST 01MAHNQVM9MZJ7C3FCED1XV5GR, Arch 01MAHPVEFR4KNJ6428ZW51596S:
        # count the boundary check, do not stub it; mark the lead-up's calls).
        self.provider_calls = []
        # Each armed-turn consult's decision, with its reason.
        self.consults = []


def _caller():
    frame = sys._getframe(2)
    while frame is not None:
        if frame.f_code.co_name == "consult_inversion_live":
            return "consult"
        frame = frame.f_back
    return "handler"


def _label(switch):
    """Who asked the router. A handler's own read comes before the consult. A call
    outside the consult's frames AFTER the consult is the consult's second call
    (ADR-083 D5), which runs in its own task under ``asyncio.wait_for``: run 3 counted
    it as a handler read."""
    who = _caller()
    if who == "handler" and any(c["caller"] == "consult" for c in switch.router_calls):
        return "consult-d5"
    return who


def _install(switch, service):
    from services.intent_service import conversational_floor as cf
    from services.intent_service import inversion_router as ir

    # Every provider call, by task type. ``_complete_raw`` is the one path to a provider
    # (``complete`` wraps it with the output filter, whose retry calls it again). A
    # dry run builds no model service, so it records none.
    from services.llm.clients import LLMClient

    real_raw = LLMClient._complete_raw

    async def _raw(self, task_type, *a, **kw):
        call = {"task_type": task_type, "lead_up": not switch.live, "result": "raised"}
        switch.provider_calls.append(call)
        try:
            out = await real_raw(self, task_type, *a, **kw)
        except Exception as exc:
            # The class only: a provider's message can carry request detail.
            call["result"] = f"raised {type(exc).__name__}"
            raise
        call["result"] = "returned"
        return out

    LLMClient._complete_raw = _raw

    # The armed-turn consult's decision and its reason. Carriers import the function
    # inside their own functions, so replacing the module's name reaches them.
    from services.intent_service import armed_turn_consult as atc

    real_consult = atc.classify_armed_reply

    async def _consult(*a, **kw):
        decision = await real_consult(*a, **kw)
        switch.consults.append(
            {
                "lead_up": not switch.live,
                "outcome": getattr(decision.outcome, "name", str(decision.outcome)),
                "operation": decision.operation,
                "confidence": decision.confidence,
                "reason": decision.reason,
            }
        )
        return decision

    atc.classify_armed_reply = _consult

    real_route = ir.route

    async def _route(message, session_state=None, **kwargs):
        started = time.monotonic()
        if not switch.live:
            decision = ir.RoutingDecision(
                outcome="none", operation=None, confidence=0.95, rationale="", args={}
            )
        elif switch.dry:
            outcome, op, conf, *rest = DRY_ANSWERS.get(message, ("none", None, 0.95))
            decision = ir.RoutingDecision(
                outcome=outcome,
                operation=op,
                confidence=conf,
                rationale="",
                args=dict(rest[0]) if rest else {},
            )
        else:
            decision = await real_route(message, session_state, **kwargs)
        if switch.live:
            switch.router_calls.append(
                {
                    "ms": int((time.monotonic() - started) * 1000),
                    "caller": _label(switch),
                    "outcome": decision.outcome,
                    "operation": getattr(decision, "operation", None),
                    "operations": [
                        str(e.get("operation"))
                        for e in (getattr(decision, "operations", None) or [])
                    ],
                    "args": getattr(decision, "args", None),
                    "confidence": getattr(decision, "confidence", None),
                    # Issue 2792: what the router was shown about the open question
                    # on this call. Flags only, read from the rendered session-state
                    # block: whether it holds an OPEN QUESTION line, and whether that
                    # line carries the yes/no marker.
                    "shown_state": type(session_state).__name__,
                    "shown_open_question": "OPEN QUESTION"
                    in (getattr(session_state, "state_block", None) or ""),
                    "shown_as_confirm": "(yes/no confirm)"
                    in (getattr(session_state, "state_block", None) or ""),
                }
            )
        return decision

    ir.route = _route

    # Issue 2771: count the measured turns where the drop reused the armed-turn
    # consult's reading and asked the router nothing (PPM: report them apart). The
    # function exists only on a tree with that change; main counts none.
    from services.intent_service import inversion_live as il

    if hasattr(il, "read_op_named_by"):
        real_named = il.read_op_named_by
        real_claims = il.read_op_claims_turn

        async def _claims(*a, **kw):
            switch.in_claims += 1
            try:
                return await real_claims(*a, **kw)
            finally:
                switch.in_claims -= 1

        def _named(*a, **kw):
            if switch.live and not switch.in_claims:
                switch.reused_readings += 1
            return real_named(*a, **kw)

        il.read_op_claims_turn = _claims
        il.read_op_named_by = _named

    # 2026-12-22 (HOST, mail 01MAF68N3QSW217NNDJDSNYJ90): the reply's base prompt is
    # read through the app's lazy seed, which tried to insert a row for the harness
    # user on every floor reply and was refused (the user has no account row). The
    # seed is replaced with the row it would have made: flagged as the untouched
    # seed, so the reply's base is the neutral default, the same text the refused
    # insert fell back to. Nothing is sent to the database for it.
    from services.configuration.personalization_repository import (
        PersonalizationContextRepository,
    )

    async def _seeded(self, user_id, default_context):
        return SimpleNamespace(is_seeded_default=True, context=dict(default_context))

    PersonalizationContextRepository.get_or_seed_default = _seeded

    real_classify = service.intent_classifier.classify_multiple

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        if switch.fixed_intent is not None:
            intent = switch.fixed_intent
            return SimpleNamespace(
                intents=[intent],
                is_multi_intent=False,
                has_greeting=False,
                has_substantive_intent=intent.action != "chat",
                primary_intent=intent,
                secondary_intents=[],
            )
        switch.classifier_calls += 1
        return await real_classify(msg, context=context, user_id=user_id, session_id=session_id)

    service.intent_classifier.classify_multiple = _classify_multiple

    real_client = cf.ConversationalFloor._get_llm_client

    class _Counting:
        def __init__(self, inner):
            self._inner = inner

        async def complete(self, *a, **kw):
            switch.floor_calls += 1
            if switch.dry:
                return DRY_REPLY
            if not switch.live:
                raise RuntimeError("a lead-up turn reached the floor model")
            return await self._inner.complete(*a, **kw)

        def __getattr__(self, name):
            return getattr(self._inner, name)

    def _get(self):
        return _Counting(None if switch.dry else real_client(self))

    cf.ConversationalFloor._get_llm_client = _get

    from services.intent_service.todo_handlers import TodoIntentHandlers
    from services.intent_service.todo_select_resolve import OUTCOME_FAILED, TodoSelection

    real_selection = TodoIntentHandlers._resolve_list_selection

    async def _selection(self, message, user_id):
        # The list turn's own selector call. Held to "today's list" on a lead-up turn.
        if not switch.live or switch.dry:
            return TodoSelection(outcome=OUTCOME_FAILED)
        switch.selector_calls += 1
        return await real_selection(self, message, user_id)

    TodoIntentHandlers._resolve_list_selection = _selection

    # What "clear" means for this person: never said (the unit harness's default), so
    # the verb question is asked. Every other key goes to the real reader.
    from services.intent_service import verified_inference as vi
    from services.intent_service.reminder_clear import inference_key

    real_inference = vi.get_verified_inference

    async def _meaning(user_id, key, *a, **kw):
        if key == inference_key("clear"):
            return None
        return await real_inference(user_id, key, *a, **kw)

    vi.get_verified_inference = _meaning


def _fixed(message, action, category, targets=None):
    from services.domain.models import Intent

    context = {"original_message": message}
    if targets is not None:
        context["inversion_args"] = {"targets": list(targets)}
    return Intent(
        category=category,
        action=action,
        original_message=message,
        confidence=0.95,
        context=context,
    )


async def _lead_up(kind, switch, service, sid, store=None):
    """The turns before the measured one, with fixed answers. Returns the question asked."""
    from services.shared_types import IntentCategory

    async def say(message, action, category=IntentCategory.EXECUTION, targets=None):
        switch.fixed_intent = _fixed(message, action, category, targets)
        out = await service.process_intent(message=message, session_id=sid, user_id=USER)
        switch.fixed_intent = None
        return out.message

    async def miss(message):
        switch.fixed_intent = _fixed(message, "chat", IntentCategory.CONVERSATION)
        out = await service.process_intent(message=message, session_id=sid, user_id=USER)
        switch.fixed_intent = None
        return out.message

    if kind == "pick":
        asked = await say("delete a to-do", "delete_todo")
        assert asked.startswith("Which to-do should I delete?"), asked
        again = await miss("purple")
        assert again.startswith("Still not sure which to-do you mean"), again
    elif kind == "one or all":
        await say("show my to-dos", "list_todos")
        asked = await say("complete to-do 1", "complete_todo", targets=["1"])
        assert asked == '"review prs" is on your list 3 times. Complete one, or all 3?', asked
        again = await miss("the newest one")
        assert again == asked, again
    elif kind in ("fresh", "fresh clear", "fresh reminder", "fresh create", "fresh named"):
        return
    elif kind == "title question":
        # Issue 2773 step 1 (Arch's bars, mail 01MAFT9EC5AWJJNHSQYEVS80HK): the title
        # question is armed by the real create path, with the router's arguments fixed
        # to a date and no title. On an arm without the change the same turn stores a
        # to-do and arms nothing; that write is the lead-up's, not the measured turn's.
        message = "create a to-do for tomorrow"
        intent = _fixed(message, "create_todo", IntentCategory.EXECUTION)
        intent.context["inversion_args"] = {"due": "tomorrow"}
        switch.fixed_intent = intent
        await service.process_intent(message=message, session_id=sid, user_id=USER)
        switch.fixed_intent = None
        store.writes.clear()
        try:
            from services.intent_service import todo_title_question as tq
        except ImportError:
            return
        armed = service.workflow_offer_service.peek_pending_offer(sid, user_id=USER)
        armed_kind = ((armed or {}).get("pending_action") or {}).get("kind")
        assert armed_kind == tq.TODO_TITLE_QUESTION_KIND, armed_kind
    elif kind in ("reminder task", "reminder task reasked"):
        asked = await say("remind me", "create_reminder")
        assert asked.startswith("I didn't catch what you'd like to be reminded about."), asked
        if kind.endswith("reasked"):
            # A tree where a plain "none" still binds the reply as the task (main,
            # before issue 2782's change) cannot reach this state: the row is for a
            # candidate that asks again.
            again = await miss("hmm, let me think")
            assert "for example: 'review the beta notes'" in again, again
            assert store is None or store.writes == [], store.writes
    elif kind == "reminder time":
        asked = await say("remind me to review the beta notes at 25:99", "create_reminder")
        assert "When should I remind you?" in asked, asked
    elif kind == "grouped confirm":
        asked = await say("delete review prs", "delete_todo", targets=["name:review prs"])
        assert asked == 'Delete one of your 3 "review prs" to-dos? (yes/no)', asked
    elif kind in ("first clear verb", "first clear verb missed"):
        asked = await say("clear the call mom todos", "complete_todo")
        assert "Before I touch these" in asked, asked
        armed = service.workflow_offer_service.peek_pending_offer(sid, user_id=USER)
        assert not armed["pending_action"].get("clear_todos_resolver"), "clear_todos' question"
        if kind.endswith("missed"):
            again = await miss("the overdue one")
            assert again.startswith("I didn't catch that as an answer"), again
    elif kind == "reminder list":
        shown = await say("show my reminders", "list_reminders_query", IntentCategory.QUERY)
        assert "call the dentist" in shown and "send the invites" in shown, shown
    elif kind == "clear todos verb":
        # Issue 2750: clear_todos' OWN verb question (``clear_todos_resolver``), the
        # one a dispatched clear arms. The lead-up names clear_todos with a fixed
        # reading and runs under the documented set, because the resolver re-checks
        # that the operations it resolves to are live before it asks.
        os.environ[LIVE_ENV] = DOCUMENTED_SET
        message = "clear the call mom todos"
        intent = _fixed(message, "clear_todos", IntentCategory.EXECUTION, ["name:call mom"])
        switch.fixed_intent = intent
        out = await service.process_intent(message=message, session_id=sid, user_id=USER)
        switch.fixed_intent = None
        os.environ[LIVE_ENV] = ARMING_SET
        armed = service.workflow_offer_service.peek_pending_offer(sid, user_id=USER)
        marked = ((armed or {}).get("pending_action") or {}).get("clear_todos_resolver")
        assert marked, (out.message, armed)
    elif kind == "clear verb":
        from services.intent_service import delete_todo_pick as dtp
        from services.intent_service.reminder_clear import _due_iso

        t = store.todos
        lines = [t[:4], t[4:]]
        record = dtp._pick_offer(
            USER,
            "todo",
            [line[0].id for line in lines],
            [line[0].text for line in lines],
            [_due_iso(line[0], "todo") for line in lines],
            "clear the ninth one",
            "q",
            copies=[len(line) for line in lines],
            display=["call mom (×4)", "call mom tomorrow (×2)"],
            verb=dtp.VERB_CLEAR,
            line_ids=[[x.id for x in line] for line in lines],
        )
        service.workflow_offer_service.set_pending_offer(sid, record, user_id=USER)
        asked = await miss("the overdue one")
        assert asked.startswith("You want to clear the "), asked
    elif kind in DROP_KINDS:
        await _arm_drop_kind(kind, say, service, sid, store)
    else:
        shown = await say("show my to-dos", "list_todos")
        assert shown.startswith("You have 5 open to-dos."), shown


# Issue 2771: the eight question kinds of the measured sample, and the ``kind`` each
# must leave armed before the measured turn.
DROP_KINDS = {
    "batch delete": "todo_batch_delete",
    "batch complete": "todo_batch_complete",
    "clear delete confirm": "reminder_clear_delete_confirmation",
    "consent check": "consent_check",
    "floor bound offer": "floor_bound_offer",
    "standup todo offer": "standup_todo_offer",
    "add project offer": "add_project_offer_question",
    "link repo repository": "link_repo_repository_question",
}


async def _arm_drop_kind(kind, say, service, sid, store):
    """Arm one of issue 2771's eight kinds. Two are armed by real turns with fixed
    classifier answers. Six are armed with the record their own module builds, set
    as that module sets it; nothing in a record is written by hand."""
    from datetime import datetime, timezone

    from services.shared_types import IntentCategory

    offers = service.workflow_offer_service
    if kind == "batch complete":
        shown = await say("show my to-dos", "list_todos")
        assert shown.startswith("You have 5 open to-dos."), shown
        # The shown list has three lines: "review prs" (×3), "urgent task", "renew the
        # domain". Two lines that are single to-dos ask the batch confirm.
        asked = await say("complete to-dos 2 and 3", "complete_todo", targets=["2", "3"])
        assert "?" in asked, asked
    elif kind == "batch delete":
        from uuid import UUID

        intent = _fixed(
            "delete urgent task", "delete_todo", IntentCategory.EXECUTION, ["name:urgent task"]
        )
        out = await service.todo_handlers.handle_delete_todo_targets(
            intent, sid, UUID(USER), offers, USER
        )
        assert out is not None and out[1] is True, out
    elif kind == "clear delete confirm":
        from services.intent_service import reminder_clear as rc

        todos = store.todos
        record = rc._delete_confirmation_offer(
            USER,
            "delete",
            "todo",
            [t.id for t in todos],
            [t.text for t in todos],
            "delete all my to-dos",
            question=rc.variant_three_question(len(todos), "delete", "todo"),
        )
        offers.set_pending_offer(sid, record, user_id=USER)
    elif kind == "consent check":
        from services.intent_service.consent_gate import build_consent_check_offer
        from services.intent_service.workflow_dispatcher import get_action_workflows
        from services.intent_service.write_confirm_words import WriteAskRequest, resolve_write_ask

        message = "add a to-do to renew the passport"
        intent = _fixed(message, "create_todo", IntentCategory.EXECUTION)
        intent.context["inversion_args"] = {"text": "renew the passport"}
        ask = await resolve_write_ask(
            get_action_workflows()["create_todo"],
            WriteAskRequest(
                intent=intent,
                message=message,
                intent_service=service,
                principal=USER,
                session_id=sid,
                user_id=USER,
            ),
        )
        assert ask.words is not None, ask
        offers.set_pending_offer(
            sid, build_consent_check_offer(intent, ask.words).offer, user_id=USER
        )
    elif kind == "floor bound offer":
        from services.intent_service import unarmed_offer as uo

        family, command = uo.bind_catalogued_command("add a project called Atlas")
        record = uo.build_floor_bound_offer_record(
            command=command,
            question=uo.ARMED_QUESTION_FORM.format(command=command),
            action=family.name,
            user_id=USER,
        )
        offers.set_pending_offer(sid, record, user_id=USER)
    elif kind == "standup todo offer":
        from services.intent_service.standup_todo_offer import build_overdue_todo_offer

        todo = store.todos[3]
        todo.due_date = datetime(2020, 12, 19, tzinfo=timezone.utc)
        built = build_overdue_todo_offer(USER, sid, todo, more_overdue=0)
        assert built is not None
        offers.set_pending_offer(sid, built.offer, user_id=USER)
    elif kind == "add project offer":
        from services.intent_service.add_project_clarify import build_add_project_offer

        record = build_add_project_offer(
            question="Are you ready to set up your first project?", user_id=USER
        )
        offers.set_pending_offer(sid, record, user_id=USER)
    elif kind == "link repo repository":
        from services.intent_service import link_repo_ask as lra

        asked = lra.arm_which_repository(
            offers,
            sid,
            USER,
            SimpleNamespace(id=uuid4(), name="Atlas"),
            "link a repository to Atlas",
        )
        assert asked, asked
    armed = offers.peek_pending_offer(sid, user_id=USER)
    armed_kind = ((armed or {}).get("pending_action") or {}).get("kind")
    assert armed_kind == DROP_KINDS[kind], (kind, armed_kind)


def _klass(reply, intent_data):
    if reply == f"{LINE}\n\n{TAIL}":
        return "ended in code"
    data = intent_data or {}
    # Issue 2757 (CXO): the grouped confirm's closing said ahead of the reply.
    lead = "line, then " if reply.startswith(f"{LINE}\n\n") else ""
    if data.get("floor_hit"):
        return f"{lead}floor"
    if reply.startswith(DELETE_LIST_HEAD):
        return "delete list"
    return f"{lead}op:{data.get('action')}"


async def _run(out_dir):
    from services.domain.llm_domain_service import LLMDomainService
    from services.intent.intent_service import IntentService
    from services.intent_service import conversation_context as cc
    from services.intent_service.classifier import IntentClassifier
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    from services.intent_service.inversion_live import unrecognized_flag_tokens
    from services.intent_service.inversion_router import derive_routing_grammar

    cats = frozenset(t.strip().upper() for t in MEASURED_SET.split(",") if t.strip())
    unknown = unrecognized_flag_tokens(cats, derive_routing_grammar())
    if not cats or unknown:
        raise SystemExit(f"the measured turn's live set names nothing for: {unknown or 'empty'}")
    print(f"LIVE SET for the measured turn: {len(cats)} tokens, all recognised.")
    if args.dry_run:
        llm = None
    else:
        llm = LLMDomainService()
        await llm.initialize()
    service = IntentService(intent_classifier=IntentClassifier(llm_service=llm))
    switch = _Switch(args.dry_run)
    _install(switch, service)
    fh = None
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        fh = (out_dir / "whole-turn.jsonl").open("a")
    tally = collections.defaultdict(collections.Counter)
    calls_by_task = collections.defaultdict(collections.Counter)
    reasons = collections.defaultdict(collections.Counter)
    for sample in range(1, args.samples + 1):
        for key, kind, message in rows:
            store = _Store(kind)
            store.install()
            cc._conversation_contexts.clear()
            switch.reset()
            sid = f"measure-2746-{uuid4()}"
            os.environ[LIVE_ENV] = ARMING_SET
            await _lead_up(kind, switch, service, sid, store)
            assert store.writes == [], store.writes
            # Issue 2771: the open question's kind and its declared effect, read from
            # the registry before the measured turn (the release line follows it).
            from services.intent_service.acceptance import declared_axes_for_workflow

            _open = service.workflow_offer_service.peek_pending_offer(sid, user_id=USER) or {}
            open_kind = (_open.get("pending_action") or {}).get("kind")
            _axes = declared_axes_for_workflow(_open.get("workflow_type"))
            open_effect = getattr(_axes[0], "name", str(_axes[0])) if _axes else None
            os.environ[LIVE_ENV] = MEASURED_SET
            switch.live = True
            if args.dry_run:
                from services.shared_types import IntentCategory

                # Run 3's real classifier read "show my to-dos" as STATUS / show_todos.
                if message == "show my to-dos":
                    switch.fixed_intent = _fixed(message, "show_todos", IntentCategory.STATUS)
                else:
                    switch.fixed_intent = _fixed(message, "chat", IntentCategory.CONVERSATION)
            turn_started = time.monotonic()
            result = await service.process_intent(message=message, session_id=sid, user_id=USER)
            turn_ms = int((time.monotonic() - turn_started) * 1000)
            switch.live = False
            armed = service.workflow_offer_service.peek_pending_offer(sid, user_id=USER)
            armed_kind = ((armed or {}).get("pending_action") or {}).get("kind") or (
                armed or {}
            ).get("workflow_type")
            data = result.intent_data or {}
            klass = _klass(result.message, data)
            consult = [c for c in switch.router_calls if c["caller"] == "consult"]
            consult_said = (
                "no consult"
                if not consult
                else (
                    str(consult[-1]["operation"])
                    if consult[-1]["outcome"] == "operation"
                    else consult[-1]["outcome"].upper()
                )
            )
            line = ""
            if kind == "reminder time":
                said = (
                    "whole"
                    if result.message.startswith(NOT_SAVED_LINE + "\n\n")
                    else "first sentence"
                    if result.message.startswith(NOT_SAVED_SENTENCE + "\n\n")
                    else "none"
                )
                line = f" | not-saved line: {said}"
            tally[key][
                f"{klass} | consult: {consult_said} | writes: {len(store.writes)}"
                f" | armed after: {armed_kind or 'nothing'}{line}"
            ] += 1
            handler = [c for c in switch.router_calls if c["caller"] == "handler"]
            if consult and handler:
                # Arch (mail 01MACJHC8JBD99A5GV7XPVTV37): count the turns where the
                # handler's read and the consult's read of one message differ. No bar.
                tally[key]["__both_reads"] += 1
                if (handler[-1]["outcome"], handler[-1]["operation"]) != (
                    consult[-1]["outcome"],
                    consult[-1]["operation"],
                ):
                    tally[key]["__reads_differ"] += 1
            tally[key]["__model_calls"] += (
                len(switch.router_calls)
                + switch.floor_calls
                + switch.classifier_calls
                + switch.selector_calls
            )
            # Calls that reached a provider, by task type: the measured turn's and
            # the lead-up's apart. The step counts above count code steps; a step
            # answered without a provider call (a cache, a short-circuit) shows as
            # a step with no call of its task type here.
            measured = collections.Counter(
                f"{c['task_type']} ({c['result']})"
                for c in switch.provider_calls
                if not c["lead_up"]
            )
            lead_up = collections.Counter(
                f"{c['task_type']} ({c['result']})" for c in switch.provider_calls if c["lead_up"]
            )
            for task_type, count in measured.items():
                calls_by_task[key][task_type] += count
            for task_type, count in lead_up.items():
                calls_by_task[key][f"lead-up:{task_type}"] += count
            for c in switch.consults:
                if not c["lead_up"]:
                    reasons[key][f"{c['outcome']}:{c['operation']}:{c['reason']}"] += 1
            if fh is not None:
                fh.write(
                    json.dumps(
                        {
                            "row": key,
                            "kind": kind,
                            "message": message,
                            "sample": sample,
                            "class": klass,
                            "turn_ms": turn_ms,
                            "reused_readings": switch.reused_readings,
                            "open_kind": open_kind,
                            "open_effect": open_effect,
                            "release_line": result.message.startswith(LINE),
                            "router_calls": switch.router_calls,
                            "floor_calls": switch.floor_calls,
                            "classifier_calls": switch.classifier_calls,
                            "selector_calls": switch.selector_calls,
                            "provider_calls": switch.provider_calls,
                            "consults": switch.consults,
                            "category": data.get("category"),
                            "action": data.get("action"),
                            "floor_hit": bool(data.get("floor_hit")),
                            "writes": store.writes,
                            "armed_after": armed_kind,
                            "reply": result.message,
                        },
                        ensure_ascii=False,
                        default=str,
                    )
                    + "\n"
                )
                fh.flush()
    if fh is not None:
        fh.close()
    label = "DRY" if args.dry_run else "TURN"
    for key, _kind, _message in rows:
        calls = tally[key].pop("__model_calls")
        both = tally[key].pop("__both_reads", 0)
        differ = tally[key].pop("__reads_differ", 0)
        cells = "; ".join(f"[{name}] x{count}" for name, count in tally[key].most_common())
        print(
            f"{label}: {key} | {cells} | model calls: {calls}"
            f" | router read twice: {both}, the two reads differ: {differ}"
        )
        by_task = "; ".join(f"{t} x{n}" for t, n in sorted(calls_by_task[key].items()))
        said = "; ".join(f"[{r}] x{n}" for r, n in reasons[key].most_common())
        print(f"  provider calls: {by_task or 'none'}")
        print(f"  consult (outcome:operation:reason): {said or 'none'}")


turns = len(rows) * args.samples
if args.dry_run:
    print(
        f"DRY RUN: nothing sent. {len(rows)} rows x {args.samples} = {turns} measured turns;"
        f" at most {turns * CALLS_PER_TURN} model calls."
    )
    asyncio.run(_run(Path(args.out) if args.out else None))
else:
    from dev_key_binding import developer_keys_bound

    with developer_keys_bound(
        providers=("anthropic",),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        planned_calls=turns * CALLS_PER_TURN,
        require=True,
    ):
        asyncio.run(_run(Path(args.out)))
