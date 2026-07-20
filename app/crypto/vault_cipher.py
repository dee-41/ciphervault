import base64
import os

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

# ============================================================
# INTENTIONALLY VULNERABLE CRYPTO MODULE — DO NOT "FIX" THIS.
#
# The IV below is hardcoded and reused for EVERY encryption call.
# In a correct CBC implementation, the IV must be unique and
# unpredictable per message (see NIST SP 800-38A). Reusing a fixed
# IV means identical plaintext blocks always produce identical
# ciphertext blocks — this is the entire CTF vulnerability.
#
# The AES key is configurable via the AES_KEY environment variable
# so deployments can set a unique key per instance without touching
# code. This does NOT affect the vulnerability — only the IV being
# fixed matters for the exploit.
# ============================================================

_DEFAULT_KEY = "CipherVaultKey16"  # 16 bytes -> AES-128, same as pre-Day-5 hardcoded value

FIXED_KEY = os.environ.get("AES_KEY", _DEFAULT_KEY).encode("utf-8")
FIXED_IV = b"0123456789ABCDEF"   # 16 bytes, reused for every message — intentionally not configurable

BLOCK_SIZE = AES.block_size  # 16 bytes

if len(FIXED_KEY) != 16:
    raise ValueError(
        f"AES_KEY must be exactly 16 bytes when UTF-8 encoded (got {len(FIXED_KEY)}). "
        "Check your AES_KEY environment variable."
    )


def encrypt(plaintext: str) -> str:
    """
    Encrypt a plaintext string using AES-128-CBC with a fixed key
    and fixed IV. Returns Base64-encoded ciphertext, safe to store
    as a TEXT column in SQLite.
    """
    cipher = AES.new(FIXED_KEY, AES.MODE_CBC, FIXED_IV)
    padded = pad(plaintext.encode("utf-8"), BLOCK_SIZE)
    ciphertext = cipher.encrypt(padded)
    return base64.b64encode(ciphertext).decode("utf-8")


def decrypt(ciphertext_b64: str) -> str:
    """
    Decrypt a Base64-encoded ciphertext string produced by encrypt().
    """
    cipher = AES.new(FIXED_KEY, AES.MODE_CBC, FIXED_IV)
    ciphertext = base64.b64decode(ciphertext_b64)
    padded = cipher.decrypt(ciphertext)
    plaintext = unpad(padded, BLOCK_SIZE)
    return plaintext.decode("utf-8")


def ciphertext_prefix_hex(ciphertext_b64: str, num_bytes: int = 16) -> str:
    """
    Return the first `num_bytes` of the raw ciphertext as a hex string.
    Used by the Notes UI to visibly highlight the first block, so
    players can notice that identical plaintext yields identical
    ciphertext prefixes (the fixed-IV tell).
    """
    raw = base64.b64decode(ciphertext_b64)
    return raw[:num_bytes].hex().upper()