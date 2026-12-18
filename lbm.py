"""Experimental D3Q19 BGK lattice Boltzmann solver; SI mapping documented in README."""
import numpy as np
import trimesh
from pathlib import Path
C=np.array([(0,0,0),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,1,0),(-1,-1,0),(1,-1,0),(-1,1,0),(1,0,1),(-1,0,-1),(1,0,-1),(-1,0,1),(0,1,1),(0,-1,-1),(0,1,-1),(0,-1,1)])
W=np.array([1/3]+[1/18]*6+[1/36]*12)
OPP=[int(np.where((C==-c).all(axis=1))[0][0]) for c in C]
def atmosphere(h):
    if not 0<=h<=11000: raise ValueError('Altitude must be 0–11000 m')
    t=288.15-.0065*h; p=101325*(t/288.15)**5.25588
    return p/(287.05*t),1.458e-6*t**1.5/(t+110.4),t

def load_model(path,scale=1):
    if scale<=0: raise ValueError('Scale must be positive')
    if Path(path).suffix.lower() in ('.step','.stp'):
        import cadquery as cq
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/'mesh.stl'); cq.exporters.export(cq.importers.importStep(str(path)),p,tolerance=.1,angularTolerance=.1)
            mesh=trimesh.load(p,force='mesh')
    else: mesh=trimesh.load(path,force='mesh')
    mesh.apply_scale(scale)
    if not mesh.is_watertight: raise ValueError('Model must be watertight; repair geometry before importing.')
    if not mesh.is_winding_consistent: raise ValueError('Inconsistent surface winding')
    return mesh

def grid(mesh,n=64):
    # x aligned wind tunnel; equal spacing, generous padding
    if not 12<=n<=256: raise ValueError('Resolution must be 12–256 cells along longest model dimension')
    extent=mesh.extents; dx=max(extent)/n
    lo=mesh.bounds[0]-np.array([.75,.6,.6])*max(extent)
    hi=mesh.bounds[1]+np.array([1.5,.6,.6])*max(extent)
    shape=np.ceil((hi-lo)/dx).astype(int)
    if np.prod(shape)>8_000_000: raise ValueError('Grid exceeds prototype 8 million cell safety limit')
    solid=np.zeros(tuple(shape),bool)
    # Surface subdivision and flood-fill voxelization; staircase approximation.
    vox=mesh.voxelized(dx).fill()
    idx=np.floor((vox.points-lo)/dx).astype(int)
    valid=((idx>=0)&(idx<shape)).all(axis=1)
    solid[tuple(idx[valid].T)]=True
    if not solid.any(): raise ValueError('No solid cells; increase resolution')
    return solid,lo,dx

class Solver:
    def __init__(self,solid,tau=.56,u=.06,backend='cpu'):
        if not .5<tau<=2 or not 0<u<=.1: raise ValueError('Invalid lattice parameters')
        if min(solid.shape)<4 or any(np.any(np.take(solid,[0,-1],axis=i)) for i in range(3)): raise ValueError('Solid must be inside domain')
        if backend=='gpu': import cupy as xp
        else: xp=np
        self.xp=xp; self.solid=xp.asarray(solid); self.tau=tau; self.u=u
        self.f=xp.empty((19,*solid.shape),dtype=xp.float32)
        self.inlet=np.array([w*(1+3*c[0]*u+4.5*(c[0]*u)**2-1.5*u*u) for c,w in zip(C,W)],np.float32)
        for i in range(19): self.f[i].fill(self.inlet[i])
    def fields(self):
        xp=self.xp; rho=self.f.sum(axis=0); vel=xp.stack([sum(int(c[j])*self.f[i] for i,c in enumerate(C) if c[j]) /rho for j in range(3)])
        vel[:,self.solid]=0
        return rho,vel
    def step(self):
        xp=self.xp; rho,v=self.fields(); vv=(v*v).sum(axis=0); post=xp.empty_like(self.f)
        for i,(c,w) in enumerate(zip(C,W)):
            cu=sum(int(c[j])*v[j] for j in range(3)); eq=w*rho*(1+3*cu+4.5*cu*cu-1.5*vv)
            post[i]=self.f[i]+(eq-self.f[i])/self.tau
        for i,c in enumerate(C):
            streamed=xp.roll(post[i],tuple(int(k) for k in c),axis=(0,1,2))
            hit=xp.roll(self.solid,tuple(int(k) for k in c),axis=(0,1,2))
            self.f[i]=xp.where(hit,post[OPP[i]],streamed)
        # equilibrium inlet, zero-gradient outlet; periodic transverse boundaries
        self.f[:,0,:,:]=xp.asarray(self.inlet)[:,None,None]; self.f[:,-1,:,:]=self.f[:,-2,:,:]
    def host(self,a): return a if self.xp is np else self.xp.asnumpy(a)

def export_vtk(path,solid,lo,dx,rho,vel,speed,density,u):
    # legacy structured points, x fastest; cell centers as sample points
    with open(path,'w') as f:
        f.write('# vtk DataFile Version 3.0\nAutoCFD experimental\nASCII\nDATASET STRUCTURED_POINTS\n')
        f.write('DIMENSIONS %d %d %d\n'%solid.shape+'ORIGIN %g %g %g\n'%tuple(lo+dx*.5)+'SPACING %g %g %g\n'%(dx,dx,dx)+'POINT_DATA %d\n'%solid.size)
        for name,a in [('solid',solid),('pressure_gauge_Pa',(rho-1)*density*(speed/u)**2/3)]:
            f.write(f'SCALARS {name} float 1\nLOOKUP_TABLE default\n'); np.savetxt(f,a.ravel(order='F'),fmt='%.7g')
        f.write('VECTORS velocity_m_s float\n'); np.savetxt(f,np.column_stack([x.ravel(order='F') for x in vel])*speed/u,fmt='%.7g')
