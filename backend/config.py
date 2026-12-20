"""Settings, read from environment variables (and an optional .env file).

Secrets (API key, webhook secret, admin token) must never be committed.
Copy .env.example to .env and fill it in locally.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Minimal .env loader: KEY=VALUE lines, no overriding of real env vars."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")


class Settings:
    def __init__(self) -> None:
        self.db_path = os.getenv("DAUYS_DB", str(ROOT / "dauys.sqlite"))
        self.frontend_dir = os.getenv("DAUYS_FRONTEND_DIR", str(ROOT / "frontend"))
        self.admin_token = os.getenv("ADMIN_TOKEN", "")

        # CipherPay. If no API key is set, the app runs in clearly labelled SIMULATION mode.
        self.cipherpay_api_key = os.getenv("CIPHERPAY_API_KEY", "")
        self.cipherpay_api_base = os.getenv("CIPHERPAY_API_BASE", "https://api.cipherpay.app").rstrip("/")
        self.cipherpay_checkout_base = os.getenv("CIPHERPAY_CHECKOUT_BASE", "https://www.cipherpay.app").rstrip("/")
        self.cipherpay_webhook_secret = os.getenv("CIPHERPAY_WEBHOOK_SECRET", "")

        # Price of one vote. Covers nothing but the on-chain transfer; it goes to the poll wallet.
        self.vote_price_eur = float(os.getenv("VOTE_PRICE_EUR", "0.10"))
        self.poll_interval_s = float(os.getenv("POLL_INTERVAL_S", "15"))
        self.pass_key_bits = int(os.getenv("PASS_KEY_BITS", "2048"))  # RSA key for anonymous voting passes
        self.network_label = os.getenv("ZCASH_NETWORK", "mainnet")

    @property
    def simulation(self) -> bool:
        return not self.cipherpay_api_key


settings = Settings()
