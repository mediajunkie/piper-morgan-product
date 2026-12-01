"""Issue 2493: the "Default repository" select on Settings, Integrations, GitHub tells
the truth about the stored default, and a choice made there counts.

Seen on beta 10cfe00718 (Web, 2026-12-01): one repository listed, and the select
offering only its placeholder, while a chat write with no repository named went to a
saved default. The select listed only TICKED repositories, and showed a saved default
only when its box was ticked. So the page said "none" while Piper wrote to one (gap B,
Arch: a status must come from the same source the action uses), and with one connected
repository the select looked broken (gap A, CXO).

What the page does now (Arch's mechanism, mails 01M8SXDMER and 01M8SXXM2Q; CXO's words,
mail 01M8SYK0VE):
- a default the PERSON designated is listed and selected, marked when its box is not
  ticked;
- a default PIPER picked, or an older one with no source, is never pre-selected: a line
  beside the select says what Piper reads from, and the placeholder asks for a choice;
- picking a repository in the select fires a change event, and only then does Save say
  the default was chosen (``default_confirmed``), which makes it the person's;
- saving the boxes with nothing picked sends a Piper-picked default unchanged and
  unconfirmed.

Layer: the page's own script run in node against a small stand-in for the select, the
line, the checkbox list, the preferences read and ``fetch``. Not a browser, not beta.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).resolve().parents[3] / "templates" / "settings_github.html"

NONE_TICKED = "Tick a repository above to choose a default"
PLACEHOLDER = "Select a default repository..."
CHOOSE = "Choose a default for changes"
SAVED_UNTICKED = "(your saved default; not ticked above)"
READING_TICKED = "(picked by Piper; used for reading only). Choose a default for changes."
READING_UNTICKED = (
    "(picked by Piper; used for reading only; not ticked above). "
    "Tick it, then choose a default for changes."
)

_HARNESS = r"""
const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const input = JSON.parse(process.argv[3]);
function slice(from, to) {
  const start = html.indexOf(from);
  const end = html.indexOf(to, start);
  if (start < 0 || end < 0) { throw new Error("could not find " + from); }
  return html.slice(start, end);
}
const selectCode = slice("// Issue 2493 (CXO's words, 2026-12-01).", "async function loadGitHubPreferences()");
const saveCode = slice("async function saveGitHubPreferences()", "\n      // #1582: escapeHtml");
const select = {
  options: [],
  _value: "",
  set innerHTML(v) { this.options = []; this._value = ""; },
  get innerHTML() { return ""; },
  appendChild(o) { this.options.push(o); if (o.selected) this._value = o.value; },
  // Like a real select: a value with no matching option is not taken.
  set value(v) { if (this.options.some(o => o.value === v)) this._value = v; },
  get value() { return this._value; },
};
select._value = input.current || "";
if (input.current) { select.options.push({ value: input.current, textContent: input.current }); }
const line = {
  hidden: true, children: [],
  set textContent(v) { this.children = v ? [{ text: String(v) }] : []; },
  get textContent() { return this.children.map(c => c.text).join(""); },
  appendChild(c) { this.children.push(c); },
};
const document = {
  getElementById(id) {
    if (id === "default-repository-select") return select;
    if (id === "default-repository-reading-line") return line;
    throw new Error("unexpected element " + id);
  },
  createElement(tag) {
    if (tag === "option") return { value: "", textContent: "", selected: false };
    if (tag === "code") return { tag: "code", text: "", set textContent(v) { this.text = String(v); }, get textContent() { return this.text; } };
    throw new Error("unexpected tag " + tag);
  },
  createTextNode(t) { return { text: String(t) }; },
  querySelectorAll() { return input.ticked.map(v => ({ value: v })); },
};
let reads = 0;
const posts = [];
const toasts = [];
const loadedRepositories = input.listed.map(n => ({ full_name: n }));
const loadGitHubPreferences = async () => { reads += 1; return input.prefs; };
const fetch = async (url, init) => { posts.push(JSON.parse(init.body)); return { ok: true, json: async () => ({}) }; };
const Toast = { show(kind, title, text) { toasts.push([kind, text]); } };
const api = new Function(
  "document", "loadedRepositories", "loadGitHubPreferences", "fetch", "Toast",
  "let prefsLoadFailed = false; let appNotInstalled = false;\n" +
  "function parseApiDetail(d, f) { return f; }\n" +
  selectCode + "\n" + saveCode +
  "\nreturn { updateDefaultDropdown, defaultRepositoryChosen, saveGitHubPreferences };"
)(document, loadedRepositories, loadGitHubPreferences, fetch, Toast);
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  for (let i = 0; i < (input.calls || 1); i++) { api.updateDefaultDropdown(); }
  await wait(20);
  for (let i = 0; i < (input.then || 0); i++) { api.updateDefaultDropdown(); }
  await wait(20);
  if (input.pick) {
    // What a person does: choose an option, which fires the select's change event.
    select.value = input.pick;
    api.defaultRepositoryChosen();
  }
  if (input.rebuild_after_pick) { api.updateDefaultDropdown(); await wait(20); }
  if (input.save) { await api.saveGitHubPreferences(); }
  console.log(JSON.stringify({
    options: select.options.map(o => [o.value, o.textContent]),
    value: select.value,
    line: line.hidden ? null : line.textContent,
    lineHasCode: line.children.some(c => c.tag === "code"),
    reads, posts, toasts,
  }));
})();
"""


def _run(tmp_path, **case):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed; the source pins below still ran")
    harness = tmp_path / "harness.js"
    harness.write_text(_HARNESS)
    out = subprocess.run(
        [node, str(harness), str(TEMPLATE), json.dumps(case)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout.strip().splitlines()[-1])


REPO = "pipermorgan/piper-test"
OTHER = "pipermorgan/other"


def _user(repo):
    return {"default_repository": repo, "default_repository_source": "user"}


def _auto(repo, source="auto"):
    return {"default_repository": repo, "default_repository_source": source}


# ── a default the person designated ─────────────────────────────────────────────


def test_the_served_case_a_saved_default_whose_box_is_not_ticked_is_shown(tmp_path):
    """seat-github-1 on 2026-12-01: one repository listed, none ticked, a default the
    person designated (by answering the which-repository question in chat). The select
    shows it, marked, and is set to it. No reading line: it is their own."""
    out = _run(tmp_path, listed=[REPO], ticked=[], prefs=_user(REPO))
    assert out["value"] == REPO
    assert out["options"] == [["", NONE_TICKED], [REPO, f"{REPO} {SAVED_UNTICKED}"]]
    assert out["line"] is None


def test_the_persons_default_is_selected_unmarked_when_ticked(tmp_path):
    out = _run(tmp_path, listed=[REPO, OTHER], ticked=[REPO, OTHER], prefs=_user(OTHER))
    assert out["options"] == [["", PLACEHOLDER], [REPO, REPO], [OTHER, OTHER]]
    assert out["value"] == OTHER and out["line"] is None


def test_the_persons_default_is_shown_beside_other_ticked_repositories(tmp_path):
    out = _run(tmp_path, listed=[REPO, OTHER], ticked=[OTHER], prefs=_user(REPO))
    assert out["options"] == [
        ["", PLACEHOLDER],
        [OTHER, OTHER],
        [REPO, f"{REPO} {SAVED_UNTICKED}"],
    ]
    assert out["value"] == REPO


# ── nothing stored ──────────────────────────────────────────────────────────────


def test_nothing_ticked_and_nothing_saved_says_what_to_do(tmp_path):
    out = _run(tmp_path, listed=[REPO], ticked=[], prefs={"default_repository": None})
    assert out["value"] == "" and out["options"] == [["", NONE_TICKED]]
    assert out["line"] is None


def test_something_ticked_and_nothing_saved_keeps_the_old_placeholder(tmp_path):
    out = _run(tmp_path, listed=[REPO], ticked=[REPO], prefs={"default_repository": None})
    assert out["options"] == [["", PLACEHOLDER], [REPO, REPO]] and out["value"] == ""


# ── a default Piper picked is never pre-selected, and the page still says what is ──


@pytest.mark.parametrize("source", ["auto", None, "something-else"])
def test_a_default_piper_picked_is_not_selected_and_the_line_names_it(tmp_path, source):
    ticked = _run(tmp_path, listed=[REPO, OTHER], ticked=[REPO, OTHER], prefs=_auto(REPO, source))
    assert ticked["value"] == "", "a Piper-picked default must not be pre-selected"
    assert ticked["options"] == [["", CHOOSE], [REPO, REPO], [OTHER, OTHER]]
    assert ticked["line"] == f"Piper is reading from {REPO} {READING_TICKED}"
    assert ticked["lineHasCode"] is True

    unticked = _run(tmp_path, listed=[REPO, OTHER], ticked=[OTHER], prefs=_auto(REPO, source))
    assert unticked["value"] == ""
    assert unticked["options"] == [["", CHOOSE], [OTHER, OTHER]]
    assert unticked["line"] == f"Piper is reading from {REPO} {READING_UNTICKED}"

    none_ticked = _run(tmp_path, listed=[REPO], ticked=[], prefs=_auto(REPO, source))
    assert none_ticked["options"] == [["", NONE_TICKED]] and none_ticked["value"] == ""
    assert none_ticked["line"] == f"Piper is reading from {REPO} {READING_UNTICKED}"


# ── a choice counts only when the person made it ────────────────────────────────


def test_picking_pipers_repository_and_saving_confirms_it(tmp_path):
    """The dead end this closes: a person who wants the repository Piper picked as
    their default for changes can say so on the Settings page."""
    out = _run(
        tmp_path,
        listed=[REPO, OTHER],
        ticked=[REPO, OTHER],
        prefs=_auto(REPO),
        pick=REPO,
        save=True,
    )
    assert out["posts"] == [
        {
            "selected_repositories": [REPO, OTHER],
            "default_repository": REPO,
            "default_confirmed": True,
        }
    ]
    # Saved: it is theirs now, so the page stops saying Piper picked it.
    assert out["line"] is None and out["value"] == REPO
    assert out["options"][0] == ["", PLACEHOLDER]


def test_saving_the_boxes_with_nothing_picked_sends_pipers_pick_unconfirmed(tmp_path):
    """A leftover can never confirm: nothing is pre-selected, the load and the rebuilds
    set no flag, and the stored default goes back as it was."""
    out = _run(
        tmp_path, listed=[REPO, OTHER], ticked=[REPO, OTHER], prefs=_auto(REPO), then=2, save=True
    )
    assert out["value"] == ""
    assert out["posts"] == [
        {
            "selected_repositories": [REPO, OTHER],
            "default_repository": REPO,
            "default_confirmed": False,
        }
    ]
    assert out["toasts"][-1][0] == "success"


def test_saving_the_persons_own_default_untouched_is_not_a_confirmation(tmp_path):
    out = _run(tmp_path, listed=[REPO], ticked=[REPO], prefs=_user(REPO), then=1, save=True)
    assert out["posts"][0]["default_repository"] == REPO
    assert out["posts"][0]["default_confirmed"] is False


def test_a_pick_survives_a_rebuild_and_is_still_confirmed(tmp_path):
    out = _run(
        tmp_path,
        listed=[REPO, OTHER],
        ticked=[REPO, OTHER],
        prefs=_auto(REPO),
        pick=OTHER,
        rebuild_after_pick=True,
        save=True,
    )
    assert out["value"] == OTHER
    assert out["posts"][0]["default_repository"] == OTHER
    assert out["posts"][0]["default_confirmed"] is True


def test_nothing_stored_and_nothing_picked_still_asks_for_a_default(tmp_path):
    out = _run(
        tmp_path, listed=[REPO], ticked=[REPO], prefs={"default_repository": None}, save=True
    )
    assert out["posts"] == []
    assert out["toasts"][-1] == ["warning", "Please select a default repository"]


def test_the_preferences_are_read_once_however_often_the_select_rebuilds(tmp_path):
    out = _run(tmp_path, listed=[REPO], ticked=[], prefs=_user(REPO), calls=1, then=3)
    assert out["reads"] == 1
    assert [o for o in out["options"] if o[0] == REPO] == [[REPO, f"{REPO} {SAVED_UNTICKED}"]]


# ── the words and the wiring ────────────────────────────────────────────────────


def test_the_words_on_the_page():
    """CXO's words (issue 2493; mails 01M8SX9E1P and 01M8SYK0VE)."""
    src = TEMPLATE.read_text(encoding="utf-8")
    assert f"const DEFAULT_REPOSITORY_NONE_TICKED = '{NONE_TICKED}';" in src
    assert f"const DEFAULT_REPOSITORY_PLACEHOLDER = '{PLACEHOLDER}';" in src
    assert f"const DEFAULT_REPOSITORY_CHOOSE_FOR_CHANGES = '{CHOOSE}';" in src
    assert f"' {READING_TICKED}';" in src
    assert f"' {READING_UNTICKED}';" in src
    assert (
        "Used when a chat command or workflow doesn't name a repository. "
        "Only repositories you have ticked above can be chosen.</p>"
    ) in src


def test_only_the_selects_change_event_sets_the_flag():
    """Arch's pin: the page sets the flag only after a change event. One assignment to
    true, inside the handler the select's ``onchange`` names; a rebuild and the load
    do not call it."""
    src = TEMPLATE.read_text(encoding="utf-8")
    assert src.count("defaultRepositoryChosenThisVisit = true") == 1
    assert '<select id="default-repository-select" onchange="defaultRepositoryChosen()">' in src
    assert src.count("defaultRepositoryChosen()") == 2  # the onchange and the definition
    start = src.index("function updateDefaultDropdown")
    body = src[start : src.index("function getSelectedRepositoryFullNames", start)]
    assert "defaultRepositoryChosen" not in body
    # The repository name reaches the page as text, never as markup.
    assert "name.textContent = saved.repository;" in src
    assert "innerHTML = ''" in body and "innerHTML = '<option" not in body
