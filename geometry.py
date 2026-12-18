"""Geometry in SI units; original vertices never modified."""
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET
import numpy as np
import trimesh

UNITS = {'micron':1e-6,'millimeter':1e-3,'centimeter':.01,'meter':1.,'inch':.0254,'foot':.3048,'mm':.001,'cm':.01,'m':1.,'in':.0254,'ft':.3048}

class Geometry:
    def __init__(self, mesh, source_units):
        if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
            raise ValueError('Empty or invalid geometry')
        self._original = mesh.copy()
        self.source_units = source_units
        self.set_scale(1)

    def set_scale(self, factor):
        factor = np.broadcast_to(np.asarray(factor,dtype=float),(3,)).copy()
        if not np.isfinite(factor).all() or (factor<=0).any():
            raise ValueError('Scale must be finite and positive')
        self._scale = factor

    @property
    def mesh(self):
        mesh = self._original.copy()
        mesh.apply_scale(self._scale)
        return mesh

    @property
    def original_dimensions(self):
        return self._original.extents.copy()

    @property
    def dimensions(self):
        return self.mesh.extents

    def reset_scale(self):
        self.set_scale(1)

    def report(self):
        m = self.mesh
        return dict(source_units=self.source_units, original_dimensions_m=self.original_dimensions.tolist(), dimensions_m=m.extents.tolist(), scale=self._scale.tolist(), surface_area_m2=float(m.area), watertight=bool(m.is_watertight), winding_consistent=bool(m.is_winding_consistent), triangles=len(m.faces))


def _step(path, mesh_size_mm):
    import gmsh
    if gmsh.isInitialized():
        raise RuntimeError('STEP importer requires exclusive Gmsh session')
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal',0)
        gmsh.option.setString('Geometry.OCCTargetUnit','MM')
        gmsh.model.add('import')
        gmsh.model.occ.importShapes(str(path))
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber('Mesh.MeshSizeMax',mesh_size_mm)
        gmsh.option.setNumber('Mesh.ElementOrder',1)
        gmsh.model.mesh.generate(2)
        tags, coords, _ = gmsh.model.mesh.getNodes()
        lookup = {int(t):i for i,t in enumerate(tags)}
        _, nodes = gmsh.model.mesh.getElementsByType(2)
        faces = np.array([lookup[int(t)] for t in nodes],dtype=int).reshape(-1,3)
        mesh = trimesh.Trimesh(vertices=np.asarray(coords).reshape(-1,3)*.001, faces=faces,process=True)
        mesh.remove_unreferenced_vertices()
        return mesh
    finally:
        gmsh.finalize()


def load_model(path, source_units=None, step_mesh_size_mm=5.):
    path = Path(path)
    ext = path.suffix.lower()
    if ext in ('.step','.stp'):
        if source_units is not None: raise ValueError('STEP uses embedded CAD units')
        if not np.isfinite(step_mesh_size_mm) or step_mesh_size_mm<=0: raise ValueError('Invalid mesh size')
        return Geometry(_step(path,step_mesh_size_mm),'STEP embedded units (converted by Gmsh)')
    if ext not in ('.obj','.stl','.3mf'): raise ValueError('Unsupported format')
    if ext == '.3mf':
        if source_units is not None: raise ValueError('3MF uses embedded units')
        with zipfile.ZipFile(path) as z:
            # Resolve the primary model through the package relationship.
            rel = ET.fromstring(z.read('_rels/.rels'))
            targets = [r.attrib['Target'].lstrip('/') for r in rel if r.attrib.get('Type','').endswith('/3dmodel')]
            if len(targets)!=1: raise ValueError('Expected one primary 3MF model')
            root = ET.fromstring(z.read(targets[0]))
            source_units = root.attrib.get('unit','millimeter')
    else:
        source_units = source_units or 'mm'
    if source_units not in UNITS: raise ValueError('Unknown length unit')
    scene = trimesh.load_scene(path, process=False)
    mesh = scene.to_geometry()
    if not isinstance(mesh,trimesh.Trimesh): raise ValueError('No triangle geometry')
    mesh = mesh.copy()
    mesh.apply_scale(UNITS[source_units])
    mesh.merge_vertices(merge_tex=True,merge_norm=True)
    mesh.remove_unreferenced_vertices()
    return Geometry(mesh,source_units)
