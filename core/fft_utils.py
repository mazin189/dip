"""Shared helpers for centered two-dimensional Fourier transforms."""
import numpy as np


def frequency_grid(shape):
    """Return centered distance-from-DC grid in pixels and its maximum radius."""
    rows, cols = shape[:2]
    y, x = np.ogrid[:rows, :cols]
    distance = np.sqrt((y - rows // 2) ** 2 + (x - cols // 2) ** 2)
    return distance, float(np.hypot(rows // 2, cols // 2))


def fft2_centered(image):
    return np.fft.fftshift(np.fft.fft2(np.asarray(image, dtype=np.float32)))


def ifft2_centered(spectrum):
    return np.fft.ifft2(np.fft.ifftshift(spectrum)).real


def scale_radius(radius, shape):
    """Interpret GUI radii as fractions of the maximum centered radius."""
    _, maximum = frequency_grid(shape)
    return max(0.0, min(float(radius), 1.0)) * maximum


def normalize_uint8(image):
    image = np.asarray(image, dtype=np.float64)
    finite = np.nan_to_num(image, nan=0.0, posinf=0.0, neginf=0.0)
    lo, hi = float(finite.min()), float(finite.max())
    if hi - lo < 1e-12:
        return np.zeros(finite.shape, dtype=np.uint8)
    return np.clip((finite - lo) * (255.0 / (hi - lo)), 0, 255).astype(np.uint8)
