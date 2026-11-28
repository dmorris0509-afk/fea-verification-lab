import tempfile
import unittest
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fea_lab.external import GmshMesh, read_gmsh_msh22, write_calculix_deck, write_gmsh_geometry, validate_mesh
from fea_lab.model import BeamModel

MODEL = BeamModel(1.0, 0.05, 0.10, 200e9, 1000.0)

class ExternalAdapterTests(unittest.TestCase):
    def test_geo_generation(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_gmsh_geometry(MODEL, Path(d) / "beam.geo", 0.02)
            text = p.read_text()
            self.assertIn('Mesh 3;', text)
            self.assertIn('Mesh.MshFileVersion = 2.2;', text)

    def test_msh22_import(self):
        fixture = '''$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$Nodes\n4\n1 0 0 0\n2 1 0 0\n3 0 1 0\n4 0 0 1\n$EndNodes\n$Elements\n1\n1 4 2 0 1 1 2 3 4\n$EndElements\n'''
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "tiny.msh"
            p.write_text(fixture)
            mesh = read_gmsh_msh22(p)
            self.assertEqual(len(mesh.nodes), 4)
            self.assertEqual(mesh.tetrahedra[1], (1, 2, 3, 4))

    def test_calculix_deck_uses_distributed_top_pressure(self):
        nodes = {
            1:(0,-0.025,-0.05), 2:(1,-0.025,-0.05), 3:(1,0.025,-0.05), 4:(0,0.025,-0.05),
            5:(0,-0.025,0.05), 6:(1,-0.025,0.05), 7:(1,0.025,0.05), 8:(0,0.025,0.05),
        }
        tets = {1:(1,2,3,7), 2:(1,3,4,7), 3:(1,4,8,7), 4:(1,8,5,7), 5:(1,5,6,7), 6:(1,6,2,7)}
        mesh = GmshMesh(nodes, tets)
        with tempfile.TemporaryDirectory() as d:
            p = write_calculix_deck(MODEL, mesh, Path(d) / "beam.inp")
            text = p.read_text()
            self.assertIn('*ELEMENT, TYPE=C3D4', text)
            self.assertIn('*BOUNDARY', text)
            self.assertIn('*DLOAD', text)
            self.assertNotIn('*CLOAD', text)
            pressure_lines = [line for line in text.splitlines() if ', P' in line]
            self.assertTrue(pressure_lines)
            self.assertTrue(all(line.endswith(', 20000') for line in pressure_lines))


    def test_mesh_quality_gate_valid_box(self):
        # Eight corners of the benchmark solid, decomposed into six tetrahedra.
        nodes = {
            1:(0,-0.025,-0.05), 2:(1,-0.025,-0.05),
            3:(1,0.025,-0.05), 4:(0,0.025,-0.05),
            5:(0,-0.025,0.05), 6:(1,-0.025,0.05),
            7:(1,0.025,0.05), 8:(0,0.025,0.05),
        }
        tets = {
            1:(1,2,3,7), 2:(1,3,4,7), 3:(1,4,8,7),
            4:(1,8,5,7), 5:(1,5,6,7), 6:(1,6,2,7),
        }
        report = validate_mesh(MODEL, GmshMesh(nodes, tets))
        self.assertEqual(report['status'], 'PRE_SOLVER_CHECKS_PASS')
        self.assertAlmostEqual(report['mesh_volume_m3'], MODEL.length_m*MODEL.width_m*MODEL.height_m)
        self.assertAlmostEqual(report['applied_resultant_n'], 1000.0)
        self.assertAlmostEqual(report['loaded_surface_area_m2'], 0.05)
        self.assertAlmostEqual(report['load_resultant_centroid_x_m'], 0.5)
        self.assertAlmostEqual(report['expected_root_bending_moment_nm'], 500.0)

    def test_mesh_quality_gate_rejects_wrong_bounds(self):
        mesh = GmshMesh({1:(0,0,0),2:(0.5,0,0),3:(0,0.05,0),4:(0,0,0.1)}, {1:(1,2,3,4)})
        with self.assertRaises(ValueError):
            validate_mesh(MODEL, mesh)

    def test_mesh_quality_gate_rejects_negative_orientation(self):
        nodes = {1:(0,0,0), 2:(1,0,0), 3:(0,1,0), 4:(0,0,1)}
        mesh = GmshMesh(nodes, {1:(1,3,2,4)})
        with self.assertRaises(ValueError):
            validate_mesh(MODEL, mesh)

if __name__ == '__main__':
    unittest.main()
