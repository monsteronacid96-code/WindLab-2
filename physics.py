"""SI-unit atmospheric and aerodynamic utilities; not a CFD solver."""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class Atmosphere:
    altitude_m: float = 0
    temperature_c: float = 15
    def __post_init__(self):
        if not (-500 <= self.altitude_m <= 11000):
            raise ValueError('Altitude must be between -500 and 11000 m')
        if not (-100 <= self.temperature_c <= 100):
            raise ValueError('Temperature must be between -100 and 100 C')
    @property
    def temperature_k(self): return self.temperature_c + 273.15
    @property
    def pressure_pa(self): return 101325 * (1 - 0.0065*self.altitude_m/288.15)**(9.80665/(287.05*0.0065))
    @property
    def density(self): return self.pressure_pa/(287.05*self.temperature_k)
    @property
    def viscosity(self):
        t=self.temperature_k
        return 1.716e-5*(t/273.15)**1.5*(273.15+110.4)/(t+110.4)

@dataclass(frozen=True)
class Wind:
    speed_m_s: float = 10
    azimuth_deg: float = 0
    elevation_deg: float = 0
    def __post_init__(self):
        if not all(map(math.isfinite,(self.speed_m_s,self.azimuth_deg,self.elevation_deg))) or self.speed_m_s<0 or abs(self.elevation_deg)>90:
            raise ValueError('Invalid wind settings')
    @property
    def velocity(self):
        a,e=map(math.radians,(self.azimuth_deg,self.elevation_deg))
        return self.speed_m_s*np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)])

@dataclass(frozen=True)
class Environment:
    atmosphere: Atmosphere = Atmosphere()
    wind: Wind = Wind()
    @property
    def dynamic_pressure(self): return .5*self.atmosphere.density*self.wind.speed_m_s**2
    @property
    def power_flux(self): return self.dynamic_pressure*self.wind.speed_m_s
    def reynolds(self,length_m):
        if not math.isfinite(length_m) or length_m<=0: raise ValueError('Length must be positive')
        return self.atmosphere.density*self.wind.speed_m_s*length_m/self.atmosphere.viscosity
    def coefficient_force(self, coefficient, area_m2):
        if not math.isfinite(area_m2) or area_m2<0 or not math.isfinite(coefficient): raise ValueError('Invalid area or coefficient')
        return self.dynamic_pressure*area_m2*coefficient
    def solver_inputs(self):
        return {'velocity_m_s':self.wind.velocity.tolist(),'density_kg_m3':self.atmosphere.density,'dynamic_viscosity_pa_s':self.atmosphere.viscosity,'kinematic_viscosity_m2_s':self.atmosphere.viscosity/self.atmosphere.density,'ambient_pressure_pa':self.atmosphere.pressure_pa,'temperature_k':self.atmosphere.temperature_k}

def integrate_loads(triangles, gauge_pressure_pa, shear_pa=None, origin=(0,0,0)):
    """Integrate face-average pressure and fluid-on-solid shear traction.
    Triangles (N,3,3) in metres, consistently outward wound; pressure (N,) in Pa
    relative to ambient; shear (N,3) in Pa in global axes. Returns N and Nm.
    Does not predict pressure or shear; these must come from a solver or measurement.
    """
    t=np.asarray(triangles,dtype=float); p=np.asarray(gauge_pressure_pa,dtype=float); o=np.asarray(origin,dtype=float)
    if t.ndim!=3 or t.shape[1:]!=(3,3) or len(t)==0 or p.shape!=(len(t),) or o.shape!=(3,): raise ValueError('Invalid input shape')
    s=np.zeros((len(t),3)) if shear_pa is None else np.asarray(shear_pa,dtype=float)
    if s.shape!=(len(t),3) or not all(np.isfinite(x).all() for x in (t,p,o,s)): raise ValueError('Invalid traction or nonfinite input')
    av=.5*np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); area=np.linalg.norm(av,axis=1)
    if np.any(area<=0): raise ValueError('Degenerate triangle')
    forces=-p[:,None]*av+s*area[:,None]
    moments=np.cross(t.mean(axis=1)-o,forces)
    return {'force_n':forces.sum(axis=0),'torque_nm':moments.sum(axis=0),'face_forces_n':forces,'area_m2':area.sum()}
