from pathlib import Path
from src.pipeline import DemoConfig,export_outputs,run_pipeline
from src.visualization import overview_figure
r=run_pipeline(DemoConfig()); root=Path(__file__).parent; paths=export_outputs(r,root/"outputs"); figure=root/"outputs"/"demo_overview.png"; overview_figure(r).savefig(figure,dpi=150)
print("Decision:",r["update_record"]["decision"]); print("Confidence:",f"{r['update_record']['confidence']:.3f}")
for k,v in r["metrics"].items(): print(f"{k}: {v}")
print("Generated:",*[str(p) for p in [*paths,figure]],sep="\n- ")
