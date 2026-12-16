"""Parametric volume for the little pig. Facing -Y, Z up. No external libs."""
import numpy as np
from math import sin, cos, pi, sqrt

def trunk(x,y,z):
    t = y / 1.94
    cz = 1.55 + .172*t + .019*np.cos(t*2.7) - .058*t**4
    rz = 1.055 - .044*t
    rx = 1.142 + .035*t - .02*t*t
    h = (z-cz)/rz
    # The cheeks are a little fuller below the eye line
    w = x/(rx*(1 - .07*h))
    return (np.sqrt(w*w+h*h+abs(t)**np.where(t<0,2.60,2.23))-1)*1.17

def front(x,z):
    low,high=-2.3,-.25
    for _ in range(32):
        m=(low+high)*.5
        if trunk(x,m,z)>0: low=m
        else: high=m
    return (low+high)*.5

def side(y,z):
    low,high=0,1.45
    for _ in range(32):
        m=(low+high)*.5
        if trunk(m,y,z)>0: high=m
        else: low=m
    return (low+high)*.5

def implicit(x,y,z):
    a=trunk(x,y,z)
    hip=np.where(y>0,1.215,-.992)
    h=np.minimum(1,np.maximum(0,z))
    r=.215+.012*h+.045*h**3+.013*(y>0)
    # soft squared, gently tapered feet
    u=(abs(x)-.552+.021*h)/r
    v=(y-hip+.024*h*np.sign(y))/(r*1.065)
    leg=((u*u+v*v)**1.62+(np.maximum(.152-z,0)/.152)**3.24)**(1/3.24)-1
    leg=np.maximum(r*leg,z-1.11)
    k=.188+.057*(y>0)
    return np.minimum(a,leg)-np.maximum(k-abs(a-leg),0)**2/(4*k)

def surface(step=.044):
    xyz=np.ogrid[-1.42:1.425:step,-2.16:2.17:step,-.18:2.92:step]
    F=implicit(*(c.astype('f') for c in xyz))
    dims=F.shape
    N=F.size
    mark=F<0
    stride=np.array([dims[1]*dims[2],dims[2],1])
    sums=np.zeros((N,3),dtype='f')
    cnt=np.zeros(N,dtype=np.int8)
    patches=[]
    for ax in range(3):
        q=np.array(np.where(np.diff(mark,axis=ax))).T
        j=q@stride
        f=F.ravel()[j]
        p=q.astype('f')
        p[:,ax]+= f/(f-F.ravel()[j+stride[ax]])
        A,B=stride[(ax+1)%3],stride[(ax+2)%3]
        faces=np.stack([j,j-A,j-A-B,j-B],axis=1)
        for corner in faces.T:
            sums[corner]+=p
            cnt[corner]+=1
        faces[f>0]=faces[f>0,::-1]
        patches.append(faces)
    live=cnt>0
    pts=sums[live]/cnt[live,None]*step + np.array([a.flat[0] for a in xyz])
    faces=(live.cumsum()-1)[np.concatenate(patches)]
    # Relax the nets tangentially and take out sampling ripples
    i,j=faces.ravel(),np.roll(faces,1,1).ravel()
    n=np.bincount(i)
    for it in range(7):
        avg=np.column_stack([np.bincount(i,weights=row[j])/n for row in pts.T])
        pts+=.52*(avg-pts)
    pts[:,2]=np.maximum(0,pts[:,2])
    return pts,faces
