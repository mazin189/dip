import numpy as np
import customtkinter as ctk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg



class HistogramView(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="#172033", corner_radius=14, height=180, **kwargs)

        lbl_title = ctk.CTkLabel(
            self, 
            text="256-Bin Luminance Histograms (Original · Frequency · Spatial)",
            font=ctk.CTkFont(size=11, weight="bold"), 
            text_color="#cbd5e1"
        )
        lbl_title.pack(anchor="w", padx=12, pady=(6, 2))

        # Matplotlib embedded canvas
        self.fig = Figure(figsize=(8, 1.8), dpi=100, facecolor='#172033')
        self.axes = [self.fig.add_subplot(131), self.fig.add_subplot(132), self.fig.add_subplot(133)]
        for axis, title in zip(self.axes, ("Original", "Frequency result", "Spatial reference")):
            self._style_axis(axis, title)
        self.fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0, 6))

    def _style_axis(self, ax, title):
        ax.set_facecolor('#0b1220')
        ax.set_title(title, color='#e2e8f0', fontsize=9, pad=3)
        ax.tick_params(colors='#94a3b8', labelsize=7)
        ax.set_xlim([0, 256])
        for spine in ax.spines.values():
            spine.set_color('#334155')

    def update_histograms(self, histograms):
        """Draw precomputed histograms; counting is done by the worker thread."""
        if histograms is None:
            return
        colors = ("#22d3ee", "#a78bfa", "#34d399")
        bins = np.arange(256)
        for axis, hist, title, color in zip(self.axes, histograms, ("Original", "Frequency result", "Spatial reference"), colors):
            axis.clear()
            self._style_axis(axis, title)
            axis.bar(bins, hist, width=1.0, color=color, alpha=0.85)

        self.fig.tight_layout()
        self.canvas.draw()

    def clear(self):
        for axis, title in zip(self.axes, ("Original", "Frequency result", "Spatial reference")):
            axis.clear()
            self._style_axis(axis, title)
        self.canvas.draw()
