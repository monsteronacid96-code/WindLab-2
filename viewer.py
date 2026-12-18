"""Embedded model and numerical field inspection, no external viewer required."""
import tkinter as tk
from tkinter import ttk
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

class Viewer:
    def __init__(self, parent):
        self.fig=Figure(figsize=(6,5),dpi=90); self.canvas=FigureCanvasTkAgg(self.fig,master=parent)
        self.canvas.get_tk_widget().pack(fill='both',expand=True)
        NavigationToolbar2Tk(self.canvas,parent).update()
        bar=ttk.Frame(parent); bar.pack(fill='x'); self.mode=tk.StringVar(value='Velocity'); self.axis=tk.StringVar(value='Z'); self.fraction=tk.DoubleVar(value=.5); self.data=None
        for var,values in [(self.mode,['Velocity','Pressure']),(self.axis,['X','Y','Z'])]:
            c=ttk.Combobox(bar,textvariable=var,values=values,state='readonly',width=10); c.pack(side='left'); c.bind('<<ComboboxSelected>>',lambda e:self.slice())
        ttk.Scale(bar,from_=0,to=1,variable=self.fraction,command=lambda _:self.slice()).pack(side='left',fill='x',expand=True)
        ttk.Button(bar,text='Show slice',command=self.slice).pack(side='left')
    def model(self,assembly):
        self.data=None; self.fig.clear(); ax=self.fig.add_subplot(111,projection='3d'); mesh=assembly.combined_mesh(); b=mesh.bounds
        for p in assembly.parts.values():
            if not p.visible: continue
            m=p.mesh; triangles=m.triangles; stride=max(1,int(np.ceil(len(triangles)/25000))); ax.add_collection3d(Poly3DCollection(triangles[::stride],alpha=.8,linewidths=0))
        center=b.mean(axis=0); radius=max(mesh.extents)/2 or 1
        ax.set(xlim=(center[0]-radius,center[0]+radius),ylim=(center[1]-radius,center[1]+radius),zlim=(center[2]-radius,center[2]+radius),xlabel='X (m)',ylabel='Y (m)',zlabel='Z (m)',title='Geometry preview (large meshes sampled)'); ax.set_box_aspect((1,1,1)); self.canvas.draw_idle()
    def result(self,data):
        self.data=data; self.slice()
    def slice(self):
        if self.data is None:return
        solid,lo,dx,r,v,speed,density,u,R=self.data; axis='XYZ'.index(self.axis.get()); index=round(self.fraction.get()*(solid.shape[axis]-1)); dims=[i for i in range(3) if i!=axis]
        pressure=self.mode.get()=='Pressure'; field=(r-1)*density*(speed/u)**2/3 if pressure else np.linalg.norm(v,axis=0)*speed/u
        a=np.ma.array(np.take(field,index,axis=axis),mask=np.take(solid,index,axis=axis)); self.fig.clear(); ax=self.fig.add_subplot(111); cmap=__import__('matplotlib').colormaps['coolwarm' if pressure else 'viridis'].copy(); cmap.set_bad('gray')
        extent=[lo[dims[0]],lo[dims[0]]+solid.shape[dims[0]]*dx,lo[dims[1]],lo[dims[1]]+solid.shape[dims[1]]*dx]; im=ax.imshow(a.T,origin='lower',extent=extent,cmap=cmap,aspect='equal'); self.fig.colorbar(im,ax=ax,label='Gauge pressure (Pa)' if pressure else 'Speed (m/s)'); ax.set(xlabel='XYZ'[dims[0]]+' (m)',ylabel='XYZ'[dims[1]]+' (m)',title=f'Experimental {self.mode.get()} | wind-frame {self.axis.get()} slice {index+1}'); self.canvas.draw_idle()
