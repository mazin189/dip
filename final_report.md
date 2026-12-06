# Image Enhancement in the Frequency Domain

**Digital Image Processing project report**  
Demonstration application: Spectrum Studio  
Input used for generated experiment figures: repository `assets/samples/lena.jpg` (512 × 512 RGB)

## 1. Introduction

Image enhancement changes an image to emphasize useful structures or improve its visual appearance. Spatial methods operate directly on pixel neighborhoods. Frequency-domain methods first represent the image as a sum of spatial frequencies, modify selected frequency components, and transform the result back. This project implements frequency-domain filtering and enhancement in a desktop application and provides spatial-domain references for a practical comparison.

## 2. Project objectives

- Implement ideal and Gaussian low-pass and high-pass filters using a centered two-dimensional FFT.
- Implement configurable annular band-pass filtering and homomorphic enhancement.
- Equalize grayscale intensity or RGB luminance without independently remapping RGB channels.
- Present input and output images, luminance histograms, parameters, and spatial references in a CustomTkinter GUI.
- Generate reproducible experiment images and comparison figures from a real image supplied in the existing repository.

## 3. Theoretical background

For an image `f(x,y)`, the discrete Fourier transform `F(u,v)` represents its spatial-frequency content. The implementation computes a 2D FFT and uses `fftshift` so DC (zero frequency) is at the center. A transfer mask `H(u,v)` modifies the spectrum as `G(u,v)=H(u,v)F(u,v)`. An inverse shift and inverse FFT reconstruct the filtered image. Low frequencies describe slowly changing illumination and broad shapes; high frequencies describe edges and fine detail.

The radius controls in the GUI are fractions of the largest distance from the centered DC point to a corner. Gaussian masks are smooth; ideal masks have abrupt cutoffs and can produce ringing around sharp edges. Reconstruction is clipped to the 8-bit display range for low-pass results. Detail-only outputs are linearly normalized for visibility.

## 4. Implemented techniques

### Low-pass filter

The ideal mask is one inside the selected radial cutoff and zero outside. The Gaussian mask is `exp(-D²/(2D0²))`. Both are applied in the shifted Fourier plane and reconstructed with an inverse FFT. The GUI offers both masks.

### High-pass filter

The high-pass transfer function is the complement of the corresponding low-pass mask, `1-HLP`. It suppresses DC and low-frequency content. The resulting detail image is normalized to 8-bit for display. Both ideal and Gaussian options are provided.

### Band-pass filter

The ideal option retains the annulus between the inner and outer radii. The Gaussian option subtracts the narrower Gaussian low-pass response from the broader one to form a smooth annular response. The two radii are independently adjustable; when supplied in reverse order they are reordered before constructing the mask.

### Homomorphic filter

The image intensity is mapped with `ln(1+I)`, transformed, and multiplied by `H(D)=(γH−γL)(1−exp(−cD²/D0²))+γL`. This suppresses slowly varying illumination and raises relative high-frequency detail. The inverse transformed log image is exponentiated with `exp(x)−1`, then normalized. For RGB, the transform acts on the Y luminance channel in YCrCb and carries chroma through unchanged.

### Histogram equalization

The 256-bin cumulative distribution is remapped through OpenCV's histogram equalizer. Grayscale is processed directly. For RGB, only the Y luminance channel is equalized in YCrCb before conversion back to RGB. Histograms in the app use a 256-bin grayscale brightness conversion.

## 5. Implementation details

Processing is separate from GUI state. `core/fft_utils.py` contains the centered FFT, frequency grid, and normalization helpers. `core/frequency_filters.py`, `core/homomorphic.py`, and `core/histogram.py` contain the operations and reference implementations. The GUI dispatches the selected operation, handles file decoding, and catches processing errors. Image previews are resized for display only; the original processing arrays retain their loaded width and height.

The application starts with blank viewers. Open Image accepts PNG, JPG/JPEG, BMP, and TIFF. Reset restores the loaded source. Applying an operation automatically calculates its spatial reference from the same input and displays the original, frequency output, and spatial result. Processing, histogram calculation, and preview scaling run in a worker thread; the main thread polls a queue with `after()` and performs all widget updates. There are no image export controls.

## 6. GUI screenshots

The GUI was launched during implementation, but this environment's Python 3.13 Tcl/Tk installation fails with `TclError: Can't find a usable init.tcl`. Therefore no screenshot of the redesigned application could be captured here. The application should be launched on a machine with a working Tcl/Tk runtime using `python main.py`; capture its window for submission. No screenshot has been fabricated or reused from the previous spatial-domain interface.

## 7. Experimental results

The figures below were generated from a 512 × 512 Lena RGB image; its source is not bundled in this workspace. Every technique has a PNG output and a three-panel original/frequency/spatial figure in `results/`. `results/metrics.csv` records output mean, standard deviation, and mean absolute difference (MAE) between frequency and spatial references, computed over all RGB channel samples. To regenerate with another image, run `python scripts/generate_results.py --input path/to/image.jpg`.

![All techniques and luminance histograms](../results/techniques_and_histograms.png)

| Technique | Frequency output mean | Standard deviation | MAE vs spatial reference |
| --- | ---: | ---: | ---: |
| Low-pass (Gaussian) | 127.73 | 57.39 | 0.66 |
| High-pass (Gaussian) | 113.06 | 13.85 | 48.20 |
| Band-pass (Gaussian) | 117.76 | 17.49 | 6.03 |
| Homomorphic | 62.88 | 43.47 | 35.60 |
| Histogram equalization | 131.63 | 76.74 | 0.00 |

The equality case is expected: the spatial reference for histogram equalization calls the same luminance equalization operation, since histogram equalization is inherently a pixel-value remapping and not a frequency filter. The other measurements show that the chosen spatial references differ from the frequency outputs; they are useful comparisons, not evidence of mathematical equivalence.

Individual comparisons: [Low-pass](../results/low_pass_comparison.png), [High-pass](../results/high_pass_comparison.png), [Band-pass](../results/band_pass_comparison.png), [Homomorphic](../results/homomorphic_comparison.png), [Histogram equalization](../results/histogram_equalization_comparison.png).

## 8. Spatial versus frequency-domain comparison

For low-pass, a spatial Gaussian blur is a useful reference because Gaussian smoothing in the image plane has a Gaussian-shaped frequency response. The cutoff/sigma mapping is approximate for finite image sizes and boundary handling differs: the FFT assumes periodic boundaries, while OpenCV's blur uses its own border extension. The ideal frequency mask has no exact equivalent in the chosen finite spatial Gaussian kernel.

For high-pass, spatial unsharp masking (`image + strength × (image − GaussianBlur(image))`) is compared to a direct complementary FFT mask. Both emphasize detail, but unsharp masking retains the original low-frequency image and uses a Gaussian blur, whereas the frequency output is a high-pass response and is normalized for display. These are not mathematically identical.

For band-pass, a difference of two spatial Gaussian blurs approximates an annular frequency response. The Gaussian scales are chosen from the selected fractional cutoff radii, but finite boundaries and normalization mean the outputs differ. For homomorphic filtering, the spatial reference separates a locally Gaussian-smoothed log illumination estimate from log detail; it approximates the effect but does not apply the same global frequency transfer function. Histogram equalization is the same luminance remapping in either view, so its paired outputs are identical by design.

## 9. Conclusion

The project replaces its prior spatial-filtering workflow with centered FFT-based low-pass, high-pass, band-pass, and homomorphic processing, plus luminance histogram equalization. The GUI supports parameter selection, side-by-side viewing, histograms, and automatic spatial references. Reproducible output figures and numeric comparisons are in `results/`. A working Tcl/Tk runtime is still needed to launch the GUI and capture a real application screenshot for the final university submission.
