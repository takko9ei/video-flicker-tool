import unittest

import numpy as np

from fourier import compute_fourier


class FourierTests(unittest.TestCase):
    def assert_coefficients(self, result, offset, harmonic_count, expected):
        np.testing.assert_allclose(result["A0"], offset, rtol=0, atol=1e-6)
        harmonics = result["harmonics"]
        indices = list(range(1, harmonic_count + 1))
        self.assertEqual([harmonic["n"] for harmonic in harmonics], indices)
        np.testing.assert_allclose(
            [(harmonic["a"], harmonic["b"]) for harmonic in harmonics],
            [expected.get(n, (0.0, 0.0)) for n in indices],
            rtol=0,
            atol=1e-6,
        )

    def test_recovers_known_series(self):
        frame_count = 99
        frames = np.arange(frame_count)
        offset = 80.0
        signal = np.full(frame_count, offset)
        expected = {}
        for n, amplitude in ((1, 4.0), (49, 1.5)):
            # Center the cosine between frames so the sampled endpoints agree.
            shift = np.pi * n / frame_count
            signal += amplitude * np.cos(2 * np.pi * n * frames / frame_count + shift)
            expected[n] = (amplitude * np.cos(shift), -amplitude * np.sin(shift))

        self.assert_coefficients(compute_fourier(signal), offset, 49, expected)

    def test_recovers_known_series_with_linear_trend(self):
        frames = np.arange(121)
        phase = 2 * np.pi * frames / len(frames)
        signal = (
            80 + 4 * np.cos(phase) + 2 * np.sin(phase)
            + 1.5 * np.cos(5 * phase) - 3 * np.sin(5 * phase)
        )
        # Make the observed endpoint difference equal the full-period drift.
        slope = signal[-1] - signal[0]
        with_trend = signal + slope * frames

        self.assert_coefficients(
            compute_fourier(with_trend), 80.0, 50, {1: (4.0, 2.0), 5: (1.5, -3.0)}
        )

    def test_nyquist_has_single_real_coefficient(self):
        # 10 - 3 sin(pi*i/2) + 1.5 cos(pi*i), with equal sampled endpoints.
        result = compute_fourier([11.5, 5.5, 11.5, 11.5])

        self.assert_coefficients(result, 10.0, 2, {1: (0.0, -3.0), 2: (1.5, 0.0)})
        self.assertEqual(result["harmonics"][-1]["b"], 0.0)

    def test_empty_and_single_frame_have_no_harmonics(self):
        for signal in ([], [42.0]):
            with self.subTest(signal=signal):
                self.assertEqual(compute_fourier(signal), {"A0": 0.0, "harmonics": []})


if __name__ == "__main__":
    unittest.main()
