"""A session minted before a PyJWT upgrade still signs a person in after it.

HOST's condition for the 2026-12-08 pin (2.11.0 to 2.15.0, on Dependabot's alerts):
newer PyJWT releases have tightened how claims are checked, and if one of ours changed
type, everyone signed in would be signed out at the promotion.

The two tokens below were minted by ``JWTService`` itself under PyJWT 2.11.0, on
2026-12-08, with a secret that exists only in this file and an expiry in 2086. They
are fixtures, not sessions: no host has this secret. If a later PyJWT stops accepting
them, this test fails before the promotion does the same thing to real sessions.

To refresh the fixtures after a deliberate change to the claims, mint new ones with
the release that is in production at that time, never with the one being adopted.
"""

from __future__ import annotations

from uuid import UUID

import jwt
import pytest

from services.auth.jwt_service import JWTService

MINTED_WITH = "2.11.0"
FIXTURE_SECRET = "test-only-fixture-secret-for-the-pyjwt-pin-check-not-used-anywhere"  # gitleaks:allow a fixture secret, used by no host
FIXTURE_USER = UUID("33333333-3333-4333-8333-333333333333")

ACCESS_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJwaXBlci1tb3JnYW4iLCJhdWQiOiJwaXBlci1tb3JnYW4tYXBpIiwic3ViIjoiMzMzMzMzMzMtMzMzMy00MzMzLTgzMzMtMzMzMzMzMzMzMzMzIiwiZXhwIjozNjg4OTQwMzExLCJpYXQiOjE3OTY3ODAzMTEsImp0aSI6IjEyNmEwM2RiLWFjODEtNDVjZS05ZDA5LTQ0ZjI3YTZkNjg0NiIsInVzZXJfaWQiOiIzMzMzMzMzMy0zMzMzLTQzMzMtODMzMy0zMzMzMzMzMzMzMzMiLCJ1c2VyX2VtYWlsIjoiZml4dHVyZUBleGFtcGxlLmNvbSIsInVzZXJuYW1lIjoiZml4dHVyZSIsInNjb3BlcyI6WyJyZWFkIiwid3JpdGUiXSwidG9rZW5fdHlwZSI6ImFjY2VzcyIsInNlc3Npb25faWQiOiJzLTEiLCJ3b3Jrc3BhY2VfaWQiOm51bGwsIm1jcF9jb21wYXRpYmxlIjp0cnVlfQ.xQQgCi0rpgullyWFe2wTnFy-iW6K355Riu1Y6mSVmfE"  # gitleaks:allow a fixture token signed with the fixture secret
REFRESH_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJwaXBlci1tb3JnYW4iLCJhdWQiOiJwaXBlci1tb3JnYW4tYXBpIiwic3ViIjoiMzMzMzMzMzMtMzMzMy00MzMzLTgzMzMtMzMzMzMzMzMzMzMzIiwiZXhwIjozNjg4OTQwMzExLCJpYXQiOjE3OTY3ODAzMTEsImp0aSI6IjA3ZWZhYTlmLWQ5YjUtNGYwMC1iOWY2LTcxYTI1NzRmNzIxMiIsInVzZXJfaWQiOiIzMzMzMzMzMy0zMzMzLTQzMzMtODMzMy0zMzMzMzMzMzMzMzMiLCJ1c2VyX2VtYWlsIjoiZml4dHVyZUBleGFtcGxlLmNvbSIsInVzZXJuYW1lIjoiZml4dHVyZSIsInNjb3BlcyI6WyJyZWZyZXNoIl0sInRva2VuX3R5cGUiOiJyZWZyZXNoIiwic2Vzc2lvbl9pZCI6bnVsbCwid29ya3NwYWNlX2lkIjpudWxsLCJtY3BfY29tcGF0aWJsZSI6dHJ1ZX0.oZPMeeNv4FqzztK2kuuZHlwmJeLEWuF1uG7DELfVH-I"  # gitleaks:allow a fixture token signed with the fixture secret


def _service() -> JWTService:
    return JWTService(secret_key=FIXTURE_SECRET, blacklist=None)


@pytest.mark.parametrize(
    "token, token_type, scopes, session_id",
    [
        (ACCESS_TOKEN, "access", ["read", "write"], "s-1"),
        (REFRESH_TOKEN, "refresh", None, None),
    ],
)
async def test_a_token_minted_under_the_old_pin_still_validates(
    token, token_type, scopes, session_id
):
    claims = await _service().validate_token(token)
    assert claims is not None
    assert claims.sub == str(FIXTURE_USER)
    assert str(claims.user_id) == str(FIXTURE_USER)
    assert claims.user_email == "fixture@example.com"
    assert claims.username == "fixture"
    assert claims.token_type == token_type
    assert claims.iss == "piper-morgan" and claims.aud == "piper-morgan-api"
    assert isinstance(claims.exp, int) and isinstance(claims.iat, int)
    assert isinstance(claims.jti, str) and claims.jti
    if scopes is not None:
        assert claims.scopes == scopes
    assert claims.session_id == session_id


def test_the_old_tokens_header_and_claim_types_are_what_the_service_writes_now():
    """Same header, same claim names, same types on both sides of the pin: a token
    minted today by the installed PyJWT reads the same as one minted under 2.11.0."""
    service = _service()
    new = service.generate_access_token(
        FIXTURE_USER, "fixture@example.com", ["read", "write"], username="fixture", session_id="s-1"
    )

    def shape(token: str):
        claims = jwt.decode(
            token,
            FIXTURE_SECRET,
            algorithms=["HS256"],
            audience="piper-morgan-api",
            issuer="piper-morgan",
        )
        return jwt.get_unverified_header(token), {k: type(v).__name__ for k, v in claims.items()}

    old_header, old_types = shape(ACCESS_TOKEN)
    new_header, new_types = shape(new)
    assert old_header == new_header == {"alg": "HS256", "typ": "JWT"}
    assert old_types == new_types
    assert old_types["sub"] == "str" and old_types["exp"] == "int" and old_types["iat"] == "int"


@pytest.mark.parametrize("token", [ACCESS_TOKEN, REFRESH_TOKEN])
async def test_the_old_token_is_refused_under_any_other_secret_or_audience(token):
    """The fixture proves acceptance only under its own secret: the checks still bite."""
    from services.auth.jwt_service import TokenInvalid

    with pytest.raises(TokenInvalid):
        await JWTService(secret_key=FIXTURE_SECRET + "x", blacklist=None).validate_token(token)
    with pytest.raises(TokenInvalid):
        await JWTService(
            secret_key=FIXTURE_SECRET, audience="someone-else", blacklist=None
        ).validate_token(token)
