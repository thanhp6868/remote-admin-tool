from __future__ import annotations

import asyncio
import subprocess
from contextlib import suppress
from pathlib import Path
from typing import Any

from .protocol import decode_message, encode_message, from_base64, to_base64
from .system import collect_system_info
from .transfer import list_directory, read_file_bytes, resolve_within_root, write_file_bytes


class RemoteAdminClient:
    def __init__(self, host: str, port: int, token: str, root: Path, client_id: str) -> None:
        self.host = host
        self.port = port
        self.token = token
        self.root = root.resolve()
        self.client_id = client_id

    async def run(self) -> None:
        reader: asyncio.StreamReader | None = None
        writer: asyncio.StreamWriter | None = None
        try:
            reader, writer = await asyncio.open_connection(self.host, self.port)
            hello = {
                "type": "hello",
                "client_id": self.client_id,
                "hostname": self.root.name,
                "token": self.token,
            }
            writer.write(encode_message(hello))
            await writer.drain()

            while True:
                raw = await self._read_framed(reader)
                message = decode_message(raw)
                if message.get("type") != "request":
                    continue
                request_id = str(message.get("request_id"))
                action = str(message.get("action"))
                payload = dict(message.get("payload") or {})
                try:
                    result = await self._dispatch(action, payload)
                    response = {
                        "type": "response",
                        "request_id": request_id,
                        "ok": True,
                        "result": result,
                    }
                except Exception as exc:  # pragma: no cover - defensive boundary
                    response = {
                        "type": "response",
                        "request_id": request_id,
                        "ok": False,
                        "error": str(exc),
                    }
                writer.write(encode_message(response))
                await writer.drain()
        except asyncio.CancelledError:
            raise
        finally:
            if writer is not None:
                writer.close()
                with suppress(Exception):
                    await writer.wait_closed()

    async def _dispatch(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        if action == "system_info":
            return collect_system_info()
        if action == "list_dir":
            path = resolve_within_root(self.root, payload.get("path", "."))
            return {"entries": list_directory(path)}
        if action == "read_file":
            path = resolve_within_root(self.root, payload["path"])
            return {"path": str(path), "content": to_base64(read_file_bytes(path))}
        if action == "write_file":
            path = resolve_within_root(self.root, payload["path"])
            data = from_base64(str(payload["content"]))
            write_file_bytes(path, data)
            return {"path": str(path), "bytes_written": len(data)}
        if action == "run_file":
            path = resolve_within_root(self.root, payload["path"])
            args = [str(item) for item in payload.get("args", [])]
            completed = await asyncio.to_thread(
                subprocess.run,
                [str(path), *args],
                capture_output=True,
                text=True,
                cwd=str(path.parent),
                check=False,
            )
            return {
                "path": str(path),
                "returncode": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }
        if action == "upload_file":
            path = resolve_within_root(self.root, payload["path"])
            data = from_base64(str(payload["content"]))
            write_file_bytes(path, data)
            return {"path": str(path), "bytes_written": len(data)}
        if action == "download_file":
            path = resolve_within_root(self.root, payload["path"])
            return {"path": str(path), "content": to_base64(read_file_bytes(path))}
        raise ValueError(f"Unsupported action: {action}")

    @staticmethod
    async def _read_framed(reader: asyncio.StreamReader) -> bytes:
        header = await reader.readexactly(4)
        size = int.from_bytes(header, "big")
        return await reader.readexactly(size)
