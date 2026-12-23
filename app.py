"""SmartScan — streamlined, local document scanner."""
import streamlit as st
from ui.common import ROOT_CSS,DARK_CSS,PREFERENCES
from scanner.library import load_preferences
from ui import scanner_page,scans_page,settings_page,about_page

st.set_page_config(page_title="SmartScan",page_icon=":material/document_scanner:",layout="wide",initial_sidebar_state="collapsed")
if "pages" not in st.session_state: st.session_state.pages=[]
if "step" not in st.session_state: st.session_state.step="capture"
if "prefs" not in st.session_state:
    try: st.session_state.prefs={**PREFERENCES,**load_preferences()}
    except Exception: st.session_state.prefs=PREFERENCES.copy()
dark=st.session_state.prefs.get("appearance")=="Dark"
st.markdown(ROOT_CSS+(DARK_CSS if dark else ""),unsafe_allow_html=True)
if "next_nav" in st.session_state: st.session_state.nav=st.session_state.pop("next_nav")
st.markdown('<div class="brand"><span class="brand-icon" aria-hidden="true">▤</span> SmartScan</div>',unsafe_allow_html=True)
with st.container(key="main_nav"):
    nav=st.radio("Navigation",["Scanner","My Documents","Settings"],format_func=lambda x:{"Scanner":"▣  Scanner","My Documents":"▤  My Documents","Settings":"⚙  Settings"}[x],horizontal=True,label_visibility="collapsed",key="nav",width="stretch")
if st.session_state.get("notice"): st.toast(st.session_state.pop("notice"))
if nav=="Scanner": scanner_page.render()
elif nav=="My Documents": scans_page.render()
else: settings_page.render()
st.caption("SmartScan · Local document scanner")
if st.button("About SmartScan",type="tertiary"): about_page.render()
