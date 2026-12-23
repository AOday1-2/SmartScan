"""Compact export workflow, including optional searchable PDFs."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import re
import streamlit as st
from PIL import Image
from scanner.session import output_array,current,signature
from scanner.exports import export_pdf,export_zip
from scanner.pdf_export import prepare_image
from scanner.ocr import searchable_pdf,extract_text
from ui.common import language_selector,error,size_label

def make_export(pages,fmt,paper,quality,lang=None,margin=12):
    if not pages or not all(current(p) for p in pages): raise ValueError("Pages are not ready.")
    images=[output_array(p) for p in pages]
    if fmt=="PDF":
        if lang: return searchable_pdf(images,lang),"pdf","application/pdf"
        return export_pdf(images,"Original dimensions" if paper=="Auto" else paper,
                          "High quality" if quality=="High" else quality,margin=margin),"pdf","application/pdf"
    if fmt=="ZIP": return export_zip([p["output"] for p in pages]),"zip","application/zip"
    blobs=[]
    for image in images:
        out=BytesIO(); im=prepare_image(image)
        if quality=="Compressed": im.thumbnail((1600,1600),Image.Resampling.LANCZOS)
        if fmt=="JPG": im.convert("RGB").save(out,"JPEG",quality={"High":98,"Standard":90,"Compressed":75}[quality],subsampling=0 if quality=="High" else 2)
        else: im.save(out,"PNG",optimize=quality!="High")
        blobs.append(out.getvalue())
    ext=fmt.lower()
    if len(blobs)==1: return blobs[0],ext,"image/jpeg" if fmt=="JPG" else "image/png"
    buf=BytesIO()
    with ZipFile(buf,"w",ZIP_DEFLATED) as z:
        for i,blob in enumerate(blobs,1): z.writestr(f"page_{i:03}.{ext}",blob)
    return buf.getvalue(),"zip","application/zip"

@st.dialog("Export document",width="small")
def render(pages,name):
    prefs=st.session_state.prefs
    name=st.text_input("Document name",value=name,max_chars=120,key="export_name")
    formats=["PDF","JPG","PNG","ZIP"];sizes=["Auto","A4","Letter"];qualities=["High","Standard","Compressed"]
    fmt=st.selectbox("File format",formats,index=formats.index(prefs["format"]))
    a,b=st.columns(2)
    paper=a.selectbox("Page size",sizes,index=sizes.index(prefs["page_size"]),disabled=fmt!="PDF")
    quality=b.selectbox("Quality",qualities,index=qualities.index(prefs["quality"]),disabled=fmt=="ZIP")
    lang=None; searchable=False; margin=12
    with st.expander("Advanced Export Settings"):
        chosen=st.multiselect("Pages to export",list(range(len(pages))),default=list(range(len(pages))),format_func=lambda i:f"Page {i+1}")
        if fmt=="PDF":
            searchable=st.checkbox("Searchable PDF (OCR)")
            if searchable:
                lang=language_selector("export_languages")
                st.caption("Searchable PDF uses original dimensions; page size and quality are ignored.")
            elif paper!="Auto": margin=st.slider("Page margin (pt)",0,36,12)
        elif fmt=="ZIP": st.caption("ZIP contains full-resolution PNG pages.")
    pages=[p for i,p in enumerate(pages) if i in chosen]
    if fmt in ("JPG","PNG") and len(pages)>1: st.caption("Multiple images are downloaded together as a ZIP, in page order.")
    if fmt=="PNG" and quality=="Standard": st.caption("PNG stays lossless at original resolution.")
    if fmt=="PDF" and quality=="Standard" and not searchable: st.caption("Standard uses high-quality JPEG at original resolution; High preserves pixels losslessly.")
    sig=(name,fmt,paper,quality,lang,margin,tuple((p["id"],signature(p)) for p in pages))
    if st.button("Prepare download",type="primary",width="stretch",disabled=not name.strip() or not pages or (searchable and not lang)):
        try:
            with st.spinner("Preparing your document…"):
                data,ext,mime=make_export(pages,fmt,paper,quality,lang,margin)
                base=re.sub(r'[\\/:*?"<>|]+','_',name.strip()).strip(". ") or "SmartScan"
                st.session_state.export_result=(sig,data,base+"."+ext,mime)
        except Exception as exc: error("Could not export. Check the pages and try again.",exc)
    result=st.session_state.get("export_result")
    if result and result[0]==sig:
        st.success("Your document is ready.")
        st.download_button(f"Download · {size_label(len(result[1]))}",result[1],result[2],result[3],type="primary",width="stretch",on_click="ignore")

def ocr_panel(page):
    with st.expander("Extract text (OCR)"):
        lang=language_selector("ocr_"+page["id"])
        sig=(page["id"],signature(page),lang)
        if lang and st.button("Recognize text",key="recognize_"+page["id"]):
            try:
                with st.spinner("Recognizing text…"): st.session_state.ocr_result=(sig,extract_text(output_array(page),lang))
            except Exception as exc: error("Text recognition failed. Check the installed language pack and try again.",exc)
        result=st.session_state.get("ocr_result")
        if result and result[0]==sig:
            st.text_area("Recognized text",result[1],height=160,key="ocr_text_"+page["id"]+str(hash(sig)))
            st.download_button("Download text",result[1],"scan.txt",on_click="ignore")
