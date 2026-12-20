# Dauys — private one-person-one-vote polls on Zcash

**Track:** IV. Governance & Coordination · Zcash Build Weekend 2026
**Demo video:** _link added at submission_
**License:** MIT · **UI:** Kazakh / Russian / English

*Dauys* (Kazakh: «дауыс») means *voice* and *vote*.

## The problem

Crypto communities usually vote with coins: one coin is one vote. A few large holders decide,
and on transparent chains everyone can see who voted for what. Small communities like student clubs,
meetups and local Zcash groups need the opposite: **one person, one vote**, a **secret ballot**,
and a **result anyone can recount**. They also need it without a crypto PhD, in their own language.

## What Dauys does (working now, tested on mainnet)

1. **Create a poll.** The organizer writes a question and options and chooses the number of members.
   The server generates one-time codes (`XXXX-XXXX-XXXX`). They are shown **once**. The server stores
   only SHA-256 hashes and a **commitment** over the whole list, so codes cannot be added later unnoticed.
2. **Vote.** A member enters a code and picks an option. Dauys creates a CipherPay invoice with a
   **unique shielded address for this vote**.
3. **Pay privately.** The member pays a small amount (≈ €0.10) from any shielded Zcash wallet.
   CipherPay detects the payment with the poll wallet's **viewing key** (watch-only; it cannot spend).
4. **Count.** A vote is counted only when the payment is confirmed and has a txid, and only once per code.
   Repeat votes, unknown codes and votes after closing are rejected.
5. **Verify.** Anyone can download the protocol and recount it. *Verify live* asks the payment
   processor about every counted vote.

Demo convenience: «Fill with an example», click a code to vote with it, option cards, live result bars, and
a one-click «Verify this poll» button.

## Why each vote is a Zcash payment

One-person-one-vote comes from the **codes**, not from money. The payment adds three things:

- **An on-chain receipt for every counted vote.** The server cannot invent votes: each one must match
  a paid invoice with the same txid.
- **Privacy by default.** The payment is shielded, so sender, amount and memo are not visible on-chain.
- **Spam resistance.** A leaked code list still cannot be turned into thousands of free votes.

The money is not burned. It goes to the community's own wallet, so a vote works like a small contribution
to the fund the poll is about. The price is set by `VOTE_PRICE_EUR`.

## Privacy: who sees what

| Data | Server (organizer) | CipherPay | Zcash chain | Public protocol |
|---|---|---|---|---|
| Plain voting code | no (hash only) | no | no | no (hash only) |
| Who a code was given to | only if the organizer records it | no | no | no |
| Option chosen | yes | **no while the poll is open**: invoice label carries only `H(poll, option, salt)` | no | yes, per code hash |
| Payment sender / amount | no | amount only | **no** (shielded) | no |
| Invoice id, txid, salt | yes | its own invoices | — | **only after the poll closes** |
| Voter IP | yes (web server) | yes, if the voter opens the checkout page | no | no |

While a poll is open, the protocol publishes code hashes, options and the tally, but **not** invoice ids,
txids or timestamps. Otherwise the payment processor could match its invoices to choices. When the poll is
closed, everything is published, including each salt. Anyone can then recompute the invoice label and
confirm that the counted option is the one fixed at payment time.

## How to verify a result

- **Offline (`POST /api/verify`):** the commitment matches the code list, only known codes, no code counted twice,
  valid options, the tally equals a recount, and (after closing) every vote has a txid.
- **Against the pre-published commitment:** pass `published_commitment` to detect a changed voter list.
- **Live (`GET /api/polls/{id}/verify-live`):** for every counted vote, the invoice is paid, the txid is the same,
  and the hashed option on the invoice matches the counted option. This catches a server that rewrote votes
  and recomputed the tally (covered by a test).
- **Each voter** can find their own code hash in the protocol and check their option.

## Zcash integration

| | |
|---|---|
| Network | **mainnet**, tested with real shielded transactions. Simulation mode without an API key (red banner, never presented as real) |
| Zcash features | shielded payments, unified addresses, unique address per vote, viewing key (watch-only) |
| Payment service | [CipherPay](https://cipherpay.app): invoices, payment detection via viewing key |
| Wallets tested | Zillions (voter), Zingo (poll wallet) |
| Status updates | polling the CipherPay API every few seconds; signed webhook endpoint as a second path |

## Run it

Requires Python 3.11+.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env     # then edit .env: set ADMIN_TOKEN (and CIPHERPAY_API_KEY for real payments)
uvicorn backend.main:app --reload
```

**macOS / Linux**
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # then edit .env
uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000.

- **Without** `CIPHERPAY_API_KEY`, the app runs in **SIMULATION** mode. A red banner is shown, and payments are faked
  only through `POST /api/dev/simulate-payment/{invoice_id}` (admin token required).
- **With** a CipherPay API key, votes are real shielded mainnet payments. Create a merchant at cipherpay.app
  with your poll wallet's viewing key and put the API key in `.env`. **Never commit `.env`.**

## Tests

```bash
pytest -q        # 17 tests
```

The tests cover:

- the full vote flow, one code = one vote, invalid codes, admin protection and closed polls;
- webhook signature checks;
- **20 parallel requests with one code** produce exactly one invoice and one vote;
- no counting without a txid;
- tamper detection: a changed vote, an added code, a wrong tally or a duplicate;
- a server-side option rewrite, caught by `verify-live`;
- **no option, invoice id or txid leaks** to the payment processor or the public protocol while a poll is open.

One code = one counted vote is enforced twice: by a per-code lock in the app and by partial UNIQUE indexes in SQLite.

## API

| Method | Path | |
|---|---|---|
| GET | `/api/config` · `/api/capabilities` | mode (live / simulation), network, price |
| GET | `/api/polls` · `/api/polls/{id}` · `/api/polls/{id}/results` | polls and tallies |
| POST | `/api/polls` | create a poll (header `X-Admin-Token`); returns the codes once |
| POST | `/api/polls/{id}/close` | close a poll (admin) |
| POST | `/api/polls/{id}/vote` · `/api/polls/{id}/invoice` | `{code, option}` → payment link |
| GET | `/api/ballots/{invoice_id}` | payment / vote status |
| GET | `/api/polls/{id}/protocol` · `/api/polls/{id}/audit` | public protocol |
| POST | `/api/verify` | offline recount of a protocol |
| GET | `/api/polls/{id}/verify-live` | re-check every counted vote with the payment processor |
| POST | `/api/cipherpay/webhook` | signed payment notifications |

## Limitations and next steps

We are explicit about what this prototype does **not** solve:

- **Trust in the organizer.** The organizer generates and hands out the codes. The commitment stops codes being
  added later, and turnout (`used / issued`) is public, but an organizer could still vote with codes they never
  handed out. *Next:* members create their own secret and the organizer only approves it (blind signatures or
  Semaphore-style membership proofs).
- **No coercion resistance.** A voter can show someone their code and prove how they voted. This is an open
  problem for most e-voting systems (see MACI).
- **Payment processor.** CipherPay cannot read choices while voting is open. After closing it can link its
  invoices to options, though not to people. A voter who opens the checkout page reveals their IP to CipherPay;
  paying straight from the wallet to the shown address avoids that. *Next:* our own watch-only node with the
  viewing key instead of a third party.
- **Single server**, no high availability.
- **Paying to vote** needs a Zcash wallet. *Next:* sponsored votes paid by the organizer.
- The webhook path is implemented and signature-checked but was not exercised against CipherPay during the weekend
  (status comes from API polling). Some CipherPay API fields were inferred from public docs.
- Hackathon prototype. Not audited.

## Team

| Name | Role |
|---|---|
| _name_ | _role_ |
| _name_ | _role_ |
| _name_ | _role_ |
| _name_ | _role_ |

## Existing work, third-party components and AI assistance

- **Third-party components:** [FastAPI](https://fastapi.tiangolo.com), Uvicorn, httpx, pytest (see `requirements.txt`).
  Payment detection by [CipherPay](https://cipherpay.app). Wallets: Zillions, Zingo. No code was copied from other projects.
- **Written this weekend:** all code in this repository.
- **AI assistance:** we used Claude (Anthropic) as a coding assistant for backend code, tests, frontend layout and styling,
  and this README. The team chose the idea, made the design decisions, ran the real mainnet payments, reviewed the code
  and tested every flow by hand.
