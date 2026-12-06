import customtkinter as ctk


class Sidebar(ctk.CTkScrollableFrame):
    TECHNIQUES = ["Low-Pass Filter", "High-Pass Filter", "Band-Pass Filter", "Homomorphic Filter", "Histogram Equalization"]

    def __init__(self, master, on_open, on_apply, on_reset, **kwargs):
        super().__init__(master, width=285, corner_radius=0, fg_color="#111827", **kwargs)
        self.callbacks = (on_open, on_apply, on_reset)
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self, text="SPECTRUM\nSTUDIO", justify="left", font=ctk.CTkFont(size=24, weight="bold"), text_color="#67e8f9").grid(row=0, column=0, padx=22, pady=(25, 18), sticky="w")
        ctk.CTkLabel(self, text="IMAGE ENHANCEMENT\nIN THE FREQUENCY DOMAIN", justify="left", font=ctk.CTkFont(size=11, weight="bold"), text_color="#94a3b8").grid(row=1, column=0, padx=22, pady=(0, 22), sticky="w")
        self._section("IMAGE", 2)
        ctk.CTkButton(self, text="Open Image", height=40, command=on_open, fg_color="#0891b2", hover_color="#0e7490").grid(row=3, column=0, padx=16, pady=6, sticky="ew")
        self._section("ENHANCEMENT", 4)
        self.technique = ctk.StringVar(value=self.TECHNIQUES[0])
        self.dropdown = ctk.CTkOptionMenu(self, values=self.TECHNIQUES, variable=self.technique, command=self._changed, height=36, fg_color="#1e293b", button_color="#0891b2", button_hover_color="#0e7490")
        self.dropdown.grid(row=5, column=0, padx=16, pady=(5, 12), sticky="ew")
        self.filter_type = ctk.StringVar(value="Gaussian")
        self.type_menu = ctk.CTkOptionMenu(self, values=["Gaussian", "Ideal"], variable=self.filter_type, height=32, command=self._changed)
        self.type_menu.grid(row=6, column=0, padx=16, pady=5, sticky="ew")
        self.param_box = ctk.CTkFrame(self, fg_color="transparent")
        self.param_box.grid(row=7, column=0, padx=16, pady=4, sticky="ew")
        self.param_box.grid_columnconfigure(0, weight=1)
        self.params = {}
        self._changed(self.TECHNIQUES[0])
        self.apply_button = ctk.CTkButton(self, text="Apply Enhancement", height=42, font=ctk.CTkFont(size=13, weight="bold"), fg_color="#059669", hover_color="#047857", command=on_apply)
        self.apply_button.grid(row=8, column=0, padx=16, pady=(14, 6), sticky="ew")
        ctk.CTkButton(self, text="Reset", fg_color="transparent", border_width=1, border_color="#475569", command=on_reset).grid(row=9, column=0, padx=16, pady=(14, 5), sticky="ew")
        ctk.CTkLabel(self, text="FFT · FILTER · RECONSTRUCT", font=ctk.CTkFont(size=10, weight="bold"), text_color="#64748b").grid(row=10, column=0, padx=18, pady=(28, 18), sticky="w")

    def _section(self, title, row):
        ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=10, weight="bold"), text_color="#22d3ee").grid(row=row, column=0, padx=18, pady=(8, 2), sticky="w")

    def _add_slider(self, key, title, lo, hi, value, row, steps=None):
        block = ctk.CTkFrame(self.param_box, fg_color="transparent")
        block.grid(row=row, column=0, sticky="ew", pady=3)
        block.grid_columnconfigure(0, weight=1)
        label = ctk.CTkLabel(block, text=f"{title}: {value:.2f}", anchor="w", font=ctk.CTkFont(size=11))
        label.grid(row=0, column=0, sticky="ew")
        slider = ctk.CTkSlider(block, from_=lo, to=hi, number_of_steps=steps, command=lambda v, k=key, l=label, t=title: (self.params.__setitem__(k, float(v)), l.configure(text=f"{t}: {v:.2f}")))
        slider.set(value)
        slider.grid(row=1, column=0, sticky="ew", pady=(2, 0))
        self.params[key] = value

    def _changed(self, choice):
        for child in self.param_box.winfo_children():
            child.destroy()
        self.params.clear()
        technique = self.technique.get()
        show_type = technique in ("Low-Pass Filter", "High-Pass Filter", "Band-Pass Filter")
        if show_type:
            self.type_menu.grid()
        else:
            self.type_menu.grid_remove()
        if technique == "Low-Pass Filter":
            self._add_slider("radius", "Cutoff radius", .02, .8, .18, 0)
        elif technique == "High-Pass Filter":
            self._add_slider("radius", "Cutoff radius", .01, .5, .12, 0)
        elif technique == "Band-Pass Filter":
            self._add_slider("inner", "Inner radius", .01, .45, .08, 0)
            self._add_slider("outer", "Outer radius", .05, .8, .30, 1)
        elif technique == "Homomorphic Filter":
            self._add_slider("gamma_low", "Low gain γL", .1, 1.0, .6, 0)
            self._add_slider("gamma_high", "High gain γH", 1.0, 3.0, 1.8, 1)
            self._add_slider("cutoff", "Cutoff radius", .02, .5, .12, 2)
            self._add_slider("sharpness", "Slope c", .2, 3.0, 1.0, 3)

    def values(self):
        return dict(self.params)

    def set_processing(self, active):
        self.apply_button.configure(
            state="disabled" if active else "normal",
            text="Processing…" if active else "Apply Enhancement",
        )
