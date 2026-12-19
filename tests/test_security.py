"""Regression tests for issues found in review: races, missing txid, tampered protocol."""
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from backend import main
from backend.main import app, apply_payment_status, db

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin"}


def new_poll(pid, voters=2):
    r = client.post("/api/polls", headers=ADMIN, json={
        "id": pid, "title_ru": "q", "title_kz": "q", "title_en": "q", "options": ["A", "B"], "voters": voters})
    assert r.status_code == 200, r.text
    return r.json()["codes"]


def test_parallel_votes_with_one_code_create_one_invoice_and_one_vote():
    code = new_poll("RACE-1")[0]
    with ThreadPoolExecutor(max_workers=20) as ex:
        results = list(ex.map(lambda opt: client.post("/api/polls/RACE-1/vote", json={"code": code, "option": opt}),
                              ["A"] * 10 + ["B"] * 10))
    ok = [r.json() for r in results if r.status_code == 200]
    assert len({r["invoice_id"] for r in ok}) == 1, "only one invoice may exist for a code"
    assert len(db.ballots_for_poll("RACE-1")) == 1

    invoice = ok[0]["invoice_id"]
    main.payments.simulate_payment(invoice)
    with ThreadPoolExecutor(max_workers=20) as ex:
        list(ex.map(lambda _: client.get(f"/api/ballots/{invoice}"), range(20)))
    assert client.get("/api/polls/RACE-1").json()["votes"] == 1


def test_confirmed_without_txid_is_not_counted():
    code = new_poll("TXID-1")[0]
    inv = client.post("/api/polls/TXID-1/vote", json={"code": code, "option": "A"}).json()["invoice_id"]
    b = apply_payment_status(inv, "confirmed", None)
    assert b["status"] == "detected"
    assert client.get("/api/polls/TXID-1").json()["votes"] == 0
    b = apply_payment_status(inv, "confirmed", "abc123")
    assert b["status"] == "confirmed"
    assert client.get("/api/polls/TXID-1").json()["votes"] == 1


def test_verify_live_catches_option_rewritten_on_server():
    code = new_poll("TAMPER-1")[0]
    inv = client.post("/api/polls/TAMPER-1/vote", json={"code": code, "option": "A"}).json()["invoice_id"]
    main.payments.simulate_payment(inv)
    client.get(f"/api/ballots/{inv}")
    assert client.get("/api/polls/TAMPER-1/verify-live").json()["valid"] is True

    db.execute("UPDATE ballots SET option = 'B' WHERE invoice_id = ?", (inv,))  # malicious server edit
    proto = client.get("/api/polls/TAMPER-1/protocol").json()
    assert client.post("/api/verify", json=proto).json()["valid"] is True   # internally consistent...
    live = client.get("/api/polls/TAMPER-1/verify-live").json()
    assert live["valid"] is False and live["all_options_match_invoices"] is False  # ...but caught live


def test_published_commitment_catches_swapped_voter_list():
    new_poll("COMMIT-1")
    proto = client.get("/api/polls/COMMIT-1/protocol").json()
    good = proto["commitment"]
    assert client.post("/api/verify", json={**proto, "published_commitment": good}).json()["valid"] is True
    assert client.post("/api/verify", json={**proto, "published_commitment": "0" * 64}).json()["valid"] is False
