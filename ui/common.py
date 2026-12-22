import hashlib
import io
import cv2
import numpy as np
from PIL import Image, ImageOps
import streamlit as st
from scanner.pipeline import analyze
from scanner.ocr import languages

ROOT_CSS = """
<style>
.block-container {max-width:1100px; padding-top:2rem; padding-bottom:3rem;}
.brand {font-size:2.35rem;font-weight:800;letter-spacing:-.07em;color:#087F73;margin:0;}
.brand-sub {color:#506673;font-size:.95rem;margin:0 0 1rem;}
[data-testid="stMetric"] {background:#fff;border:1px solid #dce6eb;border-radius:14px;padding:12px;}
.stButton button,.stDownloadButton button {min-height:44px;border-radius:12px;}
[data-testid="stFileUploaderDropzone"] {border:1px dashed #8ca8ac;border-radius:14px;}
[data-testid="stImage"] img {border-radius:8px;}
@media(max-width:680px) {
 .block-container {padding:1rem .85rem 3rem;}
 .brand {font-size:1.85rem;}
 [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important;gap:.5rem!important;}
 [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width: min(100%, 250px)!important;flex: 1 1 100%!important;}
 [data-testid="stRadio"] label {min-height:42px;}
}
</style>
"""

@st.cache_data(max_entries=8,show_spinner=False)
def decode(raw):
    with Image.open(io.BytesIO(raw)) as im:
        if im.width*im.height>40_000_000: raise ValueError("Image exceeds 40 megapixels.")
        rgb=np.array(ImageOps.exif_transpose(im).convert("RGB"))
    return cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)

@st.cache_data(max_entries=8,show_spinner=False)
def cached_analysis(image,kernel,lower,upper,auto,min_area,eps):
    return analyze(image,kernel,lower,upper,auto,min_area,eps)

def digest(img):
    return hashlib.sha256(str(img.shape).encode()+img.tobytes()).hexdigest()

def show(img,caption=None):
    st.image(img,channels="BGR" if img.ndim==3 else "RGB",caption=caption,width="stretch")

def png(img):
    success,encoded=cv2.imencode(".png",img)
    if not success: raise ValueError("Cannot encode image.")
    return encoded.tobytes()

def invalidate():
    st.session_state.pop("pdf_bytes",None)
    st.session_state.pop("zip_bytes",None)

def language_selector(key):
    label={"eng":"English","chi_sim":"Simplified Chinese","chi_tra":"Traditional Chinese","ara":"Arabic"}
    try: available=languages()
    except Exception as e:
        st.info(str(e)); return None
    choices=[x for x in available if x not in ("osd","equ")]
    if not choices: st.info("No OCR language packs installed."); return None
    selected=st.multiselect("OCR languages",choices,default=["eng"] if "eng" in choices else choices[:1],format_func=lambda x:label.get(x,x),key=key)
    return "+".join(selected) if selected else None
