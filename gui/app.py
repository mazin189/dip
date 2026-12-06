"""CustomTkinter application; worker jobs never access Tk widgets."""
import os
import queue
import threading
import cv2
import numpy as np
import customtkinter as ctk
from tkinter import filedialog, messagebox

from gui.components.sidebar import Sidebar
from gui.components.viewer import ImageViewer
from gui.components.histogram_view import HistogramView
from core.frequency_filters import (
    low_pass, high_pass, band_pass, spatial_gaussian_low_pass,
    spatial_high_pass, spatial_band_pass,
)
from core.homomorphic import homomorphic_filter, spatial_homomorphic_approximation
from core.histogram import apply_histogram_equalization, spatial_histogram_equalization, compute_histogram


def _decode_image(path):
    """Decode and normalize an image without touching GUI state."""
    raw = np.fromfile(path, dtype=np.uint8)
    decoded = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
    if decoded is None or decoded.size == 0:
        raise ValueError("The selected file is not a readable image.")
    if decoded.ndim == 2:
        image = decoded
    elif decoded.shape[2] == 4:
        image = cv2.cvtColor(decoded, cv2.COLOR_BGRA2RGB)
    else:
        image = cv2.cvtColor(decoded, cv2.COLOR_BGR2RGB)
        if np.array_equal(image[..., 0], image[..., 1]) and np.array_equal(image[..., 1], image[..., 2]):
            image = image[..., 0]
    if image.dtype != np.uint8:
        image = cv2.normalize(image, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    return np.ascontiguousarray(image)


def _make_preview(image, max_width=520, max_height=410):
    """Create a display-only preview; never changes the processing array."""
    height, width = image.shape[:2]
    scale = min(1.0, max_width / max(1, width), max_height / max(1, height))
    if scale >= 1.0:
        return image.copy()
    size = (max(1, round(width * scale)), max(1, round(height * scale)))
    return cv2.resize(image, size, interpolation=cv2.INTER_AREA)


def _view_data(images):
    return {
        "previews": tuple(None if image is None else _make_preview(image) for image in images),
        "histograms": tuple(compute_histogram(image) for image in images),
    }


def _load_image_job(path):
    image = _decode_image(path)
    view_data = _view_data((image, image, image))
    return {"image": image, "path": path, **view_data}


def _sigma_for(radius):
    # Approximate spatial Gaussian scale for exp(-D²/2D0²), with radius as
    # a fraction of the maximum centered frequency radius.
    return max(0.5, 1.0 / (2.0 * np.pi * max(float(radius), 1e-3) / np.sqrt(2.0)))


def _run_enhancement(image, operation, parameters, filter_type):
    """Run both domain methods and prepare display-only data in a worker."""
    p = parameters
    if operation == "Low-Pass Filter":
        frequency = low_pass(image, p["radius"], filter_type)
        spatial = spatial_gaussian_low_pass(image, _sigma_for(p["radius"]))
    elif operation == "High-Pass Filter":
        frequency = high_pass(image, p["radius"], filter_type)
        spatial = spatial_high_pass(image, 1.0, _sigma_for(p["radius"]))
    elif operation == "Band-Pass Filter":
        frequency = band_pass(image, p["inner"], p["outer"], filter_type)
        spatial = spatial_band_pass(image, _sigma_for(p["outer"]), _sigma_for(p["inner"]))
    elif operation == "Homomorphic Filter":
        frequency = homomorphic_filter(image, p["gamma_low"], p["gamma_high"], p["cutoff"], p["sharpness"])
        spatial = spatial_homomorphic_approximation(image, p["gamma_low"], p["gamma_high"], _sigma_for(p["cutoff"]))
    else:
        frequency = apply_histogram_equalization(image)
        spatial = spatial_histogram_equalization(image)

    view_data = _view_data((image, frequency, spatial))
    return {"frequency": frequency, "spatial": spatial, **view_data}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("Image Enhancement in the Frequency Domain")
        self.geometry("1480x940")
        self.minsize(1120, 760)

        self.original = self.processed = self.spatial = None
        self.preview_original = None
        self.image_path = None
        self._state_revision = 0
        self._worker_busy = False
        self._pending_job = None
        self._refresh_needed = False
        self._worker_results = queue.Queue()
        self._layout()
        self.after(40, self._poll_worker_results)

    def _layout(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.sidebar = Sidebar(self, self.open_image, self.apply, self.reset)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        panel = ctk.CTkFrame(self, fg_color="#0b1220", corner_radius=0)
        panel.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=3)
        panel.grid_rowconfigure(2, weight=1)
        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, padx=20, pady=(18, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="Frequency Domain Image Lab", font=ctk.CTkFont(size=22, weight="bold"), text_color="#f1f5f9").grid(row=0, column=0, sticky="w")
        self.status = ctk.CTkLabel(header, text="No image loaded · Open an image to get started", text_color="#94a3b8", font=ctk.CTkFont(size=11))
        self.status.grid(row=1, column=0, pady=(4, 0), sticky="w")
        self.viewer = ImageViewer(panel)
        self.viewer.grid(row=1, column=0, padx=14, pady=8, sticky="nsew")
        self.hist = HistogramView(panel)
        self.hist.grid(row=2, column=0, padx=20, pady=(6, 16), sticky="nsew")
        self.viewer.set_previews(None, None, None)
        self.hist.clear()

    def _begin_job(self, kind, revision, runner, status_text):
        """Run a pure callable in one worker; all widget updates use the poller."""
        job = (kind, revision, runner, status_text)
        if self._worker_busy:
            self._pending_job = job
            self.sidebar.set_processing(True)
            self.status.configure(text=status_text)
            return

        self._worker_busy = True
        self.sidebar.set_processing(True)
        self.status.configure(text=status_text)
        result_queue = self._worker_results

        def execute():
            try:
                result_queue.put((kind, revision, runner(), None))
            except Exception as exc:  # transported to the UI thread for reporting
                result_queue.put((kind, revision, None, exc))

        threading.Thread(target=execute, name=f"image-{kind}-worker", daemon=True).start()

    def _poll_worker_results(self):
        try:
            while True:
                kind, revision, result, error = self._worker_results.get_nowait()
                self._worker_busy = False
                is_current = revision == self._state_revision
                if is_current:
                    if error is not None:
                        self.status.configure(text=f"{kind.title()} failed")
                        messagebox.showerror("Processing error" if kind == "enhance" else "Image error", str(error))
                    else:
                        self._apply_worker_result(kind, result)
                if self._pending_job is not None:
                    pending = self._pending_job
                    self._pending_job = None
                    self._begin_job(*pending)
                elif self._refresh_needed and self.original is not None:
                    self._start_refresh_job()
                else:
                    self.sidebar.set_processing(False)
        except queue.Empty:
            pass
        self.after(40, self._poll_worker_results)

    def _apply_worker_result(self, kind, result):
        if kind == "load":
            self.original = result["image"]
            self.processed = self.original.copy()
            self.spatial = None
            self.preview_original = result["previews"][0]
            self.image_path = result["path"]
            h, w = self.original.shape[:2]
            mode = "RGB" if self.original.ndim == 3 else "Grayscale"
            self.status.configure(text=f"{os.path.basename(self.image_path)} · {w} × {h} px · {mode}")
            self.viewer.set_previews(self.preview_original, None, None)
            self.hist.update_histograms(result["histograms"])
            self._refresh_needed = False
        elif kind == "enhance":
            self.processed = result["frequency"]
            self.spatial = result["spatial"]
            self.viewer.set_previews(*result["previews"])
            self.hist.update_histograms(result["histograms"])
            self.status.configure(text=f"{result['operation']} applied · frequency and spatial results ready")
            self._refresh_needed = False
        elif kind == "refresh":
            self.viewer.set_previews(*result["previews"])
            self.hist.update_histograms(result["histograms"])
            self._refresh_needed = False

    def open_image(self):
        path = filedialog.askopenfilename(
            title="Open image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff")],
        )
        if not path:
            return
        self._state_revision += 1
        revision = self._state_revision
        self.original = self.processed = self.spatial = self.preview_original = None
        self.image_path = path
        self._refresh_needed = False
        self.viewer.set_previews(None, None, None)
        self.hist.clear()
        self._begin_job(
            "load", revision,
            lambda: _load_image_job(path),
            f"Loading {os.path.basename(path)}…",
        )

    def apply(self):
        if self.original is None:
            messagebox.showinfo("No image", "Open an image before applying an enhancement.")
            return
        if self._worker_busy:
            return
        operation = self.sidebar.technique.get()
        parameters = self.sidebar.values()
        filter_type = self.sidebar.filter_type.get().lower()
        image = self.original.copy()
        revision = self._state_revision

        def runner():
            result = _run_enhancement(image, operation, parameters, filter_type)
            result["operation"] = operation
            return result

        self._begin_job("enhance", revision, runner, f"Processing {operation} · frequency + spatial…")

    def _start_refresh_job(self):
        image = self.original.copy()
        processed = self.processed.copy() if self.processed is not None else image.copy()
        spatial = self.spatial.copy() if self.spatial is not None else image.copy()
        revision = self._state_revision
        self._refresh_needed = False
        self._begin_job("refresh", revision, lambda: _view_data((image, processed, spatial)), "Refreshing image display and histograms…")

    def reset(self):
        if self.original is None:
            return
        self._state_revision += 1
        self.processed = self.original.copy()
        self.spatial = None
        self.viewer.set_previews(self.preview_original, None, None)
        self.status.configure(text="Reset to original image")
        self._refresh_needed = True
        if not self._worker_busy:
            self._start_refresh_job()

