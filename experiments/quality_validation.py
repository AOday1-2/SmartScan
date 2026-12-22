"""Evaluate 3.1 boundary suggestions on the existing labeled synthetic dataset."""
from pathlib import Path
from time import perf_counter
import json,csv
import cv2
import numpy as np
from scanner.quality import suggest,full_coordinates
from experiments.evaluation import iou

ROOT=Path(__file__).resolve().parents[1]
def run():
    folder=ROOT/"experiments/test_images"
    records=json.loads((folder/"annotations.json").read_text())
    rows=[]
    for record in records:
        img=cv2.imread(str(folder/record["image"]))
        for scale in (1,2,4):
            im=cv2.resize(img,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC) if scale!=1 else img
            t=perf_counter();p,method,score=suggest(im);ms=(perf_counter()-t)*1000
            gt=np.array(record["corners"],np.float32)*scale
            overlap=iou(full_coordinates(p,im.shape),gt) if method!="none" else 0.
            rows.append(dict(image=record["image"],scenario=record["scenario"],scale=scale,width=im.shape[1],height=im.shape[0],method=method,score=score,iou=overlap,success=int(overlap>=.8),ms=ms))
    path=ROOT/"experiments/results/quality_3_1.csv"
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    result={}
    for scale in (1,2,4):
        subset=[r for r in rows if r["scale"]==scale]
        result[str(scale)]={"count":len(subset),"success":sum(r["success"] for r in subset),"mean_iou":float(np.mean([r["iou"] for r in subset])),"median_ms":float(np.median([r["ms"] for r in subset]))}
    (ROOT/"experiments/results/quality_3_1_summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
if __name__=="__main__":run()
