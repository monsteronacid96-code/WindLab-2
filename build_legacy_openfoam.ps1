param([Parameter(Mandatory=$true)][string]$Engine)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$Engine=(Resolve-Path $Engine).Path
foreach ($tool in @('blockMesh','snappyHexMesh','checkMesh','simpleFoam')) { if (!(Test-Path "$Engine\bin\$tool.exe")) { throw "Missing native solver: $tool" } }
if (!(Test-Path "$Engine\etc")) { throw 'Missing solver configuration' }
py -3 -m venv .buildenv
if ($LASTEXITCODE) { throw 'venv failed' }
$python='.buildenv\Scripts\python.exe'
& $python -m pip install -r requirements.txt -r requirements-step.txt pyinstaller
if ($LASTEXITCODE) { throw 'Dependency install failed' }
& $python -m PyInstaller --noconfirm --clean --onedir --windowed --name WindLab --collect-all trimesh --collect-all gmsh --collect-all lxml --collect-all scipy app.py
if ($LASTEXITCODE) { throw 'Packaging failed' }
Copy-Item $Engine dist\WindLab\engine -Recurse -Force
Write-Host 'Portable build created. Native runtime and Windows clean-machine tests still required.'
