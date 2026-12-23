"""Guided scanner: capture, crop, enhance, review and save."""
import base64
from pathlib import Path
from datetime import datetime
import numpy as np
import cv2
import streamlit as st
from scanner.quality import decode_original,suggest,full_coordinates,small,enhance_full
from scanner.perspective import four_point_transform
from scanner.session import new_page,preview_uri,current,update_page,reorder,page_image,rotate_editor
from scanner.library import save_document
from ui.components import crop_editor,camera_editor,page_strip,filter_strip
from ui.common import FILTERS,FILTER_LABELS,IMAGE_TYPES,settings_for,notify,error,invalidate,go
from ui import export_dialog

ROOT=Path(__file__).resolve().parents[1]

@st.cache_data(max_entries=5,show_spinner=False)
def editor_preview(raw,rotation):
    im=np.ascontiguousarray(np.rot90(decode_original(raw),-rotation//90))
    return preview_uri(im,1800)

@st.cache_data(max_entries=8,show_spinner=False)
def enhancement_preview(raw,rotation,points,settings):
    image=small(np.ascontiguousarray(np.rot90(decode_original(raw),-rotation//90)),1000)
    flat=four_point_transform(image,full_coordinates(points,image.shape))
    flat=np.ascontiguousarray(np.rot90(flat,-settings.get("rotation",0)//90))
    out=enhance_full(flat,**settings)
    icons=[]
    for label,mode in FILTERS.items():
        sample=small(flat,240)
        s=dict(settings,mode=mode)
        if label=="Original": s.update(brightness=0,contrast=1.,sharpness=0,noise=0)
        icons.append(dict(label=label,image=preview_uri(enhance_full(sample,**s),180)))
    return preview_uri(flat,1000),preview_uri(out,1000),icons

def consume(value,slot):
    if not isinstance(value,dict) or not value.get("token"):return False
    events=st.session_state.setdefault("component_events",{})
    if events.get(slot)==value["token"]:return False
    events[slot]=value["token"];return True

def reset_draft():
    st.session_state.pages=[]
    for k in ("active","editing_id","draft_name","draft_name_input","source"):st.session_state.pop(k,None)
    st.session_state.step="capture"
    st.session_state.upload_revision=st.session_state.get("upload_revision",0)+1
    invalidate()

def add_files(files):
    pages=st.session_state.pages
    progress=st.progress(0,text="Preparing your pages…"); count=0
    for i,(name,raw) in enumerate(files):
        try:
            p=new_page(raw,name);p["settings"]=settings_for(st.session_state.prefs["filter"])
            pages.append(p);st.session_state.active=p["id"];count+=1
        except Exception as exc:
            error(f"Couldn't add {name}. Try a clear JPG or PNG image.",exc)
        progress.progress((i+1)/len(files),text=f"Preparing page {i+1} of {len(files)}")
    progress.empty();invalidate()
    if count:
        notify(f"Added {count} page{'s' if count!=1 else ''}.")
        st.session_state.step="crop"
        st.session_state.upload_revision=st.session_state.get("upload_revision",0)+1
    return count

def active_page():
    pages=st.session_state.pages
    return next((p for p in pages if p["id"]==st.session_state.get("active")),pages[0]) if pages else None

def step(name):
    st.session_state.step=name;st.rerun()

def batch(pages):
    progress=st.progress(0,text="Processing your document…");bad=[]
    for i,p in enumerate(pages):
        try:update_page(p)
        except Exception as exc:
            bad.append(i+1);error(f"Page {i+1} could not be processed. Check its crop and try again.",exc)
            st.session_state.active=p["id"]
        progress.progress((i+1)/len(pages),text=f"Processing page {i+1} of {len(pages)}")
    progress.empty();invalidate()
    return not bad

def capture():
    pages=st.session_state.pages
    st.header("Add pages" if pages else "Scan a document")
    if not pages: st.caption("Capture a photo or upload images to create your document.")
    a,b=st.columns(2)
    if a.button(":material/photo_camera: Scan Document",type="primary",width="stretch"): st.session_state.source="camera"
    if b.button(":material/upload_file: Upload Images",width="stretch"): st.session_state.source="upload"
    source=st.session_state.get("source","upload")
    with st.container(border=True):
        if source=="camera":
            val=camera_editor("capture_camera")
            if consume(val,"capture_camera") and val.get("action")=="capture":
                try:
                    data=base64.b64decode(val["data"].split(",",1)[1],validate=True)
                    if add_files([(val.get("name","camera.jpg"),data)]):st.rerun()
                except Exception as exc:error("Photo could not be added. Retake it or upload an image.",exc)
            with st.expander("Camera not working?"):
                photo=st.camera_input("Take a photo",key="compat_camera")
                if photo and st.button("Use photo"):
                    if add_files([(photo.name,photo.getvalue())]):st.rerun()
        else:
            files=st.file_uploader("Upload images",type=IMAGE_TYPES,accept_multiple_files=True,key="uploads_"+str(st.session_state.get("upload_revision",0)))
            if files and st.button("Add images",type="primary",width="stretch"):
                if add_files([(f.name,f.getvalue()) for f in files]):st.rerun()
    with st.expander("Try sample images"):
        samples=sorted((ROOT/"assets/sample_images").glob("*.jpg"))
        chosen=st.multiselect("Sample images",[p.name for p in samples],default=[samples[0].name] if samples else [])
        if st.button("Add samples",disabled=not chosen):
            if add_files([(name,(ROOT/"assets/sample_images"/name).read_bytes()) for name in chosen]):st.rerun()
    if pages and st.button("Back to editing",width="stretch"):step("crop")
    if not pages:
        st.caption("Your images stay on the computer running SmartScan.")

def strip(p,allow_add=True):
    pages=st.session_state.pages
    value=page_strip([dict(id=x["id"],name=x["name"],thumb=x["output_preview"] if current(x) else x["thumb"]) for x in pages],p["id"],"workspace_strip")
    if consume(value,"workspace_strip"):
        if value.get("action")=="select" and any(x["id"]==value.get("id") for x in pages):st.session_state.active=value["id"];st.rerun()
        if value.get("action")=="order":
            try:reorder(pages,value["ids"]);invalidate();st.rerun()
            except ValueError: st.warning("Couldn't reorder pages. Try again.")
    i=pages.index(p)
    with st.expander("Page order & actions"):
        a,b,c=st.columns(3)
        if a.button("Move left",disabled=i==0,width="stretch"):pages[i-1],pages[i]=pages[i],pages[i-1];invalidate();st.rerun()
        if b.button("Move right",disabled=i==len(pages)-1,width="stretch"):pages[i+1],pages[i]=pages[i],pages[i+1];invalidate();st.rerun()
        if c.button("Add page",width="stretch"):step("capture")
        replacement=st.file_uploader("Replace this page",type=IMAGE_TYPES,key="repl_"+p["id"])
        if replacement and st.button("Replace page"):
            try:
                new=new_page(replacement.getvalue(),replacement.name);new["settings"]=p["settings"].copy()
                pages[i]=new;st.session_state.active=new["id"];invalidate();step("crop")
            except Exception as exc:error("Couldn't replace this page. Choose a valid image.",exc)
        st.download_button("Download original",p["raw"],p["name"],on_click="ignore")
        if st.checkbox("Discard entire draft",key="discard_draft_"+p["id"]):
            if st.button("Discard draft",key="discard_now_"+p["id"]):reset_draft();st.rerun()
        if st.checkbox("Confirm remove this page",key="remove_"+p["id"]):
            if st.button("Delete page",key="delete_"+p["id"]):
                pages.pop(i);invalidate()
                if pages:
                    st.session_state.active=pages[min(i,len(pages)-1)]["id"];step("crop")
                else:
                    # Keep the saved document untouched until a new version is explicitly saved.
                    reset_draft();st.rerun()

def crop(p):
    st.header("Crop")
    pages=st.session_state.pages
    st.caption(f"Page {pages.index(p)+1} of {len(pages)} · Drag the corners to fit the paper.")
    if p["method"]=="none":st.warning("No document detected. Adjust the corners manually.")
    elif p["score"]<.6:st.info("Check the corners and adjust if needed.")
    if any("blurry" in w for w in p["metrics"]["warnings"]):st.warning("Your image appears blurry. Retake the photo for better results.")
    a,b,c=st.columns(3)
    if a.button(":material/rotate_right: Rotate",width="stretch"):
        rotate_editor(p);invalidate();st.rerun()
    if b.button(":material/auto_fix_high: Auto crop",width="stretch"):
        with st.spinner("Finding edges…"):
            try:
                p["points"],p["method"],p["score"]=suggest(page_image(p));p["initial"]=[q[:] for q in p["points"]];p["revision"]+=1
                invalidate();st.rerun()
            except Exception as exc:error("Couldn't detect the document. Adjust the corners manually.",exc)
    if c.button(":material/add: Add Page",width="stretch"):step("capture")
    slot="crop_"+p["id"]+"_"+str(p["revision"])
    val=crop_editor(editor_preview(p["raw"],p["view_rotation"]),p["points"],p["initial"],slot)
    if consume(val,slot) and val.get("action")=="crop":
        try:
            full_coordinates(val["points"],p["shape"])
            if p["points"]!=val["points"]:p["points"]=val["points"];invalidate();st.rerun()
        except Exception:
            st.warning("Keep the corners in a non-crossing shape.");p["revision"]+=1;st.rerun()
    strip(p)
    with st.container(key="actions"):
        a,b=st.columns([1,2])
        if a.button("Back",width="stretch"):step("capture")
        if b.button("Next: Enhance",type="primary",width="stretch"):step("enhance")

def enhance(p):
    st.header("Enhance")
    pages=st.session_state.pages
    st.caption(f"Page {pages.index(p)+1} of {len(pages)}")
    try:
        before,after,filters=enhancement_preview(p["raw"],p["view_rotation"],p["points"],p["settings"])
    except Exception as exc:
        error("Couldn't preview this crop. Go back and adjust the corners.",exc)
        if st.button("Back to crop"):step("crop")
        return
    col,reset=st.columns([3,1])
    compare=col.toggle("Before & after",key="compare_"+p["id"])
    if reset.button("Reset",width="stretch"):
        p["settings"]=settings_for("Auto Enhance");p["revision"]+=1;invalidate();st.rerun()
    with st.container(key="preview_card"):
        if compare:
            left,right=st.columns(2);left.image(before,caption="Before",width="stretch");right.image(after,caption="After",width="stretch")
        else: st.image(after,width="stretch")
    selected=FILTER_LABELS[p["settings"]["mode"]]
    slot="filter_"+p["id"]
    val=filter_strip(filters,selected,slot)
    if consume(val,slot) and val.get("action")=="filter" and val.get("label") in FILTERS:
        p["settings"].update(settings_for(val["label"]),rotation=p["settings"]["rotation"]);p["revision"]+=1;invalidate();st.rerun()
    with st.expander("Advanced Adjustments"):
        s=p["settings"]
        with st.form("adjust_"+p["id"]+"_"+str(p["revision"])):
            brightness=st.slider("Brightness",-80,80,s["brightness"])
            contrast=st.slider("Contrast",.5,2.,float(s["contrast"]),.05)
            sharpness=st.slider("Sharpness",0.,2.,float(s["sharpness"]),.05)
            noise=st.select_slider("Noise reduction",[0,1,2,3],value=s["noise"],format_func=lambda n:["Off","Light","Medium","Strong"][n])
            orient=st.checkbox("Automatically orient text",value=s["auto_orientation"])
            rotation=st.selectbox("Output rotation",[0,90,180,270],index=[0,90,180,270].index(s["rotation"]),format_func=lambda n:f"{n}°")
            if st.form_submit_button("Apply adjustments"):
                s.update(brightness=brightness,contrast=contrast,sharpness=sharpness,noise=noise,auto_orientation=orient,rotation=rotation);invalidate();st.rerun()
    strip(p)
    with st.container(key="actions"):
        a,b=st.columns([1,2])
        if a.button("Back",width="stretch"):step("crop")
        if b.button("Next: Review",type="primary",width="stretch"):
            if batch(pages):step("review")
            else:step("crop")

def review(p):
    pages=st.session_state.pages
    st.header("Review document")
    if not all(current(x) for x in pages):
        st.info("Some pages need processing before saving.")
        if st.button("Process pages",type="primary"):
            if batch(pages):st.rerun()
            else:step("crop")
        return
    st.caption(f"{len(pages)} page{'s' if len(pages)!=1 else ''} · Ready to save")
    with st.container(key="preview_card"):st.image(p["output_preview"],width="stretch")
    strip(p)
    name=st.text_input("Document name",value=st.session_state.get("draft_name","Scan "+datetime.now().strftime("%Y-%m-%d %H%M")),max_chars=120,key="draft_name_input")
    st.session_state.draft_name=name
    export_dialog.ocr_panel(p)
    with st.container(key="actions"):
        a,b,c=st.columns([1,1,2])
        if a.button("Back",width="stretch"):step("enhance")
        if b.button("Export",width="stretch"):export_dialog.render(pages,name)
        if c.button(":material/save: Save",type="primary",width="stretch",disabled=not name.strip()):
            try:
                doc_id=save_document(name,pages,st.session_state.get("editing_id"))
                reset_draft();st.session_state.open_doc=doc_id;notify("Document saved.");go("My Documents")
            except Exception as exc:error("Couldn't save your document. Check disk space and try again.",exc)
    with st.expander("Discard draft"):
        if st.checkbox("Discard unsaved changes"):
            if st.button("Discard"):reset_draft();st.rerun()

def render():
    p=active_page()
    phase=st.session_state.step
    stages=["capture","crop","enhance","review"]
    if phase=="capture" or p is None: capture();return
    st.progress((stages.index(phase)+1)/4,text={"crop":"2 of 4 · Crop","enhance":"3 of 4 · Enhance","review":"4 of 4 · Review & save"}[phase])
    st.session_state.active=p["id"]
    if phase=="crop":crop(p)
    elif phase=="enhance":enhance(p)
    else:review(p)
