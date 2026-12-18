import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import threading,queue
from pathlib import Path
from assembly import load_assembly
from physics import Atmosphere,Wind,Environment
from unified import simulate,UNITS
from viewer import Viewer
import sys
import tempfile

def main():
    root=tk.Tk(); root.title('WindLab 0.7 — unified CFD prototype'); root.geometry('1280x780'); fields={}; events=queue.Queue(); stop=threading.Event(); assembly=None
    frame=ttk.Frame(root,padding=10); frame.pack(side='left',fill='both',expand=True); right=ttk.Frame(root); right.pack(side='right',fill='both',expand=True); viewer=Viewer(right)
    for i,(k,v) in enumerate([('Model',str(Path(getattr(sys,'_MEIPASS',Path(__file__).parent))/'demo_sphere.stl')),('Source units','mm'),('Altitude m','0'),('Temperature C','15'),('Speed','33'),('Speed unit','m/s'),('Yaw deg','0'),('Pitch deg','0'),('Resolution','12'),('Steps','20'),('Backend','cpu'),('Output VTK',str(Path.home()/'WindLab_results'/'result.vtk'))]):
        ttk.Label(frame,text=k).grid(row=i,column=0,sticky='w'); fields[k]=tk.StringVar(value=v); ttk.Entry(frame,textvariable=fields[k],width=35).grid(row=i,column=1,sticky='ew')
    def browse():
        p=filedialog.askopenfilename(filetypes=[('Models','*.stl *.obj *.step *.stp *.3mf')]);
        if p: fields['Model'].set(p)
    ttk.Button(frame,text='Browse',command=browse).grid(row=0,column=2)
    parts=ttk.Combobox(frame,state='readonly',width=35); parts.grid(row=13,column=1)
    def load():
        nonlocal assembly
        try:
            p=Path(fields['Model'].get()); assembly=load_assembly(p,fields['Source units'].get() if p.suffix.lower() in ('.stl','.obj') else None); parts['values']=[p.name for p in assembly.parts.values()]; parts.current(0); viewer.model(assembly); log.insert('end',f'Loaded {len(assembly.parts)} parts; dimensions m: {assembly.combined_mesh().extents}\n')
        except Exception as e: messagebox.showerror('Import',str(e))
    ttk.Button(frame,text='Load assembly',command=load).grid(row=12,column=1)
    transform=tk.StringVar(value='0,0,0;0,0,1;0;1'); ttk.Label(frame,text='Move m; axis; angle deg; scale').grid(row=14,column=0); ttk.Entry(frame,textvariable=transform,width=35).grid(row=14,column=1)
    def apply():
        try:
            p=assembly.parts[parts.current()]; m,a,d,s=transform.get().split(';'); p.set_axis([float(x) for x in a.split(',')]); p.rotate(float(d)); p.move([float(x) for x in m.split(',')]); p.set_scale(float(s)); viewer.model(assembly); log.insert('end',f'Updated {p.name}\n')
        except Exception as e: messagebox.showerror('Transform',str(e))
    ttk.Button(frame,text='Apply part transform',command=apply).grid(row=15,column=1)
    log=tk.Text(frame,height=12); log.grid(row=18,column=0,columnspan=3,sticky='nsew'); frame.rowconfigure(18,weight=1)
    def run():
        if assembly is None: messagebox.showerror('WindLab','Load assembly first'); return
        import copy
        model=copy.deepcopy(assembly); f={k:v.get() for k,v in fields.items()}; stop.clear(); start.config(state='disabled')
        def worker():
            try:
                env=Environment(Atmosphere(float(f['Altitude m']),float(f['Temperature C'])),Wind(float(f['Speed'])*UNITS[f['Speed unit']],float(f['Yaw deg']),float(f['Pitch deg'])))
                simulate(model,env,f['Output VTK'],int(f['Resolution']),int(f['Steps']),backend=f['Backend'],progress=lambda x:events.put(('log',x)),cancel=stop.is_set,result_callback=lambda data:events.put(('result',data))); events.put(('done','Saved results'))
            except Exception as e: events.put(('done',str(e)))
        threading.Thread(target=worker,daemon=True).start()
    start=ttk.Button(frame,text='Run independent CFD',command=run); start.grid(row=16,column=1); ttk.Button(frame,text='Cancel',command=stop.set).grid(row=16,column=2)
    def poll():
        while not events.empty():
            kind,msg=events.get()
            if kind=='result': viewer.result(msg); continue
            log.insert('end',msg+'\n'); log.see('end')
            if kind=='done': start.config(state='normal')
        root.after(100,poll)
    ttk.Button(frame,text='Preview model',command=lambda:viewer.model(assembly) if assembly else None).grid(row=17,column=1); poll(); root.mainloop()
if __name__=='__main__': main()
