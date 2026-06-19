from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from .client import RemoteAdminClient


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="remote-admin-client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--token", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--client-id", default="client-1")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    client = RemoteAdminClient(host=args.host, port=args.port, token=args.token, root=args.root, client_id=args.client_id)
    try:
        asyncio.run(client.run())
    except KeyboardInterrupt:
        print("Client stopped.", flush=True)


if __name__ == "__main__":
    main()
