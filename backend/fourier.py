import numpy as np


def compute_fourier(raw_intensities):
    """Return the offset and up to 50 harmonics over one frame period."""
    frame_count = len(raw_intensities)
    if frame_count <= 1:
        return {"A0": 0.0, "harmonics": []}

    intensities = np.asarray(raw_intensities, dtype=float)
    # Spread the observed endpoint difference across the full FFT period.
    # The final sample is one frame before the next period begins.
    slope = (intensities[-1] - intensities[0]) / frame_count
    trend = np.arange(frame_count) * slope
    coeffs = np.fft.rfft(intensities - trend)

    harmonics = []
    for n in range(1, min(51, len(coeffs))):
        if 2 * n == frame_count:
            # The Nyquist bin has no distinct negative-frequency partner.
            a = float(coeffs[n].real / frame_count)
            b = 0.0
        else:
            a = float(2 * coeffs[n].real / frame_count)
            b = float(-2 * coeffs[n].imag / frame_count)
        harmonics.append({"n": n, "a": a, "b": b})

    return {"A0": float(coeffs[0].real / frame_count), "harmonics": harmonics}
