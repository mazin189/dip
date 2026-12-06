"""Frequency-domain enhancement filters for grayscale or RGB uint8 images."""
import cv2
import numpy as np
from .fft_utils import fft2_centered, frequency_grid, ifft2_centered, normalize_uint8, scale_radius


def _mask(shape, kind, radius, order=2):
    distance, _ = frequency_grid(shape)
    cutoff = max(1.0, scale_radius(radius, shape))
    if kind == "ideal":
        return (distance <= cutoff).astype(np.float32)
    return np.exp(-(distance ** 2) / (2.0 * cutoff ** 2)).astype(np.float32)


def _channelwise(image, transfer, normalize=True):
    src = np.asarray(image)
    if src.ndim == 2:
        out = ifft2_centered(fft2_centered(src) * transfer(src.shape))
        return normalize_uint8(out) if normalize else np.clip(out, 0, 255).astype(np.uint8)
    # Reuse one mask and process color planes sequentially to bound peak memory
    # on large images; each plane still uses the full-resolution 2D FFT.
    mask = transfer(src.shape[:2])
    channels = []
    for channel in range(src.shape[2]):
        out = ifft2_centered(fft2_centered(src[..., channel]) * mask)
        channels.append(normalize_uint8(out) if normalize else np.clip(out, 0, 255).astype(np.uint8))
    return np.stack(channels, axis=-1)


def low_pass(image, radius=0.18, filter_type="gaussian"):
    """Ideal or Gaussian LPF; radius is a fraction of the maximum frequency radius."""
    return _channelwise(image, lambda shape: _mask(shape, filter_type, radius), normalize=False)


def high_pass(image, radius=0.12, filter_type="gaussian"):
    """Complementary ideal or Gaussian HPF."""
    return _channelwise(image, lambda shape: 1.0 - _mask(shape, filter_type, radius))


def band_pass(image, inner_radius=0.08, outer_radius=0.3, filter_type="gaussian"):
    """Preserve a configurable annulus in the centered frequency plane."""
    inner_radius = min(float(inner_radius), float(outer_radius))
    outer_radius = max(float(inner_radius), float(outer_radius))

    def transfer(shape):
        d, _ = frequency_grid(shape)
        inner, outer = scale_radius(inner_radius, shape), scale_radius(outer_radius, shape)
        if filter_type == "ideal":
            return ((d >= inner) & (d <= max(inner + 1.0, outer))).astype(np.float32)
        outer = max(1.0, outer)
        inner = max(0.0, inner)
        return (np.exp(-(d ** 2) / (2 * outer ** 2)) -
                np.exp(-(d ** 2) / (2 * max(inner, 1.0) ** 2))).clip(0, 1).astype(np.float32)
    return _channelwise(image, transfer)


def spatial_gaussian_low_pass(image, sigma=3.0):
    return cv2.GaussianBlur(image, (0, 0), sigmaX=max(0.1, float(sigma)), sigmaY=max(0.1, float(sigma)))


def spatial_high_pass(image, strength=1.0, sigma=2.0):
    blurred = spatial_gaussian_low_pass(image, sigma)
    result = image.astype(np.float32) + float(strength) * (image.astype(np.float32) - blurred.astype(np.float32))
    return np.clip(result, 0, 255).astype(np.uint8)


def spatial_band_pass(image, inner_sigma=1.5, outer_sigma=5.0):
    """Difference of two spatial Gaussian blurs, an approximate band-pass."""
    low = spatial_gaussian_low_pass(image, inner_sigma).astype(np.float32)
    broad = spatial_gaussian_low_pass(image, outer_sigma).astype(np.float32)
    return normalize_uint8(low - broad)
