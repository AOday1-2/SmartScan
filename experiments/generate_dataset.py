"""Reproducible synthetic benchmark (NOT real camera photographs)."""
import json
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def generate(folder=ROOT/"experiments/test_images"):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(2026)
    page=np.full((570,410,3),247,np.uint8)
    cv2.putText(page,"SMARTSCAN",(28,60),cv2.FONT_HERSHEY_SIMPLEX,1.1,(22,50,57),2,cv2.LINE_AA)
    cv2.putText(page,"Computer Vision Lab",(28,92),cv2.FONT_HERSHEY_SIMPLEX,.65,(40,40,40),1,cv2.LINE_AA)
    for i in range(12):
        cv2.putText(page,f"{i+1:02d}  Document scanning test line",(28,140+i*30),cv2.FONT_HERSHEY_SIMPLEX,.46,(35,35,35),1,cv2.LINE_AA)
    cv2.rectangle(page,(28,505),(380,540),(60,60,60),1)
    src=np.array([[0,0],[409,0],[409,569],[0,569]],np.float32)
    records=[]
    for scenario in ["normal","perspective","shadow","clutter","low_contrast","rotated"]:
        for i in range(5):
            canvas=np.full((720,900,3), (72,86,92),np.uint8)
            if scenario=="low_contrast": canvas[:]=[206,208,210]
            if scenario=="clutter":
                for _ in range(14):
                    x,y=rng.integers([0,0],[900,720]); x2,y2=np.minimum([900,720],[x+rng.integers(30,180),y+rng.integers(30,140)])
                    cv2.rectangle(canvas,(int(x),int(y)),(int(x2),int(y2)),tuple(map(int,rng.integers(20,190,3))),-1)
            q=np.array([[240,70],[655,70],[655,645],[240,645]],np.float32)
            q+=rng.uniform(-20,20,(4,2)).astype(np.float32)
            if scenario=="perspective": q+=np.array([[85,25],[-65,-18],[50,0],[-45,-30]],np.float32)*((i+1)/3)
            if scenario=="rotated":
                angle=np.deg2rad([16,25,36,48,61][i]); rot=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
                q=(q-[450,360])@rot.T+[450,360];q=(q-[450,360])*.88+[450,360]
            q=q.astype(np.float32)
            H=cv2.getPerspectiveTransform(src,q)
            local=page.copy()
            if scenario=="shadow":
                yy,xx=np.indices(page.shape[:2]); shade=1-.55*np.exp(-((xx-70-i*50)/110)**2);local=np.clip(local*shade[:,:,None],0,255).astype(np.uint8)
            warped=cv2.warpPerspective(local,H,(900,720));mask=cv2.warpPerspective(np.full(page.shape[:2],255,np.uint8),H,(900,720))
            canvas[mask>127]=warped[mask>127]
            noise=rng.normal(0,1.4,canvas.shape[:2])[:,:,None]
            canvas=np.clip(canvas.astype(np.float32)+noise,0,255).astype(np.uint8)
            name=f"{scenario}_{i+1:02d}.jpg"
            cv2.imwrite(str(folder/name),canvas,[cv2.IMWRITE_JPEG_QUALITY,93])
            records.append({"image":name,"scenario":scenario,"corners":q.tolist()})
    (folder/"annotations.json").write_text(json.dumps(records,indent=2))
    return records
if __name__=="__main__":generate()
