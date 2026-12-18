"""Upload-directory path safety.

Pure logic with no web-framework imports so it can be unit-tested without
the FastAPI/OpenCV stack, mirroring fourier.py.
"""

import os


def safe_upload_name(filename: str) -> str:
    """Return ``filename`` if it is a plain file name, else raise ValueError.

    Rejects empty names, "." / "..", NUL bytes, and any path separator
    (both POSIX and Windows style), so a client-supplied name can never
    escape the upload directory via "../" segments.
    """
    if not filename or filename in (".", ".."):
        raise ValueError("Invalid filename")
    if "\x00" in filename or "/" in filename or "\\" in filename:
        raise ValueError("Invalid filename")
    if os.path.basename(filename) != filename:
        raise ValueError("Invalid filename")
    return filename


def safe_upload_path(upload_dir: str, filename: str) -> str:
    """Join ``filename`` onto ``upload_dir`` after validating it."""
    return os.path.join(upload_dir, safe_upload_name(filename))
