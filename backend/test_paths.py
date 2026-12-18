"""Unit tests for backend.paths (stdlib only, no heavy deps)."""

import os
import unittest

from paths import safe_upload_name, safe_upload_path


class SafeUploadNameTest(unittest.TestCase):
    def test_plain_name_ok(self):
        self.assertEqual(safe_upload_name("clip.mp4"), "clip.mp4")

    def test_name_with_spaces_and_dots_ok(self):
        self.assertEqual(safe_upload_name("my clip.v2.mp4"), "my clip.v2.mp4")

    def test_parent_traversal_rejected(self):
        with self.assertRaises(ValueError):
            safe_upload_name("../secret.mp4")

    def test_nested_path_rejected(self):
        with self.assertRaises(ValueError):
            safe_upload_name("sub/clip.mp4")

    def test_windows_separator_rejected(self):
        with self.assertRaises(ValueError):
            safe_upload_name("..\\secret.mp4")

    def test_dot_and_empty_rejected(self):
        for bad in ("", ".", ".."):
            with self.assertRaises(ValueError):
                safe_upload_name(bad)


class SafeUploadPathTest(unittest.TestCase):
    def test_joins_inside_upload_dir(self):
        self.assertEqual(
            safe_upload_path("uploads", "clip.mp4"),
            os.path.join("uploads", "clip.mp4"),
        )

    def test_traversal_rejected(self):
        with self.assertRaises(ValueError):
            safe_upload_path("uploads", "../../etc/passwd")


if __name__ == "__main__":
    unittest.main()
