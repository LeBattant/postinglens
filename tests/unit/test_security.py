import re

from app.core.security import DISPLAY_PREFIX_LENGTH, generate_api_key, hash_api_key


def test_generated_key_has_prefix_and_enough_entropy() -> None:
    key = generate_api_key()

    assert key.plain.startswith("pl_")
    # 32 random bytes as URL-safe base64 = 43 characters after the prefix.
    assert re.fullmatch(r"pl_[A-Za-z0-9_-]{43}", key.plain)


def test_keys_are_unique() -> None:
    assert len({generate_api_key().plain for _ in range(100)}) == 100


def test_display_prefix_is_the_start_of_the_key() -> None:
    key = generate_api_key()

    assert key.display_prefix == key.plain[:DISPLAY_PREFIX_LENGTH]
    assert len(key.display_prefix) == 9


def test_hash_is_sha256_hex_of_the_key_and_not_the_key() -> None:
    key = generate_api_key()

    assert key.hash == hash_api_key(key.plain)
    assert re.fullmatch(r"[0-9a-f]{64}", key.hash)
    assert key.plain not in key.hash


def test_hash_is_deterministic_for_lookup() -> None:
    assert hash_api_key("pl_example") == hash_api_key("pl_example")
    assert hash_api_key("pl_example") != hash_api_key("pl_examplf")
