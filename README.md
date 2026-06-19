# Remote Admin Tool

An authenticated Python client/server starter for managing owned machines with consent.

## Features

- Server initiates requests to connected clients.
- Clients return system information such as hostname, IP addresses, and platform details.
- Safe file transfer for upload and download inside a configured root directory.
- File execution using an explicit path and argument list, without shell execution.

## Safety model

This starter is designed for legitimate administration only:

- Each client must present the shared token.
- File access is restricted to a configured root directory.
- The client does not expose arbitrary shell command execution.

## Layout

- `src/remote_admin_tool/server.py` - async server and request broker
- `src/remote_admin_tool/client.py` - client runtime and command handlers
- `src/remote_admin_tool/protocol.py` - message encoding and decoding
- `src/remote_admin_tool/system.py` - system inventory helpers
- `src/remote_admin_tool/transfer.py` - file transfer helpers
- `src/remote_admin_tool/cli.py` - command-line entry point

## Run

### Windows setup

From PowerShell or CMD, run:

```cmd
.\setup_windows.cmd
```

That creates `.venv` with Python 3.12, installs the package into that environment, and avoids the PowerShell execution-policy issue.

If you want to do it manually, use the venv interpreter directly instead of activating first:

```bash
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

### Start server

Start the server from the project root. Use the CMD wrapper by default:

```cmd
.\run_server.cmd --host 0.0.0.0 --port 8765 --token change-me
```

If you want to run the PowerShell script directly, bypass execution policy in that shell:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_server.ps1 --host 0.0.0.0 --port 8765 --token change-me
```

The server listens for client connections and keeps connected clients in memory.
If you installed with `.venv\Scripts\python.exe -m pip install -e .`, you can also run `remote-admin-tool server ...` from an activated venv or use the wrappers below.

### Open GUI

You can open the graphical console with:

```cmd
.\run_gui.cmd
```

If the window does not appear, check for a hidden error in the terminal and make sure Tkinter is available in the Python 3.12 installation.

Or, if you prefer the existing CLI:

```cmd
remote-admin-tool gui
```

The GUI lets you start/stop the server, view connected clients, and run basic actions from buttons.

When the server is running, you can type commands at the `server>` prompt:

- `clients` - show connected clients.
- `info <client_id>` - fetch system information.
- `ls <client_id> [path]` - list files in the client root.
- `read <client_id> <path>` - read a file from the client.
- `run <client_id> <path> [args...]` - execute a file on the client.
- `quit` - stop the server.

### Start client

Start the client from the project root. Use the CMD wrapper by default:

```cmd
.\run_client.cmd --host 127.0.0.1 --port 8765 --token change-me --root C:\\Users\\Public --client-id client-1
```

If you want to run the PowerShell script directly, bypass execution policy in that shell:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_client.ps1 --host 127.0.0.1 --port 8765 --token change-me --root C:\\Users\\Public --client-id client-1
```

The `--root` folder is the only area the client can access. Anything inside that folder and its subfolders can be listed, read, uploaded, downloaded, or used as the target of `run_file`.

### Verify on one machine

If the server and client run on the same PC, use `127.0.0.1` for the client host.

Smoke test:

1. Start the server and leave that terminal open.
2. Start the client in another terminal.
3. Confirm the client prints `Connected.`.
4. In the server console, run `clients`.
5. If the client appears, run `info client-1`.

If `clients` shows nothing, check that:

- the server is running first,
- the host and port match on both sides,
- the token is the same on both sides,
- Windows Firewall allows the chosen port if you are connecting by LAN IP instead of `127.0.0.1`.

### Supported client file access

- `list_dir`: list files and folders inside `--root` or a subfolder.
- `read_file`: read a file under `--root` and return its content as base64.
- `write_file`: write bytes to a file under `--root`.
- `upload_file`: same as `write_file`, intended for server-to-client transfer.
- `download_file`: read bytes from a file under `--root`.
- `run_file`: execute a file under `--root` with an explicit argument list.

### Build a Windows EXE for the client

Use PyInstaller:

```bash
pip install pyinstaller
pyinstaller --onefile --name remote-admin-client --paths src src/remote_admin_tool/client_entry.py
```

The resulting executable will be in `dist/remote-admin-client.exe`.

If you prefer a scripted build, run:

```powershell
.\build_client.ps1
```

## Next steps

If you want, I can add TLS, an HTTP dashboard, or a richer interactive server console next.
