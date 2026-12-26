import re

from oauth2_demo.client.pkce import challenge_for, generate_verifier


def test_challenge_matches_the_rfc_7636_appendix_b_vector() -> None:
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"

    assert challenge_for(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_verifier_uses_the_allowed_length_and_characters() -> None:
    assert re.fullmatch(r"[A-Za-z0-9\-._~]{43,128}", generate_verifier())


def test_each_verifier_is_different() -> None:
    assert len({generate_verifier() for _ in range(100)}) == 100
