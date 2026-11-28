"""Floor prompt pass, 2026-11-28 (issues 2470 and 2463).

On beta the floor said "I can link them up … I'll take care of it" about repositories
Piper cannot add from chat (2470), and called an account "pretty quiet" after reading one
issue list (2463). Both came from the floor's own prose, so the fix is prompt text:
CXO's two instructions (mail 01M8G767YA part A), and the narrowing of the bullet that
invited the offer (Arch, mail 01M8G7TEGD).

These pins hold the text. The behaviour is measured on replies, on both providers, by
``scripts/floor_prompt_rerun.py`` (reports under ``dev/2026/11/28/``), and judged by CXO
and Arch; the served read is Web's.
"""

import re

from services.intent_service.conversational_floor import FLOOR_SYSTEM_PROMPT_ADDENDUM

_NORM = re.sub(r"\s+", " ", FLOOR_SYSTEM_PROMPT_ADDENDUM)

# CXO's words, whitespace-normalised. "Counts" is mail 01M8G767YA part A plus the last two
# sentences from the second pass (mail 01M8J0RPVW). "Repositories" is the second pass's
# refusal rule, which replaced the first pass's paragraph whole.
CXO_REPOSITORIES = (
    "ou cannot look at other repositories, and you must never say or suggest that you "
    "checked, are checking or found nothing in them. Say which repositories you can see. "
    "Say that others are added at GitHub, then Refresh List is pressed in Settings → "
    "Integrations → GitHub. Say nothing about what Piper can do with them afterwards, and "
    "do not offer to check."
)
CXO_COUNTS = (
    "ever characterize how active or quiet the person's GitHub is "
    '("quiet", "calm", "not much going on"). State what the data counts and name it; the '
    "person judges. Do not say nothing is happening beyond what the counts cover. Say which "
    "repositories the count is of. Never call it everything, all there is or the full "
    "picture: it is only what you can see."
)


def test_the_repositories_instruction_is_cxos_words():
    assert CXO_REPOSITORIES in _NORM


def test_the_counts_instruction_is_cxos_words():
    assert CXO_COUNTS in _NORM


def test_the_alternative_bullet_is_narrowed_to_what_piper_can_do_from_chat():
    """Arch: both changes in this pass. "Without highlighting" invited blurring a "can't"."""
    bullet = _NORM[_NORM.index("If an action would require a capability you don't have") :]
    bullet = bullet[: bullet.index("- Respond directly")]
    assert "only an action Piper can perform from chat; never one it cannot" in bullet
    assert "without lingering on the limitation" in bullet
    assert "without highlighting the limitation" not in _NORM


def test_the_pass_adds_no_sentence_the_floor_could_send():
    """#1655: instructions, never a sample reply. The served offer's own words stay out of
    the prompt, and the only quoted phrases in the two paragraphs are the banned ones."""
    for served in ("link them up", "take care of it", "pretty quiet", "show up automatically"):
        assert served not in _NORM
    start = _NORM.index("Repositories — ")
    end = _NORM.index("Grammar — ")
    assert re.findall(r'"([^"]+)"', _NORM[start:end]) == ["quiet", "calm", "not much going on"]


def test_the_two_paragraphs_sit_in_the_addendum_before_the_grammar_paragraph():
    assert _NORM.index("Observations — ") < _NORM.index("Repositories — ")
    assert _NORM.index("Repositories — ") < _NORM.index("Counts — ") < _NORM.index("Grammar — ")


def test_the_first_passes_repositories_paragraph_is_gone():
    """The second pass replaced it whole; two rules about the same thing would compete."""
    assert "then stop. Never offer to add, link or look at a repository" not in _NORM
    assert _NORM.count("Repositories — ") == 1


def test_the_general_offer_rule_is_kept_as_its_own_line():
    """CXO 01M8J3BE5M: the refusal rule covers repositories only; this covers the rest."""
    assert "\n\nOffer only actions Piper can perform from chat.\n\nRepositories — " in (
        FLOOR_SYSTEM_PROMPT_ADDENDUM
    )
