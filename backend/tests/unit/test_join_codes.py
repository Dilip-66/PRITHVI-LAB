import string

import pytest

from app.security import join_codes
from app.security.join_codes import (
    JOIN_CODE_ALPHABET,
    JOIN_CODE_LENGTH,
    GeneratedJoinCode,
    generate_join_code,
    hash_join_code,
    normalize_join_code,
    verify_join_code,
)


PEPPER = "test-server-side-pepper"


def test_join_code_constants():
    assert JOIN_CODE_LENGTH == 6
    assert JOIN_CODE_ALPHABET == "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def test_generated_code_has_expected_length():
    generated = generate_join_code(PEPPER)

    assert len(generated.code) == JOIN_CODE_LENGTH
    assert len(generated.digest) == 64


def test_generated_code_uses_only_allowed_alphabet():
    generated = generate_join_code(PEPPER)

    assert set(generated.code) <= set(JOIN_CODE_ALPHABET)


def test_generated_code_avoids_ambiguous_characters():
    generated = generate_join_code(PEPPER)

    assert not set(generated.code) & set("01IO")


def test_generate_uses_secrets_choice(monkeypatch):
    calls = []
    real_choice = join_codes.secrets.choice

    def spy(alphabet):
        calls.append(alphabet)
        return real_choice(alphabet)

    monkeypatch.setattr(join_codes.secrets, "choice", spy)

    generate_join_code(PEPPER)

    assert len(calls) == JOIN_CODE_LENGTH
    assert all(alphabet == JOIN_CODE_ALPHABET for alphabet in calls)


@pytest.mark.parametrize(
    "raw_code",
    [
        "abc-23d",
        " ab c2 3d ",
        "AB-C2-3D",
        "abc23d",
    ],
)
def test_normalization_removes_separators_and_uppercases(raw_code):
    assert normalize_join_code(raw_code) == "ABC23D"


def test_normalization_preserves_valid_code():
    assert normalize_join_code("9XYZ7K") == "9XYZ7K"


def test_generated_digest_verifies():
    generated = generate_join_code(PEPPER)

    assert verify_join_code(
        generated.code, generated.digest, PEPPER
    ) is True


def test_normalized_variant_verifies():
    generated = generate_join_code(PEPPER)
    variant = f"{generated.code[:3].lower()}-{generated.code[3:]}"

    assert verify_join_code(variant, generated.digest, PEPPER) is True


def test_wrong_code_is_rejected():
    generated = generate_join_code(PEPPER)
    different_code = "AAAAAB" if generated.code == "AAAAAA" else "AAAAAA"

    assert verify_join_code(
        different_code, generated.digest, PEPPER
    ) is False


def test_wrong_pepper_is_rejected():
    generated = generate_join_code(PEPPER)

    assert verify_join_code(
        generated.code, generated.digest, "different-pepper"
    ) is False


def test_hash_is_deterministic_and_sha256_sized():
    first = hash_join_code("ABC23D", PEPPER)
    second = hash_join_code("ABC23D", PEPPER)

    assert first == second
    assert len(first) == 64
    int(first, 16)


def test_hash_normalizes_input():
    assert hash_join_code("abc-23d", PEPPER) == hash_join_code(
        "ABC23D", PEPPER
    )


@pytest.mark.parametrize(
    "raw_code",
    ["ABC23", "ABC23DD", ""],
)
def test_invalid_length_is_rejected(raw_code):
    with pytest.raises(ValueError, match="length|exactly"):
        normalize_join_code(raw_code)


@pytest.mark.parametrize(
    "raw_code",
    ["ABC23O", "ABC230", "ABC23I", "ABC23!", "ABC 23_"],
)
def test_invalid_characters_are_rejected(raw_code):
    with pytest.raises(ValueError, match="invalid"):
        normalize_join_code(raw_code)


@pytest.mark.parametrize("raw_code", [None, 123, True])
def test_non_string_code_is_rejected(raw_code):
    with pytest.raises(ValueError, match="string"):
        normalize_join_code(raw_code)


@pytest.mark.parametrize("pepper", ["", "   ", None, 123])
def test_invalid_pepper_is_rejected(pepper):
    with pytest.raises(ValueError, match="pepper"):
        hash_join_code("ABC23D", pepper)

    with pytest.raises(ValueError, match="pepper"):
        generate_join_code(pepper)


def test_verify_fails_closed_for_malformed_input():
    digest = hash_join_code("ABC23D", PEPPER)

    assert verify_join_code("ABC23O", digest, PEPPER) is False
    assert verify_join_code("ABC23", digest, PEPPER) is False
    assert verify_join_code("ABC23D", 123, PEPPER) is False
    assert verify_join_code(None, digest, PEPPER) is False
    assert verify_join_code("ABC23D", digest, "") is False


def test_verify_uses_constant_time_comparison(monkeypatch):
    generated = generate_join_code(PEPPER)
    comparisons = []
    real_compare = join_codes.hmac.compare_digest

    def spy(left, right):
        comparisons.append((left, right))
        return real_compare(left, right)

    monkeypatch.setattr(
        join_codes.hmac, "compare_digest", spy
    )

    assert verify_join_code(
        generated.code, generated.digest, PEPPER
    ) is True
    assert len(comparisons) == 1


def test_generated_code_repr_redacts_raw_code():
    generated = generate_join_code(PEPPER)
    rendered = repr(generated)

    assert "[REDACTED]" in rendered
    assert generated.code not in rendered
    assert generated.digest in rendered


def test_generated_join_code_validates_inputs():
    with pytest.raises(ValueError, match="invalid|length|exactly"):
        GeneratedJoinCode(code="INVALID!", digest="digest")

    with pytest.raises(ValueError, match="digest"):
        GeneratedJoinCode(code="ABC23D", digest="")

    with pytest.raises(ValueError, match="digest"):
        GeneratedJoinCode(code="ABC23D", digest=123)


def test_alphabet_letters_are_uppercase_ascii():
    letters = set(JOIN_CODE_ALPHABET) & set(string.ascii_letters)

    assert letters
    assert letters <= set(string.ascii_uppercase)
