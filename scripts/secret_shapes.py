"""The shapes of a credential, in one place (issue 2640).

THIS FILE EXISTS TWICE, byte for byte:
  services/infrastructure/logging/secret_shapes.py   read by the log redaction filter
  scripts/secret_shapes.py                           read by the credential guards
Edit both. A check refuses a difference: the staged credential scan at commit time, the
guard harness, and a test in the suite.

Two copies, because each side must stand alone: the app imports nothing from scripts/,
and the guards run from a clone with the system Python and import nothing from services/.
So this file is data and one pure function, standard library only, and imports nothing
from this repository.

Nothing here is a credential. These are patterns, and a pattern holds no value.

Concept: docs/internal/operations/adr-084-one-time-steps.md (secret_shapes.py)
"""

from __future__ import annotations

import re

# Not preceded by a letter, digit or underscore: "task-…" and "risk-…" are not keys.
_NOT_INSIDE_A_WORD = r"(?<![A-Za-z0-9_])"

# Keys and tokens that announce themselves with a prefix.
PREFIXED_KEY_SOURCE = (
    _NOT_INSIDE_A_WORD + r"(?:sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{20,}"
    r"|xox[bpa]-[A-Za-z0-9-]{10,}|xapp-[A-Za-z0-9-]{10,}"
    r"|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"
    r"|AIza[0-9A-Za-z_-]{30,}|fo1_[A-Za-z0-9_-]{20,}|FlyV1 [A-Za-z0-9_=+/-]{20,})"
)

# GitHub app tokens (server, user, refresh) and a Fly macaroon written without its
# "FlyV1 " scheme word.
EXTRA_KEY_SOURCE = _NOT_INSIDE_A_WORD + r"(?:gh[sur]_[A-Za-z0-9]{20,}|fm[12]_[A-Za-z0-9_=+/-]{20,})"

PREFIXED_KEY = re.compile(PREFIXED_KEY_SOURCE)
EXTRA_KEY = re.compile(EXTRA_KEY_SOURCE)


def is_identifier(candidate: str) -> bool:
    """A log event name that happens to start like a token: no digit and no upper-case
    letter anywhere. A minted key of 20 or more characters has one or the other (base62
    without either: under 1e-8). Both readers apply this rule, so what the guards let
    through as a name the filter leaves in a log line."""
    return not any(ch.isdigit() or ch.isupper() for ch in candidate)
