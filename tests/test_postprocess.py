import sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fea_lab.postprocess import process_calculix_frd

class PostprocessTests(unittest.TestCase):
    def test_integrated_frd_postprocess(self):
        def rec(node, vals):
            return ' -1'+f'{node:10d}'+''.join(f'{v:12.5E}' for v in vals)
        frd=('  100C\n -4  DISP        3    1\n'+rec(1,(0,0,-.001))+'\n -3\n'
             +' -4  STRESS      6    1\n'+rec(1,(100,0,0,0,0,0))+'\n -3\n 9999\n')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.frd'; p.write_text(frd)
            result=process_calculix_frd(p,Path(d)/'out')
            self.assertEqual(result['status'],'FRD_POSTPROCESS_PASS')
            self.assertEqual(result['displacement_records'],1)
            self.assertEqual(result['stress_component_audit']['maximum_von_mises'],100)
            self.assertTrue((Path(d)/'out/nodal_displacement.csv').exists())

if __name__=='__main__': unittest.main()
