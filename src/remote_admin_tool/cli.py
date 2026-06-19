from __future__ import annotations

import argparse
import asyncio
import shlex
from pathlib import Path

from .client import RemoteAdminClient
from .gui import main as run_gui
from .server import RemoteAdminServer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="remote-admin-tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    server_parser = subparsers.add_parser("server", help="start the command server")
    server_parser.add_argument("--host", default="0.0.0.0")
    server_parser.add_argument("--port", type=int, default=8765)
    server_parser.add_argument("--token", required=True)

    client_parser = subparsers.add_parser("client", help="start the client agent")
    client_parser.add_argument("--host", default="127.0.0.1")
    client_parser.add_argument("--port", type=int, default=8765)
    client_parser.add_argument("--token", required=True)
    client_parser.add_argument("--root", type=Path, required=True)
    client_parser.add_argument("--client-id", default="client-1")

    subparsers.add_parser("gui", help="open the graphical server console")

    return parser


async def run_server(host: str, port: int, token: str) -> None:
    server = RemoteAdminServer(host=host, port=port, token=token)
    try:
        await server.start()
        print(f"Server listening on {host}:{port}")
        print("Type 'help' for commands.")
        await asyncio.gather(server.serve_forever(), server_console(server))
    finally:
        await server.close()


async def run_client(host: str, port: int, token: str, root: Path, client_id: str) -> None:
    client = RemoteAdminClient(host=host, port=port, token=token, root=root, client_id=client_id)
    await client.run()


async def server_console(server: RemoteAdminServer) -> None:
    print("Available commands: clients, info <id>, ls <id> [path], read <id> <path>, run <id> <path> [args...], quit")
    while True:
        line = await asyncio.to_thread(input, "server> ")
        command = line.strip()
        if not command:
            continue
        if command in {"quit", "exit"}:
            raise KeyboardInterrupt
        if command == "help":
            print("clients | info <id> | ls <id> [path] | read <id> <path> | run <id> <path> [args...] | quit")
            continue

        try:
            parts = shlex.split(command, posix=False)
        except ValueError as exc:
            print(f"Invalid command: {exc}")
            continue

        action = parts[0]
        try:
            if action == "clients":
                if not server.clients:
                    print("No connected clients.")
                    continue
                for client_id, client in server.clients.items():
                    print(f"{client_id}\t{client.hostname}")
                continue

            if len(parts) < 2:
                print("Missing client id.")
                continue

            client_id = parts[1]
            if action == "info":
                result = await server.request(client_id, "system_info", {})
                print(result["result"])
            elif action == "ls":
                path = parts[2] if len(parts) > 2 else "."
                result = await server.request(client_id, "list_dir", {"path": path})
                for entry in result["result"]["entries"]:
                    print(f"{entry['name']}{'/' if entry['is_dir'] else ''}")
            elif action == "read":
                if len(parts) < 3:
                    print("Missing path.")
                    continue
                result = await server.request(client_id, "read_file", {"path": parts[2]})
                print(result["result"]["content"])
            elif action == "run":
                if len(parts) < 3:
                    print("Missing path.")
                    continue
                path = parts[2]
                args = parts[3:]
                result = await server.request(client_id, "run_file", {"path": path, "args": args})
                print(result["result"])
            else:
                print(f"Unknown command: {action}")
        except KeyError:
            print(f"Client not found: {client_id}")
        except Exception as exc:
            print(f"Command failed: {exc}")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "server":
            asyncio.run(run_server(args.host, args.port, args.token))
        elif args.command == "client":
            asyncio.run(run_client(args.host, args.port, args.token, args.root, args.client_id))
        elif args.command == "gui":
            run_gui()
    except KeyboardInterrupt:
        print("Stopped.", flush=True)


if __name__ == "__main__":
    main()
