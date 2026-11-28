import tempfile, unittest
from pathlib import Path
from fea_lab.judgment import assess_model, write_dashboard, write_json
from fea_lab.model import BeamModel

class JudgmentTests(unittest.TestCase):
    def setUp(self):
        self.model = BeamModel(1.0, .05, .10, 200e9, 1000, .3)
    def test_missing_evidence_returns_review(self):
        result = assess_model(self.model)
        self.assertEqual(result['status'], 'REVIEW')
        codes = {f['code'] for f in result['findings']}
        self.assertIn('ALLOWABLE_STRESS_MISSING', codes)
        self.assertIn('CONVERGENCE_EVIDENCE_MISSING', codes)
    def test_allowable_exceedance_fails(self):
        result = assess_model(self.model, allowable_stress_pa=10e6, observed_max_von_mises_pa=12e6, convergence_change=.01, mesh_min_quality=.3)
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(next(f for f in result['findings'] if f['code']=='ALLOWABLE_COMPARISON')['utilization'], 1.2)
    def test_complete_screening_pass_is_not_certification(self):
        result = assess_model(self.model, allowable_stress_pa=20e6, observed_max_von_mises_pa=10e6, convergence_change=.02, mesh_min_quality=.4)
        self.assertEqual(result['status'], 'SCREENING_PASS')
        self.assertTrue(any('not a certified' in x for x in result['limitations']))
    def test_outputs_written(self):
        result = assess_model(self.model)
        with tempfile.TemporaryDirectory() as d:
            write_json(result, Path(d)/'a.json'); write_dashboard(result, Path(d)/'index.html')
            self.assertTrue((Path(d)/'a.json').exists())
            self.assertIn('Engineering Simulation Evidence', (Path(d)/'index.html').read_text())
    def test_invalid_quality_rejected(self):
        with self.assertRaises(ValueError): assess_model(self.model, mesh_min_quality=1.5)

if __name__ == '__main__': unittest.main()
