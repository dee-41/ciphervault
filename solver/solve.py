#!/usr/bin/env python3
"""
CipherVault — Official Solver
==============================

This script automatically exploits the CipherVault audit oracle
(POST /audit/compare) to recover the hidden flag, without ever
knowing the AES key.

WHY THIS WORKS (short version):
--------------------------------
The server encrypts `player_input + FLAG` using AES-CBC with a
FIXED IV and FIXED KEY every single time. Because the IV never
changes, encrypting the exact same prefix bytes always produces
the exact same ciphertext blocks for that prefix — the encryption
is fully deterministic.

That lets us do a "byte-at-a-time" attack:
  1. We control `player_input` completely.
  2. We can pad our input so exactly ONE unknown flag byte sits at
     the very end of a block we can see in the ciphertext.
  3. We then try all 256 possible byte values in that position and
     compare the resulting ciphertext block to the *real* target
     block. When they match, we've found the correct byte.
  4. Repeat, one byte at a time, until the whole flag is recovered.

No math beyond XOR/byte comparison and no knowledge of the AES key
is required — that's the entire point of the challenge.

USAGE:
    python solver/solve.py --url http://localhost:5000
"""

import argparse
import sys

import requests

# --------------------------------------------------------------
# Configuration / constants
# --------------------------------------------------------------

LOGIN_USERNAME = "employee"
LOGIN_PASSWORD = "password123"

# Safety cap so the solver can't loop forever if something is
# misconfigured on the server side.
MAX_FLAG_LENGTH = 200


# --------------------------------------------------------------
# HTTP helpers
# --------------------------------------------------------------

def make_session(base_url: str) -> requests.Session:
    """
    Log in as the demo employee account and return an authenticated
    requests.Session (cookies persist across requests automatically).
    """
    session = requests.Session()

    try:
        response = session.post(
            f"{base_url}/login",
            data={"username": LOGIN_USERNAME, "password": LOGIN_PASSWORD},
            timeout=10,
        )
    except requests.exceptions.RequestException as exc:
        print(f"[!] Could not reach {base_url}. Is the server running?")
        print(f"    Details: {exc}")
        sys.exit(1)

    # A successful login redirects to /dashboard. If we're still on
    # /login, something went wrong (wrong creds, app not seeded, etc).
    if "/login" in response.url:
        print("[!] Login failed. Check that the demo 'employee' account exists (run utils/seed.py).")
        sys.exit(1)

    print(f"[+] Logged in as '{LOGIN_USERNAME}'")
    return session


def query_oracle(session: requests.Session, base_url: str, player_input: str) -> bytes:
    """
    Call POST /audit/compare with the given player_input and return
    the raw ciphertext bytes (decoded from the hex the server returns).
    """
    try:
        response = session.post(
            f"{base_url}/audit/compare",
            data={"player_input": player_input},
            timeout=10,
        )
    except requests.exceptions.RequestException as exc:
        print(f"[!] Network error while calling the oracle: {exc}")
        sys.exit(1)

    if response.status_code != 200:
        print(f"[!] Oracle returned HTTP {response.status_code}: {response.text}")
        sys.exit(1)

    data = response.json()
    ciphertext_hex = data["ciphertext_hex"]
    return bytes.fromhex(ciphertext_hex)


# --------------------------------------------------------------
# Step 1: Discover the block size
# --------------------------------------------------------------

def discover_block_size(session: requests.Session, base_url: str) -> int:
    """
    Feed the oracle increasingly long input and watch the output
    ciphertext length. When the length jumps, the size of that jump
    is the cipher's block size.
    """
    baseline_len = len(query_oracle(session, base_url, ""))

    for extra_bytes in range(1, 65):  # 64 is far more than any real block size
        current_len = len(query_oracle(session, base_url, "A" * extra_bytes))
        if current_len > baseline_len:
            block_size = current_len - baseline_len
            print(f"[+] Discovered block size: {block_size} bytes")
            return block_size

    print("[!] Could not determine block size — oracle may not be behaving as expected.")
    sys.exit(1)


# --------------------------------------------------------------
# Step 2: Byte-at-a-time flag recovery
# --------------------------------------------------------------

def recover_flag(session: requests.Session, base_url: str, block_size: int) -> str:
    """
    Recover the flag one byte at a time.

    At each step:
      - We compute how much filler ("A" * pad_len) is needed so that
        the NEXT unknown byte lands exactly at the end of some block.
      - We ask the oracle for the ciphertext of that filler alone —
        this gives us the "target" block we're trying to match.
      - We then try every possible next byte (0-255), appending it
        after our filler + already-known bytes, and compare the
        resulting block to the target block.
      - A match means we've correctly guessed the next byte.

    We stop when no byte value produces a match — at that point we've
    walked past the real secret and into PKCS7 padding territory,
    meaning the flag has been fully recovered.
    """
    known_bytes = bytearray()
    print("[+] Starting byte-at-a-time recovery...")

    while len(known_bytes) < MAX_FLAG_LENGTH:
        # How many filler bytes are needed so the next unknown byte
        # sits at the last position of some block?
        pad_len = (block_size - 1 - (len(known_bytes) % block_size)) % block_size
        filler = "A" * pad_len

        # Index of the block that will contain our target byte.
        target_block_index = (pad_len + len(known_bytes)) // block_size

        # Ask the oracle for the ciphertext of filler + FLAG (no guess
        # appended) — this is the "ground truth" block we're matching against.
        target_ciphertext = query_oracle(session, base_url, filler)
        block_start = target_block_index * block_size
        block_end = block_start + block_size
        target_block = target_ciphertext[block_start:block_end]

        found_byte = None

        # Try every possible byte value for the next unknown character.
        for guess in range(256):
            candidate_input = filler + known_bytes.decode("latin-1") + chr(guess)
            candidate_ciphertext = query_oracle(session, base_url, candidate_input)
            candidate_block = candidate_ciphertext[block_start:block_end]

            if candidate_block == target_block:
                found_byte = guess
                break

        if found_byte is None:
            # No guess matched — we've run past the real secret and
            # into PKCS7 padding bytes. The flag is fully recovered.
            print("[+] No further matches — reached end of secret (padding boundary).")
            break

        known_bytes.append(found_byte)

        # Print progress so the operator can watch the flag build up live.
        printable = known_bytes.decode("latin-1", errors="replace")
        print(f"    Recovered so far ({len(known_bytes)} bytes): {printable}")

        # Early-exit once we see a closing brace, matching the known
        # MERIDIAN{...} flag format — avoids grinding through padding.
        if printable.endswith("}"):
            print("[+] Detected flag closing brace — stopping early.")
            break

    return known_bytes.decode("latin-1", errors="replace")


# --------------------------------------------------------------
# Entry point
# --------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Official CipherVault solver — recovers the flag via CBC fixed-IV oracle attack."
    )
    parser.add_argument(
        "--url",
        default="http://localhost:5000",
        help="Base URL of the running CipherVault instance (default: http://localhost:5000)",
    )
    args = parser.parse_args()
    base_url = args.url.rstrip("/")

    print(f"[+] Target: {base_url}")

    session = make_session(base_url)
    block_size = discover_block_size(session, base_url)
    flag = recover_flag(session, base_url, block_size)

    print()
    print("=" * 50)
    print(f"RECOVERED FLAG: {flag}")
    print("=" * 50)


if __name__ == "__main__":
    main()