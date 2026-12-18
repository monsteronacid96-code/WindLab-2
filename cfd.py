"""OpenCFD OpenFOAM v2412 steady external flow case generator (SI)."""
import argparse, json, math, shlex, subprocess, platform
from pathlib import Path
import numpy as np
from physics import Environment, Atmosphere, Wind
from assembly import load_assembly

def fmt(v): return '('+' '.join(f'{x:.12g}' for x in v)+')'
def write(root,name,body,cls='dictionary'):
    p=root/name; p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(f'FoamFile\n{{ version 2.0; format ascii; class {cls}; object {p.name}; }}\n'+body+'\n')

def generate(assembly, env, destination, resolution=20, vehicle=False):
    root=Path(destination)
    if root.exists(): raise ValueError('Choose a new case directory')
    if not 8<=resolution<=80: raise ValueError('Resolution must be 8–80')
    u=env.wind.velocity; speed=np.linalg.norm(u)
    if not 0<speed<100: raise ValueError('Use wind speed between 0 and 100 m/s')
    if vehicle and abs(u[2])>1e-8: raise ValueError('Vehicle mode requires horizontal wind')
    meshes=[p.mesh for p in assembly.parts.values() if p.visible]
    if not meshes or any(not m.is_volume for m in meshes): raise ValueError('Each visible part must be a closed, outward-wound solid')
    import trimesh
    m=trimesh.util.concatenate(meshes)
    # Rotate coordinates so inlet is always -X. Preserve vertical in vehicle mode.
    ex=u/speed; up=np.array([0.,0.,1.]); ey=np.cross(up,ex)
    if np.linalg.norm(ey)<1e-8: ey=np.cross([0.,1.,0.],ex)
    ey/=np.linalg.norm(ey); ez=np.cross(ex,ey); R=np.stack([ex,ey,ez]); m.vertices=m.vertices@R.T
    lo,hi=m.bounds; L=max(hi-lo); center=(lo+hi)/2
    low=lo-L*np.array([3,3,3]); high=hi+L*np.array([7,3,3]);
    if vehicle: low[2]=lo[2]-.02*L # clearance below lowest geometry; explicit approximation
    n=np.maximum(4,np.ceil((high-low)/L*resolution/4).astype(int)); x,y,z=low; X,Y,Z=high
    vertices=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    root.mkdir(parents=True); (root/'constant/triSurface').mkdir(parents=True); m.export(root/'constant/triSurface/body.stl')
    patches={'inlet':('patch','(0 4 7 3)'), 'outlet':('patch','(1 2 6 5)'), 'sides':('symmetry','(0 1 5 4) (3 7 6 2) (4 5 6 7)'), 'ground':('wall' if vehicle else 'symmetry','(0 3 2 1)')}
    write(root,'system/blockMeshDict','convertToMeters 1;\nvertices ( '+ ' '.join(map(fmt,vertices))+' );\nblocks ( hex (0 1 2 3 4 5 6 7) '+fmt(n)+' simpleGrading (1 1 1) );\nedges ();\nboundary (\n'+'\n'.join(f'{k} {{ type {t}; faces ({f}); }}' for k,(t,f) in patches.items())+'\n); mergePatchPairs ();')
    loc=low+.1*(high-low)
    write(root,'system/snappyHexMeshDict',f'''castellatedMesh true; snap true; addLayers false;
geometry {{ body.stl {{ type triSurfaceMesh; name body; }} }}
castellatedMeshControls {{ maxLocalCells 1000000; maxGlobalCells 2000000; minRefinementCells 0; nCellsBetweenLevels 3; features (); refinementSurfaces {{ body {{ level (2 3); patchInfo {{ type wall; }} }} }} resolveFeatureAngle 30; refinementRegions {{}} locationInMesh {fmt(loc)}; allowFreeStandingZoneFaces true; }}
snapControls {{ nSmoothPatch 3; tolerance 2; nSolveIter 30; nRelaxIter 5; nFeatureSnapIter 10; implicitFeatureSnap true; explicitFeatureSnap false; multiRegionFeatureSnap false; }}
addLayersControls {{ relativeSizes true; layers {{}} expansionRatio 1.2; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedianAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }}
meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.02; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; }}
mergeTolerance 1e-6;''')
    rho=env.atmosphere.density; nu=env.atmosphere.viscosity/rho
    write(root,'constant/transportProperties',f'transportModel Newtonian; nu [0 2 -1 0 0 0 0] {nu};')
    write(root,'constant/turbulenceProperties','simulationType RAS; RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }')
    k=1.5*(.05*speed)**2; omega=math.sqrt(k)/(.09**.25*.07*L); V=fmt([speed,0,0])
    def field(name,dim,val,inlet,outlet,wall,ground=None,vector=False):
        write(root,'0/'+name,f'dimensions {dim}; internalField uniform {val}; boundaryField {{ inlet {{ {inlet} }} outlet {{ {outlet} }} sides {{ type symmetry; }} ground {{ {ground if vehicle else "type symmetry;"} }} body {{ {wall} }} }}','volVectorField' if vector else 'volScalarField')
    fixed=lambda v:f'type fixedValue; value uniform {v};'
    zero='type zeroGradient;'
    field('U','[0 1 -1 0 0 0 0]',V,fixed(V),f'type inletOutlet; inletValue uniform {V}; value uniform {V};',fixed('(0 0 0)'),fixed(V),True)
    field('p','[0 2 -2 0 0 0 0]',0,zero,fixed(0),zero,zero)
    for name,dim,val,w in [('k','[0 2 -2 0 0 0 0]',k,'kqRWallFunction'),('omega','[0 0 -1 0 0 0 0]',omega,'omegaWallFunction'),('nut','[0 2 -1 0 0 0 0]',0,'nutkWallFunction')]:
        wall=f'type {w}; value uniform {val};'; field(name,dim,val,'type calculated; value uniform 0;' if name=='nut' else fixed(val),'type calculated; value uniform 0;' if name=='nut' else f'type inletOutlet; inletValue uniform {val}; value uniform {val};',wall,wall)
    write(root,'system/fvSchemes','ddtSchemes { default steadyState; } gradSchemes { default Gauss linear; } divSchemes { default none; div(phi,U) bounded Gauss upwind; div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; } laplacianSchemes { default Gauss linear corrected; } interpolationSchemes { default linear; } snGradSchemes { default corrected; } wallDist { method meshWave; }')
    write(root,'system/fvSolution','solvers { p { solver GAMG; tolerance 1e-7; relTol 0.05; smoother GaussSeidel; } "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-7; relTol 0.1; } } SIMPLE { nNonOrthogonalCorrectors 1; residualControl { p 1e-5; U 1e-5; k 1e-5; omega 1e-5; } } relaxationFactors { fields { p 0.3; } equations { U 0.7; k 0.7; omega 0.7; } }')
    write(root,'system/controlDict',f'''application simpleFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 1000; deltaT 1; writeControl timeStep; writeInterval 100; purgeWrite 0; writeFormat ascii; runTimeModifiable true;
functions {{ loads {{ type forces; libs (forces); patches (body); rho rhoInf; rhoInf {rho}; CofR (0 0 0); writeControl timeStep; writeInterval 1; }} }}''')
    (root/'metadata.json').write_text(json.dumps({'world_to_solver':R.tolist(),'density':rho,'speed':speed,'vehicle':vehicle,'ground_clearance_m':.02*L if vehicle else None,'moment_origin_world_m':[0,0,0]},indent=2))
    (root/'case.foam').touch()
    (root/'run.sh').write_text('''#!/bin/bash
set -eo pipefail
source "${FOAM_BASHRC:-/usr/lib/openfoam/openfoam2412/etc/bashrc}"
cd "$(dirname "$0")"
blockMesh | tee log.blockMesh
snappyHexMesh -overwrite | tee log.snappyHexMesh
checkMesh -allTopology -allGeometry | tee log.checkMesh
grep -q 'Mesh OK' log.checkMesh || { echo 'Mesh validation failed'; exit 1; }
simpleFoam | tee log.simpleFoam
''')
    return root

def run_case(root):
    root=Path(root).resolve()
    from native_solver import run_native
    run_native(root)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('model'); p.add_argument('case'); p.add_argument('--units'); p.add_argument('--speed',type=float,default=33); p.add_argument('--altitude',type=float,default=0); p.add_argument('--temperature',type=float,default=15); p.add_argument('--azimuth',type=float,default=0); p.add_argument('--elevation',type=float,default=0); p.add_argument('--vehicle',action='store_true'); p.add_argument('--run',action='store_true'); a=p.parse_args()
    root=generate(load_assembly(a.model,a.units),Environment(Atmosphere(a.altitude,a.temperature),Wind(a.speed,a.azimuth,a.elevation)),a.case,vehicle=a.vehicle)
    print('Generated',root)
    if a.run: run_case(root)
