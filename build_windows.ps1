$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
py -3.11 -m venv .buildenv
if ($LASTEXITCODE) { throw 'venv failed' }
$p='.buildenv\Scripts\python.exe'
& $p -m pip install -r requirements.txt -r requirements-step.txt pyinstaller pytest
if ($LASTEXITCODE) { throw 'dependencies failed' }
& $p -m pytest -q
if ($LASTEXITCODE) { throw 'tests failed' }
& $p -m PyInstaller --noconfirm --onedir --windowed --name WindLab --add-data 'demo_sphere.stl;.' --collect-all trimesh --collect-all gmsh --collect-all scipy --collect-all lxml app.py
if ($LASTEXITCODE) { throw 'build failed' }
