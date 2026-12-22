"""Resolution-preserving scan enhancement and capture quality checks."""
import cv2
import numpy as np
from PIL import Image, ImageOps
from io import BytesIO
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass  # JPEG, PNG and WebP remain supported without HEIF.
from scanner.pipeline import analyze
from scanner.perspective import four_point_transform

MODES = ["Original color", "Enhanced color", "Grayscale", "Black and white",
         "High-contrast document", "Automatic enhancement", "Shadow removal"]
DEFAULT_SETTINGS = dict(mode="Automatic enhancement",brightness=0,contrast=1.0,
                        sharpness=.35,noise=1,auto_orientation=True,rotation=0)
def decode_original(raw):
    if not raw: raise ValueError("No image data received.")
    with Image.open(BytesIO(raw)) as im:
        if im.width*im.height > 80_000_000:
            raise ValueError("Image exceeds 80 megapixels. Select a smaller original.")
        if min(im.size)<24: raise ValueError("Image is too small.")
        im=ImageOps.exif_transpose(im)
        if im.mode in ("RGBA","LA") or "transparency" in im.info:
            rgba=im.convert("RGBA"); bg=Image.new("RGBA",rgba.size,"white")
            im=Image.alpha_composite(bg,rgba).convert("RGB")
        else: im=im.convert("RGB")
        return cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2BGR)

def small(image,max_side=1200):
    h,w=image.shape[:2]; f=min(1,max_side/max(h,w))
    return cv2.resize(image,(max(1,round(w*f)),max(1,round(h*f))),interpolation=cv2.INTER_AREA) if f<1 else image.copy()

def quality_metrics(image):
    g=cv2.cvtColor(small(image,1000),cv2.COLOR_BGR2GRAY)
    score=float(cv2.Laplacian(g,cv2.CV_32F).var())
    p10,p90=np.percentile(g,[10,90])
    warnings=[]
    if score<65: warnings.append("Image may be blurry or low in texture. Hold the phone steady, tap to focus and retake if text is unclear.")
    if g.mean()<75: warnings.append("Image is very dark. Improve lighting before capturing.")
    if p90-p10<25: warnings.append("Low contrast: document edges or text may be difficult to detect.")
    if max(image.shape[:2])<1200: warnings.append("Low-resolution capture. Use the native rear-camera photo option for more detail.")
    return dict(sharpness=round(score,1),mean=round(float(g.mean()),1),warnings=warnings)

def suggest(image):
    # First run existing robust algorithm. Retry on normalized luminance
    # when the edges are weak; compare geometric scores.
    a=analyze(image,max_side=1400)
    if a.detection.corners is None or a.detection.score<.72:
        p=a.preview
        lab=cv2.cvtColor(p,cv2.COLOR_BGR2LAB)
        lab[:,:,0]=cv2.createCLAHE(clipLimit=2.2,tileGridSize=(8,8)).apply(lab[:,:,0])
        b=analyze(cv2.cvtColor(lab,cv2.COLOR_LAB2BGR),max_side=1400)
        if b.detection.corners is not None and (a.detection.corners is None or b.detection.score>a.detection.score+.025):
            a.detection=b.detection; a.detection.method="Contrast retry / "+a.detection.method
    h,w=a.preview.shape[:2]
    points=a.detection.corners
    if points is None: points=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])
    normalized=np.clip(points/np.array([w-1,h-1],np.float32),0,1).tolist()
    return normalized,a.detection.method,a.detection.score

def full_coordinates(points,shape):
    p=np.asarray(points,np.float32)
    if p.shape!=(4,2) or not np.isfinite(p).all() or (p<0).any() or (p>1).any():
        raise ValueError("Select four valid corners inside the image.")
    h,w=shape[:2]; q=p*np.array([w-1,h-1],np.float32)
    # Match the editor's clockwise winding; never silently reorder manual points.
    if not cv2.isContourConvex(q) or cv2.contourArea(q,oriented=True)<max(16,h*w*.0003):
        raise ValueError("The corners must form a non-crossing quadrilateral with a usable area.")
    return q

def lighting_correct(gray):
    # Estimate background at reduced scale, then apply it to every full-resolution pixel.
    mini=small(gray,600)
    k=max(9,int(min(mini.shape[:2])*.075)|1)
    background=cv2.morphologyEx(mini,cv2.MORPH_CLOSE,np.ones((k,k),np.uint8))
    background=cv2.GaussianBlur(background,(0,0),max(3,k/3))
    background=cv2.resize(background,(gray.shape[1],gray.shape[0]),interpolation=cv2.INTER_LINEAR)
    return cv2.divide(gray,np.maximum(background,20),scale=245)

def tonal(gray, strength=1.0):
    sample=small(gray,600); lo,hi=np.percentile(sample,[1,99])
    if hi-lo<20: return gray.copy()
    lut=np.clip((np.arange(256)-lo)*255/(hi-lo),0,255)
    lut=np.clip(np.arange(256)*(1-strength)+lut*strength,0,255).astype(np.uint8)
    return cv2.LUT(gray,lut)

def enhance_full(image, mode="Automatic enhancement",brightness=0,contrast=1.,sharpness=.35,noise=1,**_):
    if mode not in MODES: raise ValueError("Unsupported enhancement mode.")
    if not -80<=brightness<=80 or not .5<=contrast<=2 or not 0<=sharpness<=2 or noise not in (0,1,2,3):
        raise ValueError("Invalid enhancement settings.")
    # Keep original color unchanged at neutral settings.
    # Auto mode preserves meaningful color (stamps/highlights/photos); ordinary
    # monochrome documents remain grayscale. Estimate on a bounded preview.
    color=mode in ("Original color","Enhanced color")
    if mode=="Automatic enhancement":
        thumb=small(image,600)
        hsv=cv2.cvtColor(thumb,cv2.COLOR_BGR2HSV)
        color=float(np.mean((hsv[:,:,1]>55)&(hsv[:,:,2]>45)))>.003

    if color and mode=="Original color" and brightness==0 and contrast==1 and sharpness==0 and noise==0:
        return image.copy()
    lab=cv2.cvtColor(image,cv2.COLOR_BGR2LAB) if color else None
    g=lab[:,:,0] if color else cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    if noise==1: g=cv2.bilateralFilter(g,3,12,4)
    elif noise==2: g=cv2.bilateralFilter(g,5,20,5)
    elif noise==3: g=cv2.bilateralFilter(g,7,30,7)
    if mode in ("Enhanced color","Automatic enhancement","Shadow removal","Black and white","High-contrast document"):
        if mode in ("Shadow removal","Black and white","High-contrast document","Automatic enhancement"):
            g=lighting_correct(g)
        if mode!="Shadow removal": g=tonal(g,.65 if mode=="Enhanced color" else .85)
        if mode=="Enhanced color": g=cv2.createCLAHE(2.0,(8,8)).apply(g)
    lut=np.clip((np.arange(256)-128)*contrast+128+brightness,0,255).astype(np.uint8)
    g=cv2.LUT(g,lut)
    if sharpness: g=cv2.addWeighted(g,1+sharpness,cv2.GaussianBlur(g,(0,0),1),-sharpness,0)
    if mode=="Black and white":
        block=max(15,min(151,int(min(g.shape[:2])*.04)|1))
        return cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,block,12)
    if mode=="High-contrast document": g=tonal(g,1.)
    if mode=="Original color":
        # Use correct original colors when only tone adjustment is applied.
        if sharpness==0 and noise==0: return cv2.LUT(image,lut)
    if color:
        lab[:,:,0]=g
        return cv2.cvtColor(lab,cv2.COLOR_LAB2BGR)
    return g

def orientation_hint(image):
    """Optional local Tesseract OSD; only rotate on confident text evidence."""
    import re, subprocess
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from scanner.ocr import executable
    try:
        with TemporaryDirectory() as td:
            p=Path(td)/"doc.png"; cv2.imwrite(str(p),small(image,1400))
            r=subprocess.run([executable(),str(p),"stdout","--psm","0","--dpi","300"],
                             capture_output=True,text=True,timeout=12)
        angle=re.search(r"Rotate:\s*(\d+)",r.stdout); conf=re.search(r"Orientation confidence:\s*([\d.]+)",r.stdout)
        if r.returncode==0 and angle and conf and float(conf[1])>=12:
            return int(angle[1])%360
    except (OSError,RuntimeError,subprocess.SubprocessError): pass
    return 0

def process(image,points,settings):
    q=full_coordinates(points,image.shape)
    flat=four_point_transform(image,q)
    angle=orientation_hint(flat) if settings.get("auto_orientation",True) else 0
    angle=(angle+int(settings.get("rotation",0)))%360
    flat=np.ascontiguousarray(np.rot90(flat,-angle//90))
    return flat,enhance_full(flat,**settings),angle
