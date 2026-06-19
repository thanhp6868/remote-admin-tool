$ErrorActionPreference = 'Stop'

Set-Location $PSScriptRoot

if (-not (Get-Command pyinstaller -ErrorAction SilentlyContinue)) {
    Write-Host 'PyInstaller not found. Install it with: pip install pyinstaller'
    exit 1
}

pyinstaller --onefile --name remote-admin-client --paths src src/remote_admin_tool/client_entry.py
