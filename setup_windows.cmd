@echo off
setlocal

py -3.12 -m venv .venv
if errorlevel 1 exit /b 1

.\.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 exit /b 1

.\.venv\Scripts\python.exe -m pip install -e .
if errorlevel 1 exit /b 1

echo.
echo Setup complete.
echo Run the server with: .\run_server.cmd --host 0.0.0.0 --port 8765 --token change-me
echo Run the client with: .\run_client.cmd --host 127.0.0.1 --port 8765 --token change-me --root C:\Users\Public --client-id client-1
