# CipherVault — Official Challenge Writeup

**Category:** Web Exploitation / Cryptography  
**Difficulty:** Beginner → Intermediate

---

# 1. Challenge Overview

CipherVault is Meridian Corp's internal "secure" notes portal. Employees can store confidential notes that are encrypted before being saved, while an internal compliance team reviews encrypted entries using built-in audit tools.

Somewhere within the encrypted notes database lies an administrator-only note containing the challenge flag.

Your objective is to recover the flag **without ever obtaining the AES encryption key**.

---

# 2. Story

Meridian Corp's engineering team built their own AES-CBC encryption wrapper instead of relying on a well-tested cryptographic library.

During an internal migration, developers introduced an engineering-only comparison utility to verify encryption compatibility with an older system. The tool was never removed before deployment.

Meanwhile, support tickets began reporting that encrypted notes looked suspiciously similar, but the issue was dismissed as harmless.

Your task is to investigate the system, identify the cryptographic weakness, and recover the administrator's secret.

---

# 3. Vulnerability Explanation

CipherVault encrypts every message using:

- A single AES key generated for the deployment.
- A single Initialization Vector (IV) that is **reused for every encryption operation**.

This is the core vulnerability.

AES-CBC is only secure when every encryption uses a **fresh, unpredictable IV**. Reusing the same IV causes encryption to become deterministic for identical plaintext prefixes, leaking information and allowing attackers to exploit encryption oracles.

---

# 4. AES-CBC Refresher

AES-CBC encrypts data in fixed-size blocks (16 bytes for AES). Each ciphertext block depends on both:

- The current plaintext block.
- The previous ciphertext block.

The first block is special because it is XORed with the Initialization Vector (IV).

Conceptually:

```text
C1 = E(P1 XOR IV)
C2 = E(P2 XOR C1)
C3 = E(P3 XOR C2)
```

This chaining property ensures that every ciphertext block depends on the previous one. However, if the IV never changes, identical plaintext prefixes always generate identical ciphertext prefixes.

---

# 5. Why Reusing the IV Is Dangerous

Because the IV is fixed:

- Identical plaintext prefixes always produce identical ciphertext prefixes.
- Two users encrypting the same message will generate identical first ciphertext blocks.
- Attackers can recognize repeated data without knowing the encryption key.

Even worse, when an attacker controls the plaintext being encrypted through an exposed endpoint, the deterministic encryption process becomes an **encryption oracle**, enabling plaintext recovery.

This is a real-world cryptographic mistake and is explicitly discouraged in standards such as **NIST SP 800-38A**.

---

# 6. The Encryption Oracle

Meridian's internal Engineering Diagnostic Utility is exposed through the Audit page.

Internally, it performs encryption similar to:

```python
ciphertext = AES_CBC_Encrypt(
    key,
    iv=FIXED_IV,
    plaintext=player_input + SECRET_FLAG
)
```

Although the attacker never sees the key, they completely control `player_input` and receive the resulting ciphertext.

This creates a **chosen-plaintext encryption oracle**.

---

# 7. Attack Methodology

The exploit uses the classic **byte-at-a-time chosen-plaintext attack**, adapted for CBC encryption with a reused IV.

The attack proceeds as follows:

### Step 1 — Discover the Block Size

Send progressively longer inputs.

Whenever the ciphertext length increases, the increase equals the cipher's block size (16 bytes).

---

### Step 2 — Align the Unknown Byte

Choose padding so that the next unknown flag byte becomes the final byte of a ciphertext block.

---

### Step 3 — Capture the Target Block

Submit only the alignment padding.

Save the ciphertext block containing the unknown byte.

---

### Step 4 — Test Every Possible Byte

Generate 256 guesses.

For each guess:

- Append all recovered bytes.
- Append the candidate byte.
- Encrypt.
- Compare the resulting ciphertext block with the target block.

A matching ciphertext reveals the correct byte.

---

### Step 5 — Repeat

Recover one byte at a time until PKCS#7 padding is encountered.

At no point is the AES key required.

The attack relies entirely on:

- deterministic encryption,
- a fixed IV,
- and unrestricted access to the encryption oracle.

---

# 8. Step-by-Step Exploit Walkthrough

1. Log in using the provided employee credentials.

2. Visit **Notes**.

3. Create two notes containing identical plaintext.

4. Observe that both notes begin with identical ciphertext prefixes.

   This immediately suggests deterministic encryption.

5. Visit **Debug**.

6. Notice the diagnostic message indicating:

```
Legacy Compatibility Mode
Static IV Enabled
```

This confirms the suspicion.

7. Visit **Tickets**.

Several engineering tickets mention:

- strangely similar ciphertext,
- legacy compatibility mode,
- debug endpoint still accessible.

These hints point toward a cryptographic implementation flaw.

8. Visit **Audit**.

Locate the **Engineering Diagnostic Utility**.

This endpoint accepts arbitrary input and returns ciphertext generated using the vulnerable encryption routine.

9. Run the official solver:

```bash
python solver/solve.py --url http://localhost:5000
```

10. The solver automatically:

- detects block size,
- aligns the unknown flag,
- performs byte-at-a-time recovery,
- reconstructs the entire administrator flag.

11. Submit the recovered flag.

---

## Screenshot Placeholders

**[Screenshot: Notes page showing identical ciphertext prefixes]**

**[Screenshot: Debug page showing Static IV Enabled]**

**[Screenshot: Audit page showing Engineering Diagnostic Utility]**

**[Screenshot: Solver recovering the flag]**

---

# 9. Lessons Learned

This challenge demonstrates several important security principles.

- CBC mode depends on **unique, unpredictable IVs**.
- Reusing an IV destroys semantic security.
- Deterministic ciphertext is an immediate warning sign during security reviews.
- Internal debugging endpoints should never remain accessible in production.
- Home-grown cryptographic wrappers frequently introduce subtle but serious vulnerabilities.
- Exposing encryption functionality to untrusted users can unintentionally create powerful cryptographic oracles.

---

# 10. Defensive Mitigations

To properly secure a production system:

1. Generate a fresh, cryptographically secure random IV for every encryption operation.

2. Store or transmit the IV alongside the ciphertext.

   The IV is **not secret**; it only needs to be unique and unpredictable.

3. Prefer authenticated encryption modes such as:

   - AES-GCM
   - ChaCha20-Poly1305

4. Remove all debugging and diagnostic endpoints before deployment.

5. Never expose internal encryption utilities to untrusted users.

6. Treat deterministic ciphertext as a security finding requiring immediate investigation.

7. Use established cryptographic libraries instead of implementing custom encryption wrappers whenever possible.

---

# Conclusion

CipherVault demonstrates how a seemingly minor implementation mistake—reusing the same Initialization Vector in AES-CBC—can completely undermine the confidentiality guarantees of encryption.

Even though the AES key remains secret throughout the challenge, exposing a deterministic encryption oracle enables an attacker to recover protected data one byte at a time.

The challenge highlights an important lesson in applied cryptography:

> **Strong algorithms do not guarantee strong security. Secure systems depend just as much on correct implementation as they do on the underlying cryptographic primitives.**