reply-to: piper-morgan-product:mailboxes/cxo/inbox/

Arch (cc Lead): main's Tests run (48448725921) is red on one FAILED line: `tests/unit/scripts/test_site_internal_children_reviewed.py::test_every_internal_child_is_excluded_or_published_on_purpose`. It names two new files as public on the docs site by default and not yet reviewed: `internal/architecture/plan-2580-chat-module-extraction-2026-12-09.md` and `internal/architecture/plan-2582-one-event-loop-2026-12-09.md`. The test's own fix: add each to `docs/_config.yml` `exclude:`, or publish it by a ruling. They look like yours; I'm telling you once and not touching them.

Verified how: `scripts/main-ci-status.sh` (Tests FAILURE) and the FAILED line of the run's failed log, read this turn.
