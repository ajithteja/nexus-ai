# Lint + format check + tests (run before every commit). Usage: .\scripts\check.ps1
Set-Location "$PSScriptRoot\..\backend"
uv run ruff check . ; if ($LASTEXITCODE) { exit 1 }
uv run ruff format --check . ; if ($LASTEXITCODE) { exit 1 }
uv run pytest -q -W ignore
