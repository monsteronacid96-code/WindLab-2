import argparse,json
from physics import Atmosphere,Wind,Environment
p=argparse.ArgumentParser(description='WindLab atmospheric physics demo (not CFD)')
for name,default in [('altitude',500),('temperature',15),('speed',12),('azimuth',0),('elevation',0),('length',1)]: p.add_argument('--'+name,type=float,default=default)
a=p.parse_args(); e=Environment(Atmosphere(a.altitude,a.temperature),Wind(a.speed,a.azimuth,a.elevation))
print(json.dumps({**e.solver_inputs(),'dynamic_pressure_pa':e.dynamic_pressure,'power_flux_w_m2':e.power_flux,'reynolds_number':e.reynolds(a.length)},indent=2))
