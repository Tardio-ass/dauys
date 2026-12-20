# One-command local start (Windows):
#   powershell -ExecutionPolicy Bypass -File run.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv")) { python -m venv .venv }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $py -m pip install -q -r requirements.txt
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    $token = & $py -c "import secrets; print(secrets.token_urlsafe(18))"
    (Get-Content ".env") -replace '^ADMIN_TOKEN=.*', "ADMIN_TOKEN=$token" | Set-Content ".env" -Encoding utf8
    Write-Host "Created .env with a fresh admin token: $token"
    Write-Host "No CIPHERPAY_API_KEY set -> SIMULATION mode (red banner). Add a key to .env for real payments."
}
Write-Host "Open http://127.0.0.1:8000"
& $py -m uvicorn backend.main:app --port 8000
