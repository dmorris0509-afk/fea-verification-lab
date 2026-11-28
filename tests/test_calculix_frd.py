import sys, tempfile, unittest, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fea_lab.calculix_frd import read_frd_nodal_blocks, export_frd_stress_csv
from fea_lab.stress_audit import audit_stress_csv

def rec(node, vals):
    return ' -1' + f'{node:10d}' + ''.join(f'{v:12.5E}' for v in vals)

class CalculixFrdTests(unittest.TestCase):
    def test_reads_disp_and_stress_last_increment(self):
        frd='''  100C         1 0.10000E+01        2    0    1           0
 -4  DISP        3    1
 -5  D1           1    1    1    0
 -5  D2           1    1    2    0
 -5  D3           1    1    3    0
'''+rec(1,(0,0,-.001))+'\n'+rec(2,(0,0,-.002))+'\n -3\n -4  STRESS      6    1\n'+''.join(f' -5  {n:<8} 1 1 {i} 0\n' for i,n in enumerate(('SXX','SYY','SZZ','SXY','SYZ','SZX'),1))+rec(1,(100,0,0,0,0,0))+'\n'+rec(2,(200,0,0,0,0,0))+'\n -3\n 9999\n'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'beam.frd'; p.write_text(frd)
            got=read_frd_nodal_blocks(p)
            self.assertEqual(got['DISP'][2],(0.0,0.0,-.002))
            self.assertEqual(got['STRESS'][1],(100.0,0.0,0.0,0.0,0.0,0.0))

    def test_export_stress_to_audit_schema(self):
        frd='  100C\n -4  STRESS      6    1\n'+rec(17,(100,0,0,0,0,0))+'\n -3\n'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.frd'; out=Path(d)/'stress.csv'; p.write_text(frd)
            result=export_frd_stress_csv(p,out)
            self.assertEqual(result['identifier_kind'],'node_id')
            audit=audit_stress_csv(out)
            self.assertEqual(audit['element_count'],1)
            self.assertEqual(audit['maximum_von_mises'],100)

    def test_reads_calculix_disp_header_with_non_numeric_all_descriptor(self):
        frd = (
            '  100C\n'
            ' -4  DISP        4    1\n'
            ' -5  D1          1    2    1    0\n'
            ' -5  D2          1    2    2    0\n'
            ' -5  D3          1    2    3    0\n'
            ' -5  ALL         1    2    0    0    1ALL\n'
            + rec(7, (1.25, -2.5, 3.75)) + '\n -3\n'
            + ' -4  STRESS      6    1\n'
            + ''.join(
                f' -5  {name:<8} 1 1 {i} 0\n'
                for i, name in enumerate(('SXX','SYY','SZZ','SXY','SYZ','SZX'), 1)
            )
            + rec(7, (10, 20, 30, 4, 5, 6)) + '\n -3\n 9999\n'
        )
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'realistic.frd'
            p.write_text(frd)
            got = read_frd_nodal_blocks(p)
            self.assertEqual(got['DISP'][7], (1.25, -2.5, 3.75))
            self.assertEqual(got['STRESS'][7], (10, 20, 30, 4, 5, 6))

    def test_rejects_missing_requested_dataset(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.frd'; p.write_text('  100C\n -4  DISP        3    1\n -3\n')
            with self.assertRaises(ValueError): read_frd_nodal_blocks(p)

if __name__=='__main__': unittest.main()
