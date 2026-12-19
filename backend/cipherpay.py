"""CipherPay integration.

CipherPay watches the poll wallet with its viewing key (it cannot spend) and gives
every invoice its own shielded address, so each vote is a separate private payment.

The public docs we could read describe:
  POST /api/invoices            {product_name, size, price_eur} -> {invoice_id, price_zec, expires_at, ...}
  GET  /api/invoices/{id}/status -> {invoice_id, status, detected_txid, confirmations}
  statuses: pending, detected, confirmed (README also shows "paid"), expired, refunded
  webhook headers X-CipherPay-Signature / X-CipherPay-Timestamp,
          signature = HMAC-SHA256(webhook_secret, "<timestamp>.<raw body>")
Field names are read defensively because the docs are not fully consistent.
Without an API key the app uses SimulatedCipherPay, and every response says mode="simulation".
"""
import hashlib
import hmac
import secrets
import time
from datetime import datetime, timedelta, timezone

import httpx

PAID_STATUSES = {"confirmed", "paid", "complete", "completed"}
SEEN_STATUSES = {"detected"}
DEAD_STATUSES = {"expired", "cancelled", "canceled", "refunded"}


def normalize_status(raw: str | None) -> str:
    s = (raw or "").lower()
    if s in PAID_STATUSES:
        return "confirmed"
    if s in SEEN_STATUSES:
        return "detected"
    if s in DEAD_STATUSES:
        return "expired"
    return "pending"


class CipherPayError(RuntimeError):
    pass


class CipherPayClient:
    mode = "cipherpay"

    def __init__(self, api_key: str, api_base: str, checkout_base: str, timeout: float = 15.0):
        self.api_key = api_key
        self.api_base = api_base
        self.checkout_base = checkout_base
        self.timeout = timeout

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def create_invoice(self, product_name: str, price_eur: float) -> dict:
        body = {"product_name": product_name, "size": "1", "price_eur": price_eur}
        try:
            r = httpx.post(f"{self.api_base}/api/invoices", json=body, headers=self._headers(), timeout=self.timeout)
        except httpx.HTTPError as e:
            raise CipherPayError(f"CipherPay unreachable: {e}") from e
        if r.status_code >= 400:
            raise CipherPayError(f"CipherPay create_invoice failed: HTTP {r.status_code} {r.text[:300]}")
        data = r.json()
        invoice_id = data.get("invoice_id") or data.get("id")
        if not invoice_id:
            raise CipherPayError(f"CipherPay response has no invoice id: {data}")
        checkout_url = (
            data.get("checkout_url") or data.get("url") or data.get("hosted_url")
            or f"{self.checkout_base}/pay/{invoice_id}"
        )
        return {
            "invoice_id": invoice_id,
            "checkout_url": checkout_url,
            "price_zec": data.get("price_zec"),
            "expires_at": data.get("expires_at"),
            "raw": data,
        }

    def get_invoice_label(self, invoice_id: str) -> str | None:
        """product_name stored on the invoice when the vote was created (None if not available)."""
        try:
            r = httpx.get(f"{self.api_base}/api/invoices/{invoice_id}", headers=self._headers(), timeout=self.timeout)
        except httpx.HTTPError as e:
            raise CipherPayError(f"CipherPay unreachable: {e}") from e
        if r.status_code >= 400:
            return None
        data = r.json()
        return data.get("product_name") or data.get("description")

    def get_status(self, invoice_id: str) -> dict:
        try:
            r = httpx.get(f"{self.api_base}/api/invoices/{invoice_id}/status", headers=self._headers(), timeout=self.timeout)
        except httpx.HTTPError as e:
            raise CipherPayError(f"CipherPay unreachable: {e}") from e
        if r.status_code >= 400:
            raise CipherPayError(f"CipherPay status failed: HTTP {r.status_code} {r.text[:300]}")
        data = r.json()
        return {
            "status": normalize_status(data.get("status")),
            "raw_status": data.get("status"),
            "txid": data.get("detected_txid") or data.get("txid"),
            "confirmations": data.get("confirmations"),
        }


class SimulatedCipherPay:
    """Local stand-in for development and tests. Never presented as a real payment."""

    mode = "simulation"

    def __init__(self) -> None:
        self.invoices: dict[str, dict] = {}

    def create_invoice(self, product_name: str, price_eur: float) -> dict:
        invoice_id = "sim_" + secrets.token_hex(8)
        expires = datetime.now(timezone.utc) + timedelta(minutes=30)
        self.invoices[invoice_id] = {"status": "pending", "txid": None, "product_name": product_name}
        return {
            "invoice_id": invoice_id,
            "checkout_url": f"/simulated-checkout/{invoice_id}",
            "price_zec": None,
            "expires_at": expires.isoformat(),
            "raw": {},
        }

    def simulate_payment(self, invoice_id: str) -> None:
        inv = self.invoices.get(invoice_id)
        if inv is None:
            raise CipherPayError("unknown simulated invoice")
        inv["status"] = "confirmed"
        inv["txid"] = "SIMULATED-" + secrets.token_hex(16)

    def get_invoice_label(self, invoice_id: str) -> str | None:
        inv = self.invoices.get(invoice_id)
        return inv["product_name"] if inv else None

    def get_status(self, invoice_id: str) -> dict:
        inv = self.invoices.get(invoice_id)
        if inv is None:
            return {"status": "expired", "raw_status": "unknown", "txid": None, "confirmations": None}
        return {"status": inv["status"], "raw_status": inv["status"], "txid": inv["txid"], "confirmations": None}


def verify_webhook_signature(secret: str, timestamp: str, body: bytes, signature: str, tolerance_s: int = 300) -> bool:
    """HMAC-SHA256 over "<timestamp>.<raw body>". Accepts hex (optionally "sha256=" prefixed)."""
    if not secret or not timestamp or not signature:
        return False
    if timestamp.isdigit():
        ts = int(timestamp)
        if ts > 10**11:  # milliseconds
            ts //= 1000
        if abs(time.time() - ts) > tolerance_s:
            return False
    expected = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    provided = signature.strip()
    if provided.startswith("sha256="):
        provided = provided[len("sha256="):]
    return hmac.compare_digest(expected, provided.lower())
