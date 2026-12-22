"""Select pages and export in current session order."""
import streamlit as st
from scanner.session import current,output_array,signature
from scanner.exports import export_pdf,export_zip
from scanner.ocr import searchable_pdf
from ui.common import invalidate,language_selector

def render():
    pages=st.session_state.pages
    st.subheader("My Scans")
    if not pages:st.info("Add documents in Scan first.");return
    st.caption("Page order comes from the scanner workspace. Select processed pages for export.")
    for i,p in enumerate(pages):
        with st.container(border=True):
            l,r=st.columns([1,2])
            l.image(p["output_preview"] if current(p) else p["thumb"],width="stretch")
            r.write(f"**Page {i+1} · {p['name']}**")
            r.caption("Ready" if current(p) else "Needs processing")
            checked=r.checkbox("Include in export",value=p["selected"],key="include_"+p["id"])
            if checked!=p["selected"]:p["selected"]=checked;invalidate()
            if current(p):r.download_button("Download PNG",p["output"],f"page_{i+1:03}.png","image/png",key="download_"+p["id"])
    chosen=[p for p in pages if p["selected"]]
    ready=[p for p in chosen if current(p)]
    st.subheader("Export")
    if not chosen:st.info("Select at least one page.")
    if len(ready)!=len(chosen):st.warning("Some selected pages are not processed. Return to Scan and process all pages, or deselect them.")
    kind=st.radio("PDF type",["Image PDF","Searchable PDF"],horizontal=True)
    paper=st.selectbox("Page size",["A4","Letter","Original dimensions"],disabled=kind=="Searchable PDF")
    quality=st.radio("Image quality",["High quality","Compressed"],horizontal=True,disabled=kind=="Searchable PDF")
    lang=None
    if kind=="Searchable PDF":
        st.caption("Tesseract creates a text layer at native image dimensions (300 DPI). Image-PDF paper and compression settings do not apply.")
        lang=language_selector("export_lang")
    sig=(kind,paper,quality,lang,tuple((p["id"],signature(p)) for p in ready))
    allowed=bool(ready) and len(ready)==len(chosen)
    if st.button("Generate PDF",type="primary",disabled=not allowed or (kind=="Searchable PDF" and not lang),width="stretch"):
        try:
            with st.spinner("Building PDF…"):
                arrays=[output_array(p) for p in ready]
                data=searchable_pdf(arrays,lang) if kind=="Searchable PDF" else export_pdf(arrays,paper,quality)
                st.session_state.pdf_bytes=(sig,data)
        except Exception as e:st.error(str(e))
    saved=st.session_state.get("pdf_bytes")
    if allowed and saved and saved[0]==sig:st.download_button("Download PDF",saved[1],"SmartScan.pdf","application/pdf",width="stretch")
    zs=tuple((p["id"],signature(p)) for p in ready)
    if st.button("Prepare PNG ZIP",disabled=not allowed,width="stretch"):
        with st.spinner("Preparing images…"):st.session_state.zip_bytes=(zs,export_zip([p["output"] for p in ready]))
    savedzip=st.session_state.get("zip_bytes")
    if allowed and savedzip and savedzip[0]==zs:st.download_button("Download all images ZIP",savedzip[1],"SmartScan_images.zip","application/zip",width="stretch")
    with st.expander("Clear session"):
        confirm=st.checkbox("Delete all original and processed pages")
        if st.button("Clear all",disabled=not confirm):
            pages.clear();st.session_state.active=None;invalidate();st.rerun()
