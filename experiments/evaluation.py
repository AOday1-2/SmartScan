"""Paired baseline vs improved detector evaluation, using labeled corners."""
import argparse,csv,json,time,platform
from pathlib import Path
import cv2
import numpy as np
from scanner.pipeline import analyze
from scanner.contour_detection import draw_document_contour,order_points
from scanner.enhancement import enhance_document

ROOT=Path(__file__).resolve().parents[1]
def iou(a,b):
    if a is None:return 0.
    a,b=order_points(a),order_points(b)
    intersection,_=cv2.intersectConvexConvex(a,b)
    union=cv2.contourArea(a)+cv2.contourArea(b)-intersection
    return float(np.clip(intersection/union,0,1)) if union>0 else 0.
def evaluate(folder=ROOT/"experiments/test_images",results=ROOT/"experiments/results",threshold=.8):
    folder,results=Path(folder),Path(results)
    if not 0<threshold<=1:raise ValueError("Invalid IoU threshold.")
    records=json.loads((folder/"annotations.json").read_text())
    if not records:raise ValueError("Dataset has no annotations.")
    results.mkdir(parents=True,exist_ok=True)
    rows=[]
    for r in records:
        path=(folder/r["image"]).resolve()
        if not path.is_relative_to(folder.resolve()):raise ValueError("Image must be in dataset folder.")
        image=cv2.imread(str(path))
        if image is None:raise ValueError(f"Cannot read {path.name}")
        gt=order_points(r["corners"])
        for baseline in [True,False]:
            name="Baseline" if baseline else "Improved"
            times=[]
            for _ in range(3):
                a=analyze(image,baseline=baseline)
                times.append(a.milliseconds)
            q=a.detection.corners
            if q is not None:q=q*np.array([a.scale_x,a.scale_y],np.float32)
            score=iou(q,gt)
            rows.append({"image":path.name,"scenario":r["scenario"],"method":name,"iou":round(score,5),"success":int(score>=threshold),"detected":int(q is not None),"ms":round(float(np.median(times)),3)})
            if r["image"].endswith("_01.jpg"):
                out=draw_document_contour(image,q)
                cv2.polylines(out,[gt.astype(np.int32)],True,(255,130,40),2)
                cv2.imwrite(str(results/f"{path.stem}_{name}.jpg"),out)
    with (results/"results.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary={}
    for method in ("Baseline","Improved"):
        subset=[r for r in rows if r["method"]==method]
        summary[method]={"n":len(subset),"success_rate":100*float(np.mean([r["success"] for r in subset])),"mean_iou":float(np.mean([r["iou"] for r in subset])),"mean_ms":float(np.mean([r["ms"] for r in subset])),"median_ms":float(np.median([r["ms"] for r in subset]))}
    meta={"dataset":str(folder.name),"success_iou_threshold":threshold,"timing":"median of three detection runs per image; excludes enhancement/UI","python":platform.python_version(),"opencv":cv2.__version__,"platform":platform.platform(),"summary":summary}
    (results/"summary.json").write_text(json.dumps(meta,indent=2))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,3,figsize=(10,3.5))
    for ax,metric,title,limit in zip(axes,["success_rate","mean_iou","mean_ms"],["Success at IoU ≥ "+str(threshold)+" (%)","Mean IoU","Mean detection (ms)"],[100,1,None]):
        ax.bar(list(summary),[v[metric] for v in summary.values()],color=["#879ca9","#087f73"])
        ax.set_title(title,fontsize=10)
        if limit:ax.set_ylim(0,limit)
        ax.grid(axis="y",alpha=.2)
    fig.tight_layout();fig.savefig(results/"comparison.png",dpi=160);plt.close(fig)
    return rows,meta

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--dataset",type=Path,default=ROOT/"experiments/test_images")
    parser.add_argument("--output",type=Path,default=ROOT/"experiments/results")
    args=parser.parse_args()
    _,meta=evaluate(args.dataset,args.output);print(json.dumps(meta,indent=2))
