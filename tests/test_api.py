import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin"}


def create_poll(pid="CLUB-1", voters=3):
    r = client.post("/api/polls", headers=ADMIN, json={
        "id": pid, "title_ru": "Бюджет клуба", "title_kz": "Клуб бюджеті", "title_en": "Club budget",
        "options": ["Meetup", "Workshop"], "voters": voters})
    assert r.status_code == 200, r.text
    return r.json()


def pay(invoice_id):
    r = client.post(f"/api/dev/simulate-payment/{invoice_id}", headers=ADMIN)
    assert r.status_code == 200, r.text
    return r.json()


def test_full_flow_one_person_one_vote():
    data = create_poll()
    codes = data["codes"]
    assert len(codes) == 3
    assert codes[0] not in json.dumps(client.get("/api/polls/CLUB-1/protocol").json())  # plain codes never published

    r = client.post("/api/polls/CLUB-1/vote", json={"code": codes[0], "option": "Workshop"})
    assert r.status_code == 200, r.text
    inv = r.json()
    assert inv["mode"] == "simulation"
    assert client.get("/api/polls/CLUB-1").json()["votes"] == 0  # not counted before payment

    assert pay(inv["invoice_id"])["status"] == "confirmed"
    poll = client.get("/api/polls/CLUB-1").json()
    assert poll["votes"] == 1 and poll["tally"] == {"Meetup": 0, "Workshop": 1}

    # same code cannot vote again
    r = client.post("/api/polls/CLUB-1/vote", json={"code": codes[0], "option": "Meetup"})
    assert r.status_code == 409

    # protocol verifies offline and "live"
    proto = client.get("/api/polls/CLUB-1/protocol").json()
    assert client.post("/api/verify", json=proto).json()["valid"] is True
    assert client.get("/api/polls/CLUB-1/verify-live").json()["valid"] is True

    # tampering with the published protocol is caught
    proto["ballots"][0]["option"] = "Meetup"
    assert client.post("/api/verify", json=proto).json()["valid"] is False


def test_invalid_code_and_admin_protection():
    create_poll("CLUB-2", 1)
    assert client.post("/api/polls/CLUB-2/vote", json={"code": "NOPE-NOPE-NOPE", "option": "Meetup"}).status_code == 403
    r = client.post("/api/polls", json={"id": "X1", "title_ru": "a", "title_kz": "b", "options": ["1", "2"], "voters": 1})
    assert r.status_code == 401


def test_two_open_invoices_count_only_once():
    codes = create_poll("CLUB-3", 1)["codes"]
    first = client.post("/api/polls/CLUB-3/vote", json={"code": codes[0], "option": "Meetup"}).json()
    # same option again -> the open invoice is reused, not duplicated
    again = client.post("/api/polls/CLUB-3/vote", json={"code": codes[0], "option": "Meetup"}).json()
    assert again["invoice_id"] == first["invoice_id"] and again["resumed"] is True
    # different option while one is open -> refused
    assert client.post("/api/polls/CLUB-3/vote", json={"code": codes[0], "option": "Workshop"}).status_code == 409


def test_closed_poll_rejects_votes():
    codes = create_poll("CLUB-4", 1)["codes"]
    client.post("/api/polls/CLUB-4/close", headers=ADMIN)
    assert client.post("/api/polls/CLUB-4/vote", json={"code": codes[0], "option": "Meetup"}).status_code == 409


def test_webhook_requires_valid_signature():
    body = json.dumps({"event": "invoice.confirmed", "invoice_id": "nope"}).encode()
    ts = str(int(time.time()))
    assert client.post("/api/cipherpay/webhook", content=body,
                       headers={"X-CipherPay-Timestamp": ts, "X-CipherPay-Signature": "bad"}).status_code == 401
    sig = hmac.new(b"whsec_test", f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    r = client.post("/api/cipherpay/webhook", content=body,
                    headers={"X-CipherPay-Timestamp": ts, "X-CipherPay-Signature": sig})
    assert r.status_code == 200 and r.json()["ignored"] is True
