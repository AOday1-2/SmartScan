# SmartScan 4.0 — Scan. Edit. Save.

A local document scanner built with Python, Streamlit, OpenCV and NumPy. This redesign is based on SmartScan 3.1 and retains its original computer vision pipeline and academic experiments.

## Quick start (Windows)

Extract the ZIP, open PowerShell in the extracted SmartScan_4.0 directory.

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If activation is blocked, run the environment's Python directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. Python 3.11 or 3.12 is recommended. On Linux/macOS, use `python3 -m venv venv`, then `source venv/bin/activate` and the same install/run commands.

## Scan, edit, save

1. **Scanner:** choose **Scan Document** for the camera, or **Upload Images** for multiple JPG, JPEG, PNG, WebP, HEIC or HEIF files. Press Add images. Sample images are available from the collapsed sample section.
2. **Crop:** the boundaries are detected automatically. Drag four corners or edges to fit the paper. A magnifier appears while dragging. Reset, full-image crop, rotation, auto crop and fullscreen are available. Add another page; tap thumbnails to change pages, drag reorder handles to change page order, or use the accessible Move left/right controls in Page order & actions.
3. **Enhance:** Auto Enhance is the default. Tap one of seven filter previews. Toggle Before & after. Expand Advanced Adjustments if needed for brightness, contrast, sharpness, noise reduction, rotation and text orientation. Filters are per page; selecting a filter resets tone adjustments to its defaults.
4. **Review:** SmartScan processes the pages at original resolution. Check the final pages, name the document, then choose **Save** (local editable library) or **Export** (download).
5. **My Documents:** saved documents can be searched, sorted, previewed in grid/list views, renamed, edited, deleted, or exported. Select multiple saved documents in Combine documents to create a new document in selection order. Finish/discard a current draft before editing another saved document.
6. **Settings:** choose default filter, OCR orientation, export format, paper size and quality. Choose Light or Dark under Appearance. Changes to defaults apply to future pages/exports, not existing saved pages.

## Export

Choose PDF, JPG, PNG or ZIP. Multiple JPG/PNG pages are packaged in a ZIP. ZIP explicitly contains full-resolution lossless PNG pages in scan order. PDF supports Auto (native pixels at 300 DPI), A4 and Letter; margins and a page subset are optional under Advanced Export Settings. High PDF quality embeds original processed pixels losslessly; Standard uses high-quality native-size JPEG; Compressed resamples to at most 150 DPI and uses JPEG. High JPG is still lossy; choose PNG or High PDF when exact processed pixels matter. Compressed JPG/PNG limits the longest side to 1600 pixels. Standard PNG is lossless and full resolution. Prepare the file, then click Download. The exported file is a separate copy.

## Local storage and privacy

Saved documents (original encoded images, manual boundaries, scan settings and processed PNGs) are stored in a SQLite database at `~/.smartscan/documents.sqlite3`. Set `SMARTSCAN_DATA_DIR` to change the data directory. Settings are saved there too. The displayed file size is the original-plus-processed image bytes, not the estimated PDF size. Unsaved drafts live in Streamlit session memory and can be lost when the server or browser session closes. Back up the database while SmartScan is stopped.

This is a **single-user** local tool. No authentication, per-user isolation, encryption at rest or cloud synchronization is implemented. Anyone who can access the running app may access saved documents. Do not expose it publicly. SQLite deletion removes app records, but is not a secure-erasure guarantee.

## Mobile & camera

For local trusted Wi-Fi, run:

```powershell
python -m streamlit run app.py --server.address 0.0.0.0
ipconfig
```

Open http://YOUR-PC-IP:8501 on your phone. Permit the firewall only on a trusted private network. The host computer must stay on. Use **Take photo** for the native camera/file picker with rear-camera preference; the OS/browser decides whether to honor it. Confirm or retake. Original still image bytes are preserved. Live camera requests high available stream resolution, attempts ImageCapture where supported, and falls back to a frame capture. The actual available resolution is device-dependent. Live camera requires HTTPS or localhost and camera permissions; on plain HTTP LAN use native photo capture or your phone Camera app followed by Upload Images.

HEIC/HEIF decode is supported with pillow-heif; some browsers cannot preview HEIC before confirming. Blur warnings are heuristic and cannot recover missed focus. Fullscreen depends on browser/iframe permissions.

## OCR

Install Tesseract independently (https://github.com/tesseract-ocr/tesseract). Add it to PATH or set `$env:TESSERACT_CMD="C:\Program Files\Tesseract-OCR\tesseract.exe"`. Check `tesseract --list-langs`; install eng, osd and any other language packs. In Review or a saved document, expand Extract text (OCR). In export, Advanced Export Settings offers Searchable PDF (OCR); native dimensions at 300 DPI are used, so ordinary PDF page size and quality settings do not apply. OCR runs locally, and accuracy depends on source clarity and language packs.

## Architecture

- `app.py`: navigation and shared layout.
- `ui/scanner_page.py`: scanner workflow, touch cropping, filters and review.
- `ui/scans_page.py`: persistent document library UI.
- `ui/settings_page.py`, `ui/export_dialog.py`: preferences, export and OCR.
- `ui/components/frontend/`: JavaScript/HTML editor, camera, page and filter strips without external CDNs or Node build.
- `scanner/library.py`: SQLite persistence; no external database dependency.
- `scanner/quality.py`, `scanner/session.py`, `scanner/pipeline.py`: existing full-resolution warp and enhancements, independent page state, detection and signatures.
- `scanner/exports.py`: native PDF and explicit quality modes.
- `experiments/` and `documentation/`: original academic scripts, references, data and validation; not in the end-user navigation.

## Tests

```powershell
python -m unittest discover -s tests -v
python -m experiments.quality_validation
python -m experiments.evaluation
```

The benchmark data/results from 3.1 remain unchanged. The 30 annotated images are synthetic; upscaled copies are not independent camera data. For browser tests, install `requirements-dev.txt`, install Playwright Chromium (`python -m playwright install chromium`), and start the app on port 8516 with an isolated `SMARTSCAN_DATA_DIR`. Then run `python tests/browser_smoke.py`. Set `CHROMIUM_PATH` if using a system Chromium executable or `SMARTSCAN_TEST_URL` to target a different local URL.

See `documentation/VALIDATION_4_0.md` for the current test report. Previous validation documents remain for historical reference.

## Device acceptance checklist

- Try the native rear camera and live camera where supported; retake and add several pages.
- On phone portrait/landscape, drag corners and edges; verify the magnifier, reorder pages, and check bottom navigation.
- Try each visual filter, compare before/after and export a multi-page high-quality PDF.
- Reopen saved scans after restarting. Confirm rename, combine, deletion, and original downloads.
- Check Light and Dark appearance using SmartScan Settings.

Limitations: flat documents are required for accurate homography; glare, hidden corners, curved pages and busy backgrounds can confuse detection. The app caps original photos at 80 megapixels and HTTP file uploads at 100 MB. Large batches may require substantial host memory. Browser-specific camera and fullscreen behavior must be validated on physical devices.
