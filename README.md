# Image Enhancement in the Frequency Domain

Spectrum Studio is a CustomTkinter desktop application for exploring 2D Fourier-domain image enhancement. Load a PNG, JPG/JPEG, BMP, or TIFF image, select an operation, adjust its parameters, and inspect the original, frequency result, and spatial reference side by side.

## Features

- **Low-pass:** centered 2D FFT with ideal or Gaussian low-pass transfer mask.
- **High-pass:** complementary ideal or Gaussian mask to suppress low spatial frequencies.
- **Band-pass:** configurable inner and outer radii with ideal annular or smooth Gaussian-difference mask.
- **Homomorphic:** log intensity transform, high-frequency emphasis transfer function, inverse transform, and exponentiation. For color images, it operates on luminance.
- **Histogram equalization:** grayscale equalization or equalization of the luminance channel for RGB images.
- **Automatic spatial comparison:** every applied enhancement also calculates a corresponding spatial reference.
- **Three 256-bin luminance histograms** for the original, frequency result, and spatial reference.
- **Background processing:** filter execution, reference processing, histogram calculation, and preview resizing run on a worker thread; UI updates are polled on the Tk main thread.
- **Reset** and image loading. Export controls are not part of the current GUI.

The radius controls are fractions of the largest distance from the centered DC component. The Gaussian band-pass is the difference between two Gaussian low-pass transfer functions; the ideal band-pass is a hard annulus. Spatial methods are references and are not generally mathematically identical to their frequency counterparts.

## Run

Python 3.10 or newer is recommended.

```bash
python -m pip install -r requirements.txt
python main.py
```

No image is loaded at startup. Use **Open Image** to choose an image from your computer.

## Project structure

```text
core/
  fft_utils.py             # Centered FFT, frequency grids, reconstruction scaling
  frequency_filters.py     # Ideal/Gaussian LPF, HPF, BPF and spatial references
  homomorphic.py           # Frequency homomorphic filter and spatial approximation
  histogram.py             # Luminance histogram and equalization
gui/
  app.py                   # CustomTkinter app state, file actions, processing dispatch
  components/              # Sidebar, three-panel image viewer, histogram view
results/                   # Generated technique outputs, comparisons and report data
docs/final_report.md        # Project report
```

## Experiments and report

Regenerate the demonstration figures and numeric summary from a chosen image with:

```bash
python scripts/generate_results.py --input path/to/image.jpg
```

The checked-in figures were generated from a 512 × 512 Lena RGB image. That source image is not bundled, so provide your own image when regenerating them. See [the final report](docs/final_report.md) for theory, implementation notes, generated results, and spatial/frequency comparisons. The repository does not ship a screenshot from a fabricated GUI session; capture the running application on the presentation machine for the report's GUI screenshot section.

## Dependencies

CustomTkinter, OpenCV, NumPy, Matplotlib, and Pillow. Processing functions are in `core/` and can also be imported and used without launching the GUI.
