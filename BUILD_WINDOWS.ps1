$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
python scripts/build_windows.py
if ($LASTEXITCODE -ne 0) { throw 'Windows build failed' }
