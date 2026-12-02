import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from main import AnalyzeRequest, analyze_video


class AnalyzeVideoTest(unittest.TestCase):
    def test_synthetic_mp4_fourier_reconstruction(self):
        for levels in ([40, 180, 40, 180, 40, 180], [40, 100, 180, 100, 40]):
            with self.subTest(levels=levels), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "sample.mp4"
                writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 12, (32, 32))
                try:
                    self.assertTrue(writer.isOpened())
                    for level in levels:
                        writer.write(np.full((32, 32, 3), level, dtype=np.uint8))
                finally:
                    writer.release()

                with patch("main.UPLOAD_DIR", directory):
                    result = asyncio.run(analyze_video(AnalyzeRequest(filename=path.name)))

                frame_count = len(levels)
                frames = np.arange(frame_count)
                self.assertEqual(result["fps"], 12)
                self.assertEqual(result["total_frames"], frame_count)
                self.assertEqual([row["frame"] for row in result["data"]], frames.tolist())
                intensities = np.array([row["intensity"] for row in result["data"]])
                np.testing.assert_allclose(intensities, levels, atol=6)

                fourier = result["fourier"]
                harmonics = fourier["harmonics"]
                self.assertEqual([row["n"] for row in harmonics], list(range(1, frame_count // 2 + 1)))
                reconstructed = np.full(frame_count, fourier["A0"])
                for harmonic in harmonics:
                    phase = 2 * np.pi * harmonic["n"] * frames / frame_count
                    reconstructed += harmonic["a"] * np.cos(phase) + harmonic["b"] * np.sin(phase)

                trend = np.linspace(0, intensities[-1] - intensities[0], frame_count)
                np.testing.assert_allclose(reconstructed, intensities - trend, atol=0.01)
