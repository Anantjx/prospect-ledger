$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..\..')
$env:HF_HUB_OFFLINE='1'
if (-not $env:DEFAULT_MODEL) { $env:DEFAULT_MODEL='qwen3:4b' }
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
