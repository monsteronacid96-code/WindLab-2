import argparse,json
from geometry import load_model
p=argparse.ArgumentParser()
p.add_argument('model'); p.add_argument('--units'); p.add_argument('--scale',type=float,default=1); p.add_argument('--step-mesh-mm',type=float,default=5)
a=p.parse_args(); g=load_model(a.model,a.units,a.step_mesh_mm); g.set_scale(a.scale); print(json.dumps(g.report(),indent=2))
