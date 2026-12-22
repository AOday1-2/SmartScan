# Validation of SmartScan 2.0

Tests ran in Python 3.12.16 and OpenCV 4.14.0 (Linux), using Streamlit 1.69.0, NumPy 2.3.5, Pillow 13.0.0, ReportLab 4.4.10, and pypdf 6.21.4. English Tesseract OCR was available.

## Automated checks
- All source modules compile.
- Cyclic corner ordering regression (including a previously misordered quadrilateral).
- Duplicate corner rejection, document detection and perspective warp.
- All seven enhancement modes, including constant-intensity shadow correction.
- Multipage PDF with landscape orientation.
- English OCR and searchable two-page PDF text extraction.
- Streamlit AppTest: sample input, add page, My Scans, image PDF generation, experiment page.
- Physical camera, Chinese/Arabic OCR and visual mobile viewport were not verified. A headless Chromium launch was attempted, but the browser executable was unavailable. The responsive CSS and controls are included; verify using your phone.

## Synthetic benchmark
The 30 labeled images were generated with a known planar warp, controlled noise, and simulated backgrounds/lighting. The benchmark compares fixed-threshold Canny and first valid quadrilateral against the improved detector. It measures detection only, not full pipeline or OCR accuracy. The same input set and robust corner ordering are used for both methods. Success = IoU >= 0.80. Results from actual execution:

| Metric | Baseline | Improved |
|---|---:|---:|
| Success | 27/30 (90%) | 30/30 (100%) |
| Mean IoU | 0.8971 | 0.9937 |
| Mean detection time | 3.81 ms | 74.75 ms |
| Median detection time | 3.46 ms | 70.24 ms |

Timing varies by hardware. Results do not establish real-world document accuracy. The improved method is substantially slower on this dataset, trading speed for more candidate masks and scoring.

See experiments/results for actual measurements, chart, polygon overlays (green = predicted, blue = ground truth) and the example shadow-image rectification/enhancement. For the academic report, collect actual camera images separately and annotate their corners.
