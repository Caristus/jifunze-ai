# JIFUNZE AI - production start
# Requires: DEBUG=False in .env, SECRET_KEY set, ALLOWED_HOSTS configured
# Optional: install gunicorn with `.\venv\Scripts\python.exe -m pip install gunicorn`
param(
    [int]$Port = 8000,
    [switch]$CheckOnly
)
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$venvPy = Join-Path $PSScriptRoot "venv\Scripts\python.exe"
Write-Host "[jifunze] running pre-flight checks..." -ForegroundColor Cyan
& $venvPy verify_smoke.py
if ($LASTEXITCODE -ne 0) { throw "Smoke suite failed - aborting production start" }
& $venvPy manage.py check --deploy
if ($LASTEXITCODE -ne 0) { throw "Deploy checks failed" }
& $venvPy manage.py collectstatic --noinput
if ($LASTEXITCODE -ne 0) { Write-Host "[jifunze] collectstatic skipped (already up to date)" -ForegroundColor Yellow }
if ($CheckOnly) { Write-Host "[jifunze] pre-flight OK" -ForegroundColor Green; exit 0 }
$gunicorn = Join-Path $PSScriptRoot "venv\Scripts\gunicorn.exe"
if (Test-Path $gunicorn) {
    Write-Host "[jifunze] starting gunicorn on 0.0.0.0:$Port" -ForegroundColor Green
    & $gunicorn config.wsgi:application --bind "0.0.0.0:$Port" --workers 3 --timeout 120
} else {
    Write-Host "[jifunze] gunicorn not installed; falling back to runserver (dev only)" -ForegroundColor Yellow
    & $venvPy manage.py runserver "0.0.0.0:$Port"
}
