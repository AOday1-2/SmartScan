"""SmartScan 2.0 — responsive Streamlit application."""
import streamlit as st
from ui.common import ROOT_CSS
from ui import scanner_page,scans_page,experiment_page,about_page

st.set_page_config(page_title="SmartScan 2.0",page_icon="📄",layout="wide",initial_sidebar_state="collapsed")
st.markdown(ROOT_CSS,unsafe_allow_html=True)
if "pages" not in st.session_state: st.session_state.pages=[]
st.markdown('<div class="brand">SmartScan<span style="color:#506673;font-size:.6em;letter-spacing:0"> 2.0</span></div><div class="brand-sub">Capture, straighten and digitize documents.</div>',unsafe_allow_html=True)
page=st.radio("Navigation",["Scan","My Scans","Experiments","About"],horizontal=True,label_visibility="collapsed")
st.divider()
if page=="Scan": scanner_page.render()
elif page=="My Scans": scans_page.render()
elif page=="Experiments": experiment_page.render()
else: about_page.render()
