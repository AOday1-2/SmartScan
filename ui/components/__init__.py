"""Bundled Streamlit iframe component, no Node build or external CDN required."""
from pathlib import Path
import streamlit.components.v1 as components

_component=components.declare_component("smartscan_editor",path=str(Path(__file__).parent/"frontend"))

def crop_editor(image,points,initial,key):
    return _component(mode="crop",image=image,points=points,initial=initial,key=key,default=None)
def camera_editor(key):
    return _component(mode="camera",key=key,default=None)
def page_strip(pages,selected,key):
    return _component(mode="pages",pages=pages,selected=selected,key=key,default=None)
