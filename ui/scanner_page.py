import time
from pathlib import Path
import cv2
import numpy as np
import streamlit as st
from scanner.contour_detection import draw_document_contour,order_points
from scanner.pipeline import rectify
from scanner.enhancement import enhance_document
from scanner.ocr import extract_text
from ui.common import decode,cached_analysis,digest,show,png,invalidate,language_selector

ROOT=Path(__file__).resolve().parents[1]
MODES=["Auto Enhance","Original Color","Enhanced Color","Original Grayscale","CLAHE","Adaptive Threshold","Shadow Removal"]

@st.cache_data(max_entries=8,show_spinner=False)
def finish(img,corners,aspect,rotation,mode,block,constant,clip,kernel):
    t=time.perf_counter()
    rect=rectify(img,corners,aspect,rotation)
    out=enhance_document(rect,mode,block,constant,clip,8,kernel)
    return rect,out,(time.perf_counter()-t)*1000

def render():
    lab=st.radio("Workspace",["Quick Scan","Computer Vision Lab"],horizontal=True)
    st.subheader("1. Capture a document")
    source=st.radio("Input",["Upload","Camera","Sample"],horizontal=True)
    raw=None
    if source=="Upload":
        f=st.file_uploader("Select a photo",type=["png","jpg","jpeg","webp"])
        if f: raw=f.getvalue()
    elif source=="Camera":
        f=st.camera_input("Take a photo")
        if f: raw=f.getvalue()
    else:
        files=sorted((ROOT/"assets/sample_images").glob("*.jpg"))
        if files:
            sample=st.selectbox("Sample document",files,format_func=lambda f:f.stem)
            raw=sample.read_bytes()
    if not raw:
        st.info("Upload a photo, use the camera or try a sample document."); return
    try: image=decode(raw)
    except Exception as e: st.error(f"Unable to load image: {e}"); return
    if min(image.shape[:2])<20: st.error("Image is too small."); return
    kernel,low,high,auto,area,eps=5,50,150,True,.03,.02
    with st.expander("Detection settings",expanded=lab=="Computer Vision Lab"):
        auto=st.checkbox("Automatic Canny thresholds",value=True)
        if not auto:
            low,high=st.slider("Canny threshold range",0,255,(50,150))
            if low==high: st.warning("Choose distinct thresholds."); return
        kernel=st.select_slider("Gaussian kernel",options=[3,5,7,9],value=5)
        area=st.slider("Minimum document area",.01,.5,.03,.01)
        eps=st.slider("Polygon approximation",.005,.05,.02,.005)
    try:
        with st.spinner("Detecting document…"):
            a=cached_analysis(image,kernel,low,high,auto,area,eps)
    except Exception as e: st.error(str(e)); return
    h,w=a.preview.shape[:2]
    st.subheader("2. Confirm document boundary")
    if a.detection.corners is not None:
        st.caption(f"Method: {a.detection.method} · geometric score {a.detection.score:.2f} (not probability)")
        if a.detection.score<.60: st.warning("Check the suggested corners carefully.")
    else: st.warning("Automatic detection failed. Adjust the four points manually.")
    manual=st.toggle("Adjust corners manually",value=a.detection.corners is None,key="manual_"+digest(image)[:16]+str(a.detection.corners is None))
    if a.detection.corners is None: manual=True
    default=a.detection.corners if a.detection.corners is not None else np.array([[w*.05,h*.05],[w*.95,h*.05],[w*.95,h*.95],[w*.05,h*.95]])
    corners=default.copy()
    if manual:
        st.caption("Touch-friendly corner controls: move each point by changing its horizontal/vertical percentage. Origin is the top-left.")
        signature=digest(image)[:12]+str((kernel,low,high,auto,area,eps))
        for i,name in enumerate(["Top left","Top right","Bottom right","Bottom left"]):
            with st.expander(f"{i+1} · {name}",expanded=i==0):
                x=st.slider("Horizontal %",0,100,int(np.clip(round(default[i,0]*100/(w-1)),0,100)),key=f"x{i}{signature}")
                y=st.slider("Vertical %",0,100,int(np.clip(round(default[i,1]*100/(h-1)),0,100)),key=f"y{i}{signature}")
                corners[i]=[x*(w-1)/100,y*(h-1)/100]
    show(draw_document_contour(a.preview,corners),"Review the boundary before saving")
    try: corners=order_points(corners)
    except ValueError as e: st.warning(str(e)); return
    if lab=="Computer Vision Lab":
        st.subheader("Processing stages")
        cols=st.columns(4)
        for col,img,name in zip(cols,[a.preview,a.gray,a.blur,a.edges],["Original","Grayscale","Gaussian blur","Canny"]):
            with col: show(img,name)
        st.caption(f"Detection resolution {w} × {h} · thresholds {a.thresholds[0]}/{a.thresholds[1]}")
    st.subheader("3. Enhance and save")
    aspect=st.selectbox("Document format",["Detected","A4 portrait","A4 landscape","Letter portrait"])
    rotation=st.selectbox("Rotate clockwise",[0,90,180,270],format_func=lambda n:f"{n}°")
    mode=st.selectbox("Enhancement",MODES)
    block,constant,clip,shadow=21,10,2.,31
    with st.expander("Enhancement settings"):
        if mode in ["Auto Enhance","Adaptive Threshold"]:
            block=st.select_slider("Threshold block size",options=[11,15,21,25,31,41,51],value=21)
            constant=st.slider("Threshold constant",0,30,10)
        if mode in ["Auto Enhance","CLAHE","Enhanced Color"]: clip=st.slider("CLAHE clip limit",1.,5.,2.,.5)
        if mode in ["Auto Enhance","Shadow Removal"]: shadow=st.select_slider("Shadow kernel",options=[11,21,31,41,51],value=31)
    full=corners*np.array([a.scale_x,a.scale_y],dtype=np.float32)
    full[:,0]=np.clip(full[:,0],0,image.shape[1]-1);full[:,1]=np.clip(full[:,1],0,image.shape[0]-1)
    try:
        with st.spinner("Correcting perspective…"): rect,out,ms=finish(image,full,aspect,rotation,mode,block,constant,clip,shadow)
    except Exception as e: st.error(f"Could not straighten document: {e}"); return
    c1,c2=st.columns(2)
    with c1: show(rect,"Perspective corrected")
    with c2: show(out,"Final scan")
    st.caption(f"{out.shape[1]} × {out.shape[0]} px · {a.milliseconds+ms:.1f} ms (computed pipeline time; excludes UI)")
    st.download_button("Download PNG",png(out),"SmartScan.png","image/png",width="stretch")
    page_hash=digest(out)
    already=any(p["id"]==page_hash for p in st.session_state.pages)
    if st.button("Add page to My Scans" if not already else "Already added",type="primary",disabled=already,width="stretch"):
        st.session_state.pages.append({"id":page_hash,"image":out.copy()})
        invalidate();st.rerun()
    with st.expander("Extract text (OCR)"):
        lang=language_selector("scan_lang")
        key=page_hash+str(lang)
        if lang and st.button("Recognize text",width="stretch"):
            try:
                with st.spinner("Recognizing text…"): st.session_state.ocr_result=(key,extract_text(out,lang))
            except Exception as e: st.error(str(e))
        result=st.session_state.get("ocr_result")
        if result and result[0]==key:
            st.text_area("Recognized text",value=result[1],height=200,key="text"+key)
            st.download_button("Download text",result[1],"SmartScan.txt","text/plain")
