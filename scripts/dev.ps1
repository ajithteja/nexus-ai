# Run the Nexus AI backend with auto-reload. Usage: .\scripts\dev.ps1
Set-Location "$PSScriptRoot\..\backend"
uv run uvicorn app.main:app --reload --port 8000
