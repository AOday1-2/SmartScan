"""Reusable scanner pipeline; full-resolution warp, resized detection."""
from dataclasses import dataclass
from time import perf_counter
import cv2
import numpy as np
from scanner.preprocessing import to_grayscale, apply_gaussian_blur
from scanner.edge_detection import detect_edges
from scanner.contour_detection import detect_document, order_points, Detection
from scanner.perspective import four_point_transform

@dataclass
class Analysis:
    preview: np.ndarray
    gray: np.ndarray
    blur: np.ndarray
    edges: np.ndarray
    detection: Detection
    scale_x: float
    scale_y: float
    milliseconds: float
    thresholds: tuple

def analyze(image, kernel=5, lower=50, upper=150, automatic=True,
            min_area=.03, epsilon=.02, max_side=1000, baseline=False):
    started=perf_counter()
    if image is None or image.ndim!=3 or image.shape[2]!=3 or image.dtype!=np.uint8:
        raise ValueError("Expected a BGR uint8 image.")
    h,w=image.shape[:2]
    if min(h,w)<20: raise ValueError("Image is too small.")
    ratio=min(1,max_side/max(h,w))
    preview=cv2.resize(image,(max(1,round(w*ratio)),max(1,round(h*ratio))),interpolation=cv2.INTER_AREA) if ratio<1 else image.copy()
    gray=to_grayscale(preview); blur=apply_gaussian_blur(gray,kernel)
    if automatic and not baseline:
        gradients=cv2.magnitude(cv2.Sobel(blur,cv2.CV_32F,1,0),cv2.Sobel(blur,cv2.CV_32F,0,1))
        positive=gradients[gradients>0]
        upper=int(np.clip(np.percentile(positive,85),25,250)) if positive.size else 50
        lower=max(1,int(upper*.4))
    edges=detect_edges(blur,lower,upper)
    if baseline:
        contours,_=cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        detection=Detection(None)
        for c in sorted(contours,key=cv2.contourArea,reverse=True):
            if cv2.contourArea(c)<preview.shape[0]*preview.shape[1]*min_area: break
            p=cv2.approxPolyDP(c,epsilon*cv2.arcLength(c,True),True)
            if len(p)==4 and cv2.isContourConvex(p):
                try: detection=Detection(order_points(p),0,"Baseline Canny"); break
                except ValueError: pass
    else: detection=detect_document(edges,blur,min_area,epsilon)
    return Analysis(preview,gray,blur,edges,detection,w/preview.shape[1],h/preview.shape[0],(perf_counter()-started)*1000,(lower,upper))

def rectify(image,corners,aspect="Detected",rotation=0):
    q=order_points(corners)
    if (q[:,0]<0).any() or (q[:,1]<0).any() or (q[:,0]>=image.shape[1]).any() or (q[:,1]>=image.shape[0]).any():
        raise ValueError("Corners must stay inside the image.")
    out=four_point_transform(image,q)
    if aspect != "Detected":
        ratio={"A4 portrait":210/297,"A4 landscape":297/210,"Letter portrait":8.5/11}[aspect]
        h,w=out.shape[:2]
        target_w=max(2,round((h*w*ratio)**.5)); target_h=max(2,round(target_w/ratio))
        out=cv2.resize(out,(target_w,target_h),interpolation=cv2.INTER_CUBIC)
    return np.ascontiguousarray(np.rot90(out,-rotation//90))
