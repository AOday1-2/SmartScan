"""Shared visual language and non-technical UI helpers."""
import logging
import streamlit as st
from scanner.ocr import languages
from scanner.quality import DEFAULT_SETTINGS

LOG=logging.getLogger("smartscan")
FILTERS={"Auto Enhance":"Automatic enhancement","Original":"Original color","Color":"Enhanced color",
         "Grayscale":"Grayscale","Black & White":"Black and white",
         "High Contrast":"High-contrast document","Shadow Removal":"Shadow removal"}
FILTER_LABELS={v:k for k,v in FILTERS.items()}
PREFERENCES={"filter":"Auto Enhance","page_size":"Auto","quality":"High","format":"PDF","auto_orientation":True,"appearance":"Light"}
IMAGE_TYPES=["jpg","jpeg","png","webp","heic","heif"]
ROOT_CSS="""
<style>
.block-container{max-width:1050px;padding-top:1.35rem;padding-bottom:6rem}
header[data-testid="stHeader"]{background:transparent}
.brand{display:flex;align-items:center;gap:10px;font-size:1.45rem;font-weight:750;letter-spacing:-.04em;margin:0}
.brand-icon{display:inline-grid;place-items:center;background:#087e78;color:white;width:36px;height:36px;border-radius:10px;font-size:21px}
.st-key-main_nav [role=radiogroup]{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;padding:5px;border-radius:12px;background:var(--ss-surface,#e9eff2)}
.st-key-main_nav [data-testid="stRadioOption"]{width:100%;display:flex!important;align-items:center!important;justify-content:center!important;min-height:44px;border-radius:8px;margin:0!important;font-weight:600}
.st-key-main_nav [data-testid="stRadioOption"]:has(input:checked){background:var(--ss-bg,#fff);box-shadow:0 1px 3px #0002}
.st-key-main_nav [role=radiogroup]{width:100%}
.st-key-main_nav [data-testid="stRadioOption"]>div{display:flex;align-items:center;justify-content:center}
.st-key-main_nav [data-testid="stRadioOption"]>div>div:not([data-testid="stMarkdownContainer"]){display:none}
.st-key-main_nav [data-testid="stRadioOption"]:focus-within{outline:2px solid #087e78;outline-offset:2px}
.st-key-main_nav [data-testid="stRadioOption"] p{margin:0;text-align:center;line-height:1.25}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{min-height:44px;border-radius:10px;font-weight:600}
[data-testid="stFileUploaderDropzone"]{border:1px dashed #91a8ae;border-radius:12px;padding:1.05rem}
[data-testid="stImage"] img{border-radius:8px;object-fit:contain}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:12px}
[data-testid="stHeadingWithActionElements"] h1{font-size:1.75rem;letter-spacing:-.04em}
[data-testid="stHeadingWithActionElements"] h2{font-size:1.35rem;letter-spacing:-.025em}
[data-testid="stHeadingWithActionElements"] h3{font-size:1.08rem}
.st-key-actions{position:fixed!important;bottom:0;left:50%;transform:translateX(-50%);width:min(calc(100% - 2rem),890px)!important;z-index:99;padding:.55rem 0;background:var(--ss-bg,#fff);border-top:1px solid rgba(128,128,128,.19)}
.st-key-step_line{padding:0}
.st-key-preview_card [data-testid="stImage"] img{max-height:420px}
.st-key-document_grid [data-testid="stImage"] img{height:150px;width:100%;object-fit:contain;background:var(--ss-surface,#edf2f3)}
@media(max-width:680px){
 .block-container{padding:1rem .8rem 11rem}
 .brand{font-size:1.3rem}
 .st-key-main_nav{position:fixed!important;bottom:0;left:0;right:0;z-index:1000;padding:6px 8px calc(6px + env(safe-area-inset-bottom));background:var(--ss-bg,#fff);box-shadow:0 -1px 10px #0002}
 .st-key-main_nav [role=radiogroup]{gap:2px}
 .st-key-main_nav [data-testid="stRadioOption"]{font-size:.78rem;white-space:normal;text-align:center;min-height:49px}
 .st-key-main_nav [data-testid="stRadioOption"] p{font-size:.81rem}
 .st-key-actions{bottom:70px;width:calc(100% - 1.6rem)!important}
 .st-key-actions button p{font-size:.82rem}
 .st-key-preview_card [data-testid="stImage"] img{max-height:340px}
 [data-testid="stHorizontalBlock"]{flex-wrap:wrap;gap:.45rem!important}
 [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:0!important;flex:1 1 42%!important;width:auto!important}
 .st-key-preview_card [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important}
 .st-key-document_grid [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important}
 .st-key-actions [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 0!important}
}
</style>
"""

DARK_CSS="""
<style>
:root{color-scheme:dark;--ss-bg:#121820;--ss-surface:#222c36}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#121820!important;color:#e7eef3!important}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp label,.stApp [data-testid="stCaptionContainer"],.stApp summary,.stApp [data-testid="stMarkdownContainer"]{color:#e7eef3}
.stApp [data-testid="stCaptionContainer"] p{color:#aab9c6}
.stApp input:not([type=radio]):not([type=checkbox]),.stApp textarea{background:#222c36!important;color:#f3f6f8!important;caret-color:#fff}
.stApp input::placeholder,.stApp textarea::placeholder{color:#aab9c6!important}
.stApp [data-baseweb="input"],.stApp [data-baseweb="select"]>div,.stApp [data-baseweb="base-input"],.stApp [data-testid="stFileUploaderDropzone"]{background:#222c36!important;color:#e7eef3!important;border-color:#495967!important}
.stApp [data-baseweb="select"] button{background:#222c36!important;color:#d5dfe5!important}
.stApp [data-baseweb="select"] svg,.stApp [data-baseweb="input"] svg,.stApp summary svg{color:#d5dfe5!important;fill:currentColor}
.stApp [data-testid="stFileUploaderDropzone"] *{color:#e7eef3}
.stApp [data-testid="stVerticalBlockBorderWrapper"],.stApp [data-testid="stExpander"] details{border-color:#42515e!important}
.stApp button[kind="secondary"],.stApp button[kind="tertiary"],.stApp button[data-testid="stBaseButton-secondary"],.stApp button[data-testid="stBaseButton-tertiary"]{background:#222c36!important;color:#edf4f8!important;border-color:#495967!important}
.stApp button[kind="primary"]{background:#087e78!important;color:#fff!important}
.stApp button:disabled{opacity:.48}
.stApp [data-testid="stToolbar"] button,.stApp [data-testid="stMainMenu"] button{color:#e7eef3!important}
div[data-baseweb="modal"]>div,div[data-baseweb="modal"] [role="dialog"],div[data-baseweb="popover"],div[data-baseweb="menu"],div[role="listbox"],div[role="menu"],[data-testid="stToast"]{background:#222c36!important;color:#e7eef3!important}
div[data-baseweb="modal"] p,div[data-baseweb="modal"] label,div[role="listbox"] li,div[role="menu"] li{color:#e7eef3!important}
div[role="option"]{color:#e7eef3!important;background:#222c36!important}
div[role="option"]:hover{background:#3b4e5b!important}
.stApp [data-testid="stAlert"] p{color:inherit!important}
</style>
"""

def show(img,caption=None):
    st.image(img,channels="BGR" if img.ndim==3 else "RGB",caption=caption,width="stretch")

def notify(message):
    st.session_state.notice=message

def error(message,exc=None):
    if exc is not None: LOG.exception(message,exc_info=exc)
    st.error(message)

def go(nav):
    st.session_state.next_nav=nav
    st.rerun()

def invalidate():
    st.session_state.pop("export_result",None)
    st.session_state.pop("ocr_result",None)

def settings_for(label):
    result=dict(DEFAULT_SETTINGS,mode=FILTERS[label],auto_orientation=st.session_state.prefs["auto_orientation"])
    if label=="Original": result.update(sharpness=0,noise=0)
    return result

def language_selector(key):
    labels={"eng":"English","chi_sim":"Simplified Chinese","chi_tra":"Traditional Chinese","ara":"Arabic"}
    try: available=languages()
    except Exception:
        st.info("Install local Tesseract to recognize text. See Settings for setup."); return None
    choices=[x for x in available if x not in ("osd","equ")]
    if not choices: st.info("Install an OCR language pack to continue."); return None
    selected=st.multiselect("Text languages",choices,default=["eng"] if "eng" in choices else choices[:1],format_func=lambda x:labels.get(x,x),key=key)
    return "+".join(selected) if selected else None

def size_label(n):
    return f"{n/1024/1024:.1f} MB" if n>=1024*1024 else f"{n/1024:.0f} KB"
