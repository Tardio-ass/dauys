"""Anonymous voting passes: the organizer's server cannot link a ballot to the invite code it was issued for."""
import json
import secrets

from fastapi.testclient import TestClient

from backend import blind as B
from backend.main import app, db

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin"}


def make_poll(pid, voters=3):
    r = client.post("/api/polls", headers=ADMIN, json={
        "id": pid, "title_ru": "a", "title_kz": "b", "options": ["Alpha", "Beta"], "voters": voters, "blind": True})
    assert r.status_code == 200, r.text
    return r.json()


def get_pass(pid, code, key):
    """What the voter's browser does."""
    n, e = int(key["n"], 16), key["e"]
    token = secrets.token_hex(32)
    blinded, r = B.blind(pid, token, n, e)
    res = client.post(f"/api/polls/{pid}/pass", json={"code": code, "blinded": format(blinded, "x")})
    assert res.status_code == 200, res.text
    sig = B.unblind(int(res.json()["blind_signature"], 16), r, n)
    assert B.verify_pass(pid, token, sig, n, e)
    return token, format(sig, "x"), format(blinded, "x")


def vote_and_pay(pid, token, sig, option):
    inv = client.post(f"/api/polls/{pid}/vote", json={"token": token, "signature": sig, "option": option})
    assert inv.status_code == 200, inv.text
    client.post(f"/api/dev/simulate-payment/{inv.json()['invoice_id']}", headers=ADMIN)
    return inv.json()


def test_anonymous_pass_flow_and_unlinkability():
    data = make_poll("BLIND-1")
    codes, key = data["codes"], data["poll"]["pass_key"]
    assert key and "d" not in key and "pass_d" not in json.dumps(data)

    token, sig, blinded = get_pass("BLIND-1", codes[0], key)
    vote_and_pay("BLIND-1", token, sig, "Beta")

    # What the server stored about the invite: only the blinded value, which reveals nothing about the token.
    rows = db.query("SELECT * FROM codes WHERE poll_id = 'BLIND-1' AND pass_issued = 1")
    assert len(rows) == 1
    stored = json.dumps([dict(r) for r in rows])
    assert token not in stored and sig not in stored
    ballot_row = json.dumps([dict(r) for r in db.query("SELECT * FROM ballots WHERE poll_id = 'BLIND-1'")])
    assert blinded not in ballot_row and rows[0]["code_hash"] not in ballot_row  # no link invite -> ballot

    proto = client.get("/api/polls/BLIND-1/protocol").json()
    assert proto["passes_issued"] == 1 and proto["tally"] == {"Alpha": 0, "Beta": 1}
    assert client.post("/api/verify", json=proto).json()["valid"] is True


def test_one_pass_per_invite_and_one_vote_per_pass():
    data = make_poll("BLIND-2")
    codes, key = data["codes"], data["poll"]["pass_key"]
    token, sig, blinded = get_pass("BLIND-2", codes[0], key)
    # same request repeated -> same answer (lost response is not a lost vote)
    again = client.post("/api/polls/BLIND-2/pass", json={"code": codes[0], "blinded": blinded})
    assert again.status_code == 200
    # a second, different pass for the same invite -> refused
    other, _ = B.blind("BLIND-2", secrets.token_hex(32), int(key["n"], 16), key["e"])
    assert client.post("/api/polls/BLIND-2/pass", json={"code": codes[0], "blinded": format(other, "x")}).status_code == 409
    # unknown invite -> refused
    assert client.post("/api/polls/BLIND-2/pass", json={"code": "AAAA-BBBB-CCCC", "blinded": format(other, "x")}).status_code == 403

    vote_and_pay("BLIND-2", token, sig, "Alpha")
    assert client.post("/api/polls/BLIND-2/vote", json={"token": token, "signature": sig, "option": "Beta"}).status_code == 409


def test_forged_passes_and_plain_codes_are_rejected():
    data = make_poll("BLIND-3")
    codes = data["codes"]
    fake = client.post("/api/polls/BLIND-3/vote", json={"token": secrets.token_hex(32), "signature": "abc123", "option": "Alpha"})
    assert fake.status_code == 403
    # the invite code alone cannot vote in an anonymous-pass poll
    assert client.post("/api/polls/BLIND-3/vote", json={"code": codes[0], "option": "Alpha"}).status_code == 400


def test_verifier_catches_tampered_pass_protocol():
    data = make_poll("BLIND-4")
    codes, key = data["codes"], data["poll"]["pass_key"]
    for c, opt in [(codes[0], "Alpha"), (codes[1], "Beta")]:
        t, s, _ = get_pass("BLIND-4", c, key)
        vote_and_pay("BLIND-4", t, s, opt)
    proto = client.get("/api/polls/BLIND-4/protocol").json()
    assert client.post("/api/verify", json=proto).json()["valid"] is True

    forged = json.loads(json.dumps(proto))  # server invents a third vote with a made-up pass
    t = secrets.token_hex(32)
    forged["ballots"].append({"code_hash": B.voter_key("BLIND-4", t), "token": t, "signature": "1234", "option": "Alpha",
                              "status": "confirmed"})
    forged["tally"]["Alpha"] += 1
    res = client.post("/api/verify", json=forged).json()
    assert res["valid"] is False and res["invalid_passes"]

    inflated = json.loads(json.dumps(proto))
    inflated["passes_issued"] = 1  # fewer passes than counted votes
    assert client.post("/api/verify", json=inflated).json()["valid"] is False
