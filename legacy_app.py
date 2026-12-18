"""Initial Windows GUI for case generation and native solver execution."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import threading, queue, traceback
from assembly import load_assembly
from physics import Atmosphere, Wind, Environment
from cfd import generate, run_case
from native_solver import commands, solver_root

def main():
    win=tk.Tk(); win.title('WindLab — native integration preview'); win.geometry('700x550')
    fields={}; events=queue.Queue(); frame=ttk.Frame(win,padding=16); frame.pack(fill='both',expand=True)
    for i,(label,default) in enumerate([('Model',''),('Source units (STL/OBJ)','mm'),('Altitude (m)','0'),('Temperature (°C)','15'),('Speed (m/s)','33'),('Azimuth (deg)','0'),('Elevation (deg)','0'),('Case folder (new)','')]):
        ttk.Label(frame,text=label).grid(row=i,column=0,sticky='w'); v=tk.StringVar(value=default); fields[label]=v; ttk.Entry(frame,textvariable=v,width=48).grid(row=i,column=1,sticky='ew')
    def browse():
        p=filedialog.askopenfilename(filetypes=[('3D models','*.stl *.obj *.3mf *.step *.stp')]);
        if p: fields['Model'].set(p)
    ttk.Button(frame,text='Browse',command=browse).grid(row=0,column=2)
    vehicle=tk.BooleanVar(); ttk.Checkbutton(frame,text='Moving ground (vehicle)',variable=vehicle).grid(row=8,column=1,sticky='w')
    status=tk.StringVar(value='Ready'); ttk.Label(frame,textvariable=status,wraplength=620).grid(row=10,column=0,columnspan=3,sticky='w')
    def start(run):
        f={k:v.get() for k,v in fields.items()}; veh=vehicle.get()
        if not f['Model'] or not f['Case folder (new)']: messagebox.showerror('WindLab','Select model and enter a new case folder'); return
        for b in buttons: b.config(state='disabled')
        status.set('Working…')
        def worker():
            try:
                if run: commands(solver_root())
                p=Path(f['Model']); units=f['Source units (STL/OBJ)'] if p.suffix.lower() in ('.stl','.obj') else None
                a=load_assembly(p,units); env=Environment(Atmosphere(float(f['Altitude (m)']),float(f['Temperature (°C)'])),Wind(float(f['Speed (m/s)']),float(f['Azimuth (deg)']),float(f['Elevation (deg)'])))
                case=generate(a,env,f['Case folder (new)'],vehicle=veh)
                if run: run_case(case)
                events.put(('ok',str(case)))
            except Exception as e: events.put(('error',str(e)))
        threading.Thread(target=worker,daemon=True).start()
    buttons=[ttk.Button(frame,text='Generate case',command=lambda:start(False)),ttk.Button(frame,text='Run CFD',command=lambda:start(True))]
    for i,b in enumerate(buttons): b.grid(row=9,column=i,pady=12)
    def poll():
        try:
            kind,msg=events.get_nowait(); status.set(msg)
            for b in buttons: b.config(state='normal')
            if kind=='error': messagebox.showerror('WindLab',msg)
        except queue.Empty: pass
        win.after(200,poll)
    poll(); win.mainloop()
if __name__=='__main__': main()
