"""Dauys backend: private 1-person-1-vote polls on Zcash, with a recountable protocol.

Run:  uvicorn backend.main:app --reload
"""
import asyncio
import hashlib
import hmac
import json
import logging
import re
import secrets
import sqlite3
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import blind as blindsig
from .cipherpay import CipherPayClient, CipherPayError, SimulatedCipherPay, verify_webhook_signature
from .codes import commitment, generate_codes, hash_code
from .config import settings
from .db import DB, now
from .verifier import recount, verify_protocol

log = logging.getLogger("dauys")
POLL_ID_RE = re.compile(r"^[A-Za-z0-9_-]{2,40}$")
MAX_VOTERS = 1000
TOKEN_RE = re.compile(r"^[0-9a-f]{64}$")
HEX_RE = re.compile(r"^[0-9a-f]{1,2048}$")
FINAL_STATUSES = ("confirmed", "duplicate_rejected", "late_rejected")


def ballot_digest(poll_id: str, option: str, salt: str) -> str:
    return hashlib.sha256(f"dauys:ballot:v1:{poll_id}:{option}:{salt}".encode()).hexdigest()


def invoice_label(poll_id: str, option: str, salt: str | None = None) -> str:
    """Text stored on the CipherPay invoice.

    It carries only a salted hash of the option, so the payment processor cannot read the choice while
    voting is open. The salt is published in the protocol, so anyone can later recompute the hash and
    check that the counted option is the one fixed when the invoice was created.
    Ballots created before salted labels (salt is None) used the plain option."""
    if salt is None:
        return f"Dauys {poll_id} - option: {option}"
    return f"Dauys {poll_id} - ballot {ballot_digest(poll_id, option, salt)[:24]}"


def make_payments():
    if settings.simulation:
        return SimulatedCipherPay()
    return CipherPayClient(settings.cipherpay_api_key, settings.cipherpay_api_base, settings.cipherpay_checkout_base)


db = DB(settings.db_path)
payments = make_payments()


# ---------------------------------------------------------------- per-code locking
# Two layers stop one code from producing two counted votes:
#   1. this in-process lock serialises everything done for one (poll, code);
#   2. partial UNIQUE indexes in SQLite (see db.py) reject a second open or counted ballot
#      even if requests race past the lock (e.g. several server processes).
_locks_guard = threading.Lock()
_code_locks: dict[tuple[str, str], threading.RLock] = {}


def code_lock(poll_id: str, code_hash: str) -> threading.RLock:
    with _locks_guard:
        return _code_locks.setdefault((poll_id, code_hash), threading.RLock())


# ---------------------------------------------------------------- vote state machine
def apply_payment_status(invoice_id: str, status: str, txid: str | None) -> dict | None:
    """Single place where a ballot becomes counted. Enforces one counted ballot per code."""
    ballot = db.get_ballot(invoice_id)
    if ballot is None:
        return None
    with code_lock(ballot["poll_id"], ballot["code_hash"]):
        ballot = db.get_ballot(invoice_id)  # re-read under the lock
        if ballot["status"] in FINAL_STATUSES:
            return ballot  # final states never change

        if status == "confirmed" and not txid:
            # Never count a vote without an on-chain transaction id.
            log.warning("invoice %s reported confirmed without txid; not counted yet", invoice_id)
            status = "detected"

        if status == "confirmed":
            poll = db.get_poll(ballot["poll_id"])
            already = [b for b in db.ballots_for_code(ballot["poll_id"], ballot["code_hash"])
                       if b["status"] == "confirmed" and b["invoice_id"] != invoice_id]
            if already:
                new_status = "duplicate_rejected"
            elif poll is None or poll["status"] != "open":
                new_status = "late_rejected"
            else:
                new_status = "confirmed"
            try:
                db.update_ballot(invoice_id, status=new_status, txid=txid, confirmed_at=now())
            except sqlite3.IntegrityError:
                db.update_ballot(invoice_id, status="duplicate_rejected", txid=txid, confirmed_at=now())
        elif status == "detected":
            db.update_ballot(invoice_id, status="detected", txid=txid)
        elif status == "expired":
            db.update_ballot(invoice_id, status="expired")
        return db.get_ballot(invoice_id)


def refresh_ballot(invoice_id: str) -> dict | None:
    try:
        st = payments.get_status(invoice_id)
    except CipherPayError as e:
        log.warning("status check failed for %s: %s", invoice_id, e)
        return db.get_ballot(invoice_id)
    return apply_payment_status(invoice_id, st["status"], st.get("txid"))


async def poller():
    """Fallback to webhooks: works on a laptop with no public URL."""
    while True:
        await asyncio.sleep(settings.poll_interval_s)
        for b in db.open_ballots():
            await asyncio.to_thread(refresh_ballot, b["invoice_id"])


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(poller())
    yield
    task.cancel()


app = FastAPI(title="Dauys", lifespan=lifespan)


# ---------------------------------------------------------------- helpers
def require_admin(token: str | None) -> None:
    if not settings.admin_token:
        raise HTTPException(503, "ADMIN_TOKEN is not configured on the server")
    if not token or not hmac.compare_digest(token, settings.admin_token):
        raise HTTPException(401, "admin token required")


def public_ballot(b: dict, reveal_payment_refs: bool) -> dict:
    # No plain codes exist anywhere on the server. Only the code hash, the choice and (after closing) the payment reference.
    # For anonymous-pass polls "code_hash" is the pass key H(token); token + signature let anyone check the pass.
    out = {"code_hash": b["code_hash"], "option": b["option"], "status": b["status"]}
    if b.get("token"):
        out.update(token=b["token"], signature=b["signature"])
    if not reveal_payment_refs:
        # While voting is open, publishing invoice id / txid / time next to the option would let the payment
        # processor (which knows its own invoices) read every choice. They are published when the poll closes.
        return out
    out.update(invoice_id=b["invoice_id"], txid=b["txid"], confirmed_at=b["confirmed_at"], salt=b.get("salt"))
    return out


def pass_key(poll: dict) -> dict | None:
    if not poll.get("blind"):
        return None
    return {"n": format(int(poll["pass_n"]), "x"), "e": poll["pass_e"], "scheme": "dauys-blind-rsa-fdh-sha256/v1"}


def protocol(poll: dict, reveal_payment_refs: bool | None = None) -> dict:
    if reveal_payment_refs is None:
        reveal_payment_refs = poll["status"] != "open"
    counted = db.ballots_for_poll(poll["id"], "confirmed")
    if not reveal_payment_refs:
        counted = sorted(counted, key=lambda b: b["code_hash"])  # no ordering by time either
    code_hashes = db.code_hashes(poll["id"])
    return {
        "format": "dauys-protocol/v1",
        "poll_id": poll["id"],
        "title": {"ru": poll["title_ru"], "kz": poll["title_kz"], "en": poll["title_en"]},
        "options": poll["options"],
        "status": poll["status"],
        "network": settings.network_label,
        "mode": payments.mode,
        "payment_refs": "published" if reveal_payment_refs else "hidden_until_close",
        "code_hashes": code_hashes,
        "commitment": poll["commitment"],
        "pass_key": pass_key(poll),
        "passes_issued": db.passes_issued(poll["id"]) if poll.get("blind") else None,
        "ballots": [public_ballot(b, reveal_payment_refs) for b in counted],
        "tally": recount(counted, poll["options"]),
        "generated_at": now(),
    }


def summary(poll: dict) -> dict:
    counted = db.ballots_for_poll(poll["id"], "confirmed")
    tally = recount(counted, poll["options"])
    return {
        "id": poll["id"], "title_ru": poll["title_ru"], "title_kz": poll["title_kz"], "title_en": poll["title_en"],
        "options": poll["options"], "status": poll["status"], "commitment": poll["commitment"],
        "voters": len(db.code_hashes(poll["id"])), "votes": len(counted), "tally": tally,
        "blind": bool(poll.get("blind")), "pass_key": pass_key(poll),
        "passes_issued": db.passes_issued(poll["id"]) if poll.get("blind") else None,
    }


# ---------------------------------------------------------------- API
class PollIn(BaseModel):
    id: str
    title_ru: str = Field(min_length=1, max_length=200)
    title_kz: str = Field(min_length=1, max_length=200)
    title_en: str = Field(default="", max_length=200)
    options: list[str] = Field(min_length=2, max_length=10)
    voters: int = Field(ge=1, le=MAX_VOTERS)
    # Anonymous passes: codes become invites, votes are cast with blind-signed passes (see blind.py).
    blind: bool = False


class VoteIn(BaseModel):
    option: str
    code: str | None = Field(default=None, min_length=4, max_length=40)   # simple polls
    token: str | None = None        # anonymous-pass polls: 64 hex chars made by the voter's browser
    signature: str | None = None    # unblinded server signature on the token (hex)


class PassIn(BaseModel):
    code: str = Field(min_length=4, max_length=40)
    blinded: str = Field(min_length=1, max_length=2048)


@app.get("/api/config")
def get_config():
    return {"mode": payments.mode, "network": settings.network_label, "vote_price_eur": settings.vote_price_eur}


@app.get("/api/polls")
def list_polls():
    return {"mode": payments.mode, "polls": [summary(p) for p in db.list_polls()]}


@app.get("/api/polls/{poll_id}")
def get_poll(poll_id: str):
    poll = db.get_poll(poll_id)
    if not poll:
        raise HTTPException(404, "poll not found")
    return summary(poll)


@app.post("/api/polls")
def create_poll(body: PollIn, x_admin_token: str | None = Header(default=None)):
    require_admin(x_admin_token)
    if not POLL_ID_RE.match(body.id):
        raise HTTPException(400, "poll id: 2-40 chars, letters, digits, - or _")
    options = [o.strip() for o in body.options if o.strip()]
    if len(options) < 2 or len(set(options)) != len(options):
        raise HTTPException(400, "need at least 2 distinct options")
    if db.get_poll(body.id):
        raise HTTPException(409, "poll id already exists")
    codes, hashes = generate_codes(body.id, body.voters)
    key = {}
    if body.blind:
        n, e, d = blindsig.keygen(settings.pass_key_bits)
        key = {"blind": True, "pass_n": str(n), "pass_e": e, "pass_d": str(d)}
    db.create_poll({"id": body.id, "title_ru": body.title_ru.strip(), "title_kz": body.title_kz.strip(),
                    "title_en": (body.title_en or body.title_ru).strip(), "options": options,
                    "commitment": commitment(hashes), **key}, hashes)
    return {
        "poll": summary(db.get_poll(body.id)),
        "codes": codes,  # shown ONCE. The server keeps only hashes.
        "warning": "Save and print these codes now. They are not stored and cannot be shown again.",
    }


@app.post("/api/polls/{poll_id}/close")
def close_poll(poll_id: str, x_admin_token: str | None = Header(default=None)):
    require_admin(x_admin_token)
    if not db.get_poll(poll_id):
        raise HTTPException(404, "poll not found")
    db.set_poll_status(poll_id, "closed")
    return summary(db.get_poll(poll_id))


@app.post("/api/polls/{poll_id}/pass")
def issue_pass(poll_id: str, body: PassIn):
    """Blind-signs a voting pass for a valid, unused invite code. The server never sees the pass itself."""
    poll = db.get_poll(poll_id)
    if not poll:
        raise HTTPException(404, "poll not found")
    if not poll.get("blind"):
        raise HTTPException(400, "this poll does not use anonymous passes")
    if poll["status"] != "open":
        raise HTTPException(409, "poll is closed")
    blinded_hex = body.blinded.lower()
    if not HEX_RE.match(blinded_hex):
        raise HTTPException(400, "blinded must be hex")
    n, d = int(poll["pass_n"]), int(poll["pass_d"])
    blinded = int(blinded_hex, 16)
    if not (1 < blinded < n):
        raise HTTPException(400, "blinded value out of range")
    code_hash = hash_code(poll_id, body.code)
    with code_lock(poll_id, code_hash):
        code = db.get_code(poll_id, code_hash)
        if not code:
            raise HTTPException(403, "invalid invite code")
        bh = hashlib.sha256(blinded_hex.encode()).hexdigest()
        if code["pass_issued"]:
            if code["blinded_hash"] == bh:  # same request repeated (e.g. lost response): same answer
                return {"blind_signature": code["blind_sig"]}
            raise HTTPException(409, "a pass was already issued for this code")
        sig = format(blindsig.sign_blinded(blinded, d, n), "x")
        if not db.mark_pass_issued(poll_id, code_hash, bh, sig):
            raise HTTPException(409, "a pass was already issued for this code")
    return {"blind_signature": sig}


@app.post("/api/polls/{poll_id}/vote")
def vote(poll_id: str, body: VoteIn):
    poll = db.get_poll(poll_id)
    if not poll:
        raise HTTPException(404, "poll not found")
    if poll["status"] != "open":
        raise HTTPException(409, "poll is closed")
    if body.option not in poll["options"]:
        raise HTTPException(400, "unknown option")
    token = signature = None
    if poll.get("blind"):
        token, signature = (body.token or "").lower(), (body.signature or "").lower()
        if not TOKEN_RE.match(token) or not HEX_RE.match(signature):
            raise HTTPException(400, "this poll uses anonymous passes: send token and signature (get a pass first)")
        if not blindsig.verify_pass(poll_id, token, int(signature, 16), int(poll["pass_n"]), poll["pass_e"]):
            raise HTTPException(403, "invalid voting pass")
        code_hash = blindsig.voter_key(poll_id, token)   # one counted vote per pass
    else:
        if not body.code:
            raise HTTPException(400, "code is required")
        code_hash = hash_code(poll_id, body.code)
        if not db.has_code(poll_id, code_hash):
            raise HTTPException(403, "invalid voting code")

    # Everything below runs under one lock per code, so parallel requests with the same code
    # cannot each create their own invoice.
    with code_lock(poll_id, code_hash):
        for b in db.ballots_for_code(poll_id, code_hash):
            if b["status"] in ("pending", "detected"):
                b = refresh_ballot(b["invoice_id"]) or b
            if b["status"] in ("confirmed", "detected", "duplicate_rejected", "late_rejected"):
                raise HTTPException(409, "this code has already voted")
            if b["status"] == "pending":
                if b["option"] == body.option:
                    return {"invoice_id": b["invoice_id"], "checkout_url": b["checkout_url"], "price_zec": b["price_zec"],
                            "expires_at": b["expires_at"], "status": "pending", "mode": payments.mode, "resumed": True}
                raise HTTPException(409, "a payment for another option is still open for this code; wait until it expires")

        salt = secrets.token_hex(16)
        try:
            inv = payments.create_invoice(invoice_label(poll_id, body.option, salt), settings.vote_price_eur)
        except CipherPayError as e:
            raise HTTPException(502, str(e))
        try:
            db.add_ballot({"invoice_id": inv["invoice_id"], "poll_id": poll_id, "code_hash": code_hash, "option": body.option,
                           "checkout_url": inv["checkout_url"], "price_zec": inv.get("price_zec"),
                           "expires_at": inv.get("expires_at"), "salt": salt,
                           "token": token, "signature": signature})
        except sqlite3.IntegrityError:
            raise HTTPException(409, "another vote with this code is already in progress")
    return {"invoice_id": inv["invoice_id"], "checkout_url": inv["checkout_url"], "price_zec": inv.get("price_zec"),
            "expires_at": inv.get("expires_at"), "status": "pending", "mode": payments.mode, "resumed": False}


@app.get("/api/ballots/{invoice_id}")
def ballot_status(invoice_id: str):
    b = db.get_ballot(invoice_id)
    if not b:
        raise HTTPException(404, "ballot not found")
    if b["status"] in ("pending", "detected"):
        b = refresh_ballot(invoice_id) or b
    return {"invoice_id": invoice_id, "status": b["status"], "txid": b["txid"], "poll_id": b["poll_id"], "mode": payments.mode}


@app.get("/api/polls/{poll_id}/protocol")
def get_protocol(poll_id: str):
    poll = db.get_poll(poll_id)
    if not poll:
        raise HTTPException(404, "poll not found")
    return protocol(poll)


@app.post("/api/verify")
def verify(payload: dict):
    return verify_protocol(payload)


@app.get("/api/polls/{poll_id}/verify-live")
def verify_live(poll_id: str):
    """Re-asks the payment processor about every counted ballot: is it paid, with the same txid,
    and does the option written on the invoice (when the ballot was created) match the counted option?
    This catches a protocol whose options were edited and whose tally was then recomputed."""
    poll = db.get_poll(poll_id)
    if not poll:
        raise HTTPException(404, "poll not found")
    proto = protocol(poll, reveal_payment_refs=True)
    offline = verify_protocol(proto)
    is_open = poll["status"] == "open"
    checks = []
    for b in proto["ballots"]:
        try:
            st = payments.get_status(b["invoice_id"])
            paid = st["status"] == "confirmed" and bool(st.get("txid")) and st["txid"] == b["txid"]
            label = payments.get_invoice_label(b["invoice_id"])
            option_ok = None if label is None else label == invoice_label(poll_id, b["option"], b.get("salt"))
            checks.append({"invoice_id": b["invoice_id"], "txid": b["txid"], "paid": paid,
                           "option_matches_invoice": option_ok, "remote_status": st.get("raw_status")})
        except CipherPayError as e:
            checks.append({"invoice_id": b["invoice_id"], "txid": b["txid"], "paid": False, "error": str(e)})
    all_paid = all(c["paid"] for c in checks)
    options_ok = all(c.get("option_matches_invoice") is not False for c in checks)
    if not options_ok:
        offline = {**offline, "valid": False,
                   "reason": "; ".join(filter(None, [offline["reason"], "counted option differs from the paid invoice"]))}
    offline["all_options_match_invoices"] = options_ok
    if is_open:  # do not leak invoice ids / txids next to options before the poll closes
        checks = [{"paid": c["paid"], "option_matches_invoice": c.get("option_matches_invoice")} for c in checks]
    return {**offline, "valid": offline["valid"] and all_paid, "payments_checked": len(checks),
            "all_payments_confirmed": all_paid, "payment_checks": checks, "mode": payments.mode,
            "payment_refs": "hidden_until_close" if is_open else "published"}


@app.post("/api/cipherpay/webhook")
async def cipherpay_webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("x-cipherpay-signature", "")
    ts = request.headers.get("x-cipherpay-timestamp", "")
    if not verify_webhook_signature(settings.cipherpay_webhook_secret, ts, body, sig):
        raise HTTPException(401, "bad signature")
    try:
        event = json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(400, "invalid JSON")
    invoice_id = event.get("invoice_id")
    if not invoice_id or not db.get_ballot(invoice_id):
        return {"ok": True, "ignored": True}
    # Do not trust the webhook body alone: re-check the invoice with the API.
    b = await asyncio.to_thread(refresh_ballot, invoice_id)
    return {"ok": True, "status": b["status"] if b else None}


# ---------------------------------------------------------------- compatibility routes (team frontend contract)
# Thin aliases over the endpoints above, so the team's frontend and ours can both talk to one backend.
@app.get("/api/capabilities")
def capabilities():
    live = payments.mode != "simulation"
    return {"ready": live, "cipherpay": live, "mode": payments.mode, "simulation": not live,
            "network": settings.network_label, "vote_price_eur": settings.vote_price_eur,
            "admin_configured": bool(settings.admin_token)}


@app.get("/api/public/polls")
def public_polls():
    return list_polls()


@app.post("/api/polls/{poll_id}/invoice")
def create_vote_invoice(poll_id: str, payload: dict):
    code = payload.get("code") or payload.get("voting_code") or payload.get("voter_code") or ""
    option = payload.get("option") or payload.get("choice") or payload.get("option_id") or ""
    if not isinstance(code, str) or not isinstance(option, str):
        raise HTTPException(400, "code and option must be strings")
    try:
        body = VoteIn(code=code or None, option=option, token=payload.get("token"), signature=payload.get("signature"))
    except ValueError:
        raise HTTPException(400, "code and option are required")
    return vote(poll_id, body)


@app.get("/api/polls/{poll_id}/invoices/{invoice_id}")
def poll_invoice_status(poll_id: str, invoice_id: str):
    b = db.get_ballot(invoice_id)
    if not b or b["poll_id"] != poll_id:
        raise HTTPException(404, "invoice not found for this poll")
    return ballot_status(invoice_id)


@app.get("/api/polls/{poll_id}/results")
def poll_results(poll_id: str):
    return get_poll(poll_id)


@app.get("/api/polls/{poll_id}/audit")
def poll_audit(poll_id: str):
    return get_protocol(poll_id)


# ---------------------------------------------------------------- simulation-only helpers
@app.post("/api/dev/simulate-payment/{invoice_id}")
def simulate_payment(invoice_id: str, x_admin_token: str | None = Header(default=None)):
    if payments.mode != "simulation":
        raise HTTPException(404, "not available with a real payment processor")
    require_admin(x_admin_token)
    try:
        payments.simulate_payment(invoice_id)
    except CipherPayError as e:
        raise HTTPException(404, str(e))
    return refresh_ballot(invoice_id)


@app.get("/simulated-checkout/{invoice_id}", response_class=HTMLResponse)
def simulated_checkout(invoice_id: str):
    if payments.mode != "simulation":
        raise HTTPException(404, "not available with a real payment processor")
    safe_id = json.dumps(invoice_id)  # embedded as a JS string literal
    return HTMLResponse(
        "<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>SIMULATION</title>"
        "<body style='font-family:system-ui,sans-serif;padding:40px 20px;background:#2a0b0b;color:#fff;max-width:560px;margin:auto'>"
        "<h1 style='color:#ff8a8a'>SIMULATION: no real Zcash payment</h1>"
        "<p>The server runs without a CipherPay API key. In live mode this page is CipherPay's checkout and the vote is "
        "paid from a shielded Zcash wallet.</p>"
        "<p>To continue the demo, confirm a <b>fake</b> payment with the admin token:</p>"
        "<input id='t' type='password' placeholder='admin token' style='padding:10px;width:100%;box-sizing:border-box;border-radius:8px;border:0'>"
        "<button id='b' style='margin-top:10px;padding:12px 18px;border:0;border-radius:8px;background:#f4b728;font-weight:700;cursor:pointer'>"
        "Simulate payment</button><p id='r'></p>"
        "<script>document.getElementById('b').onclick=async()=>{"
        "const r=await fetch('/api/dev/simulate-payment/'+encodeURIComponent(" + safe_id + "),"
        "{method:'POST',headers:{'X-Admin-Token':document.getElementById('t').value}});"
        "document.getElementById('r').textContent=r.ok?'Fake payment confirmed. Go back to the Dauys tab.':'Error: '+r.status;};"
        "</script></body>")


# ---------------------------------------------------------------- frontend
frontend = Path(settings.frontend_dir)
if (frontend / "static").is_dir():
    app.mount("/static", StaticFiles(directory=frontend / "static"), name="static")


@app.get("/")
def index():
    page = frontend / "index.html"
    if page.exists():
        return FileResponse(page)
    return JSONResponse({"service": "dauys", "mode": payments.mode, "hint": "frontend/index.html not found"})
