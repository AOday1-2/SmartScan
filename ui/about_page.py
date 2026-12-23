from pathlib import Path
import streamlit as st

@st.dialog("About SmartScan")
def render():
    st.write("**SmartScan 4.0**")
    st.caption("Capture, edit and save documents with local computer vision.")
    st.write("Built with Python, Streamlit, OpenCV, NumPy and ReportLab. OCR uses optional local Tesseract.")
    st.write("Original photos and edited scans are stored on the machine running SmartScan. This is a single-user application, not a shared cloud service.")
    refs=Path(__file__).resolve().parents[1]/"documentation/references.md"
    st.download_button("Academic references",refs.read_bytes(),"references.md","text/markdown")
