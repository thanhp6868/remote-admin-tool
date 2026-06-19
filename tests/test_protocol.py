import unittest

from remote_admin_tool.protocol import decode_message, encode_message


class ProtocolTests(unittest.TestCase):
    def test_roundtrip(self) -> None:
        message = {"type": "request", "value": 123}
        encoded = encode_message(message)
        size = int.from_bytes(encoded[:4], "big")
        decoded = decode_message(encoded[4 : 4 + size])
        self.assertEqual(decoded, message)
