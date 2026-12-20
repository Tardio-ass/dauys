"""SQLite storage. Plain voting codes are never stored, only their hashes."""
import json
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS polls (
    id          TEXT PRIMARY KEY,
    title_ru    TEXT NOT NULL,
    title_kz    TEXT NOT NULL,
    title_en    TEXT NOT NULL,
    options     TEXT NOT NULL,          -- JSON list
    commitment  TEXT NOT NULL,          -- sha256 over sorted code hashes
    status      TEXT NOT NULL DEFAULT 'open',
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS codes (
    poll_id    TEXT NOT NULL,
    code_hash  TEXT NOT NULL,
    PRIMARY KEY (poll_id, code_hash)
);
CREATE TABLE IF NOT EXISTS ballots (
    invoice_id    TEXT PRIMARY KEY,
    poll_id       TEXT NOT NULL,
    code_hash     TEXT NOT NULL,
    option        TEXT NOT NULL,
    status        TEXT NOT NULL,         -- pending | detected | confirmed | expired | duplicate_rejected | late_rejected
    checkout_url  TEXT,
    price_zec     TEXT,
    expires_at    TEXT,
    txid          TEXT,
    salt          TEXT,                  -- random; the invoice label carries only H(poll, option, salt)
    created_at    TEXT NOT NULL,
    confirmed_at  TEXT
);
CREATE INDEX IF NOT EXISTS ballots_by_code ON ballots(poll_id, code_hash);
-- Hard guarantees, even under concurrent requests or several server processes:
CREATE UNIQUE INDEX IF NOT EXISTS one_counted_vote_per_code ON ballots(poll_id, code_hash) WHERE status = 'confirmed';
CREATE UNIQUE INDEX IF NOT EXISTS one_open_invoice_per_code ON ballots(poll_id, code_hash) WHERE status IN ('pending', 'detected');
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DB:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.conn.executescript(SCHEMA)
            # Columns added after the first release: add them to existing databases.
            migrations = {
                "ballots": {"salt": "TEXT", "token": "TEXT", "signature": "TEXT"},
                "polls": {"blind": "INTEGER NOT NULL DEFAULT 0", "pass_n": "TEXT", "pass_e": "INTEGER", "pass_d": "TEXT"},
                "codes": {"pass_issued": "INTEGER NOT NULL DEFAULT 0", "blinded_hash": "TEXT", "blind_sig": "TEXT"},
            }
            for table, cols in migrations.items():
                have = {r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")}
                for col, decl in cols.items():
                    if col not in have:
                        self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
            self.conn.commit()

    def execute(self, sql: str, params: tuple = ()):
        with self.lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        with self.lock:
            return self.conn.execute(sql, params).fetchall()

    # --- polls ---
    def create_poll(self, poll: dict, code_hashes: list[str]) -> None:
        with self.lock:
            self.conn.execute(
                "INSERT INTO polls (id, title_ru, title_kz, title_en, options, commitment, status, created_at, "
                "blind, pass_n, pass_e, pass_d) VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?, ?, ?, ?)",
                (poll["id"], poll["title_ru"], poll["title_kz"], poll["title_en"],
                 json.dumps(poll["options"], ensure_ascii=False), poll["commitment"], now(),
                 1 if poll.get("blind") else 0, poll.get("pass_n"), poll.get("pass_e"), poll.get("pass_d")),
            )
            self.conn.executemany(
                "INSERT INTO codes (poll_id, code_hash) VALUES (?, ?)",
                [(poll["id"], h) for h in code_hashes],
            )
            self.conn.commit()

    def get_poll(self, poll_id: str) -> dict | None:
        rows = self.query("SELECT * FROM polls WHERE id = ?", (poll_id,))
        if not rows:
            return None
        p = dict(rows[0])
        p["options"] = json.loads(p["options"])
        return p

    def list_polls(self) -> list[dict]:
        out = []
        for r in self.query("SELECT * FROM polls ORDER BY created_at DESC"):
            p = dict(r)
            p["options"] = json.loads(p["options"])
            out.append(p)
        return out

    def code_hashes(self, poll_id: str) -> list[str]:
        return [r["code_hash"] for r in self.query("SELECT code_hash FROM codes WHERE poll_id = ? ORDER BY code_hash", (poll_id,))]

    def has_code(self, poll_id: str, code_hash: str) -> bool:
        return bool(self.query("SELECT 1 FROM codes WHERE poll_id = ? AND code_hash = ?", (poll_id, code_hash)))

    def get_code(self, poll_id: str, code_hash: str) -> dict | None:
        rows = self.query("SELECT * FROM codes WHERE poll_id = ? AND code_hash = ?", (poll_id, code_hash))
        return dict(rows[0]) if rows else None

    def mark_pass_issued(self, poll_id: str, code_hash: str, blinded_hash: str, blind_sig: str) -> bool:
        """Atomically marks an invite as used. False if it was already used."""
        cur = self.execute(
            "UPDATE codes SET pass_issued = 1, blinded_hash = ?, blind_sig = ? "
            "WHERE poll_id = ? AND code_hash = ? AND pass_issued = 0",
            (blinded_hash, blind_sig, poll_id, code_hash))
        return cur.rowcount == 1

    def passes_issued(self, poll_id: str) -> int:
        return self.query("SELECT COUNT(*) AS c FROM codes WHERE poll_id = ? AND pass_issued = 1", (poll_id,))[0]["c"]

    def set_poll_status(self, poll_id: str, status: str) -> None:
        self.execute("UPDATE polls SET status = ? WHERE id = ?", (status, poll_id))

    # --- ballots ---
    def add_ballot(self, b: dict) -> None:
        self.execute(
            "INSERT INTO ballots (invoice_id, poll_id, code_hash, option, status, checkout_url, price_zec, expires_at, salt, "
            "token, signature, created_at) VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?, ?, ?)",
            (b["invoice_id"], b["poll_id"], b["code_hash"], b["option"], b["checkout_url"],
             None if b.get("price_zec") is None else str(b["price_zec"]), b.get("expires_at"), b.get("salt"),
             b.get("token"), b.get("signature"), now()),
        )

    def get_ballot(self, invoice_id: str) -> dict | None:
        rows = self.query("SELECT * FROM ballots WHERE invoice_id = ?", (invoice_id,))
        return dict(rows[0]) if rows else None

    def ballots_for_code(self, poll_id: str, code_hash: str) -> list[dict]:
        return [dict(r) for r in self.query(
            "SELECT * FROM ballots WHERE poll_id = ? AND code_hash = ? ORDER BY created_at", (poll_id, code_hash))]

    def ballots_for_poll(self, poll_id: str, status: str | None = None) -> list[dict]:
        if status:
            rows = self.query("SELECT * FROM ballots WHERE poll_id = ? AND status = ? ORDER BY confirmed_at, created_at", (poll_id, status))
        else:
            rows = self.query("SELECT * FROM ballots WHERE poll_id = ? ORDER BY created_at", (poll_id,))
        return [dict(r) for r in rows]

    def open_ballots(self) -> list[dict]:
        return [dict(r) for r in self.query("SELECT * FROM ballots WHERE status IN ('pending', 'detected')")]

    def update_ballot(self, invoice_id: str, **fields) -> None:
        keys = ", ".join(f"{k} = ?" for k in fields)
        self.execute(f"UPDATE ballots SET {keys} WHERE invoice_id = ?", (*fields.values(), invoice_id))
