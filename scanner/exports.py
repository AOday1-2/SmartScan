"""Lossless PNG archives and optional compressed image PDFs."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4,letter
from reportlab.lib.utils import ImageReader
from scanner.pdf_export import prepare_image

def export_pdf(images,paper="A4",quality="High quality",margin=12):
    if not images: raise ValueError("Select at least one processed page.")
    buffer=BytesIO(); doc=canvas.Canvas(buffer,pageCompression=1)
    for image in images:
        p=prepare_image(image)
        if paper=="Original dimensions":
            pw,ph=p.width*72/300,p.height*72/300; m=0
        else:
            pw,ph=A4 if paper=="A4" else letter
            if p.width>p.height: pw,ph=ph,pw
            m=margin
        doc.setPageSize((pw,ph))
        scale=min((pw-2*m)/p.width,(ph-2*m)/p.height)
        if scale<=0:raise ValueError("Page margin exceeds page size.")
        w,h=p.width*scale,p.height*scale
        if quality in ("Standard","Compressed"):
            # Standard retains original dimensions; compressed mode limits the image to 150 DPI.
            target=(max(1,round(w*150/72)),max(1,round(h*150/72)))
            from PIL import Image
            if quality=="Compressed": p.thumbnail(target,Image.Resampling.LANCZOS)
            enc=BytesIO();p.convert("RGB").save(enc,"JPEG",quality=92 if quality=="Standard" else 82,optimize=True);enc.seek(0)
            reader=ImageReader(enc)
        else: reader=ImageReader(p)
        doc.drawImage(reader,(pw-w)/2,(ph-h)/2,width=w,height=h);doc.showPage()
    doc.save();return buffer.getvalue()

def export_zip(pages):
    if not pages:raise ValueError("No selected processed pages.")
    out=BytesIO()
    with ZipFile(out,"w",ZIP_DEFLATED) as archive:
        for i,page in enumerate(pages,1): archive.writestr(f"page_{i:03}.png",page)
    return out.getvalue()
