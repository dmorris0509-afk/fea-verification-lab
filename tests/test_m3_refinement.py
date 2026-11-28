import sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fea_lab.external import write_gmsh_geometry
from fea_lab.model import BeamModel

class M3RefinementTests(unittest.TestCase):
    def setUp(self):
        self.model=BeamModel.from_json(ROOT/'examples/benchmark.json')
    def test_local_box_field_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            p=write_gmsh_geometry(self.model,Path(d)/'m3.geo',.025,{
              'x_min':0,'x_max':.15,'y_min':-.025,'y_max':.025,
              'z_min':-.05,'z_max':.05,'size_m':.0125,'thickness_m':.05})
            t=p.read_text()
            self.assertIn('Field[1] = Box;',t)
            self.assertIn('Background Field = 1;',t)
            self.assertIn('Field[1].VIn = 0.0125;',t)
    def test_rejects_local_size_not_finer_than_global(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'finer than global'):
                write_gmsh_geometry(self.model,Path(d)/'bad.geo',.025,{
                  'x_min':0,'x_max':.15,'y_min':-.025,'y_max':.025,
                  'z_min':-.05,'z_max':.05,'size_m':.03})
    def test_rejects_refinement_box_outside_beam(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'inside the beam'):
                write_gmsh_geometry(self.model,Path(d)/'bad.geo',.025,{
                  'x_min':0,'x_max':1.1,'y_min':-.025,'y_max':.025,
                  'z_min':-.05,'z_max':.05,'size_m':.0125})
if __name__=='__main__': unittest.main()
