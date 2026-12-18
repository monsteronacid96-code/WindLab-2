# WindLab — physics foundation v0.1
Windows-compatible Python 3.10+ source. No GPU or WSL required for this module.

Open PowerShell in the extracted windlab directory:

    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe demo.py --altitude 500 --temperature 15 --speed 12 --azimuth 45
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

Coordinates: right-handed XYZ, Z up; azimuth 0 flows toward +X, 90 toward +Y; positive elevation flows upward. Direction is where air travels, not meteorological direction of origin. All geometry must be in metres. Pressure integration assumes outward triangle winding and gauge pressure in Pa. Shear is fluid-on-solid traction. OpenFOAM incompressible pressure may be kinematic (m²/s²) and must be converted before integration.

Atmospheric pressure uses the standard tropospheric profile; selected temperature independently determines local dry-air density and Sutherland viscosity. No humidity or actual weather pressure model. Coefficient forces require externally supplied coefficients. The module does not solve airflow, generate meshes, import CAD, predict surface pressures, or calculate deformation. No engineering validation has been performed. Next stage: mesh import, CFD case generation, solver execution and pressure/traction mapping.

## Geometry v0.2
Install requirements.txt as above. For STEP additionally install requirements-step.txt using pip. STEP uses Gmsh CAD import and surface tessellation; this path is not runtime-tested in the development environment. CAD curves are approximated by triangles. STL/OBJ default to mm; specify --units m (or cm, in, ft) if appropriate. 3MF uses package units and scene transforms. Complex 3MF extensions are not validated. Scaling is relative to the original, about the coordinate origin, and can be reset. Python API supports independent XYZ factors. Reports dimensions in metres, surface area, watertightness and winding consistency; no automatic repair or CFD meshing yet.

```powershell
.\.venv\Scripts\python.exe geometry_demo.py model.stl --units mm --scale 2
.\.venv\Scripts\python.exe geometry_demo.py model.step --step-mesh-mm 2
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## v0.3 assembly API
`from assembly import load_assembly` loads independent scene instances in metres. `a.parts[0].move([.1,0,0])` moves 100 mm; `set_axis([0,0,1],[0,0,0])` sets world axis and pivot; `rotate(45)` rotates in degrees. `a.rotate_group([0,1],45,[0,0,1],[0,0,0])` rotates selected parts together. `reset()` restores imported pose and scale. Scale is about the original part bounding-box centre. Visibility controls combined mesh inclusion. Lock prevents edits. STEP uses disconnected tessellated shells, not CAD hierarchy; OBJ grouping depends on loader, STL has no assembly metadata. No GUI, motion solver or collision detection yet.

## v0.4 CFD integration (experimental)
Target: OpenCFD OpenFOAM v2412 (not Foundation releases). Install WSL2 Ubuntu and the matching OpenCFD distribution using https://www.openfoam.com/download . Verify `simpleFoam`, `blockMesh`, `snappyHexMesh` and `checkMesh` in WSL after sourcing its etc/bashrc. Default script path is /usr/lib/openfoam/openfoam2412/etc/bashrc; edit run.sh if different or set FOAM_BASHRC in Linux. 

From Windows PowerShell, with dependencies installed as above:

    python cfd.py car.stl cases/car33 --units mm --speed 33 --vehicle
    wsl bash -lc 'cd /mnt/c/path/to/windlab/cases/car33 && bash run.sh'

Alternatively add --run to the Python command to generate and execute a new case. Use a new case directory each time. Open case.foam in ParaView after solving. Inspect log.checkMesh and log.simpleFoam and postProcessing/loads for force and moment history. Solver coordinates are wind-aligned; metadata.json stores the world-to-solver rotation R; convert vectors back with R transpose. Pressure p is kinematic gauge pressure; multiply by density for Pa. Forces function uses density to report N and Nm. Moment origin is world origin. Positive solver X is drag; vehicle downforce is negative solver Z.

Limitations: only closed outward-wound solids, no intersection detection or per-part loads, no rotating wheels, no boundary layers, approximate vehicle ground clearance (2% of largest model extent), serial solver, no automatic convergence certification or result viewer. Vehicle ground moves with incoming wind. The generated dictionaries and execution wrapper have not been tested against an installed OpenFOAM solver; Python generation tests only. Inspect mesh and validate against benchmarks before relying on results. No Windows execution test. Incompressible model limited to speeds below 100 m/s. Default turbulence intensity 5%, length scale 7% of largest dimension. 
