"""The team's frontend uses a second set of URLs. They must hit the same protected logic."""
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)
ADMIN = {"X-Admin-Token": "test-admin"}


def test_team_frontend_contract():
    caps = client.get("/api/capabilities").json()
    assert caps["mode"] == "simulation" and caps["ready"] is False

    r = client.post("/api/polls", headers=ADMIN, json={
        "id": "COMPAT-1", "title_ru": "a", "title_kz": "b", "options": ["A", "B"], "voters": 2})
    codes = r.json()["codes"]
    assert any(p["id"] == "COMPAT-1" for p in client.get("/api/public/polls").json()["polls"])

    inv = client.post("/api/polls/COMPAT-1/invoice", json={"voting_code": codes[0], "choice": "B"})
    assert inv.status_code == 200, inv.text
    iid = inv.json()["invoice_id"]
    assert client.get(f"/api/polls/COMPAT-1/invoices/{iid}").json()["status"] == "pending"
    assert client.get(f"/api/polls/OTHER/invoices/{iid}").status_code == 404

    client.post(f"/api/dev/simulate-payment/{iid}", headers=ADMIN)
    assert client.get("/api/polls/COMPAT-1/results").json()["tally"] == {"A": 0, "B": 1}
    # one person = one vote also through the alias
    assert client.post("/api/polls/COMPAT-1/invoice", json={"code": codes[0], "option": "A"}).status_code == 409
    audit = client.get("/api/polls/COMPAT-1/audit").json()
    assert client.post("/api/verify", json=audit).json()["valid"] is True
    assert client.post("/api/polls/COMPAT-1/invoice", json={}).status_code == 400
