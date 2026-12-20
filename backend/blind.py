"""Blind RSA voting passes (Chaum blind signatures, full-domain hash).

Flow:
  1. The voter's browser makes a random token and computes m = FDH(poll, token).
  2. It blinds m with a random r:  b = m * r^e mod n   and sends b together with its invite code.
  3. The server checks the invite (once per code) and signs blindly:  s' = b^d mod n.
  4. The browser unblinds:  s = s' * r^-1 mod n.  Now (token, s) is a valid pass: s^e == FDH(poll, token).
  5. The voter votes with (token, s), not with the invite code.

The server saw the invite code and b, but never token or s, so it cannot link a pass (and the ballot cast
with it) to the invite it issued it for. Anyone can verify a pass with the public key (n, e).
This is textbook blind RSA with a full-domain hash, not the RFC 9474 suite; fine for a prototype.
The JavaScript in frontend/static/app.js implements the same FDH byte for byte.
"""
import hashlib
import secrets

E = 65537
_SMALL_PRIMES = [p for p in range(3, 2000) if all(p % q for q in range(2, int(p ** 0.5) + 1))]


def _probable_prime(n: int, rounds: int = 40) -> bool:
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _prime(bits: int) -> int:
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if c % E != 1 and _probable_prime(c):
            return c


def keygen(bits: int = 2048) -> tuple[int, int, int]:
    """Returns (n, e, d)."""
    while True:
        p, q = _prime(bits // 2), _prime(bits // 2)
        if p == q:
            continue
        n, phi = p * q, (p - 1) * (q - 1)
        if n.bit_length() != bits:
            continue
        d = pow(E, -1, phi)
        return n, E, d


def fdh(poll_id: str, token: str, n: int) -> int:
    """Full-domain hash of the pass token into Z_n: SHA-256(counter_be32 || msg) blocks, reduced mod n."""
    msg = f"dauys:pass:v1:{poll_id}:{token}".encode()
    k = (n.bit_length() + 7) // 8 + 16
    out, i = b"", 0
    while len(out) < k:
        out += hashlib.sha256(i.to_bytes(4, "big") + msg).digest()
        i += 1
    return int.from_bytes(out[:k], "big") % n


def sign_blinded(blinded: int, d: int, n: int) -> int:
    return pow(blinded, d, n)


def verify_pass(poll_id: str, token: str, signature: int, n: int, e: int) -> bool:
    if not (0 < signature < n):
        return False
    return pow(signature, e, n) == fdh(poll_id, token, n)


def voter_key(poll_id: str, token: str) -> str:
    """What identifies a pass-holder in the ballots table (one counted vote per pass)."""
    return hashlib.sha256(f"dauys:token:v1:{poll_id}:{token}".encode()).hexdigest()


# --- client-side helpers (the browser does this; used by tests and the CLI) ---
def blind(poll_id: str, token: str, n: int, e: int) -> tuple[int, int]:
    """Returns (blinded, r)."""
    m = fdh(poll_id, token, n)
    while True:
        r = secrets.randbelow(n - 2) + 2
        try:
            pow(r, -1, n)
            break
        except ValueError:
            continue
    return (m * pow(r, e, n)) % n, r


def unblind(blind_sig: int, r: int, n: int) -> int:
    return (blind_sig * pow(r, -1, n)) % n
