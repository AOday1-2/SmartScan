"""Multi-page scanner workspace. Processing only on explicit request."""
import base64
from pathlib import Path
from PIL import UnidentifiedImageError
import numpy as np
import streamlit as st
from scanner.quality import decode_original,suggest,DEFAULT_SETTINGS,MODES,full_coordinates
from scanner.session import new_page,preview_uri,current,update_page,reorder,output_array,page_image,rotate_editor
from scanner.pipeline import analyze
from scanner.ocr import extract_text
from ui.components import crop_editor,camera_editor,page_strip
from ui.common import show,invalidate,language_selector

ROOT=Path(__file__).resolve().parents[1]
@st.cache_data(max_entries=4,show_spinner=False)
def editor_preview(raw,rotation):
    return preview_uri(np.ascontiguousarray(np.rot90(decode_original(raw),-rotation//90)),1800)

def consume(value,slot):
    if not isinstance(value,dict) or not value.get("token"):return False
    last=st.session_state.setdefault("component_events",{})
    if last.get(slot)==value["token"]:return False
    last[slot]=value["token"];return True

def add_files(files):
    pages=st.session_state.pages; errors=[]; count=0
    progress=st.progress(0,text="Preparing pages…")
    for i,(name,raw) in enumerate(files):
        try:
            doc=new_page(raw,name);pages.append(doc);st.session_state.active=doc["id"];count+=1
        except UnidentifiedImageError: errors.append(f"{name}: Unsupported or unreadable image. Try JPEG, PNG, WebP, or HEIC with pillow-heif installed.")
        except Exception as e: errors.append(f"{name}: {e}")
        progress.progress((i+1)/max(1,len(files)),text=f"Prepared {i+1}/{len(files)}")
    progress.empty();invalidate()
    st.session_state.notice=f"Added {count} page(s)."
    st.session_state.import_errors=errors

def batch(pages):
    progress=st.progress(0,text="Processing pages…");fails=[]
    for i,p in enumerate(pages):
        try:update_page(p)
        except Exception as e:fails.append(f"{p['name']}: {e}")
        progress.progress((i+1)/max(1,len(pages)),text=f"Processed {i+1}/{len(pages)}")
    progress.empty();invalidate()
    st.session_state.notice=f"{len(pages)-len(fails)} of {len(pages)} pages ready."
    st.session_state.import_errors=fails

def get_active():
    pages=st.session_state.pages
    if not pages:return None
    return next((p for p in pages if p["id"]==st.session_state.get("active")),pages[0])

def render():
    pages=st.session_state.pages
    st.subheader("Add documents")
    source=st.radio("Source",["Upload photos","Camera","Sample"],horizontal=True)
    if source=="Upload photos":
        files=st.file_uploader("Select one or more images",type=["jpg","jpeg","png","webp","heic","heif"],accept_multiple_files=True)
        if st.button("Add selected photos",disabled=not files,type="primary",width="stretch"):
            add_files([(f.name,f.getvalue()) for f in files]);st.rerun()
    elif source=="Camera":
        val=camera_editor("capture_camera")
        if consume(val,"capture_camera") and val.get("action")=="capture":
            try:
                data=val["data"].split(",",1)[1]
                add_files([(val.get("name","camera.jpg"),base64.b64decode(data,validate=True))]);st.rerun()
            except Exception as e:st.error(f"Capture not added: {e}")
        with st.expander("Camera upload fallback"):
            photo=st.camera_input("Take a single photo",key="compat_camera")
            if photo and st.button("Add fallback photo"):
                add_files([(photo.name,photo.getvalue())]);st.rerun()
    else:
        samples=sorted((ROOT/"assets/sample_images").glob("*.jpg"))
        names=st.multiselect("Sample documents",samples,format_func=lambda p:p.stem,default=samples[:1])
        if st.button("Add samples",disabled=not names,type="primary"):
            add_files([(p.name,p.read_bytes()) for p in names]);st.rerun()
    if st.session_state.get("notice"):st.success(st.session_state.pop("notice"))
    for e in st.session_state.pop("import_errors",[]):st.warning(e)
    if not pages:st.info("Add documents to start scanning.");return
    p=get_active();st.session_state.active=p["id"]
    st.subheader(f"Pages · {len(pages)}")
    value=page_strip([dict(id=x["id"],name=x["name"],thumb=x["thumb"]) for x in pages],p["id"],"workspace_strip")
    if consume(value,"workspace_strip"):
        if value.get("action")=="select" and any(x["id"]==value.get("id") for x in pages):st.session_state.active=value["id"];st.rerun()
        if value.get("action")=="order":
            try:reorder(pages,value["ids"]);invalidate();st.rerun()
            except ValueError as e:st.warning(str(e))
    # Accessible fallback and smooth previous/next navigation.
    i=pages.index(p); c1,c2,c3,c4=st.columns([1,1,1,1])
    if c1.button("Previous",disabled=i==0,width="stretch"):st.session_state.active=pages[i-1]["id"];st.rerun()
    if c2.button("Next",disabled=i==len(pages)-1,width="stretch"):st.session_state.active=pages[i+1]["id"];st.rerun()
    if c3.button("Move left",disabled=i==0,width="stretch"):pages[i-1],pages[i]=pages[i],pages[i-1];invalidate();st.rerun()
    if c4.button("Move right",disabled=i==len(pages)-1,width="stretch"):pages[i+1],pages[i]=pages[i],pages[i+1];invalidate();st.rerun()
    st.subheader(f"Page {i+1} · {p['name']}")
    st.caption(f"Original {p['shape'][1]} × {p['shape'][0]} px · {'Ready' if current(p) else 'Awaiting processing'}")
    for warning in p["metrics"]["warnings"]:st.warning(warning)
    with st.expander("Replace or remove page"):
        st.download_button("Download untouched original",p["raw"],p["name"],key="raw_"+p["id"])
        replacement=st.file_uploader("Replacement image",type=["jpg","jpeg","png","webp","heic","heif"],key="repl_"+p["id"])
        if st.button("Replace selected page",disabled=replacement is None,key="replace_"+p["id"]):
            try:
                new=new_page(replacement.getvalue(),replacement.name);new["selected"]=p["selected"];pages[i]=new;st.session_state.active=new["id"];invalidate();st.rerun()
            except Exception as e:st.error(str(e))
        if st.button("Delete selected page",key="delete_"+p["id"]):
            pages.pop(i);st.session_state.active=pages[min(i,len(pages)-1)]["id"] if pages else None;invalidate();st.rerun()
    st.subheader("Adjust document boundary")
    st.caption(f"{p['method']} · geometric score {p['score']:.2f} (not a probability). Drag any corner or edge.")
    if p["method"]=="none" or p["score"]<.6:st.warning("Automatic boundary may be unreliable; inspect and adjust the crop.")
    crop_actions=st.columns(2)
    if crop_actions[0].button("Rotate editor 90°",key="rotate_"+p["id"],width="stretch"):
        rotate_editor(p);invalidate();st.rerun()
    if crop_actions[1].button("Detect boundary again",key="redetect_"+p["id"],width="stretch"):
        with st.spinner("Detecting…"):
            p["points"],p["method"],p["score"]=suggest(page_image(p));p["initial"]=[q[:] for q in p["points"]];p["revision"]+=1
        invalidate();st.rerun()
    slot="crop_"+p["id"]+"_"+str(p["revision"])
    val=crop_editor(editor_preview(p["raw"],p["view_rotation"]),p["points"],p["initial"],slot)
    if consume(val,slot) and val.get("action")=="crop":
        try:
            full_coordinates(val["points"],p["shape"])
            if p["points"]!=val["points"]:
                p["points"]=val["points"];invalidate();st.rerun()
        except Exception as e:st.error(str(e))
    st.subheader("Enhancement")
    with st.form("settings_"+p["id"]+"_"+str(p["revision"])):
        s=p["settings"]
        mode=st.selectbox("Mode",MODES,index=MODES.index(s["mode"]))
        brightness=st.slider("Brightness",-80,80,s["brightness"])
        contrast=st.slider("Contrast",.5,2.,float(s["contrast"]),.05)
        sharpness=st.slider("Sharpness",0.,2.,float(s["sharpness"]),.05)
        noise=st.select_slider("Noise reduction",options=[0,1,2,3],value=s["noise"],format_func=lambda n:["Off","Light","Medium","Strong"][n])
        auto_orientation=st.checkbox("Automatically orient text (optional Tesseract)",value=s["auto_orientation"])
        rotation=st.selectbox("Output rotation",[0,90,180,270],index=[0,90,180,270].index(s["rotation"]),format_func=lambda n:f"{n}° clockwise")
        apply=st.form_submit_button("Apply settings & process page",type="primary",width="stretch")
        save=st.form_submit_button("Save settings for batch",width="stretch")
    if apply or save:
        p["settings"]=dict(mode=mode,brightness=brightness,contrast=contrast,sharpness=sharpness,noise=noise,auto_orientation=auto_orientation,rotation=rotation);invalidate()
        if apply:
            try:
                with st.spinner("Processing full-resolution document…"):update_page(p)
            except Exception as e:st.error(str(e))
        else:st.success("Saved settings for this page.")
    c1,c2,c3=st.columns(3)
    if c1.button("Reset enhancements",key="reset_"+p["id"],width="stretch"):
        p["settings"]=DEFAULT_SETTINGS.copy();p["revision"]+=1;invalidate();st.rerun()
    if c3.button("Original appearance",width="stretch"):
        p["settings"]=dict(DEFAULT_SETTINGS,mode="Original color",noise=0,sharpness=0,auto_orientation=False);p["revision"]+=1;invalidate();st.rerun()
    if c2.button("Process all pages",type="primary",width="stretch"):
        batch(pages);st.rerun()
    if p["error"]:st.error("Last processing error: "+p["error"])
    if current(p):
        st.subheader("Before and after")
        a,b=st.columns(2)
        a.image(p["flat_preview"],caption="Perspective corrected",width="stretch")
        b.image(p["output_preview"],caption="Enhanced scan",width="stretch")
        st.caption(f"Export resolution: {p['output_shape'][1]} × {p['output_shape'][0]} px · rotation {p['angle']}°")
        st.download_button("Download full-resolution PNG",p["output"],f"page_{i+1:03}.png","image/png",width="stretch")
        with st.expander("Extract text (OCR)"):
            lang=language_selector("ocr_"+p["id"])
            ocr_key=(p["id"],p["signature"],lang)
            if lang and st.button("Recognize text"):
                try:
                    with st.spinner("Recognizing…"):st.session_state.ocr_result=(ocr_key,extract_text(output_array(p),lang))
                except Exception as e:st.error(str(e))
            result=st.session_state.get("ocr_result")
            if result and result[0]==ocr_key:
                st.text_area("Recognized text",result[1],height=160)
                st.download_button("Download text",result[1],"scan.txt")
    else:st.info("Processing is required for the current crop and settings. Your original photo is retained.")
    with st.expander("Computer Vision Lab"):
        if st.button("Show algorithm stages",key="lab_"+p["id"]):
            a=analyze(page_image(p))
            for img,name in [(a.preview,"Original"),(a.gray,"Grayscale"),(a.blur,"Gaussian blur"),(a.edges,"Canny")]:show(img,name)
            st.caption(f"Detection preview: {a.preview.shape[1]} × {a.preview.shape[0]} · thresholds {a.thresholds}")
