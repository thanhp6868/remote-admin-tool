$ErrorActionPreference = 'Stop'

Set-Location $PSScriptRoot
$env:PYTHONPATH = (Join-Path $PSScriptRoot 'src')

Write-Host 'Starting Remote Admin GUI...'

if (Test-Path (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')) {
    & (Join-Path $PSScriptRoot '.venv\Scripts\python.exe') -m remote_admin_tool.gui @args
} elseif (Test-Path 'C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe') {
    & 'C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe' -m remote_admin_tool.gui @args
} else {
    & py -3 -m remote_admin_tool.gui @args
}
