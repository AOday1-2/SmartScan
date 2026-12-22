# SmartScan 3.1 — full-resolution batch document scanner

Upgrade of the original Python/OpenCV/Streamlit academic project. It retains the original algorithm laboratory, previous experiments, regular PDF and local OCR features, and adds a new local JavaScript canvas editor, rear-camera workflow, and page workspace. No JavaScript build or CDN is needed.

## Quick start (Windows)
Extract the archive, open PowerShell in the SmartScan_3.1 folder:
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
If PowerShell blocks activation:
```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m streamlit run app.py
```
Use Python 3.11 or 3.12. On macOS/Linux use python3 and source venv/bin/activate. The app runs at http://localhost:8501.

## Mobile & camera
For local trusted Wi-Fi:
```powershell
python -m streamlit run app.py --server.address 0.0.0.0
ipconfig
```
Open http://YOUR-PC-IP:8501 on a phone. Permit the firewall only on trusted private networks, not the public internet. Streamlit does not provide access control here. The computer must stay on.

For best camera quality, choose **Camera → Take high-resolution photo**. This opens the native file/camera picker with rear-camera preference (the browser/OS decides whether to honor it). It adds the original encoded photo on confirmation, without browser canvas resampling or JPEG re-encoding. A phone's own Camera app followed by multi-image Upload is another reliable way to use the original photographs. The camera page also supports a live rear-camera preference, requests the maximum available stream dimensions, attempts ImageCapture.takePhoto with maximum photo dimensions where supported, and falls back to PNG at the negotiated video size. Actual resolution depends on the camera/OS/browser; no app can guarantee maximum hardware resolution. Live camera requires HTTPS or localhost and browser permission; HTTP LAN use may need the native upload option. Do not disable browser security settings. HEIC/HEIF can be decoded at original resolution using the included pillow-heif dependency. Browser support for HEIC preview varies; if it cannot render the preview, confirm to decode it in the server workspace or use JPEG/PNG instead.

Preview shows capture dimensions and a heuristic blur warning; confirm to add, or retake. The app additionally checks image brightness, contrast and blur before processing. Blur warnings are advisory and can misclassify low-texture blank paper. Missing information due to focus/motion blur cannot be recovered by sharpening.

## Workflow
1. Upload multiple JPG/JPEG/PNG/WebP/HEIC/HEIF images, add samples, or capture consecutive photos. Press Add selected photos to import them.
2. Tap a thumbnail. Drag its handle onto another thumbnail to reorder, or use Move left/right. Previous/Next also work.
3. Adjust four corners by mouse/touch, or drag any boundary segment/square to translate an edge. The area outside is dimmed; the magnifier is based on the high-quality editing preview. Release to commit; Confirm crop is also available. The editor retains its canvas while the server acknowledges changes, and the four manually ordered points are used directly for the warp. Crossed or degenerate polygons are rejected.
4. Use Reset boundary (automatic suggestion), Use full image, Rotate editor 90°, or Detect boundary again. Fullscreen is conditional on browser/iframe support. Exit fullscreen returns to the app.
5. Automatic enhancement retains significant colors (e.g., stamps and highlights) and uses grayscale for near-monochrome images. Select enhancement mode, brightness, contrast, sharpness, denoising and rotation. Apply and process one page, or save settings for batch, then Process all pages. Each page retains its own settings. Editing a crop/settings marks its output stale until reprocessed. Errors are isolated to each page.
6. Compare corrected and enhanced previews. Original appearance restores neutral color settings; Reset enhancements restores defaults. Download untouched original is available under Replace or remove page. Originals are never overwritten. Use Replace or Delete per page.
7. My Scans: select pages, generate PDF or PNG ZIP in order. High quality uses lossless PDF image embedding; Compressed uses explicit JPEG compression at up to 150 DPI. Original dimensions uses the crop's pixel dimensions at 300 DPI without margins; A4 and Letter fit the image without resampling in high quality. Download individual full-resolution PNGs.
8. Optional OCR: extract text from a single page or create searchable PDFs. Searchable PDFs use Tesseract's native page sizing at 300 DPI; regular image PDF paper/compression settings don't apply to searchable output.

## Quality & architecture
- scanner/quality.py: EXIF orientation, blur checks, higher-resolution detection preview with contrast retry, accepted normalized quadrilateral → original image pixel coordinates, full-resolution homography, local illumination estimate, edge-preserving denoising, tone/sharpness options, optional OCR text orientation.
- scanner/session.py: raw encoded originals, independent page settings, normalized corners, signatures to avoid redundant processing, full-resolution lossless output bytes, page ordering.
- scanner/exports.py: lossless PDF / explicit compression and ordered PNG archives.
- ui/components/frontend: self-contained Streamlit v1 canvas, pointer events (mouse/touch), magnifier, camera capture and thumbnail drag reorder. Editing previews are JPEG for speed; the original source remains unmodified.
- Existing scanner modules, OCR, experiment scripts and sample images remain.
- 80 megapixel cap per uploaded photo, 100 MB per uploaded file, 100 megapixel warp limit. Very large batches consume server memory. Export before closing or restarting; state is not persistent across browser sessions.
- Original color is exactly preserved after geometric correction with neutral brightness/contrast/sharpness/denoise; the other modes intentionally change pixels. Perspective correction cannot perfectly infer paper aspect or recover missing/occluded detail.

## OCR and orientation
Install Tesseract separately (https://github.com/tesseract-ocr/tesseract). Windows: add the installation directory to PATH or set `$env:TESSERACT_CMD="C:\Program Files\Tesseract-OCR\tesseract.exe"`. Check `tesseract --list-langs`. Install eng, osd and additional language packs as needed. EXIF orientation always applies; optional text orientation only rotates when OSD reports a sufficiently confident result. Blank, handwritten or low-text documents may need manual rotation. English OCR tested; other language recognition requires installed packs and verification.

## Tests and experimental data
```powershell
python -m unittest discover -s tests -v
python -m experiments.quality_validation
python -m experiments.evaluation
```
The included 30 labeled synthetic samples cover normal, perspective, shadow, clutter, low contrast and rotation. The original benchmark is retained as a 2.0 comparison; quality_validation evaluates 3.1 detection using those samples at three resolutions (900×720, 1800×1440, 3600×2880). The larger images are upscaled copies, not independent camera photos. Synthetic results are not evidence of physical camera performance. See documentation/VALIDATION_3_1.md for the latest verification and limitations; the 3.0 validation is retained for historical comparison.

## Physical phone acceptance check
1. Capture a printed text page with the rear camera in bright light; confirm the displayed pixel dimensions and download the untouched original.
2. Capture a second page in uneven light at an oblique angle. Verify warnings, adjust a corner and both ends of an edge, rotate the page, and set automatic enhancement.
3. Add another image, reorder pages, process all, compare the corrected/processed previews, and export the chosen pages as high-quality PDF and PNG ZIP. Check page order, readability, and output dimensions.
4. Repeat in portrait/landscape; check device-specific camera and fullscreen permissions. The fallback on LAN HTTP is native photo capture or normal phone camera + upload.
