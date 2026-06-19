from pathlib import Path
import tempfile
import unittest

from remote_admin_tool.transfer import PathAccessError, resolve_within_root


class TransferTests(unittest.TestCase):
    def test_resolve_within_root_allows_nested_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            result = resolve_within_root(root, "sub/file.txt")
            self.assertEqual(result, root / "sub" / "file.txt")

    def test_resolve_within_root_blocks_escape(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            with self.assertRaises(PathAccessError):
                resolve_within_root(root, "..\\secret.txt")
