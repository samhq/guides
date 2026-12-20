"""Why a plain hash is not a pseudonym, and a keyed hash is.

    python3 snippets/hash_attack.py

A dataset is released with patient identifiers replaced by their SHA-256 hash. The
identifiers are numbers in the US social security number format, as in Synthea's records
(Synthea's are all fake and start with 999). Anyone can hash every possible number and
look the released hashes up.
"""
import hashlib
import hmac
import secrets
import time

released_id = "999-93-8227"  # a synthetic identifier in Synthea's format
plain = hashlib.sha256(released_id.encode()).hexdigest()
print("released plain hash:", plain[:16], "...")

# The attacker hashes every candidate from 999-00-0000 to 999-99-9999.
start = time.time()
found = None
for n in range(1_000_000):
    candidate = f"999-{n // 10000:02d}-{n % 10000:04d}"
    if hashlib.sha256(candidate.encode()).hexdigest() == plain:
        found = candidate
        break
elapsed = time.time() - start
rate = (n + 1) / elapsed
print(f"plain hash reversed: {found} after {n + 1:,} guesses in {elapsed:.1f} s")
print(f"all 10^9 nine-digit numbers at that rate: about {1e9 / rate / 60:.0f} minutes on one CPU core")

# With a keyed hash (HMAC-SHA256), the same search is useless without the key.
key = secrets.token_bytes(32)
keyed = hmac.new(key, released_id.encode(), hashlib.sha256).hexdigest()
guess = hmac.new(b"a guessed key", released_id.encode(), hashlib.sha256).hexdigest()
print("keyed hash of the id:      ", keyed[:16], "...")
print("attacker's hash, wrong key:", guess[:16], "...  (no match, so nothing to look up)")
