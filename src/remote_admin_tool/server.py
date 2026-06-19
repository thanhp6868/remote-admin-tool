from __future__ import annotations

import asyncio
import itertools
from dataclasses import dataclass, field
from typing import Any
import threading

from .protocol import decode_message, encode_message


@dataclass(slots=True)
class ConnectedClient:
    client_id: str
    hostname: str
    writer: asyncio.StreamWriter
    pending: dict[str, asyncio.Future[dict[str, Any]]] = field(default_factory=dict)


class RemoteAdminServer:
    def __init__(self, host: str, port: int, token: str) -> None:
        self.host = host
        self.port = port
        self.token = token
        self._server: asyncio.base_events.Server | None = None
        self._clients: dict[str, ConnectedClient] = {}
        self._clients_lock = threading.Lock()
        self._request_ids = itertools.count(1)

    @property
    def clients(self) -> dict[str, ConnectedClient]:
        with self._clients_lock:
            return dict(self._clients)

    def client_summaries(self) -> list[dict[str, str]]:
        with self._clients_lock:
            return [
                {"client_id": client_id, "hostname": client.hostname}
                for client_id, client in self._clients.items()
            ]

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle_client, self.host, self.port)

    async def serve_forever(self) -> None:
        if self._server is None:
            await self.start()
        assert self._server is not None
        async with self._server:
            await self._server.serve_forever()

    async def close(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()

    async def request(self, client_id: str, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        client = self._clients[client_id]
        request_id = f"req-{next(self._request_ids)}"
        loop = asyncio.get_running_loop()
        future: asyncio.Future[dict[str, Any]] = loop.create_future()
        client.pending[request_id] = future
        message = {
            "type": "request",
            "request_id": request_id,
            "action": action,
            "payload": payload,
        }
        client.writer.write(encode_message(message))
        await client.writer.drain()
        return await future

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        client: ConnectedClient | None = None
        try:
            raw = await self._read_framed(reader)
            hello = decode_message(raw)
            if hello.get("type") != "hello" or hello.get("token") != self.token:
                writer.write(encode_message({"type": "error", "message": "unauthorized"}))
                await writer.drain()
                return

            client_id = str(hello.get("client_id"))
            hostname = str(hello.get("hostname", client_id))
            client = ConnectedClient(client_id=client_id, hostname=hostname, writer=writer)
            with self._clients_lock:
                self._clients[client_id] = client
            writer.write(encode_message({"type": "welcome", "client_id": client_id}))
            await writer.drain()

            while True:
                raw = await self._read_framed(reader)
                message = decode_message(raw)
                if message.get("type") == "response":
                    request_id = str(message.get("request_id"))
                    future = client.pending.pop(request_id, None)
                    if future is not None and not future.done():
                        future.set_result(message)
                elif message.get("type") == "heartbeat":
                    continue
        except asyncio.IncompleteReadError:
            pass
        finally:
            if client is not None:
                with self._clients_lock:
                    self._clients.pop(client.client_id, None)
                for future in client.pending.values():
                    if not future.done():
                        future.set_exception(ConnectionError("client disconnected"))
            writer.close()
            await writer.wait_closed()

    @staticmethod
    async def _read_framed(reader: asyncio.StreamReader) -> bytes:
        header = await reader.readexactly(4)
        size = int.from_bytes(header, "big")
        return await reader.readexactly(size)
