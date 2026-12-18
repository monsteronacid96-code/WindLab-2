import tempfile, unittest, json
from pathlib import Path
import trimesh
from assembly import Assembly, Part
from physics import Environment, Wind
from cfd import generate
class CFDTest(unittest.TestCase):
    def test_case(self):
        with tempfile.TemporaryDirectory() as d:
            root=generate(Assembly([Part('box',trimesh.creation.box(),'m')]),Environment(wind=Wind(33,45)),Path(d)/'case',vehicle=True)
            self.assertTrue((root/'constant/triSurface/body.stl').exists())
            self.assertIn('simpleFoam',(root/'system/controlDict').read_text())
            self.assertIn('33',(root/'0/U').read_text())
            self.assertEqual(json.loads((root/'metadata.json').read_text())['speed'],33)
