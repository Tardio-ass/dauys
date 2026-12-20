"""Independent verification of a published poll protocol.

Anyone can download the protocol (GET /api/polls/{id}/protocol) and run these checks,
here or in their own code. They use only public data:
  1. the voter-list commitment matches the published code hashes;
  2. every counted ballot uses a code hash from that list;
  3. no code hash is counted twice (one person = one vote);
  4. every counted ballot names a valid option and has a payment reference (txid) -- payment references
     are withheld while the poll is open and published when it closes;
  5. the published tally equals a recount of the counted ballots.
Limits of the offline check: it proves the protocol is internally consistent. To detect a server that
rewrote ballots and recomputed everything, compare with data the server does not control:
  - the commitment published before voting  -> pass it as "published_commitment";
  - the paid invoices                        -> GET /api/polls/{id}/verify-live (checks txid and option);
  - each voter can find their own code hash in the protocol and check their option.
Checking that each txid / invoice is really paid on Zcash is done separately
(GET /api/polls/{id}/verify-live, or with the published viewing key in any wallet).
"""
from collections import Counter

from .codes import commitment


def recount(ballots: list[dict], options: list[str]) -> dict[str, int]:
    tally = {opt: 0 for opt in options}
    for b in ballots:
        if b.get("option") in tally:
            tally[b["option"]] += 1
    return tally


def verify_protocol(protocol: dict) -> dict:
    options = list(protocol.get("options") or [])
    code_hashes = list(protocol.get("code_hashes") or [])
    ballots = [b for b in (protocol.get("ballots") or []) if b.get("status", "confirmed") == "confirmed"]
    claimed_tally = protocol.get("tally") or {}

    recomputed_commitment = commitment(code_hashes)
    commitment_match = recomputed_commitment == protocol.get("commitment")
    # The commitment inside the protocol comes from the same server. For an independent check, compare it
    # with the value the organizer published elsewhere BEFORE voting (chat, forum, printed notice).
    published = (protocol.get("published_commitment") or "").strip().lower()
    published_match = None if not published else published == recomputed_commitment

    allowed = set(code_hashes)
    unknown_codes = sorted({b.get("code_hash") for b in ballots if b.get("code_hash") not in allowed})

    counts = Counter(b.get("code_hash") for b in ballots)
    duplicates = sorted(h for h, n in counts.items() if n > 1)

    invalid_options = sorted({str(b.get("option")) for b in ballots if b.get("option") not in options})
    # While a poll is open the server withholds payment references (see protocol "payment_refs").
    refs_hidden = protocol.get("payment_refs") == "hidden_until_close"
    missing_payment = [] if refs_hidden else sorted(b.get("invoice_id", "?") for b in ballots if not b.get("txid"))

    recomputed_tally = recount(ballots, options)
    tally_match = {k: int(v) for k, v in claimed_tally.items()} == recomputed_tally

    problems = []
    if not commitment_match:
        problems.append("voter-list commitment does not match the code hashes")
    if published_match is False:
        problems.append("voter list differs from the commitment published before voting")
    if unknown_codes:
        problems.append(f"{len(unknown_codes)} ballot(s) use codes that are not on the voter list")
    if duplicates:
        problems.append(f"{len(duplicates)} code(s) counted more than once")
    if invalid_options:
        problems.append("ballots with invalid options: " + ", ".join(invalid_options))
    if missing_payment:
        problems.append(f"{len(missing_payment)} counted ballot(s) without a payment txid")
    if not tally_match:
        problems.append("published tally does not match the recount")

    return {
        "valid": not problems,
        "reason": "; ".join(problems) if problems else "",
        "commitment_match": commitment_match,
        "recomputed_commitment": recomputed_commitment,
        "published_commitment_match": published_match,
        "unknown_codes": unknown_codes,
        "duplicates": duplicates,
        "invalid_options": invalid_options,
        "missing_payment": missing_payment,
        "payment_refs_hidden": refs_hidden,
        "tally_match": tally_match,
        "recomputed_tally": recomputed_tally,
        "counted_ballots": len(ballots),
    }
