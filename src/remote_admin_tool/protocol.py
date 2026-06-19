from __future__ import annotations

import base64
import json
import struct
from dataclasses import dataclass
from typing import Any


MESSAGE_LENGTH = struct.Struct("!I")


@dataclass(slots=True)
class Envelope:
    type: str
    payload: dict[str, Any]


def encode_message(message: dict[str, Any]) -> bytes:
    body = json.dumps(message, separators=(",", ":")).encode("utf-8")
    return MESSAGE_LENGTH.pack(len(body)) + body


def decode_message(raw: bytes) -> dict[str, Any]:
    return json.loads(raw.decode("utf-8"))


def to_base64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def from_base64(data: str) -> bytes:
    return base64.b64decode(data.encode("ascii"))
