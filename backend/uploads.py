"""Stream uploads to disk with a per-file size limit."""

from pathlib import Path


class UploadTooLarge(Exception):
    """The upload exceeded the configured byte limit."""


async def write_upload_capped(
    upload, dest_path, max_bytes: int, chunk_size: int = 1024 * 1024
) -> int:
    """Write at most max_bytes and remove the partial file on overflow."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    path = Path(dest_path)
    total = 0
    try:
        with path.open("wb") as dest:
            while chunk := await upload.read(chunk_size):
                total += len(chunk)
                if total > max_bytes:
                    raise UploadTooLarge
                dest.write(chunk)
    except UploadTooLarge:
        path.unlink()
        raise
    return total
