import sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from fea_lab.stress_audit import von_mises, audit_stress_csv, compare_mesh_levels
class StressAuditTests(unittest.TestCase):
 def test_uniaxial_von_mises(self): self.assertAlmostEqual(von_mises(100,0,0,0,0,0),100)
 def test_audit_csv_and_supplied_invariant(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'s.csv'; p.write_text('element_id,sx,sy,sz,txy,tyz,tzx,von_mises\n1,100,0,0,0,0,0,100\n')
   r=audit_stress_csv(p); self.assertEqual(r['element_count'],1); self.assertEqual(r['maximum_von_mises'],100)
 def test_bad_supplied_invariant_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'s.csv'; p.write_text('element_id,sx,sy,sz,txy,tyz,tzx,von_mises\n1,100,0,0,0,0,0,90\n')
   with self.assertRaises(ValueError): audit_stress_csv(p)
 def test_mesh_comparison(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'m.csv'; p.write_text('mesh_size,maximum_von_mises\n0.2,90\n0.1,99\n0.05,100\n')
   r=compare_mesh_levels(p,tolerance=.02); self.assertEqual(r['status'],'MESH_CONVERGENCE_TOLERANCE_MET')
if __name__=='__main__': unittest.main()
