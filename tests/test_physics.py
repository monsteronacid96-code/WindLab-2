import unittest
import numpy as np
from physics import Atmosphere,Wind,Environment,integrate_loads
class PhysicsTests(unittest.TestCase):
    def test_standard(self):
        a=Atmosphere(); self.assertAlmostEqual(a.density,1.225,places=3); self.assertEqual(a.pressure_pa,101325)
    def test_altitude(self): self.assertLess(Atmosphere(2000).density,Atmosphere().density)
    def test_direction(self): np.testing.assert_allclose(Wind(10,90).velocity,[0,10,0],atol=1e-10)
    def test_vertical(self): np.testing.assert_allclose(Wind(10,0,90).velocity,[0,0,10],atol=1e-10)
    def test_pressure_scaling(self): self.assertAlmostEqual(Environment(wind=Wind(20)).dynamic_pressure,4*Environment().dynamic_pressure)
    def test_zero(self): self.assertEqual(Environment(wind=Wind(0)).reynolds(1),0)
    def test_load(self):
        r=integrate_loads([[[0,0,0],[2,0,0],[0,1,0]]],[100],[[10,0,0]])
        np.testing.assert_allclose(r['force_n'],[10,0,-100]); np.testing.assert_allclose(r['torque_nm'],[-100/3,200/3,-10/3])
    def test_invalid(self):
        with self.assertRaises(ValueError): Wind(-1)
        with self.assertRaises(ValueError): Atmosphere(12000)
        with self.assertRaises(ValueError): integrate_loads([[[0,0,0]]*3],[1])
if __name__=='__main__': unittest.main()
