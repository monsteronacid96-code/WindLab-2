import unittest
import numpy as np
from lbm import Solver,atmosphere,grid
import trimesh
class Tests(unittest.TestCase):
 def test_atmosphere(self): self.assertAlmostEqual(atmosphere(0)[0],1.225,places=3)
 def test_uniform(self):
  s=Solver(np.zeros((12,8,8),bool));
  for _ in range(10): s.step()
  r,v=s.fields(); np.testing.assert_allclose(r,1,atol=1e-5); np.testing.assert_allclose(v[0],.06,atol=1e-5)
 def test_obstacle(self):
  a=np.zeros((24,12,12),bool); a[9:13,4:8,4:8]=True; s=Solver(a)
  for _ in range(30): s.step()
  r,v=s.fields(); self.assertTrue(np.isfinite(v).all()); self.assertTrue((v[:,a]==0).all()); self.assertGreater(np.max(abs(v[0][~a]-.06)),.001)
if __name__=='__main__': unittest.main()
