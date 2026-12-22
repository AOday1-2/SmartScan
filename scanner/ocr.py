"""Local Tesseract OCR. No document is sent to an external service."""
import io
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from pypdf import PdfReader, PdfWriter
from scanner.pdf_export import prepare_image

def executable():
    configured=os.environ.get("TESSERACT_CMD")
    if configured and Path(configured).is_file(): return configured
    found=shutil.which("tesseract")
    if found: return found
    for p in [r"C:\Program Files\Tesseract-OCR\tesseract.exe",r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]:
        if Path(p).is_file(): return p
    raise RuntimeError("Install Tesseract OCR and add it to PATH, or set TESSERACT_CMD.")

def languages():
    out=subprocess.run([executable(),"--list-langs"],capture_output=True,text=True,check=True,timeout=15)
    return [s.strip() for s in out.stdout.splitlines()[1:] if s.strip()]

def _run(image,lang,kind):
    with TemporaryDirectory() as tmp:
        src=Path(tmp)/"scan.png"; out=Path(tmp)/"result"
        prepare_image(image).convert("RGB").save(src,dpi=(300,300))
        command=[executable(),str(src),str(out),"-l",lang,"--psm","3","--dpi","300"]
        if kind=="pdf": command.append("pdf")
        try:
            subprocess.run(command,capture_output=True,check=True,timeout=120)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(e.stderr.decode(errors="replace").strip() or "OCR failed.") from e
        return out.with_suffix("."+kind).read_bytes()

def extract_text(image,lang="eng"):
    return _run(image,lang,"txt").decode("utf-8",errors="replace")

def searchable_pdf(images,lang="eng"):
    if not images: raise ValueError("No pages.")
    writer=PdfWriter()
    for image in images:
        writer.append(PdfReader(io.BytesIO(_run(image,lang,"pdf"))))
    output=io.BytesIO(); writer.write(output); return output.getvalue()
