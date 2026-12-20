"""Gaussian conditioning on a terminal coordinate. All times are physical."""
import numpy as np
from numpy.polynomial.legendre import leggauss
from design import example


def evaluate(tau, eps=0., order=96, mute=False):
    """For fixed epsilon return raw |.| coefficients and R=2 minus R=1 drift.
    At cancellation, omit the singular fourth terminal read.
    """
    M, _ = example(4, eps)
    lam, U = np.linalg.eigh(M)
    # S(t) = integral K(:,1) K(:,1)' / 4, computed in the eigenbasis.
    def S(t):
        L = lam[:, None] + lam
        z = U[0]*lam/2
        return U @ (-np.expm1(-np.asarray(t)[..., None, None]*L) * (np.outer(z,z)/L)) @ U.T

    x,w = leggauss(order)
    theta = (x+1)*np.pi/4
    s = tau*np.sin(theta)**2
    wt = w*(tau*np.pi/4)*np.sin(2*theta)
    P = (U*np.exp(-np.outer(tau-s,lam))[:,None,:]) @ U.T
    K = P @ M
    cov = S(s) @ P
    V = S(s).diagonal(axis1=1,axis2=2)
    out = []
    for i in range(1, 4 if eps else 3):
        v = S(tau)[i,i]
        b = np.zeros((3,4))
        for j in range(1, 3 if mute else 4):
            if eps==0 and j==3:
                continue
            cond = V[:,j] - cov[:,j,i]**2/v
            assert cond.min()>-1e-12
            b[0,j] = wt @ (K[:,i,j]**2*np.sqrt(cond.clip(min=0)/v))/np.pi
            b[1,j] = wt @ (K[:,i,j]**2*np.sqrt(V[:,j]/v))/np.pi
            rho = (cov[:,j,i]/np.sqrt(V[:,j]*v)).clip(-1,1)
            b[2,j] = (1-abs(M[j,0])/4)/4 * (wt @ (K[:,i,j]*2/np.pi*np.arcsin(rho)))
        out.append(b)
    return np.stack(out)


def direct(tau, n=8192):
    """Independent zero-link quadrature. Analytic modes, trapezoid in time."""
    r = 1/np.sqrt(8)
    s = np.linspace(0,tau,n+1)
    a,b = [z*np.exp(-z*s) for z in (1+r,1-r)]
    d = .5*(a+b)
    k = (a-b)/np.sqrt(8)
    def integral(x):
        return np.cumsum(np.r_[0.,x[1:]+x[:-1]])*(tau/n/8)
    V = integral(k*k)
    C = (integral(k*a)*np.exp(-(1+r)*(tau-s)) -
         integral(k*b)*np.exp(-(1-r)*(tau-s)))/np.sqrt(8)
    return np.array([np.trapezoid(d[::-1]**2*np.sqrt(q.clip(min=0)/V[-1])/np.pi,s)
                     for q in [V-C*C/V[-1],V]])


if __name__=='__main__':
    for t in (.0625,.125,.25,.5,1,2,4):
        v=evaluate(t).sum(-1)[0]
        print(t,v,v[0]/v[1],direct(t,65536))
    for e in (.25,.125,.0625,.03125,.015625,.001):
        v=evaluate(1,e)
        print(e,v.sum(-1)[:,[0,2]].T,'A4',v[2,0]/2)
