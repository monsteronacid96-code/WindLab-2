import unittest
import numpy as np
import trimesh
from assembly import Part,Assembly
class TestAssembly(unittest.TestCase):
    def test_move_rotate_reset(self):
        p=Part('box',trimesh.creation.box(),'m'); original=p.mesh.vertices.copy()
        p.move([2,0,0]); p.set_axis([0,0,1],[0,0,0]); p.rotate(90)
        np.testing.assert_allclose(p.mesh.centroid,[0,2,0],atol=1e-8)
        p.reset(); np.testing.assert_allclose(p.mesh.vertices,original)
    def test_group(self):
        a=Part('a',trimesh.creation.box(),'m'); b=Part('b',trimesh.creation.box(),'m'); b.move([2,0,0]); g=Assembly([a,b]); g.rotate_group([0,1],90,[0,0,1],[0,0,0]); np.testing.assert_allclose(b.mesh.centroid,[0,2,0],atol=1e-8)
    def test_scale_lock(self):
        p=Part('a',trimesh.creation.box(),'m'); p.set_scale([2,3,4]); np.testing.assert_allclose(p.dimensions,[2,3,4]); p.locked=True
        with self.assertRaises(ValueError): p.move([1,0,0])
        with self.assertRaises(ValueError): p.set_scale(1)
