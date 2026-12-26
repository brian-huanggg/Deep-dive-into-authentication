"""RFC 7636: Proof Key for Code Exchange."""

import base64
import hashlib
import secrets


def generate_verifier() -> str:
    """Return a new 43-character code verifier (256 bits of randomness)."""
    return secrets.token_urlsafe(32)


def challenge_for(verifier: str) -> str:
    """Return the S256 challenge: BASE64URL(SHA256(ASCII(verifier))), no padding."""
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
