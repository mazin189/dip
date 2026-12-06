"""Homomorphic filtering using a high-frequency emphasis transfer function."""
import numpy as np
import cv2
from .fft_utils import fft2_centered, frequency_grid, ifft2_centered, normalize_uint8


def homomorphic_filter(image, gamma_low=0.6, gamma_high=1.8, cutoff=0.12, sharpness=1.0):
    """Apply H(u,v)=(γH-γL)(1-exp(-c D²/D0²))+γL to log intensity."""
    src = np.asarray(image)
    rgb = src.ndim == 3 and src.shape[2] >= 3
    if rgb:
        ycc = cv2.cvtColor(src[..., :3], cv2.COLOR_RGB2YCrCb)
        channel = ycc[..., 0].astype(np.float32)
    else:
        channel = src.astype(np.float32)
    log_image = np.log1p(channel)
    distance, maximum = frequency_grid(channel.shape)
    d0 = max(1.0, float(cutoff) * maximum)
    transfer = (float(gamma_high) - float(gamma_low)) * (1.0 - np.exp(-float(sharpness) * distance ** 2 / d0 ** 2)) + float(gamma_low)
    restored = np.expm1(ifft2_centered(fft2_centered(log_image) * transfer))
    enhanced = normalize_uint8(restored)
    if rgb:
        ycc[..., 0] = enhanced
        return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)
    return enhanced


def spatial_homomorphic_approximation(image, gamma_low=0.6, gamma_high=1.8, sigma=12.0):
    """Local log-domain illumination/detail adjustment; an approximate reference."""
    src = np.asarray(image)
    is_rgb = src.ndim == 3 and src.shape[2] >= 3
    if is_rgb:
        ycc = cv2.cvtColor(src[..., :3], cv2.COLOR_RGB2YCrCb)
        channel = ycc[..., 0].astype(np.float32)
    else:
        channel = src.astype(np.float32)
    log_y = np.log1p(channel)
    illumination = cv2.GaussianBlur(log_y, (0, 0), sigmaX=max(1.0, sigma))
    detail = log_y - illumination
    corrected = gamma_low * illumination + gamma_high * detail
    out = np.clip(np.expm1(corrected), 0, 255).astype(np.uint8)
    if is_rgb:
        ycc[..., 0] = out
        return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)
    return out
