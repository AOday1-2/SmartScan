# SmartScan 3.1 validation and change log

## What's changed since 3.0

- Manual crop points keep their clockwise identity through perspective correction instead of being silently sorted by x+y. Rotating the editor maintains the four corner identities. Counterclockwise, crossed, and degenerate polygons are rejected.
- The JavaScript editor keeps the canvas when the server acknowledges a drag; the browser does not need to recreate it on every adjustment.
- Camera capture has explicit preview loading/error states, retake and live-stream cleanup, protection against asynchronous stale camera streams, and client blur/darkness/resolution warnings. Native camera images are transferred without resampling. HEIC/HEIF decoding is supported through pillow-heif; browsers without HEIC rendering can confirm for server-side decoding or retake as JPEG.
- Automatic enhancement detects meaningful color content on a small preview to retain colored text, stamps and highlights where appropriate. Monochrome documents still receive grayscale processing. Originals are kept untouched; a color-neutral full-image warp can be pixel-identical.
- High-quality PDF image embedding preserves the encoded scan's full pixel dimensions and color values. Compressed mode remains optional.
- Resolution tests now include 3600×2880 images (approximately 10.4 MP). Earlier 2.0 and 3.0 experiment files are retained.
- Updated upload types, README, About page, experimental results and regression tests.

## Verified in this release

All 19 tests in `python -m unittest discover -s tests -v` passed with Python 3.12.16, Streamlit 1.69 and OpenCV 4.14. Tests include the actual Streamlit sample/batch/export flow, EXIF, HEIC decoding, crop orientation and coordinate validation, full-resolution output, color retention and lighting correction, all enhancement modes, page ordering, independent settings, all PDF page sizes and quality modes, lossless PDF pixel equality, ZIP ordering, and local English OCR.

### Detection benchmark

30 labeled synthetic document photographs in normal, perspective, shadow, rotated, clutter, and low-contrast scenarios. The larger images are upscaled copies of the same samples, not independent or real smartphone photos. Success is polygon IoU ≥ 0.80. Timings are measured on the test machine and vary by hardware.

| Input size | Success | Mean IoU | Median processing time |
|---|---:|---:|---:|
| 900×720 | 30/30 | 0.9937 | 46.47 ms |
| 1800×1440 | 30/30 | 0.9946 | 84.47 ms |
| 3600×2880 | 30/30 | 0.9937 | 89.93 ms |

Source: `experiments/results/quality_3_1.csv` and `quality_3_1_summary.json`.

### Desktop and mobile browser verification

Chromium 158 headless was used at 1440×1000 desktop and 390×844 touch-emulated mobile viewports. The script loaded the Streamlit site, imported two photos, checked the page strip, reordered pages on desktop, moved a corner and an entire edge in each viewport, and verified the canvas identity across server acknowledgement, retook a native-file fixture without adding a page, and confirmed a second fixture as a third page. The mobile viewport was also resized to 844×390 landscape without horizontal overflow. No page JavaScript exceptions were observed. Desktop fake camera negotiated 1280×720 and produced an in-app preview. This is not proof of real camera performance. JavaScript syntax check passed.

## Known limitations

- No physical Android or iOS device was connected. Native camera picker selection, rear-camera lenses, autofocus, real maximum resolution, Safari support, and camera/iframe fullscreen permissions remain device-dependent and must be tested on the user's phone. The simulated camera and programmatic file picker are not physical-device tests. Fullscreen is conditional on browser support.
- HEIC preview may not be available in a particular browser. The full server-side HEIF decode was tested; primary image only.
- Synthetic test accuracy does not guarantee real-world document boundary performance; glare, occlusions, curled paper and near-identical background edges remain difficult.
- The magnifier works from the high-resolution editing preview rather than the entire original. The final warp always uses full-resolution original bytes.
- Live camera requires HTTPS or localhost. On a trusted HTTP LAN use native camera or normal camera-app upload. Maximum resolution is negotiated with the browser; no web application can guarantee all camera hardware capabilities.
- Session stored in server memory; export before closing the session. Per-image and warp size limits prevent excessive memory use.
- OCR language packs and text orientation depend on local Tesseract; only English OCR is tested here.

Use the physical-phone acceptance check in the README to collect device-specific evidence before a class demonstration.
