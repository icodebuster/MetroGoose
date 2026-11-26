"""Where uploaded PDFs are kept.

Local folders today (data/statements, data/receipts/<retailer>). On AWS the same three functions
are the only place that needs an S3 implementation: set STORAGE_BACKEND=s3 and add it here.
"""
from pathlib import Path

from ..config import get_settings


def _root() -> Path:
    s = get_settings()
    if s.storage_backend != "local":
        raise NotImplementedError(f"Storage backend {s.storage_backend!r} is not built yet. Use STORAGE_BACKEND=local.")
    return s.data_path


def save(folder: str, file_name: str, data: bytes, sha256: str) -> str:
    """Store the file and return its key (a path relative to the data folder)."""
    safe = Path(file_name).name or "upload.pdf"
    target = _root() / folder / safe
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and target.read_bytes() != data:
        target = target.with_name(f"{target.stem}-{sha256[:8]}{target.suffix}")  # same name, different file
    if not target.exists():
        target.write_bytes(data)
    return str(target.relative_to(_root()))


def read(key: str) -> bytes:
    path = (_root() / key).resolve()
    if not path.is_relative_to(_root()):
        raise FileNotFoundError(key)
    return path.read_bytes()


def exists(key: str) -> bool:
    try:
        return (_root() / key).is_file()
    except NotImplementedError:
        return False
