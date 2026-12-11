"""Issue 2601 (an amendment to ADR-079 D3, Arch's ruling): every declared table is
owner-bearing or listed in OWNERLESS_BY_DESIGN with how it is scoped.

The unscoped-read check derives the owner-bearing tables from their owner_id or user_id
column. A table that holds a person's words but has no owner column at all was invisible
to it; on 2026-12-09 one such table was found listed in full to every signed-in account.
Now a new table with no owner column fails here until someone writes down how it is
scoped, and HOST reads that reason.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_unscoped_reads as check  # noqa: E402


@pytest.mark.smoke
def test_every_ownerless_table_is_listed_with_a_reason_in_an_allowed_form():
    unlisted, stale, badly_worded = check.ownerless_tables()
    assert unlisted == [], (
        f"\\nTables with no owner_id or user_id column and no entry in OWNERLESS_BY_DESIGN "
        f"(scripts/check_unscoped_reads.py): {unlisted}. Either give the table an owner "
        "column, or list it with how it is scoped; HOST reads the reason (issue 2601)."
    )
    assert stale == [], f"OWNERLESS_BY_DESIGN names tables that are not ownerless here: {stale}"
    assert badly_worded == [], f"reasons in none of the forms {check.REASON_FORMS}: {badly_worded}"


def test_the_derivation_sees_what_arch_measured():
    """51 declared tables and 13 ownerless on 2026-12-10, by Arch's count and this one."""
    declared = check.derive_declared_tables()
    owner_models = set(check.derive_owner_models())
    ownerless = {t for t, model in declared.items() if model not in owner_models}
    assert len(ownerless) == len(check.OWNERLESS_BY_DESIGN)
    assert {"work_items", "secure_credentials", "invite_tokens", "users"} <= ownerless
    assert "personalization_contexts" in declared and "personalization_contexts" not in ownerless


def test_a_new_ownerless_table_fails(monkeypatch):
    declared = dict(check.derive_declared_tables())
    declared["brand_new_notes"] = "BrandNewNotesDB"
    monkeypatch.setattr(check, "derive_declared_tables", lambda: declared)
    unlisted, _, _ = check.ownerless_tables()
    assert unlisted == ["brand_new_notes"]


def test_the_closed_table_says_so():
    assert check.OWNERLESS_BY_DESIGN["work_items"].startswith("none: refused at the route")
