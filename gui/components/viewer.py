import numpy as np
from PIL import Image
import customtkinter as ctk


class ImageViewer(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure((0, 1, 2), weight=1, uniform="views")
        self.grid_rowconfigure(0, weight=1)
        self.labels = []
        self.images = [None, None, None]
        titles = ("ORIGINAL IMAGE", "FREQUENCY DOMAIN RESULT", "SPATIAL REFERENCE RESULT")
        for idx, (title, tint) in enumerate(zip(titles, ("#cbd5e1", "#67e8f9", "#c4b5fd"))):
            card = ctk.CTkFrame(self, fg_color="#172033", corner_radius=14, border_width=1, border_color="#263449")
            card.grid(row=0, column=idx, padx=6, sticky="nsew")
            card.grid_rowconfigure(1, weight=1); card.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(card, text=title, text_color=tint, font=ctk.CTkFont(size=11, weight="bold")).grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")
            label = ctk.CTkLabel(card, text="Open an image to begin", text_color="#64748b")
            label.grid(row=1, column=0, padx=8, pady=8, sticky="nsew")
            self.labels.append(label)

    def set_previews(self, original, processed, spatial=None):
        """Display already scaled previews; full-resolution arrays stay in App state."""
        self.images = [original, processed, spatial]
        for arr, label in zip(self.images, self.labels):
            if arr is None:
                placeholder = "Waiting for enhancement" if label is not self.labels[0] and self.images[0] is not None else "Open an image to begin"
                label.configure(image=None, text=placeholder)
                label.image = None
                continue
            pil = Image.fromarray(arr if arr.ndim == 2 else arr[..., :3])
            ctk_image = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
            label.configure(image=ctk_image, text="")
            label.image = ctk_image
