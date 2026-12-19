# Dauys — private 1-person-1-vote polls on Zcash

**Category:** IV. Governance & Coordination · Zcash Build Weekend 2026
**License:** MIT

> Draft README. Team section, demo video link, final commit and AI-use statement are completed before submission.

## Problem
Zcash governance today counts coins, not people: polls are dominated by a few large holders and
very few humans take part. Local communities (clubs, meetups, student groups) have no simple way to vote
privately *and* prove the count is honest — and no tool in Kazakh or Russian.

## What works now
1. An organizer creates a poll and gets N one-time voting codes (shown once; the server keeps only SHA-256 hashes
   and publishes a commitment over them before voting starts).
2. A member enters their code, picks an option and pays a tiny vote (≈ €0.10) from any shielded Zcash wallet.
3. CipherPay, holding only the poll wallet's **viewing key**, detects the shielded payment to a per-vote address.
4. The vote is counted once per code; repeated or late votes are rejected.
5. Anyone can download the protocol and recount it (`/api/verify`), and re-check every payment (`/verify-live`).

### What the verification does and does not prove
- `/api/verify` (offline) proves the protocol is **internally consistent**: known codes only, no code counted twice,
  every counted vote has a txid, the tally matches. On its own it cannot detect a server that rewrote votes and
  recomputed everything.
- To catch that, compare with data the server does not control:
  - the voter-list **commitment published before voting** (pass it as `published_commitment`);
  - `/verify-live`: for every counted vote, the invoice must be paid, with the same txid, and the option written on
    the invoice at vote time must equal the counted option;
  - each voter can find their own code hash in the protocol and check their option.
UI in Kazakh, Russian and English.

## Zcash integration
| | |
|---|---|
| Network | **mainnet** (tested with real shielded transactions); simulation mode without an API key |
| Zcash features | shielded (Ironwood) payments, unified addresses, a unique address per vote, viewing key (watch-only) |
| Service | [CipherPay](https://cipherpay.app) — invoices + payment detection via the viewing key |
| Wallets tested | Zillions (sender), Zingo (poll wallet) |

**What Zcash guarantees:** the payment is shielded — sender, amount and memo are not visible on-chain.
**What the app guarantees:** one counted vote per code, only codes from the published list, recountable tally.
**Third party:** CipherPay sees which option each invoice is for (not who paid). It cannot spend funds.

## Run
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # set ADMIN_TOKEN; add CIPHERPAY_API_KEY for real payments
uvicorn backend.main:app --reload
# open http://127.0.0.1:8000
```
Without `CIPHERPAY_API_KEY` the app runs in **SIMULATION** mode (red banner); payments are faked with
`POST /api/dev/simulate-payment/{invoice_id}` (admin token required). Never presented as real.

## Test
```bash
pytest -q
```
Covers: full vote flow, one-code-one-vote, invalid codes, admin protection, closed polls, webhook signature,
tamper detection (changed vote, added code, wrong tally, duplicate), **20 parallel requests with one code
(exactly one invoice and one vote)**, no counting without a txid, and server-side option rewrite caught by `/verify-live`.
One code = one counted vote is enforced twice: a per-code lock in the app and partial UNIQUE indexes in SQLite.

## Limitations
- The organizer prints the codes, so voters must trust that codes are handed out at random (not linked to names).
- A voter can prove how they voted (their code hash is in the protocol) — no coercion resistance.
- CipherPay is a trusted third party for payment detection; the protocol can be re-checked with the viewing key.
- Some CipherPay API fields were inferred from public docs; webhook signature format to be confirmed.
- Hackathon prototype, not audited.

## Existing work and AI assistance
<!-- TODO: list team contributions and how AI tools were used, as the rules require. -->
