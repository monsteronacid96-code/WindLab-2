import unittest,tempfile
from pathlib import Path
import numpy as np
import trimesh
from geometry import load_model
class GeometryTests(unittest.TestCase):
    def test_formats(self):
        with tempfile.TemporaryDirectory() as d:
            for ext in ['stl','obj','3mf']:
                with self.subTest(ext=ext):
                    p=Path(d)/('box.'+ext)
                    m=trimesh.creation.box(extents=[100,200,300]); m.export(p)
                    g=load_model(p)
                    np.testing.assert_allclose(g.dimensions,[.1,.2,.3])
                    g.set_scale(2); np.testing.assert_allclose(g.dimensions,[.2,.4,.6]); g.set_scale(3); np.testing.assert_allclose(g.dimensions,[.3,.6,.9]); g.reset_scale(); np.testing.assert_allclose(g.dimensions,[.1,.2,.3]); self.assertTrue(g.report()['watertight'])
    def test_units_and_scale(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'box.obj'; trimesh.creation.box().export(p)
            g=load_model(p,'m'); g.set_scale([1,2,3]); np.testing.assert_allclose(g.dimensions,[1,2,3]); self.assertRaises(ValueError,g.set_scale,0)
