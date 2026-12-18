"""Join-code generation and hashing for classroom session discovery.

A join code is a short-lived discovery secret, not a permanent
authentication credential. Only its digest is stored in the domain and
persistence contract. Raw codes must never be logged.
"""

import hashlib
import hmac
import secrets
from dataclasses import dataclass


JOIN_CODE_LENGTH = 6
JOIN_CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"

_JOIN_CODE_CHARACTERS = frozenset(JOIN_CODE_ALPHABET)


def _validate_pepper(pepper: object) -> bytes:
    """Validate a server-side pepper and return its encoded bytes."""
    if not isinstance(pepper, str) or not pepper.strip():
        raise ValueError("pepper must be a non-empty string.")

    return pepper.encode("utf-8")


def normalize_join_code(raw_code: object) -> str:
    """Normalize a user-supplied join code.

    Whitespace and hyphens are ignored, letters are uppercased, and the
    result must be exactly ``JOIN_CODE_LENGTH`` allowed characters.
    """
    if not isinstance(raw_code, str):
        raise ValueError(
            "Join code must be a string."
        )

    normalized = "".join(
        character
        for character in raw_code
        if not character.isspace() and character != "-"
    ).upper()

    if len(normalized) != JOIN_CODE_LENGTH:
        raise ValueError(
            f"Join code must contain exactly {JOIN_CODE_LENGTH} "
            "characters."
        )

    invalid_characters = sorted(
        set(normalized) - _JOIN_CODE_CHARACTERS
    )
    if invalid_characters:
        raise ValueError(
            "Join code contains invalid characters."
        )

    return normalized


@dataclass(frozen=True, slots=True, repr=False)
class GeneratedJoinCode:
    """The one-time raw join code plus the digest that may be persisted.

    The raw ``code`` is returned only during creation. ``__repr__`` redacts
    it so accidental logging cannot expose the raw code.
    """

    code: str
    digest: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "code", normalize_join_code(self.code)
        )

        if not isinstance(self.digest, str) or not self.digest:
            raise ValueError(
                "Join code digest must be a non-empty string."
            )

    def __repr__(self) -> str:
        return (
            "GeneratedJoinCode(code='[REDACTED]', "
            f"digest={self.digest!r})"
        )


def hash_join_code(raw_code: object, pepper: object) -> str:
    """Return an HMAC-SHA256 hex digest for a normalized join code."""
    normalized = normalize_join_code(raw_code)
    key = _validate_pepper(pepper)

    return hmac.new(
        key,
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def generate_join_code(pepper: object) -> GeneratedJoinCode:
    """Generate a cryptographically secure join code and its digest."""
    _validate_pepper(pepper)

    raw_code = "".join(
        secrets.choice(JOIN_CODE_ALPHABET)
        for _ in range(JOIN_CODE_LENGTH)
    )

    return GeneratedJoinCode(
        code=raw_code,
        digest=hash_join_code(raw_code, pepper),
    )


def verify_join_code(
    raw_code: object,
    digest: object,
    pepper: object,
) -> bool:
    """Verify a join code against a stored digest in constant time.

    Malformed codes, malformed digests, and invalid peppers fail closed.
    """
    if not isinstance(digest, str):
        return False

    try:
        expected_digest = hash_join_code(raw_code, pepper)
    except ValueError:
        return False

    return hmac.compare_digest(expected_digest, digest)
