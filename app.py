from pathlib import Path
import streamlit as st
from src.pipeline import DemoConfig,export_outputs,run_pipeline
from src.visualization import offset_figure,overview_figure

st.set_page_config(page_title="MineMap AutoUpdate MVP",page_icon="🗺️",layout="wide")
st.title("MineMap AutoUpdate MVP"); st.caption("露天矿区道路边界变化检测、增量更新与质量门禁原型")
with st.sidebar:
    st.header("场景配置"); shift=st.slider("道路边界外扩 (m)",0.,3.,1.5,.1); noise=st.slider("观测噪声 σ (m)",.01,.5,.12,.01); drift=st.slider("定位横向漂移 (m)",-1.5,1.5,-.4,.05); count=st.slider("重复观测车辆数",1,8,5); threshold=st.slider("变化阈值 (m)",.2,1.2,.5,.05)
    if count == 1:
        minimum = 1
        st.text_input("最少确认车辆数", value="1（单车模式）", disabled=True)
        st.warning("单车模式无法验证跨车辆一致性，检测结果仅建议进入人工审核。")
    else:
        minimum=st.slider("最少确认车辆数",1,count,min(3,count))
r=run_pipeline(DemoConfig(boundary_shift_m=shift,noise_std_m=noise,translation_y_m=drift,vehicle_count=count,change_threshold_m=threshold,min_confirming_vehicles=minimum)); m=r["metrics"]; rec=r["update_record"]; color="green" if rec["decision"]=="AUTO_UPDATE" else "orange"
st.markdown(f"**质量门禁结论：** :{color}[{rec['decision']}]　置信度 `{rec['confidence']:.2f}`")
cols=st.columns(5); cols[0].metric("对齐前 RMSE",f"{m['mean_alignment_rmse_before_m']:.3f} m"); cols[1].metric("对齐后 RMSE",f"{m['mean_alignment_rmse_after_m']:.3f} m"); cols[2].metric("Precision",f"{m['precision']:.1%}"); cols[3].metric("Recall",f"{m['recall']:.1%}"); cols[4].metric("更新后 P95",f"{m['p95_geometry_error_m']:.3f} m")
t1,t2,t3,t4=st.tabs(["完整流程","变化证据","更新记录","设计说明"])
with t1:
    st.caption("为便于观察约 1–2 m 的横向变化，四幅图采用正方形绘图区并对 Y 轴做视觉放大；坐标刻度仍为米，但不是 1:1 等比例显示。")
    st.pyplot(overview_figure(r),clear_figure=True)
with t2: st.pyplot(offset_figure(r),clear_figure=True); st.info("变化区间必须满足几何偏差、连续长度和多车一致性；单车临时料堆不会被写入地图。")
with t3:
    st.json(rec); st.json(m)
    if st.button("导出候选地图与报告",type="primary"): st.success("已生成："+"、".join(p.name for p in export_outputs(r,Path(__file__).parent/"outputs")))
with t4: st.markdown("""1. 使用稳定路段估计二维刚体变换，消除定位漂移造成的伪变化。  
2. 计算新旧边界沿道路里程的横向偏差。  
3. 只有连续区间被足够多车辆重复观测时才确认变化。  
4. 仅替换变化区间并重算中心线。  
5. 通过道路宽度、几何误差和置信度执行质量门禁。

**MVP 边界：** 当前使用二维合成数据与几何算法。量产版可接入 LiDAR/视觉语义提取、ICP/NDT、时序融合及 Lanelet2/OpenDRIVE。""")
