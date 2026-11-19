"""Private file storage for local development and Supabase deployments."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import httpx
from storage3.utils import StorageException

from app.config import settings
from app.database import get_supabase_admin


class PrivateStorageError(RuntimeError):
    """Raised when a configured private storage operation fails."""


def _object_key(path: str) -> str:
    normalized = PurePosixPath(path)
    if (
        not path
        or "\\" in path
        or ":" in path
        or normalized.is_absolute()
        or any(part in {"", ".", ".."} for part in normalized.parts)
    ):
        raise ValueError("Invalid private storage path.")
    return str(normalized)


def store_private_file(
    root: Path,
    path: str,
    content: bytes,
    content_type: str,
) -> str:
    """Store bytes privately and return the storage key."""
    key = _object_key(path)
    if settings.DOCUMENT_STORAGE_BACKEND == "supabase":
        try:
            get_supabase_admin().storage.from_(settings.SUPABASE_STORAGE_BUCKET).upload(
                key,
                content,
                {"content-type": content_type, "upsert": "false"},
            )
        except (StorageException, httpx.HTTPError) as exc:
            raise PrivateStorageError(
                "Unable to upload the private document to Supabase Storage."
            ) from exc
        return key

    destination = root.joinpath(*PurePosixPath(key).parts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(content)
    return key


def load_private_file(root: Path, path: str) -> bytes:
    """Read a private file from the configured provider."""
    if settings.DOCUMENT_STORAGE_BACKEND == "supabase":
        key = _object_key(path)
        try:
            return get_supabase_admin().storage.from_(settings.SUPABASE_STORAGE_BUCKET).download(key)
        except (StorageException, httpx.HTTPError) as exc:
            raise PrivateStorageError(
                "Unable to download the private document from Supabase Storage."
            ) from exc

    stored_path = Path(path)
    if stored_path.is_absolute():
        target = stored_path.resolve()
    else:
        key = _object_key(path)
        target = root.joinpath(*PurePosixPath(key).parts).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("Invalid private storage path.") from exc
    return target.read_bytes()
