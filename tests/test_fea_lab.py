import math
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fea_lab.model import BeamModel
from fea_lab.reference import maximum_bending_stress, tip_deflection
from fea_lab.solver import solve
from fea_lab.verify import verify


class BeamFEATests(unittest.TestCase):
    def setUp(self):
        self.model = BeamModel(1.0, 0.05, 0.10, 200e9, 1000.0)

    def test_section_property(self):
        self.assertTrue(math.isclose(self.model.second_moment_area_m4, 0.05 * 0.1**3 / 12))

    def test_tip_deflection_matches_closed_form(self):
        result = solve(self.model, 4)
        self.assertTrue(math.isclose(result.tip_deflection_m, tip_deflection(self.model), rel_tol=1e-9))

    def test_root_reactions_balance_uniform_load(self):
        result = solve(self.model, 4)
        self.assertTrue(math.isclose(result.reaction_vertical_n, -1000.0, rel_tol=1e-9))
        self.assertTrue(math.isclose(result.reaction_moment_nm, -500.0, rel_tol=1e-9))

    def test_verification_passes_at_refined_mesh(self):
        assessment = verify(self.model, solve(self.model, 8))
        self.assertEqual(assessment["status"], "PASS", assessment)

    def test_stress_reference(self):
        self.assertTrue(math.isclose(maximum_bending_stress(self.model), 6e6, rel_tol=1e-12))

    def test_rejects_invalid_mesh(self):
        with self.assertRaises(ValueError):
            solve(self.model, 0)


if __name__ == "__main__":
    unittest.main()
