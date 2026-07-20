import base64

from app.crypto.vault_cipher import encrypt, decrypt, FIXED_IV, FIXED_KEY

BLOCK_SIZE = 16


def test_identical_plaintext_produces_identical_first_block():
    """
    Core vulnerability check: because the IV is fixed and reused,
    encrypting the same plaintext twice must produce ciphertexts
    whose first 16-byte block is identical. This is the exact
    property the CTF exploit later depends on.
    """
    ciphertext_1 = encrypt("hello")
    ciphertext_2 = encrypt("hello")

    raw_1 = base64.b64decode(ciphertext_1)
    raw_2 = base64.b64decode(ciphertext_2)

    first_block_1 = raw_1[:BLOCK_SIZE]
    first_block_2 = raw_2[:BLOCK_SIZE]

    assert first_block_1 == first_block_2


def test_different_plaintext_produces_different_first_block():
    """
    Sanity check on the other direction: different plaintext should
    NOT produce the same first block, otherwise the cipher would be
    broken in a way that isn't the intended CTF vulnerability.
    """
    ciphertext_1 = encrypt("hello")
    ciphertext_2 = encrypt("world")

    raw_1 = base64.b64decode(ciphertext_1)
    raw_2 = base64.b64decode(ciphertext_2)

    assert raw_1[:BLOCK_SIZE] != raw_2[:BLOCK_SIZE]


def test_decrypt_reverses_encrypt():
    """
    Basic correctness check — decrypt(encrypt(x)) == x.
    """
    plaintext = "The quick brown fox jumps over the lazy dog."
    ciphertext_b64 = encrypt(plaintext)
    recovered = decrypt(ciphertext_b64)

    assert recovered == plaintext


def test_iv_and_key_are_fixed_constants():
    """
    Guardrail test: fails loudly if someone "fixes" the vulnerability
    by accident (e.g. switching to a random IV) during future edits.
    """
    assert FIXED_IV == b"0123456789ABCDEF"
    assert len(FIXED_KEY) == 16
    assert len(FIXED_IV) == 16