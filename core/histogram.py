"""Luminance histogram and equalization helpers."""
import cv2
import numpy as np


def luminance(image):
    if image.ndim == 2:
        return image
    if image.shape[2] == 1:
        return image[..., 0]
    return cv2.cvtColor(image[..., :3], cv2.COLOR_RGB2GRAY)


def compute_histogram(image):
    return np.bincount(luminance(image).astype(np.uint8).ravel(), minlength=256)


def apply_histogram_equalization(image):
    src = np.asarray(image)
    if src.ndim == 2 or src.shape[2] == 1:
        gray = src if src.ndim == 2 else src[..., 0]
        return cv2.equalizeHist(gray.astype(np.uint8))
    ycc = cv2.cvtColor(src[..., :3], cv2.COLOR_RGB2YCrCb)
    ycc[..., 0] = cv2.equalizeHist(ycc[..., 0])
    return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)


def spatial_histogram_equalization(image):
    return apply_histogram_equalization(image)
