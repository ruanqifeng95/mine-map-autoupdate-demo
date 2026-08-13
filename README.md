# MineMap AutoUpdate MVP

面向露天矿区的道路边界变化检测与高精地图增量更新原型。它用可复现的二维 BEV 合成数据展示：定位漂移校正、多车变化确认、候选地图生成和发布前质量门禁。

## 默认场景与流程

右侧道路边界在 `42–78 m` 处外扩约 `1.5 m`。所有车辆存在定位漂移和噪声，一辆车还会看到临时料堆。系统先以稳定路段进行 SVD/Kabsch 刚体配准，再按道路里程计算横向偏差；变化必须满足连续长度与多车一致性，随后仅替换局部边界、重算中心线，并计算 Precision、Recall、F1、几何误差与道路宽度检查。

## 运行

```powershell
cd D:\mine-map-autoupdate-demo
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

命令行模式与测试：

```powershell
python run_demo.py
python -m unittest discover -s tests -v
```

输出包括 `updated_map.geojson`、`update_record.json`、`evaluation_report.json` 和 `demo_overview.png`。

## 面试演示（5 分钟）

1. 展示配准前后 RMSE，说明必须先消除定位漂移造成的伪变化。
2. 展示多车重复观测如何确认道路变化，而单车临时料堆被拒绝。
3. 展示局部边界替换、中心线重算和地图版本记录。
4. 展示 Precision/Recall、几何误差与自动更新/人工审核决策。
5. 强调地图验证与量产经验可以延伸到算法质量门禁和持续回归。

## MVP 边界

当前输入为二维合成边界，配准使用稳定区间和已知对应关系。量产演进可加入真实 LiDAR/视觉语义提取、ICP/NDT、Pose Graph、时序融合、Lanelet2/OpenDRIVE、版本库及服务化部署。页面指标是合成数据实验结果，不代表真实量产性能。
