"""Serializable page state and batch processing, independent of Streamlit."""
import hashlib,uuid,base64
import cv2
import numpy as np
from scanner.quality import decode_original,small,quality_metrics,suggest,process,DEFAULT_SETTINGS

def encode_png(image):
    ok,b=cv2.imencode(".png",image)
    if not ok:raise ValueError("Unable to encode scan.")
    return b.tobytes()

def preview_uri(image,max_side=1400):
    ok,b=cv2.imencode(".jpg",small(image,max_side),[cv2.IMWRITE_JPEG_QUALITY,94])
    if not ok:raise ValueError("Unable to encode preview.")
    return "data:image/jpeg;base64,"+base64.b64encode(b).decode()

def new_page(raw,name):
    image=decode_original(raw)
    points,method,score=suggest(image)
    return dict(id=uuid.uuid4().hex,name=name,raw=raw,source_hash=hashlib.sha256(raw).hexdigest(),
                view_rotation=0,shape=image.shape[:2],thumb=preview_uri(image,180),points=points,initial=[p[:] for p in points],
                method=method,score=score,metrics=quality_metrics(image),settings=DEFAULT_SETTINGS.copy(),
                output=None,flat_preview=None,output_preview=None,output_shape=None,angle=0,error=None,
                signature=None,revision=0,selected=True)

def signature(page):
    return (page["source_hash"],page.get("view_rotation",0),tuple(tuple(float(x) for x in p) for p in page["points"]),tuple(sorted(page["settings"].items())))

def current(page):return page.get("output") is not None and page.get("signature")==signature(page)

def update_page(page):
    if current(page):return False
    try:
        image=page_image(page)
        flat,out,angle=process(image,page["points"],page["settings"])
        page.update(output=encode_png(out),flat_preview=preview_uri(flat,1100),
                    output_preview=preview_uri(out,1100),output_shape=out.shape[:2],angle=angle,
                    error=None,signature=signature(page))
        return True
    except Exception as e:
        page["error"]=str(e);raise

def reorder(pages,ids):
    lookup={p["id"]:p for p in pages}
    if len(ids)!=len(pages) or set(ids)!=set(lookup):raise ValueError("Invalid page order.")
    pages[:]=[lookup[i] for i in ids]

def output_array(page):
    if not current(page):raise ValueError("Process the current page settings before export.")
    a=cv2.imdecode(np.frombuffer(page["output"],np.uint8),cv2.IMREAD_UNCHANGED)
    if a is None:raise ValueError("Invalid processed image.")
    return a

def page_image(page):
    image=decode_original(page["raw"])
    rotation=page.get("view_rotation",0)
    return np.ascontiguousarray(np.rot90(image,-rotation//90)) if rotation else image

def rotate_editor(page):
    page["view_rotation"]=(page.get("view_rotation",0)+90)%360
    for field in ("points","initial"):
        q=np.array([[1-y,x] for x,y in page[field]])
        q=np.roll(q,1,axis=0)  # preserve manual corner identity through 90° rotation
        page[field]=q.tolist()
    im=page_image(page);page["shape"]=im.shape[:2];page["thumb"]=preview_uri(im,180);page["revision"]+=1
