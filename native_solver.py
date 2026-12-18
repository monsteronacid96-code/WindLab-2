"""Native solver launcher; never falls back to WSL or system PATH."""
import os, sys, subprocess
from pathlib import Path
TOOLS=('blockMesh','snappyHexMesh','checkMesh','simpleFoam')
def solver_root():
    return Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent/'engine'
def commands(root):
    root=Path(root).resolve()
    paths={n:root/'bin'/(n+'.exe') for n in TOOLS}
    missing=[str(p) for p in paths.values() if not p.is_file()]
    if missing: raise RuntimeError('Native CFD runtime missing: '+', '.join(missing))
    return paths
def run_native(case, root=None):
    root=Path(root or solver_root()).resolve(); case=Path(case).resolve(); paths=commands(root)
    env=os.environ.copy(); env['PATH']=str(root/'bin')+os.pathsep+str(root/'lib')+os.pathsep+env.get('PATH',''); env['WM_PROJECT_DIR']=str(root); env['FOAM_ETC']=str(root/'etc')
    for name in TOOLS:
        log=case/('log.'+name)
        args=[str(paths[name])]+({'snappyHexMesh':['-overwrite'],'checkMesh':['-allTopology','-allGeometry']}.get(name,[]))
        with log.open('w',encoding='utf-8') as out:
            subprocess.run(args,cwd=case,env=env,stdout=out,stderr=subprocess.STDOUT,check=True)
        if name=='checkMesh' and 'Mesh OK' not in log.read_text(errors='replace'): raise RuntimeError('Mesh validation failed; see '+str(log))
