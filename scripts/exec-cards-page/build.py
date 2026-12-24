#!/usr/bin/env python3
"""Check Exec's cards file and put it into the page.

From Janus's kit (designinproduct docs/conventions/attention-cards-kit/). The built page is not committed.

  python3 build.py --cards CARDS.json --out index.html --agent Exec --title "What needs you" --sprint 5 --below BELOW.html [--banner "One line."]

CARDS.json is the feed: {"as_of": "...", "cards": [...]}. The build stops on a bad card and names it.
"""

import argparse
import html
import json
import pathlib
import sys

NEED = {
    "approve": ["what"],
    "pick": ["options"],
    "write": ["prompt", "placeholder"],
    "read": ["discuss"],
    "misc": ["done"],
    "guided": ["steps"],
}
EFFORT = {"click", "minutes", "sitting", "writing"}
REASON = {"due", "overdue", "blocking", "waiting", "new", "chosen"}
FIELDS = [
    "id",
    "project",
    "poc",
    "owner",
    "type",
    "essence",
    "hover",
    "why",
    "briefing",
    "context",
    "ask",
    "effort",
]


def problems(cards):
    seen = set()
    for n, c in enumerate(cards, 1):
        name = c.get("id") or f"card {n}"
        for f in FIELDS:
            if f not in c:
                yield f'{name}: no "{f}"'
        if name in seen:
            yield f"{name}: id used twice"
        seen.add(name)
        if "/" in name:
            yield f'{name}: an id cannot contain "/"'
        kind, ask = c.get("type"), c.get("ask") or {}
        if kind not in NEED:
            yield f'{name}: type "{kind}" is not one of {sorted(NEED)}'
        else:
            for f in NEED[kind]:
                if not ask.get(f):
                    yield f"{name}: a {kind} card needs ask.{f}"
            if kind == "pick" and sum(bool(o.get("rec")) for o in ask.get("options", [])) > 1:
                yield f"{name}: more than one option marked rec"
            if kind == "read" and not c.get("context"):
                yield f"{name}: a read card needs a context link"
        if c.get("effort") not in EFFORT:
            yield f'{name}: effort "{c.get("effort")}" is not one of {sorted(EFFORT)}'
        why = c.get("why") or {}
        if why.get("reason") not in REASON or not why.get("text"):
            yield f"{name}: why needs a reason from {sorted(REASON)} and a text"
        if c.get("context") and not c.get("ctxlabel"):
            yield f"{name}: the context link has no ctxlabel"


def main():
    a = argparse.ArgumentParser()
    for f in ("cards", "out", "agent"):
        a.add_argument("--" + f, required=True)
    a.add_argument("--title", default="What needs you")
    a.add_argument("--banner", default="")
    a.add_argument("--sprint", type=int, required=True)
    a.add_argument("--below", required=True, help="HTML file that goes below the cards")
    a.add_argument("--page", default=str(pathlib.Path(__file__).with_name("page.html")))
    a = a.parse_args()
    feed = json.loads(pathlib.Path(a.cards).read_text())
    bad = list(problems(feed["cards"]))
    if bad:
        sys.exit("Not built:\n  " + "\n  ".join(bad))
    cards = sorted(feed["cards"], key=lambda c: c.get("rank", 999))
    page = pathlib.Path(a.page).read_text()
    for k, v in {
        "TITLE": a.title,
        "AGENT": a.agent,
        "STAMP": "Updated " + feed["as_of"] + ".",
        "BANNER": a.banner,
    }.items():
        page = page.replace(f"__{k}__", html.escape(v))
    page = page.replace("__SPRINT__", str(a.sprint)).replace(
        "__BELOW__", pathlib.Path(a.below).read_text()
    )
    page = page.replace(
        "__CARDS__", json.dumps(cards, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    )
    pathlib.Path(a.out).write_text(page)
    print(f"Built {a.out}: {len(cards)} cards")


if __name__ == "__main__":
    main()
