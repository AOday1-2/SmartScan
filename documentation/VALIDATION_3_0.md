# SmartScan 3.0 validation

## Environment and automated checks
Python 3.12, OpenCV 4.14.0, Streamlit 1.69.0, Chromium headless, local Tesseract (English). All 13 unittest cases passed, covering the inherited detection/warp, enhancement modes, image PDF, OCR and searchable PDF tests; new tests cover EXIF orientation, 2400 × 1800 original-size crop and neutral color preservation, rejecting crossed quadrilaterals, all seven new enhancement modes, quality warnings, independent batch settings, original-byte retention, editor rotation, ordered ZIP, six image-PDF quality/paper combinations and Streamlit sample-batch/exports.

## Desktop and touch-emulated browser checks
Actual Chromium browser testing at 1440 × 1000 desktop and 390 × 844 touch-emulated phone viewport:
- Uploaded two original photos in one session and displayed thumbnails.
- Drag reordered the desktop thumbnail strip; mobile uses the same pointer handlers, but touch reorder was not separately exercised.
- Moved a corner by mouse and by dispatched touch events; confirmed the updated normalized coordinates were received by the backend after rerun.
- Moved a top edge by mouse and touch; both corresponding corners moved, while the opposite edge stayed fixed.
- Captured and inspected crop screenshots on desktop and mobile; no horizontal document overflow detected.
- Verified the camera file-input preview/confirm flow adds a third page in both viewports.
- Started a simulated live camera and captured a 1280 × 720 frame, displayed capture dimensions and warning/retake options on desktop. This used a browser fake camera, not physical hardware.
- No page errors observed during these tested interactions.
- Fullscreen behavior, actual rear-camera selection, sensor maximum resolution, hardware autofocus, native mobile camera picker launches, Safari/iOS/Android browser variations and physical phone capture quality remain unverified. Fullscreen/live capture are browser-dependent; use the native camera upload fallback when needed.

Optional reproduction: install Playwright (requirements-dev.txt) and its Chromium browser, run Streamlit on port 8516, then run python tests/browser_smoke.py from the project directory. Set CHROMIUM_PATH if using a distinct Chromium executable. This uses a simulated camera and does not require a real device.

## 3.0 detection benchmark
Measured using the existing 30 **synthetic** labeled images (normal, perspective, shadow, clutter, low contrast and rotation); tested at original and 2× dimensions. A successful detection is polygon IoU ≥ 0.80. These are not samples taken with a physical phone and do not establish physical camera reliability.

| Resolution | Successful detections | Mean IoU | Median detection time |
|---|---:|---:|---:|
| 900 × 720 | 30/30 | 0.9937 | 58.59 ms |
| 1800 × 1440 | 30/30 | 0.9946 | 118.65 ms |

Timing includes 3.0 boundary suggestion only, not camera, enhancement, OCR or exports. The upscaled set is the same scene content, not 30 independent photographs. Results: experiments/results/quality_3_0.csv and quality_3_0_summary.json. The original 2.0 benchmark stays in the project and should be cited separately.

## Important limitations and design choices
- No fixed physical megapixel guarantee: native photo picker preserves the bytes it supplies, live still capture requests maximum available settings, streamed fallback captures only negotiated video dimensions.
- A single planar homography cannot correct curved/folded pages or recover hidden or blurred text. Blur metrics are advisory, especially on blank paper. Text orientation fallback uses confidence-gated optional Tesseract OSD; EXIF rotation tested; all real-world text orientation cases not verified.
- Preview is limited to 1800 px on longest side and is separate from original bytes. Magnifier uses preview pixels; processing uses full-resolution coordinates. Neutral original mode verified to preserve an axis-aligned image. Perspective transforms interpolate pixels by necessity.
- Compressed image PDF is opt-in. Searchable PDF uses Tesseract's own output at 300 DPI and doesn't follow image-PDF paper/compression settings.
- Stored in memory for current session, not permanent storage. Large batches increase memory use. No public hosting/authentication provided.
- Existing references, original 2.0 benchmark, and sample data retained; 3.0 package is a separate copy of user project.
