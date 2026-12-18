"""Independent part transforms in world coordinates (metres, degrees)."""
import numpy as np
import trimesh
from pathlib import Path
from geometry import UNITS, Geometry
import zipfile
import xml.etree.ElementTree as ET

def vec(v):
    a=np.asarray(v,dtype=float)
    if a.shape!=(3,) or not np.isfinite(a).all(): raise ValueError('Expected finite XYZ vector')
    return a

class Part(Geometry):
    def __init__(self,name,mesh,units):
        super().__init__(mesh,units)
        self.name=name; self.visible=True; self.locked=False
        self.reset_pose()
    def reset_pose(self):
        if self.locked: raise ValueError('Part locked')
        self.pose=np.eye(4); self.pivot=self._original.bounds.mean(axis=0); self.axis=np.array([0.,0.,1.])
    def set_scale(self,factor):
        if getattr(self,'locked',False): raise ValueError('Part locked')
        super().set_scale(factor)
    def move(self,offset):
        if self.locked: raise ValueError('Part locked')
        d=vec(offset); self.pose[:3,3]+=d; self.pivot+=d
    def set_axis(self,axis,pivot=None):
        if self.locked: raise ValueError('Part locked')
        a=vec(axis); n=np.linalg.norm(a)
        if n==0: raise ValueError('Zero axis')
        p=self.pivot if pivot is None else vec(pivot)
        self.axis=a/n; self.pivot=p.copy()
    def rotate(self,degrees):
        if self.locked: raise ValueError('Part locked')
        if not np.isfinite(degrees): raise ValueError('Invalid angle')
        self.pose=trimesh.transformations.rotation_matrix(np.deg2rad(degrees),self.axis,self.pivot)@self.pose
    @property
    def mesh(self):
        m=self._original.copy(); c=self._original.bounds.mean(axis=0)
        m.vertices=(m.vertices-c)*self._scale+c
        m.apply_transform(self.pose); return m
    def reset(self):
        self.reset_pose(); self.reset_scale()

class Assembly:
    def __init__(self,parts):
        self.parts=dict(enumerate(parts))
        if not self.parts: raise ValueError('No parts')
    def rotate_group(self,ids,degrees,axis,pivot):
        parts=[self.parts[i] for i in dict.fromkeys(ids)]
        if any(p.locked for p in parts): raise ValueError('Group contains locked part')
        a=vec(axis); c=vec(pivot)
        if not np.linalg.norm(a) or not np.isfinite(degrees): raise ValueError('Invalid rotation')
        t=trimesh.transformations.rotation_matrix(np.deg2rad(degrees),a,c)
        for p in parts:
            p.pose=t@p.pose; p.pivot=trimesh.transform_points([p.pivot],t)[0]; p.axis=t[:3,:3]@p.axis
    def combined_mesh(self):
        meshes=[p.mesh for p in self.parts.values() if p.visible]
        if not meshes: raise ValueError('No visible parts')
        return trimesh.util.concatenate(meshes)

def load_assembly(path,source_units=None,split_shells=False):
    path=Path(path); ext=path.suffix.lower()
    if ext in ('.step','.stp'):
        if source_units is not None: raise ValueError('STEP uses CAD units')
        from geometry import _step
        # Tessellated disconnected shells, not native CAD assembly hierarchy.
        meshes=_step(path,5.).split(only_watertight=False)
        return Assembly([Part(f'Shell {i+1}',m,'STEP metres') for i,m in enumerate(meshes)])
    if ext not in ('.obj','.stl','.3mf'): raise ValueError('Unsupported format')
    if ext=='.3mf':
        if source_units is not None: raise ValueError('3MF uses embedded units')
        with zipfile.ZipFile(path) as z:
            rel=ET.fromstring(z.read('_rels/.rels'))
            target=next(r.attrib['Target'].lstrip('/') for r in rel if r.attrib.get('Type','').endswith('/3dmodel'))
            source_units=ET.fromstring(z.read(target)).attrib.get('unit','millimeter')
    units=source_units or 'mm'; factor=UNITS[units]
    scene=trimesh.load_scene(path,process=False); parts=[]
    for node in scene.graph.nodes_geometry:
        transform,key=scene.graph[node]; m=scene.geometry[key].copy()
        m.apply_transform(transform); m.apply_scale(factor); m.merge_vertices(merge_tex=True,merge_norm=True); m.remove_unreferenced_vertices()
        shells=m.split(only_watertight=False) if split_shells or ext=='.stl' else [m]
        for i,s in enumerate(shells): parts.append(Part(f'{node} / {i+1}' if len(shells)>1 else str(node),s,units))
    return Assembly(parts)
