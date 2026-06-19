from __future__ import annotations

from pathlib import Path


class PathAccessError(ValueError):
    pass


def resolve_within_root(root: Path, candidate: str | Path) -> Path:
    root = root.resolve()
    path = (root / candidate).resolve() if not Path(candidate).is_absolute() else Path(candidate).resolve()
    if root not in path.parents and path != root:
        raise PathAccessError(f"Path escapes allowed root: {candidate}")
    return path


def read_file_bytes(path: Path) -> bytes:
    return path.read_bytes()


def write_file_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def list_directory(path: Path) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for entry in sorted(path.iterdir(), key=lambda item: item.name.lower()):
        stat = entry.stat()
        entries.append(
            {
                "name": entry.name,
                "path": str(entry),
                "is_dir": entry.is_dir(),
                "size": stat.st_size,
            }
        )
    return entries
