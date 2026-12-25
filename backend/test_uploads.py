"""Unit tests for backend.uploads (stdlib only)."""

import tempfile
import unittest
from pathlib import Path

from uploads import UploadTooLarge, write_upload_capped


class FakeUpload:
    def __init__(self, *chunks):
        self.chunks = iter(chunks)
        self.read_sizes = []

    async def read(self, size):
        self.read_sizes.append(size)
        return next(self.chunks, b"")


class WriteUploadCappedTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.dest = Path(directory.name) / "clip.mp4"

    async def test_writes_chunks_in_order(self):
        upload = FakeUpload(b"abc", b"d", b"ef")
        total = await write_upload_capped(upload, self.dest, max_bytes=10, chunk_size=3)
        self.assertEqual(total, 6)
        self.assertEqual(self.dest.read_bytes(), b"abcdef")
        self.assertEqual(upload.read_sizes, [3, 3, 3, 3])

    async def test_overflow_stops_reading_and_removes_partial_file(self):
        upload = FakeUpload(b"abc", b"def", b"ghi")
        with self.assertRaises(UploadTooLarge):
            await write_upload_capped(upload, self.dest, max_bytes=5)
        self.assertFalse(self.dest.exists())
        self.assertEqual(upload.read_sizes, [1024 * 1024] * 2)

    async def test_exact_limit_allowed(self):
        upload = FakeUpload(b"abc", b"de")
        total = await write_upload_capped(upload, self.dest, max_bytes=5)
        self.assertEqual(total, 5)
        self.assertEqual(self.dest.read_bytes(), b"abcde")


if __name__ == "__main__":
    unittest.main()
