import matplotlib.pyplot as plt
import numpy as np

def overview_figure(r):
    g=r["geometry"]; fig,axs=plt.subplots(2,2,figsize=(13,8),constrained_layout=True)
    ax=axs[0,0]; ax.plot(*g["left"].T,label="Old left"); ax.plot(*g["old_right"].T,label="Old right"); ax.plot(*g["old_center"].T,"--",label="Old center"); ax.set_title("1. Old HD map")
    v=r["vehicles"][0]; ax=axs[0,1]; ax.plot(*g["left"].T,c="#2563eb",label="Old left boundary"); ax.plot(*g["old_right"].T,c="#2563eb",ls="--",label="Old right boundary"); ax.scatter(*v["outliers"].T,s=7,c="#94a3b8",alpha=.45,label="Outliers"); ax.scatter(*v["raw_left_boundary"].T,s=6,c="#475569",label="Raw left observation"); ax.scatter(*v["raw_boundary"].T,s=6,c="#64748b",label="Raw right observation"); ax.set_title("2. Raw observations with pose drift")
    ax=axs[1,0]; ax.plot(*g["left"].T,c="#2563eb",label="Old left boundary"); ax.plot(*g["old_right"].T,c="#2563eb",ls="--",label="Old right boundary")
    for index,v in enumerate(r["vehicles"]):
        ax.plot(*v["aligned_left_boundary"].T,c="#10b981",alpha=.25,label="Aligned observations" if index==0 else None)
        ax.plot(*v["aligned_boundary"].T,c="#10b981",alpha=.25)
    m=r["confirmed_mask"]; c=r["consensus_boundary"]; ax.scatter(c[m,0],c[m,1],s=14,c="#ef4444",label="Confirmed change"); ax.set_title("3. Alignment + multi-vehicle detection")
    fused_left=np.median(np.stack([item["aligned_left_boundary"] for item in r["vehicles"]]),axis=0)
    ax=axs[1,1]; ax.plot(*g["left"].T,"--",c="#2563eb",label="Old left boundary"); ax.plot(*g["old_right"].T,"--",c="#2563eb",label="Old right boundary"); ax.plot(*fused_left.T,c="#f97316",label="Fused left boundary (unchanged)"); ax.plot(*g["true_right"].T,c="#16a34a",lw=3,alpha=.65,label="Ground truth right"); ax.plot(*r["updated_right"].T,c="#f97316",label="Updated right boundary"); ax.plot(*r["updated_center"].T,"--",c="#7c3aed",label="Updated centerline"); ax.set_title("4. Incremental update")
    # Use panel 2 (raw observation + outliers) as the shared Y-axis reference.
    raw_y=np.concatenate((v["raw_left_boundary"][:,1],v["raw_boundary"][:,1],v["outliers"][:,1],g["left"][:,1],g["old_right"][:,1]))
    y_pad=max(.5,.05*(raw_y.max()-raw_y.min()))
    shared_ylim=(float(raw_y.min()-y_pad),float(raw_y.max()+y_pad))
    for ax in axs.flat:
        ax.legend(
            loc="lower left",
            fontsize=6,
            framealpha=.72,
            borderpad=.3,
            labelspacing=.25,
            handlelength=1.5,
            handletextpad=.4,
            markerscale=.7,
        )
        ax.grid(alpha=.2)
        ax.set_xlabel("Local X (m)")
        ax.set_ylabel("Local Y (m, visually expanded)")
        # Use a square plotting box so lateral changes are easy to see. This is
        # intentionally not a 1:1 metric aspect ratio because the road is about
        # 120 m long but only around 10 m wide.
        ax.set_aspect("auto")
        ax.set_box_aspect(1)
        ax.set_ylim(shared_ylim)
    return fig

def offset_figure(r):
    x=r["geometry"]["old_right"][:,0]; offsets=np.stack([r["geometry"]["old_right"][:,1]-v["aligned_boundary"][:,1] for v in r["vehicles"]]); fig,ax=plt.subplots(figsize=(12,3.5),constrained_layout=True)
    for i,v in enumerate(offsets): ax.plot(x,v,alpha=.35,label=f"Vehicle {i+1}")
    ax.plot(x,np.median(offsets,0),c="#111827",lw=2.5,label="Median"); ax.axhline(r["config"].change_threshold_m,c="#ef4444",ls="--",label="Threshold"); ax.fill_between(x,0,np.max(offsets)+.2,where=r["confirmed_mask"],color="#fca5a5",alpha=.25,label="Confirmed"); ax.set(xlabel="Road station s (m)",ylabel="Lateral offset (m)",title="Longitudinal change evidence"); ax.grid(alpha=.2); ax.legend(ncol=4,fontsize=8); return fig
