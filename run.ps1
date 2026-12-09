# Start LocalChat with one command:  .\run.ps1
# Then open http://localhost:8000 in your browser.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".\\.venv")) {
    Write-Host "First run: installing packages (one time, a few minutes)..." -ForegroundColor Cyan
    python -m venv .venv
}

. .\.venv\Scripts\Activate.ps1
pip install -q -r requirements.txt

Write-Host "Starting LocalChat at http://localhost:8000" -ForegroundColor Green
Start-Process "http://localhost:8000"
python server.py
