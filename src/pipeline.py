from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import numpy as np

@dataclass
class DemoConfig:
    road_length_m: float = 120.0
    road_width_m: float = 8.0
    change_start_m: float = 42.0
    change_end_m: float = 78.0
    boundary_shift_m: float = 1.5
    vehicle_count: int = 5
    noise_std_m: float = 0.12
    outlier_ratio: float = 0.08
    translation_x_m: float = 0.55
    translation_y_m: float = -0.40
    rotation_deg: float = 0.45
    change_threshold_m: float = 0.50
    min_change_length_m: float = 8.0
    min_confirming_vehicles: int = 3
    seed: int = 7

def _profile(x, start, end, edge=3.0):
    return np.minimum(np.clip((x-start)/edge, 0, 1), np.clip((end-x)/edge, 0, 1))

def map_geometry(c):
    x=np.linspace(0,c.road_length_m,241); cy=.35*np.sin(x/22)
    left=np.c_[x,cy+c.road_width_m/2]; old=np.c_[x,cy-c.road_width_m/2]
    p=_profile(x,c.change_start_m,c.change_end_m); true=old.copy(); true[:,1]-=c.boundary_shift_m*p
    return {"left":left,"old_right":old,"true_right":true,"old_center":(left+old)/2,"true_center":(left+true)/2,"profile":p}

def rigid_transform(points, angle_deg, translation):
    a=np.deg2rad(angle_deg); r=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    return points@r.T+translation

def estimate_rigid_transform(source,target):
    sc=source.mean(0); tc=target.mean(0); u,_,vt=np.linalg.svd((source-sc).T@(target-tc)); r=vt.T@u.T
    if np.linalg.det(r)<0: vt[-1]*=-1; r=vt.T@u.T
    return r,tc-sc@r.T

def _sample(c,left,true_right,vid):
    rng=np.random.default_rng(c.seed+vid*101)
    observed_left=left+rng.normal(0,c.noise_std_m,left.shape)
    observed_right=true_right+rng.normal(0,c.noise_std_m,true_right.shape)
    if vid==0: observed_right[(observed_right[:,0]>=89)&(observed_right[:,0]<=96),1]-=1.1
    angle=c.rotation_deg+rng.normal(0,.05)
    translation=np.array([c.translation_x_m+rng.normal(0,.04),c.translation_y_m+rng.normal(0,.04)])
    raw_left=rigid_transform(observed_left,angle,translation)
    raw_right=rigid_transform(observed_right,angle,translation)
    n=max(1,int(len(raw_right)*c.outlier_ratio)); out=np.c_[rng.uniform(0,c.road_length_m,n),rng.uniform(-11,8,n)]
    return raw_left,raw_right,out

def _longest(mask,spacing):
    best=cur=0
    for v in mask: cur=cur+1 if v else 0; best=max(best,cur)
    return best*spacing

def run_pipeline(c=None):
    c=c or DemoConfig(); g=map_geometry(c); old=g["old_right"]; stable=(old[:,0]<c.change_start_m-5)|(old[:,0]>c.change_end_m+5); vehicles=[]; aligned=[]
    for vid in range(c.vehicle_count):
        raw_left,raw_right,out=_sample(c,g["left"],g["true_right"],vid)
        source=np.vstack((raw_left,raw_right[stable])); target=np.vstack((g["left"],old[stable])); r,t=estimate_rigid_transform(source,target)
        aligned_left=raw_left@r.T+t; aligned_right=raw_right@r.T+t
        before=float(np.sqrt(np.mean(np.sum((source-target)**2,1)))); after_source=np.vstack((aligned_left,aligned_right[stable])); after=float(np.sqrt(np.mean(np.sum((after_source-target)**2,1))))
        vehicles.append({"vehicle_id":vid+1,"raw_left_boundary":raw_left,"raw_boundary":raw_right,"outliers":out,"aligned_left_boundary":aligned_left,"aligned_boundary":aligned_right,"before_rmse_m":before,"after_rmse_m":after,"estimated_translation_m":t,"estimated_rotation_deg":float(np.rad2deg(np.arctan2(r[1,0],r[0,0])))})
        aligned.append(aligned_right)
    stack=np.stack(aligned); offsets=old[:,1][None,:]-stack[:,:,1]; votes=np.sum(offsets>c.change_threshold_m,0); confirmed=votes>=min(c.min_confirming_vehicles,c.vehicle_count); spacing=float(np.median(np.diff(old[:,0])))
    if _longest(confirmed,spacing)<c.min_change_length_m: confirmed[:]=False
    consensus=np.median(stack,0); updated=old.copy(); updated[confirmed]=consensus[confirmed]; center=(g["left"]+updated)/2
    truth=g["profile"]>(c.change_threshold_m/max(c.boundary_shift_m,1e-6)); tp=int(np.sum(confirmed&truth)); fp=int(np.sum(confirmed&~truth)); fn=int(np.sum(~confirmed&truth)); precision=tp/(tp+fp) if tp+fp else 1.; recall=tp/(tp+fn) if tp+fn else 1.; f1=2*precision*recall/(precision+recall) if precision+recall else 0.
    error=np.linalg.norm(updated-g["true_right"],axis=1); width=g["left"][:,1]-updated[:,1]; topology=bool(width.min()>5 and width.max()<14)
    if np.any(confirmed):
        ix=np.flatnonzero(confirmed); start,end=float(old[ix[0],0]),float(old[ix[-1],0]); mean=float(np.mean(offsets[:,confirmed])); agree=float(np.mean(votes[confirmed]/c.vehicle_count)); cont=min(1.,_longest(confirmed,spacing)/max(c.change_end_m-c.change_start_m,1)); geom=min(1.,abs(mean)/max(c.boundary_shift_m,.01)); align=max(0.,1-np.mean([v["after_rmse_m"] for v in vehicles])/.5); confidence=.35*geom+.25*agree+.2*cont+.2*align
    else: start=end=mean=confidence=0.
    has_cross_vehicle_confirmation=c.vehicle_count>=2 and c.min_confirming_vehicles>=2
    decision="AUTO_UPDATE" if np.any(confirmed) and confidence>=.75 and topology and has_cross_vehicle_confirmation else "MANUAL_REVIEW"
    metrics={"precision":precision,"recall":recall,"f1":f1,"mean_geometry_error_m":float(error.mean()),"p95_geometry_error_m":float(np.percentile(error,95)),"mean_alignment_rmse_before_m":float(np.mean([v["before_rmse_m"] for v in vehicles])),"mean_alignment_rmse_after_m":float(np.mean([v["after_rmse_m"] for v in vehicles])),"topology_complete":topology,"road_width_min_m":float(width.min()),"road_width_max_m":float(width.max())}
    record={"update_id":datetime.now(timezone.utc).strftime("update_%Y%m%d_%H%M%S"),"element_id":"road_boundary_right_001","change_type":"boundary_shift","start_s_m":start,"end_s_m":end,"mean_offset_m":mean,"observation_count":c.vehicle_count,"confidence":float(confidence),"decision":decision,"source_version":"v1.0","target_version":"v1.1-candidate"}
    return {"config":c,"geometry":g,"vehicles":vehicles,"votes":votes,"confirmed_mask":confirmed,"consensus_boundary":consensus,"updated_right":updated,"updated_center":center,"metrics":metrics,"update_record":record}

def export_outputs(result,output_dir):
    out=Path(output_dir); out.mkdir(parents=True,exist_ok=True); g=result["geometry"]
    def feature(i,coords,role): return {"type":"Feature","id":i,"properties":{"role":role},"geometry":{"type":"LineString","coordinates":coords.round(4).tolist()}}
    geo={"type":"FeatureCollection","properties":{"map_version":"v1.1-candidate","coordinate_system":"local_meters"},"features":[feature("road_boundary_left_001",g["left"],"left_boundary"),feature("road_boundary_right_001",result["updated_right"],"right_boundary"),feature("road_centerline_001",result["updated_center"],"centerline")]}
    paths=[out/"updated_map.geojson",out/"update_record.json",out/"evaluation_report.json"]
    paths[0].write_text(json.dumps(geo,ensure_ascii=False,indent=2),encoding="utf-8"); paths[1].write_text(json.dumps(result["update_record"],ensure_ascii=False,indent=2),encoding="utf-8"); paths[2].write_text(json.dumps({"config":asdict(result["config"]),"metrics":result["metrics"]},ensure_ascii=False,indent=2),encoding="utf-8")
    return paths
