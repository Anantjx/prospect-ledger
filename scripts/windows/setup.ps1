$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')
if (-not (Test-Path '.venv\Scripts\python.exe')) { py -3.11 -m venv .venv; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
& .\.venv\Scripts\python.exe -m pip install -e '.[dev]'
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& .\.venv\Scripts\python.exe scripts\prepare_embeddings.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Push-Location frontend
try { npm.cmd ci; if ($LASTEXITCODE) { exit $LASTEXITCODE } } finally { Pop-Location }
Write-Host 'Install Ollama separately, pull a local model explicitly, then run scripts\windows\start-backend.ps1 and start-frontend.ps1 in separate terminals.'
