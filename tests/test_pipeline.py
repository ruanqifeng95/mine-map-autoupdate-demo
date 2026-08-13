import unittest,numpy as np
from src.pipeline import DemoConfig,run_pipeline
from src.visualization import offset_figure,overview_figure
class TestPipeline(unittest.TestCase):
    def test_default(self):
        r=run_pipeline(); self.assertEqual(r["update_record"]["decision"],"AUTO_UPDATE"); self.assertGreater(r["metrics"]["precision"],.9); self.assertGreater(r["metrics"]["recall"],.85); self.assertLess(r["metrics"]["mean_alignment_rmse_after_m"],.3)
    def test_pose_only(self):
        r=run_pipeline(DemoConfig(boundary_shift_m=0)); self.assertFalse(np.any(r["confirmed_mask"])); self.assertEqual(r["update_record"]["decision"],"MANUAL_REVIEW")
    def test_transient_rejected(self):
        r=run_pipeline(); x=r["geometry"]["old_right"][:,0]; self.assertFalse(np.any(r["confirmed_mask"][(x>=89)&(x<=96)]))
    def test_left_observations_are_aligned(self):
        r=run_pipeline(); errors=[np.sqrt(np.mean(np.sum((v["aligned_left_boundary"]-r["geometry"]["left"])**2,axis=1))) for v in r["vehicles"]]; self.assertLess(float(np.mean(errors)),.3)
    def test_single_vehicle_figures_render(self):
        r=run_pipeline(DemoConfig(vehicle_count=1,min_confirming_vehicles=1)); figures=(overview_figure(r),offset_figure(r))
        self.assertEqual(r["update_record"]["decision"],"MANUAL_REVIEW")
        for figure in figures:
            figure.canvas.draw(); self.assertGreater(len(figure.axes),0)
if __name__=="__main__": unittest.main()
