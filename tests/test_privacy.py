"""The payment processor must not be able to read choices while a poll is open."""
import json

from fastapi.testclient import TestClient

from backend import main
from backend.main import app, ballot_digest

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin"}


def make_poll(pid):
    r = client.post("/api/polls", headers=ADMIN, json={
        "id": pid, "title_ru": "a", "title_kz": "b", "options": ["Alpha", "Beta"], "voters": 2})
    return r.json()["codes"]


def test_invoice_label_hides_option_and_protocol_hides_refs_until_close():
    codes = make_poll("PRIV-1")
    inv = client.post("/api/polls/PRIV-1/vote", json={"code": codes[0], "option": "Beta"}).json()["invoice_id"]

    label = main.payments.get_invoice_label(inv)  # what the payment processor sees
    assert "Beta" not in label and "Alpha" not in label

    client.post(f"/api/dev/simulate-payment/{inv}", headers=ADMIN)
    open_proto = client.get("/api/polls/PRIV-1/protocol").json()
    assert open_proto["payment_refs"] == "hidden_until_close"
    dumped = json.dumps(open_proto)
    assert inv not in dumped and "SIMULATED-" not in dumped  # no invoice id / txid next to options
    assert client.post("/api/verify", json=open_proto).json()["valid"] is True
    live_open = client.get("/api/polls/PRIV-1/verify-live").json()
    assert live_open["valid"] is True and inv not in json.dumps(live_open)

    client.post("/api/polls/PRIV-1/close", headers=ADMIN)
    closed = client.get("/api/polls/PRIV-1/protocol").json()
    assert closed["payment_refs"] == "published"
    b = closed["ballots"][0]
    assert b["invoice_id"] == inv and b["txid"]
    # anyone can recompute the label from the published salt and check the counted option
    assert ballot_digest("PRIV-1", b["option"], b["salt"])[:24] in label
    assert client.post("/api/verify", json=closed).json()["valid"] is True
    assert client.get("/api/polls/PRIV-1/verify-live").json()["all_options_match_invoices"] is True
