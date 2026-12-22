"""Scale-aware multi-mask document detection with geometric scoring."""
import cv2
import numpy as np
from dataclasses import dataclass

@dataclass
class Detection:
    corners: np.ndarray | None
    score: float = 0.0
    method: str = "none"

def order_points(points):
    """Return four cyclic, clockwise corners, starting near the top-left.
    Orientation of text is separate from the geometric ordering.
    """
    p = np.asarray(points, np.float32).reshape(4, 2)
    if not np.isfinite(p).all() or len(np.unique(p, axis=0)) != 4:
        raise ValueError("Four distinct finite corners are required.")
    center = p.mean(axis=0)
    p = p[np.argsort(np.arctan2(p[:, 1]-center[1], p[:, 0]-center[0]))]
    p = np.roll(p, -int(np.argmin(p.sum(axis=1))), axis=0)
    if not cv2.isContourConvex(p) or cv2.contourArea(p) < 4:
        raise ValueError("Corners must form a convex quadrilateral.")
    return p.astype(np.float32)

def _score(q, contour, edge_distance, shape):
    h, w = shape
    area = cv2.contourArea(q)
    area_ratio = area / (h*w)
    if area_ratio > .985: return -1
    vec = np.roll(q, -1, axis=0) - q
    lengths = np.linalg.norm(vec, axis=1)
    if lengths.min() < max(6, min(h,w)*.025): return -1
    cosines = np.abs(np.sum(vec*np.roll(vec,1,axis=0), axis=1) /
                     (lengths*np.roll(lengths,1)+1e-6))
    if cosines.max() > .96: return -1
    rectangularity = 1-float(cosines.mean())
    fit = min(area, cv2.contourArea(contour))/max(area, cv2.contourArea(contour),1)
    samples = np.concatenate([a+(b-a)*np.linspace(0,1,40)[:,None]
                             for a,b in zip(q,np.roll(q,-1,axis=0))])
    x = np.clip(np.rint(samples[:,0]).astype(int),0,w-1)
    y = np.clip(np.rint(samples[:,1]).astype(int),0,h-1)
    support = float(np.mean(edge_distance[y,x] <= max(3,min(h,w)*.008)))
    border = np.mean((q[:,0]<3)|(q[:,0]>w-4)|(q[:,1]<3)|(q[:,1]>h-4))
    return float(.42*np.sqrt(area_ratio)+.30*support+.14*rectangularity+.14*fit-.25*border)

def detect_document(edges_image, gray_image=None, min_area_ratio=.03, epsilon_factor=.02):
    if edges_image is None or edges_image.ndim != 2 or edges_image.dtype != np.uint8:
        raise ValueError("Expected uint8 edge map.")
    if not 0 < min_area_ratio < 1 or not 0 < epsilon_factor <= .1:
        raise ValueError("Invalid detection parameters.")
    h,w = edges_image.shape
    if gray_image is not None and gray_image.shape != edges_image.shape:
        raise ValueError("Grayscale and edge maps must have equal dimensions.")
    masks = [("Canny", edges_image)]
    for k in (3,5,9):
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(k,k))
        masks.append((f"Closing {k}×{k}",cv2.morphologyEx(edges_image,cv2.MORPH_CLOSE,kernel,iterations=2)))
    if gray_image is not None:
        smooth = cv2.GaussianBlur(gray_image,(5,5),0)
        _, otsu = cv2.threshold(smooth,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
        block = max(3, min(51, (min(h,w)//8)|1))
        adaptive = cv2.adaptiveThreshold(smooth,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,block,7)
        for name, mask in (("Otsu",otsu),("Adaptive",adaptive)):
            for inverted in (False,True):
                a = cv2.bitwise_not(mask) if inverted else mask
                a = cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
                masks.append((name+(" inverse" if inverted else ""),a))
    distances = cv2.distanceTransform(cv2.bitwise_not(edges_image),cv2.DIST_L2,3)
    factors = sorted(set([epsilon_factor,.01,.015,.02,.03,.04]))
    best = Detection(None)
    for method,mask in masks:
        contours,_ = cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(contours,key=cv2.contourArea,reverse=True)[:35]:
            if cv2.contourArea(c) < h*w*min_area_ratio: break
            for factor in factors:
                poly = cv2.approxPolyDP(c,factor*cv2.arcLength(c,True),True)
                if len(poly)!=4 or not cv2.isContourConvex(poly): continue
                try: q = order_points(poly)
                except ValueError: continue
                if cv2.contourArea(q)<h*w*min_area_ratio: continue
                score = _score(q,c,distances,(h,w))
                if score > best.score: best=Detection(q,score,method)
    # A heuristic score, NOT a calibrated probability.
    return best if best.score>=.36 else Detection(None,best.score,best.method)

def detect_document_contour(edges_image,min_area_ratio=.03,epsilon_factor=.02,gray_image=None):
    return detect_document(edges_image,gray_image,min_area_ratio,epsilon_factor).corners

def draw_document_contour(image_bgr,corners):
    out=image_bgr.copy()
    if corners is not None:
        q=np.rint(corners).astype(np.int32)
        thickness=max(2, round(min(out.shape[:2])/250))
        cv2.polylines(out,[q],True,(50,220,120),thickness)
        for i,p in enumerate(q):
            cv2.circle(out,tuple(p),thickness*3,(0,105,255),-1)
            cv2.putText(out,str(i+1),tuple(p+np.array([8, -8])),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,105,255),2)
    return out
