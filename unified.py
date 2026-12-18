"""Connect WindLab assemblies and atmospheric physics to the independent LBM."""
import argparse, json
from pathlib import Path
import numpy as np
from assembly import load_assembly
from physics import Atmosphere, Wind, Environment
from lbm import Solver, grid, export_vtk

UNITS={'m/s':1,'km/h':1/3.6,'ft/s':.3048,'mph':.44704}

def simulate(assembly, env, output, resolution=20, steps=100, tau=.56, backend='cpu', progress=print, cancel=lambda:False, result_callback=None):
    speed=env.wind.speed_m_s; air=env.atmosphere
    if not 0<speed<=.3*np.sqrt(1.4*287.05*air.temperature_k) or steps<1: raise ValueError('Require positive speed, Mach <= 0.3 and positive steps')
    if backend not in ('cpu','gpu'): raise ValueError('Unknown backend')
    # Rows form an orthonormal world-to-wind basis; positive azimuth is toward +Y.
    a,e=np.deg2rad([env.wind.azimuth_deg,env.wind.elevation_deg]); R=np.array([[np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)],[-np.sin(a),np.cos(a),0],[-np.sin(e)*np.cos(a),-np.sin(e)*np.sin(a),np.cos(e)]])
    mesh=assembly.combined_mesh(); length=float(max(mesh.extents)); T=np.eye(4); T[:3,:3]=R; mesh.apply_transform(T)
    if not mesh.is_watertight or not mesh.is_winding_consistent: raise ValueError('Visible geometry must be watertight and consistently wound')
    solid,lo,dx=grid(mesh,resolution); solver=Solver(solid,tau,backend=backend)
    info={'cells':int(solid.size),'solid_cells':int(solid.sum()),'spacing_m':float(dx),'environment':env.solver_inputs(),'world_to_wind':R.tolist(),'physical_Re':env.reynolds(length),'simulated_Re':solver.u*length/dx/((tau-.5)/3),'backend':backend,'steps':steps,'warning':'Experimental stationary-wall LBM; periodic transverse boundaries, Reynolds mismatch, no validated forces or turbulence.'}
    progress(json.dumps(info,indent=2))
    for i in range(steps):
        if cancel(): raise InterruptedError('Simulation cancelled')
        solver.step()
        if i%25==0 or i==steps-1:
            r,v=map(solver.host,solver.fields())
            if not np.isfinite(r).all() or r.min()<=0 or not np.isfinite(v).all() or np.max(np.linalg.norm(v,axis=0))>.3: raise RuntimeError('Numerical instability')
            progress(f'Step {i+1}/{steps}')
    if result_callback is not None: result_callback((solid,lo,dx,r,v,speed,air.density,solver.u,R))
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    export_vtk(output,solid,lo,dx,r,v,speed,air.density,solver.u)
    output.with_suffix('.json').write_text(json.dumps(info,indent=2)); return info

def main():
    p=argparse.ArgumentParser(); p.add_argument('model'); p.add_argument('--units',default='mm'); p.add_argument('--scale',type=float,default=1); p.add_argument('--speed',type=float,default=33); p.add_argument('--unit',choices=UNITS,default='m/s'); p.add_argument('--altitude',type=float,default=0); p.add_argument('--temperature',type=float,default=15); p.add_argument('--yaw',type=float,default=0); p.add_argument('--pitch',type=float,default=0); p.add_argument('--resolution',type=int,default=20); p.add_argument('--steps',type=int,default=100); p.add_argument('--backend',choices=['cpu','gpu'],default='cpu'); p.add_argument('--output',default='result.vtk'); a=p.parse_args()
    assembly=load_assembly(a.model,a.units if Path(a.model).suffix.lower() in ('.stl','.obj') else None)
    for part in assembly.parts.values():
        part.set_scale(a.scale); part.move(part._original.bounds.mean(axis=0)*(a.scale-1))
    simulate(assembly,Environment(Atmosphere(a.altitude,a.temperature),Wind(a.speed*UNITS[a.unit],a.yaw,a.pitch)),a.output,a.resolution,a.steps,backend=a.backend)
if __name__=='__main__': main()
