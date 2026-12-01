"""Issue 2493: the "Default repository" select on Settings, Integrations, GitHub tells
the truth about the saved default.

Seen on beta 10cfe00718 (Web, 2026-12-01): one repository listed, and the select
offering only its placeholder, while a chat write with no repository named went to a
saved default. The select listed only TICKED repositories, and showed a saved default
only when its box was ticked. So the page said "none" while Piper wrote to one (gap B,
Arch: a status must come from the same source the action uses), and with one connected
repository the select looked broken (gap A, CXO).

Layer: the page's own ``updateDefaultDropdown`` run in node against a small stand-in
for the select, the checkbox list and the preferences read. Not a browser, not beta.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).resolve().parents[3] / "templates" / "settings_github.html"

NONE_TICKED = "Tick a repository above to choose a default"
PLACEHOLDER = "Select a default repository..."
SAVED = "your saved default"
UNTICKED = "not ticked above"
#: Arch's meaning, standing in for CXO's words (owed, mail 01M8SXHGBY). The pin reads the
#: constant from the page, so her words change one line there and none here.
AUTO = "picked automatically; used for changes only once you choose it"

_HARNESS = r"""
const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const input = JSON.parse(process.argv[3]);
const start = html.indexOf("// Issue 2493 (CXO's words, 2026-12-01).");
const end = html.indexOf("async function loadGitHubPreferences()");
if (start < 0 || end < 0 || end < start) { throw new Error("could not find the select's code"); }
const code = html.slice(start, end);
function option() {
  return { value: "", textContent: "", selected: false };
}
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
const document = {
  getElementById(id) {
    if (id !== "default-repository-select") throw new Error("unexpected element " + id);
    return select;
  },
  createElement(tag) { if (tag !== "option") throw new Error("unexpected tag " + tag); return option(); },
  querySelectorAll() { return input.ticked.map(v => ({ value: v })); },
};
let reads = 0;
const loadedRepositories = input.listed.map(n => ({ full_name: n }));
const loadGitHubPreferences = async () => { reads += 1; return input.prefs; };
const run = new Function(
  "document", "loadedRepositories", "loadGitHubPreferences",
  code + "\nreturn updateDefaultDropdown;"
)(document, loadedRepositories, loadGitHubPreferences);
for (let i = 0; i < (input.calls || 1); i++) { run(); }
setTimeout(() => {
  for (let i = 0; i < (input.then || 0); i++) { run(); }
  setTimeout(() => {
    console.log(JSON.stringify({
      options: select.options.map(o => [o.value, o.textContent]),
      value: select.value,
      reads,
    }));
  }, 30);
}, 30);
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


def test_the_served_case_a_saved_default_whose_box_is_not_ticked_is_shown(tmp_path):
    """seat-github-1 on 2026-12-01: one repository listed, none ticked, a default the
    person designated (by answering the which-repository question in chat). The select
    shows it, marked, and is set to it."""
    out = _run(tmp_path, listed=[REPO], ticked=[], prefs=_user(REPO))
    assert out["value"] == REPO
    assert out["options"] == [["", NONE_TICKED], [REPO, f"{REPO} ({SAVED}; {UNTICKED})"]]


def test_nothing_ticked_and_nothing_saved_says_what_to_do(tmp_path):
    out = _run(tmp_path, listed=[REPO], ticked=[], prefs={"default_repository": None})
    assert out["value"] == ""
    assert out["options"] == [["", NONE_TICKED]]


def test_a_ticked_repository_is_offered_and_the_persons_default_is_selected_unmarked(tmp_path):
    out = _run(tmp_path, listed=[REPO, OTHER], ticked=[REPO, OTHER], prefs=_user(OTHER))
    assert out["options"] == [["", PLACEHOLDER], [REPO, REPO], [OTHER, OTHER]]
    assert out["value"] == OTHER


def test_a_saved_default_is_shown_beside_other_ticked_repositories(tmp_path):
    out = _run(tmp_path, listed=[REPO, OTHER], ticked=[OTHER], prefs=_user(REPO))
    assert out["options"] == [
        ["", PLACEHOLDER],
        [OTHER, OTHER],
        [REPO, f"{REPO} ({SAVED}; {UNTICKED})"],
    ]
    assert out["value"] == REPO


@pytest.mark.parametrize("source", ["auto", None, "something-else"])
def test_a_default_piper_picked_is_shown_with_the_auto_mark(tmp_path, source):
    """Arch (mail 01M8SXDMER): only a default the person designated takes a change
    without asking (2205). One Piper picked, or an older one with no source, is listed
    and selected, so the page never says "none" while something is stored, and is
    marked so the person does not read it as where changes go."""
    prefs = {"default_repository": REPO, "default_repository_source": source}
    ticked = _run(tmp_path, listed=[REPO, OTHER], ticked=[REPO, OTHER], prefs=prefs)
    assert ticked["options"] == [["", PLACEHOLDER], [REPO, f"{REPO} ({AUTO})"], [OTHER, OTHER]]
    assert ticked["value"] == REPO
    unticked = _run(tmp_path, listed=[REPO], ticked=[], prefs=prefs)
    assert unticked["options"] == [["", NONE_TICKED], [REPO, f"{REPO} ({AUTO}; {UNTICKED})"]]
    assert unticked["value"] == REPO


def test_a_choice_the_person_just_made_is_kept(tmp_path):
    """A box change rebuilds the select. A choice still among the ticked ones stays;
    the stored default is listed with its mark and does not replace the choice."""
    out = _run(tmp_path, listed=[REPO, OTHER], ticked=[OTHER], current=OTHER, prefs=_user(REPO))
    assert out["value"] == OTHER
    assert [REPO, f"{REPO} ({SAVED}; {UNTICKED})"] in out["options"]


def test_rebuilds_read_the_preferences_once_and_list_the_default_once(tmp_path):
    out = _run(tmp_path, listed=[REPO], ticked=[], prefs=_user(REPO), calls=3, settle=True)
    assert out["reads"] <= 3
    assert [o for o in out["options"] if o[0] == REPO] == [[REPO, f"{REPO} ({SAVED}; {UNTICKED})"]]
    assert out["value"] == REPO
    # Once the preferences are known a rebuild does not read them again.
    later = _run(tmp_path, listed=[REPO], ticked=[], prefs=_user(REPO), calls=1, then=3)
    assert later["reads"] == 1
    assert [o for o in later["options"] if o[0] == REPO] == [
        [REPO, f"{REPO} ({SAVED}; {UNTICKED})"]
    ]


def test_the_words_on_the_page():
    """CXO's words (issue 2493). The auto mark is Arch's meaning until hers arrive."""
    src = TEMPLATE.read_text(encoding="utf-8")
    assert f"const DEFAULT_REPOSITORY_NONE_TICKED = '{NONE_TICKED}';" in src
    assert f"const DEFAULT_REPOSITORY_PLACEHOLDER = '{PLACEHOLDER}';" in src
    assert f"const DEFAULT_REPOSITORY_SAVED_MARK = '{SAVED}';" in src
    assert f"const DEFAULT_REPOSITORY_UNTICKED_MARK = '{UNTICKED}';" in src
    assert f"const DEFAULT_REPOSITORY_AUTO_MARK = '{AUTO}';" in src
    assert (
        "Used when a chat command or workflow doesn't name a repository. "
        "Only repositories you have ticked above can be chosen.</p>"
    ) in src
    # The repository name reaches the option as text, never as markup.
    start = src.index("function defaultRepositoryLabel")
    body = src[start : src.index("function getSelectedRepositoryFullNames", start)]
    assert "option.textContent = defaultRepositoryLabel(saved.repository, ticked);" in body
    assert "innerHTML = ''" in body and "innerHTML = '<option" not in body
