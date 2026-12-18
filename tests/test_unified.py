import unittest,tempfile
from pathlib import Path
import numpy as np
import trimesh
from assembly import Assembly,Part
from physics import Environment,Atmosphere,Wind
from unified import simulate
class UnifiedTests(unittest.TestCase):
 def test_assembly_to_results(self):
  a=Assembly([Part('box',trimesh.creation.box(),'m')]); a.parts[0].move([1,0,0]); a.parts[0].set_scale(.5)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'out.vtk'; env=Environment(Atmosphere(500,10),Wind(33,30,10)); info=simulate(a,env,p,12,3,progress=lambda x:None)
   self.assertTrue(p.exists()); self.assertTrue(p.with_suffix('.json').exists()); self.assertGreater(info['solid_cells'],0); np.testing.assert_allclose(np.array(info['world_to_wind'])@env.wind.velocity,[33,0,0],atol=1e-10)
