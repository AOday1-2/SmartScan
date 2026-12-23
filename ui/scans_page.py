"""Saved documents: search, preview, edit, rename, combine and export."""
import streamlit as st
from datetime import datetime
from copy import deepcopy
import uuid
from scanner.library import list_documents,load_document,rename_document,delete_document,save_document
from ui.common import go,error,notify,size_label,invalidate
from ui.scanner_page import reset_draft
from ui import export_dialog

def open_doc(doc_id):
    st.session_state.open_doc=doc_id;st.rerun()

def detail(doc_id):
    try:doc,pages=load_document(doc_id)
    except Exception as exc:error("This document could not be opened.",exc);st.session_state.pop("open_doc",None);return
    if st.button("← All documents",type="tertiary"):st.session_state.pop("open_doc",None);st.rerun()
    st.header(doc["name"])
    st.caption(f"{doc['page_count']} pages · {size_label(doc['size'])} stored · {doc['created'][:10]}")
    idx=st.selectbox("Page",range(len(pages)),format_func=lambda i:f"{i+1} of {len(pages)}",key="saved_preview_"+doc_id)
    with st.container(key="preview_card"):st.image(pages[idx]["output_preview"],width="stretch")
    a,b=st.columns(2)
    if a.button(":material/edit: Edit pages",width="stretch",disabled=bool(st.session_state.pages)):
        reset_draft();st.session_state.pages=pages;st.session_state.active=pages[idx]["id"]
        st.session_state.editing_id=doc_id;st.session_state.draft_name=doc["name"];st.session_state.step="crop";go("Scanner")
    if b.button(":material/download: Export",type="primary",width="stretch"):export_dialog.render(pages,doc["name"])
    if st.session_state.pages:st.caption("Finish or discard your current scanner draft before editing another document.")
    with st.expander("Rename or delete"):
        with st.form("rename_"+doc_id):
            name=st.text_input("Name",doc["name"],max_chars=120)
            if st.form_submit_button("Rename"):
                try:rename_document(doc_id,name);notify("Document renamed.");st.rerun()
                except Exception as exc:error("Enter a valid document name.",exc)
        if st.checkbox("Permanently delete this document",key="confirm_"+doc_id):
            if st.button("Delete document"):
                try:delete_document(doc_id);st.session_state.pop("open_doc",None);invalidate();notify("Document deleted.");st.rerun()
                except Exception as exc:error("Couldn't delete the document. Try again.",exc)
    export_dialog.ocr_panel(pages[idx])

def render():
    if st.session_state.get("open_doc"):
        detail(st.session_state.open_doc);return
    st.header("My Documents")
    try: docs=list_documents()
    except Exception as exc:error("Couldn't open local storage. Check permissions.",exc);return
    if not docs:
        with st.container(border=True):
            st.subheader("No documents yet")
            st.write("Your saved scans will appear here.")
            if st.button("Scan Document",type="primary",width="stretch"):go("Scanner")
        return
    query=st.text_input("Search documents",placeholder="Search by name",label_visibility="collapsed")
    a,b=st.columns(2)
    sort=a.selectbox("Sort by",["Recently updated","Newest created","Name A–Z","File size"])
    view=b.radio("View",["Grid","List"],horizontal=True)
    shown=[d for d in docs if query.casefold() in d["name"].casefold()]
    if sort=="Newest created":shown.sort(key=lambda d:d["created"],reverse=True)
    elif sort=="Name A–Z":shown.sort(key=lambda d:d["name"].casefold())
    elif sort=="File size":shown.sort(key=lambda d:d["size"],reverse=True)
    if not shown:st.info("No documents match your search.")
    def card(d):
        with st.container(border=True):
            st.image(d["thumbnail"],width="stretch")
            st.markdown("**"+d["name"].replace("*","\\*")+"**")
            st.caption(f"{d['created'][:10]} · {d['page_count']} pages · {size_label(d['size'])} stored")
            if st.button("Open",key="open_"+d["id"],width="stretch"):open_doc(d["id"])
    if view=="Grid":
        with st.container(key="document_grid"):
            for i in range(0,len(shown),3):
                for col,d in zip(st.columns(3),shown[i:i+3]):
                    with col:card(d)
    else:
        for d in shown:
            with st.container(border=True):
                a,b,c=st.columns([1,3,1]);a.image(d["thumbnail"],width="stretch")
                b.write(d["name"]);b.caption(f"{d['created'][:10]} · {d['page_count']} pages · {size_label(d['size'])} stored")
                if c.button("Open",key="list_"+d["id"],width="stretch"):open_doc(d["id"])
    with st.expander("Combine documents"):
        items={d["id"]:d for d in docs}
        chosen=st.multiselect("Select in the desired order",list(items),format_func=lambda i:items[i]["name"]+" · "+items[i]["created"][:10])
        name=st.text_input("New document name","Combined document",max_chars=120)
        if st.button("Combine",disabled=len(chosen)<2 or not name.strip()):
            try:
                pages=[]
                for id in chosen:
                    _,part=load_document(id)
                    for p in part:
                        p=deepcopy(p);p["id"]=uuid.uuid4().hex;pages.append(p)
                id=save_document(name,pages);notify("Combined document saved.");open_doc(id)
            except Exception as exc:error("Couldn't combine documents. Try again.",exc)
