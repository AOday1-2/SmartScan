import streamlit as st

def render():
    st.subheader("About SmartScan")
    st.write("SmartScan transforms document photos into clear, flat scans and multi-page PDFs using classical computer vision.")
    st.markdown("""
**Pipeline:** RGB → grayscale → Gaussian blur → Canny → morphological masks → candidate quadrilaterals → homography → enhancement → export.

Detection runs on a reduced-size image; perspective correction uses the original resolution. The detector's score is heuristic, not a calibrated probability.

**Libraries:** Python, OpenCV, NumPy, Streamlit, Pillow, ReportLab, pypdf and optional Tesseract.

**Limitations:** Folded or curved paper cannot be flattened accurately with one homography. Strong glare, occluded corners and similar rectangular objects can confuse detection. OCR accuracy depends on the image and installed languages. Pages are kept in session memory, not a permanent document database.
""")
