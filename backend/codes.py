"""One-time voting codes.

The organizer gets the plain codes exactly once (to print and hand out randomly).
The server stores and publishes only SHA-256 hashes, plus a commitment over all hashes,
before voting starts. That way codes cannot be added later without the change being visible.
"""
import hashlib
import secrets

# No 0/O/1/I/L to avoid confusion when typing. 32 symbols -> 5 bits per char.
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_GROUPS = 3
GROUP_LEN = 4  # 12 chars ~ 59 bits: too many to brute-force the published hashes


def generate_code() -> str:
    groups = ["".join(secrets.choice(ALPHABET) for _ in range(GROUP_LEN)) for _ in range(CODE_GROUPS)]
    return "-".join(groups)


def normalize_code(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum())


def hash_code(poll_id: str, code: str) -> str:
    """Hash is bound to the poll, so a code from one poll is useless in another."""
    data = f"dauys:v1:{poll_id}:{normalize_code(code)}".encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def commitment(code_hashes: list[str]) -> str:
    """Single fingerprint of the whole voter list (order-independent)."""
    joined = "\n".join(sorted(code_hashes)).encode("utf-8")
    return hashlib.sha256(joined).hexdigest()


def generate_codes(poll_id: str, count: int) -> tuple[list[str], list[str]]:
    codes: list[str] = []
    seen: set[str] = set()
    while len(codes) < count:
        c = generate_code()
        if c not in seen:
            seen.add(c)
            codes.append(c)
    return codes, [hash_code(poll_id, c) for c in codes]
