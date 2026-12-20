#!/usr/bin/env bash
# One-command local start (macOS / Linux / Codespaces): bash run.sh
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
if [ ! -f .env ]; then
  cp .env.example .env
  TOKEN=$(.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(18))")
  sed -i.bak "s/^ADMIN_TOKEN=.*/ADMIN_TOKEN=$TOKEN/" .env && rm -f .env.bak
  echo "Created .env with a fresh admin token: $TOKEN"
  echo "No CIPHERPAY_API_KEY set -> SIMULATION mode (red banner). Add a key to .env for real payments."
fi
echo "Open http://127.0.0.1:8000"
exec .venv/bin/python -m uvicorn backend.main:app --port 8000
