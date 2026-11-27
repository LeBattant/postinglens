"""API key generation and hashing.

Keys are 256 bits of randomness, so a plain SHA-256 is enough to store them safely: there is
nothing to brute-force or look up in a dictionary. Slow password hashes (bcrypt, argon2) exist
for low-entropy human passwords, and would add ~100 ms to every request here. See ADR-006.
"""

import hashlib
import secrets
from dataclasses import dataclass

KEY_PREFIX = "pl_"
# Characters shown to the user to tell keys apart, e.g. "pl_3fA9xQ". Not enough to guess a key.
DISPLAY_PREFIX_LENGTH = len(KEY_PREFIX) + 6


@dataclass(frozen=True)
class NewApiKey:
    plain: str  # shown to the user once, never stored
    display_prefix: str
    hash: str


def generate_api_key() -> NewApiKey:
    # 32 random bytes -> 43 URL-safe characters. The "pl_" prefix lets secret scanners
    # (and people) recognise a leaked key.
    plain = KEY_PREFIX + secrets.token_urlsafe(32)
    return NewApiKey(
        plain=plain, display_prefix=plain[:DISPLAY_PREFIX_LENGTH], hash=hash_api_key(plain)
    )


def hash_api_key(plain: str) -> str:
    return hashlib.sha256(plain.encode()).hexdigest()
