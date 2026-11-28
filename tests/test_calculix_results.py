import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from fea_lab.external import GmshMesh
from fea_lab.calculix_results import read_calculix_nodal_block, verify_calculix_equilibrium
from fea_lab.model import BeamModel

MODEL = BeamModel(1.0, 0.05, 0.10, 200e9, 1000.0)
NODES = {
    1:(0,-0.025,-0.05), 2:(1,-0.025,-0.05), 3:(1,0.025,-0.05), 4:(0,0.025,-0.05),
    5:(0,-0.025,0.05), 6:(1,-0.025,0.05), 7:(1,0.025,0.05), 8:(0,0.025,0.05),
}
MESH = GmshMesh(NODES, {1:(1,2,3,7), 2:(1,3,4,7), 3:(1,4,8,7), 4:(1,8,5,7), 5:(1,5,6,7), 6:(1,6,2,7)})

class CalculixResultTests(unittest.TestCase):
    def test_parse_reaction_block_and_verify_equilibrium(self):
        dat = ''' forces (fx,fy,fz) for set FIXED and time 0.1000000E+01

 1  5.000000E+03 0.000000E+00 5.000000E+02
 5 -5.000000E+03 0.000000E+00 5.000000E+02

 displacements (vx,vy,vz) for set TIP and time 0.1000000E+01

 6 0.000000E+00 0.000000E+00 -1.000000E-03
 7 0.000000E+00 0.000000E+00 -1.000000E-03
'''
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'beam.dat'
            p.write_text(dat)
            rows = read_calculix_nodal_block(p, 'forces', 'FIXED')
            self.assertEqual(len(rows), 2)
            report = verify_calculix_equilibrium(MODEL, MESH, p)
            self.assertEqual(report['status'], 'EQUILIBRIUM_PASS')
            self.assertAlmostEqual(report['support_reaction_n']['z'], 1000.0)
            self.assertAlmostEqual(report['support_reaction_moment_nm']['y'], -500.0)
            self.assertAlmostEqual(report['maximum_reported_tip_displacement_m'], 0.001)

    def test_missing_reactions_is_not_zero(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'empty.dat'
            p.write_text('no result block here')
            with self.assertRaises(ValueError):
                verify_calculix_equilibrium(MODEL, MESH, p)

if __name__ == '__main__':
    unittest.main()
