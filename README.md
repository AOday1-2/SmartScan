# SmartScan 2.0
An individual Computer Vision assignment: a mobile-friendly browser scanner built in Python using Streamlit, OpenCV, NumPy, Pillow, ReportLab and pypdf. Upgrade of the original SmartScan project.

## Install and run (Windows)
Extract the ZIP, open PowerShell inside the extracted SmartScan_2.0 directory:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

If PowerShell blocks activation, use the environment directly:
` .\venv\Scripts\python.exe -m streamlit run app.py ` after installing requirements with the same executable. Python 3.11–3.12 recommended. On Linux/macOS use `python3 -m venv venv` and `source venv/bin/activate`.

## Mobile interface
This is a responsive web application (not an Android APK or iOS native app). On the phone, open the app in a browser. To test on the same trusted Wi-Fi network:
```powershell
python -m streamlit run app.py --server.address 0.0.0.0
ipconfig
```
Open http://YOUR-PC-IP:8501 on the phone. Allow the Python/Streamlit process through Windows Firewall only for a trusted private network if necessary. Local HTTP may block browser camera permissions: use Upload and select a phone camera photo, or deploy behind HTTPS for direct camera access. Do not expose the local server publicly; it has no access-control layer. The computer running Streamlit must remain on.

## Usage
- Scan: upload/camera/sample, inspect the proposed polygon, optionally adjust four corners using percentage sliders, choose paper ratio, rotate, select enhancement and download or add the page.
- Computer Vision Lab: inspect preprocessing and adjust Canny/morphology parameters.
- My Scans: reorder, rotate, remove, export A4/Letter PDFs or searchable PDF, clear with confirmation.
- Experiments: rerun baseline/improved comparison, inspect and download actual results.
- Documents remain in session memory; restarting the server/session may lose them. Export before leaving. Caches are bounded but keep recent inputs in server memory; run locally for sensitive scans.

## OCR (optional)
Install the Tesseract command-line engine separately; it is not a Python dependency. See https://github.com/tesseract-ocr/tesseract . On Windows, install a distribution linked from the Tesseract project and add its installation directory to PATH, or set `$env:TESSERACT_CMD="C:\Program Files\Tesseract-OCR\tesseract.exe"`. Install language data such as eng, chi_sim, chi_tra or ara as needed; the UI lists only installed languages. Check with `tesseract --list-langs`. OCR runs locally and uses no external service. English was tested; other languages depend on installed data and were not tested. Searchable PDF uses Tesseract's invisible text layer; page dimensions are determined from 300 DPI image dimensions, not A4/Letter settings.

## Experiments and tests
```powershell
python -m experiments.generate_dataset
python -m experiments.evaluation
python -m unittest discover -s tests -v
```
The bundled dataset has 30 synthetic document images with known projected corner annotations (six scenarios). It is reproducible, NOT a real-world camera benchmark. Baseline: fixed 5×5 Gaussian/Canny 50–150 and first suitable contour. Improved: gradient-based thresholds, morphological and threshold masks, scored geometry. Both use the same detection resolution and robust corner ordering. Success is polygon IoU ≥ 0.80. Timing is median of three runs per image, then summarized across images; it excludes enhancement, UI and PDF. Use actual camera photographs for a separate experiment: put them in a directory with annotations.json containing an array of records with image (relative filename), scenario, corners (four labeled pixel coordinates). Run `python -m experiments.evaluation --dataset path --output path`. Do not present synthetic results as real photographs.

## Architecture
- scanner/pipeline.py: reusable analysis and full-resolution rectification.
- scanner/contour_detection.py: cyclic corner ordering, masks and heuristic scoring.
- scanner/enhancement.py: seven modes including color, shadow correction and automatic enhancement.
- scanner/pdf_export.py, scanner/ocr.py: image PDF, OCR and searchable PDF.
- ui/: scanner, scans, experiments and about pages.
- experiments/: reproducible test data, metrics, CSV and comparison chart.
- tests/: automated algorithm, PDF, OCR and UI workflow checks.

## Limitations
Manual corner control uses four pairs of sliders (not draggable handles). Automatic boundary score is not a calibrated probability. Homography assumes flat paper and cannot recover obscured or curved content. Auto-enhance is a heuristic for printed text and may erase fine detail; use color or grayscale mode for photos/art. Real-camera accuracy and physical mobile-device camera behavior require separate testing. See documentation/references.md for algorithm and library sources.
