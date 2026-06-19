$ErrorActionPreference = 'Stop'

Set-Location $PSScriptRoot
$env:PYTHONPATH = (Join-Path $PSScriptRoot 'src')

$python = if (Test-Path (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')) {
    Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
} elseif (Test-Path 'C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe') {
    'C:\Users\Administrator\AppData\Local\Programs\Python\Python312\python.exe'
} else {
    'py'
}

if ($python -eq 'py') {
    & $python -3 -m remote_admin_tool.client_entry @args
} else {
    & $python -m remote_admin_tool.client_entry @args
}
