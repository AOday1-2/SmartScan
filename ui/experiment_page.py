from pathlib import Path
from tempfile import TemporaryDirectory
import json
import streamlit as st
import pandas as pd
from experiments.evaluation import evaluate

ROOT=Path(__file__).resolve().parents[1]
def render():
    st.subheader("Experiment results")
    st.caption("The bundled 30 images are synthetic, with known corner coordinates. They are not evidence of real-camera performance.")
    if st.button("Run paired benchmark",type="primary",width="stretch"):
        try:
            with st.spinner("Testing baseline and improved detectors…"),TemporaryDirectory() as tmp:
                rows,meta=evaluate(ROOT/"experiments/test_images",tmp)
                st.session_state.benchmark=(rows,meta,Path(tmp,"results.csv").read_bytes(),Path(tmp,"comparison.png").read_bytes())
        except Exception as e:st.error(str(e))
    if "benchmark" in st.session_state:
        rows,meta,csv,chart=st.session_state.benchmark
        df=pd.DataFrame(rows)
    else:
        folder=ROOT/"experiments/results"
        if not (folder/"summary.json").exists():
            st.info("Run the benchmark to calculate results.");return
        meta=json.loads((folder/"summary.json").read_text())
        csv=(folder/"results.csv").read_bytes();chart=(folder/"comparison.png").read_bytes()
        df=pd.read_csv(folder/"results.csv")
    for name,s in meta["summary"].items():
        st.markdown(f"**{name}**")
        cols=st.columns(3)
        cols[0].metric("Detection success",f"{s['success_rate']:.1f}%")
        cols[1].metric("Mean IoU",f"{s['mean_iou']:.3f}")
        cols[2].metric("Mean time",f"{s['mean_ms']:.1f} ms")
    st.caption(f"Success = IoU ≥ {meta['success_iou_threshold']}; {meta['timing']}.")
    st.image(chart,width="stretch")
    st.dataframe(df,width="stretch",hide_index=True)
    st.download_button("Download result CSV",csv,"SmartScan_results.csv","text/csv")
    st.download_button("Download chart",chart,"SmartScan_comparison.png","image/png")
