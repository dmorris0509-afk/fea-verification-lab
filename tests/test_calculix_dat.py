import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from fea_lab.calculix_dat import read_integration_point_results, export_integration_point_csv, audit_integration_point_results

FIXTURE = '''
                        S T E P       1

                                INCREMENT     1

 global coordinates (elem, integ.pnt.,x,y,z) for set EALL and time  0.1000000E+01

         101   1  2.500000E-01  0.000000E+00  0.000000E+00
         102   1  7.500000E-01  0.000000E+00  0.000000E+00

 stresses (elem, integ.pnt.,sxx,syy,szz,sxy,sxz,syz) for set EALL and time  0.1000000E+01

         101   1  1.000000E+02  0.000000E+00  0.000000E+00  0.000000E+00  0.000000E+00  0.000000E+00
         102   1 -2.000000E+02  0.000000E+00  0.000000E+00  0.000000E+00  0.000000E+00  0.000000E+00
'''

class CalculixDatTests(unittest.TestCase):
    def test_parses_and_joins_element_ip_coordinates_and_stress(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.dat'; p.write_text(FIXTURE)
            rows = read_integration_point_results(p)
            self.assertEqual(len(rows), 2)
            self.assertEqual((rows[0].element_id, rows[0].integration_point), (101, 1))
            self.assertEqual(rows[0].x, 0.25)
            self.assertEqual(rows[0].sxx, 100.0)
            self.assertAlmostEqual(rows[1].von_mises_pa, 200.0)

    def test_audits_coverage_and_exports_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.dat'; p.write_text(FIXTURE)
            rows = read_integration_point_results(p)
            audit = audit_integration_point_results(rows, {101, 102})
            self.assertEqual(audit['status'], 'INTEGRATION_POINT_STRESS_AUDIT_PASS')
            self.assertEqual(audit['maximum_element_id'], 102)
            out = Path(d) / 'ip.csv'
            result = export_integration_point_csv(rows, out)
            self.assertEqual(result['records'], 2)
            self.assertIn('integration_point', out.read_text())

    def test_rejects_coordinate_stress_key_mismatch(self):
        dat = FIXTURE.replace('         102   1 -2.000000E+02', '         103   1 -2.000000E+02')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.dat'; p.write_text(dat)
            with self.assertRaisesRegex(ValueError, 'keys differ'):
                read_integration_point_results(p)

    def test_rejects_unexpected_record_shape(self):
        dat = FIXTURE.replace('         101   1  2.500000E-01  0.000000E+00  0.000000E+00', '         101   1  2.500000E-01  0.000000E+00')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'x.dat'; p.write_text(dat)
            with self.assertRaisesRegex(ValueError, 'Unsupported COORD record'):
                read_integration_point_results(p)

if __name__ == '__main__':
    unittest.main()
