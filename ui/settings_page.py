import streamlit as st
from ui.common import FILTERS,notify,error
from scanner.library import database_path,save_preferences

def render():
    st.header("Settings")
    p=st.session_state.prefs
    with st.form("preferences"):
        st.subheader("Appearance")
        appearance=st.radio("Theme",["Light","Dark"],index=["Light","Dark"].index(p["appearance"]),horizontal=True)
        st.subheader("Scanning")
        default=st.selectbox("Default filter",list(FILTERS),index=list(FILTERS).index(p["filter"]))
        orient=st.checkbox("Automatically orient text",value=p["auto_orientation"],help="Uses local Tesseract when installed.")
        st.subheader("Export defaults")
        formats=["PDF","JPG","PNG","ZIP"]
        sizes=["Auto","A4","Letter"]
        qualities=["High","Standard","Compressed"]
        fmt=st.selectbox("File format",formats,index=formats.index(p["format"]))
        size=st.selectbox("Page size",sizes,index=sizes.index(p["page_size"]))
        quality=st.selectbox("Quality",qualities,index=qualities.index(p["quality"]))
        if st.form_submit_button("Save preferences",type="primary",width="stretch"):
            values=dict(filter=default,auto_orientation=orient,format=fmt,page_size=size,quality=quality,appearance=appearance)
            try:
                save_preferences(values);st.session_state.prefs=values;notify("Preferences saved.");st.rerun()
            except Exception as exc: error("Could not save preferences. Check storage permissions.",exc)
    with st.expander("Storage & OCR"):
        st.write("Documents are saved locally on the computer running SmartScan.")
        st.code(str(database_path()))
        st.caption("For searchable PDFs and text extraction, install Tesseract and the language packs you need. See the README for setup.")
