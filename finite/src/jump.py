"""First variation with a compensated, finite fourth-coordinate jump."""
import numpy as np
from scipy.special import ndtr
from numpy.polynomial.legendre import leggauss


def response(V,C,VT,rho,diagonal,dt,delta,order):
    # Conditional on the driving path only. Integrate the positive part
    # of the intermediate fourth state given the terminal value y.
    sig=np.sqrt((V*(1-rho**2)).clip(min=0))
    a=diagonal*delta
    weight=diagonal**2
    weight[-1]*=.5
    result=0.
    f=1/np.sqrt(2*np.pi*VT)
    for u,w in zip(*leggauss(order)):
        y=(1+u)*.5*a
        mu=(C/VT)*y
        t=mu/np.maximum(sig,1.e-50)
        pos=mu*ndtr(t)+sig*np.exp(-t*t/2)/np.sqrt(2*np.pi)
        result+=w*(1-u)*.5*dt*((pos*f*np.exp(-y*y/(2*VT)))@weight)
    return result
