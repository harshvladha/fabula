"""Mounting-feature helpers: stud placement, hole punching, island bridging,
and a text_piece() example combining them. Depends only on mesher.py + numpy."""
import numpy as np
from mesher import *

def bridge_capsule(P1,P2,width=5.0,ext=3.0):
    P1=np.array(P1); P2=np.array(P2)
    d=P2-P1; L=np.hypot(*d); d=d/L
    n=np.array([-d[1],d[0]])
    a=P1-d*ext; b=P2+d*ext; w=width/2
    return [tuple(a+n*w),tuple(b+n*w),tuple(b-n*w),tuple(a-n*w)]

def erode(mask,it):
    m=mask.copy()
    for _ in range(it):
        m = m & np.roll(m,1,0) & np.roll(m,-1,0) & np.roll(m,1,1) & np.roll(m,-1,1)
    return m

def stud_spots(mask,org,anchors,r_mm=3.3,min_sep=30.0):
    er=erode(mask,int(r_mm/PX))
    r,c=np.nonzero(er)
    if not len(r): return []
    pts=np.stack([org[0]+c*PX, org[1]+r*PX],1)
    chosen=[]
    for ax,ay in anchors:
        d=np.hypot(pts[:,0]-ax,pts[:,1]-ay)
        q=pts[d.argmin()]
        if all(np.hypot(q[0]-cx,q[1]-cy)>min_sep for cx,cy in chosen):
            chosen.append((float(q[0]),float(q[1])))
    return chosen

def punch(mask,org,centers,r_mm):
    m=mask.copy()
    for cx,cy in centers:
        c0=int((cx-org[0])/PX); r0=int((cy-org[1])/PX); rr=int(r_mm/PX)+1
        yy,xx=np.mgrid[max(0,r0-rr):r0+rr, max(0,c0-rr):c0+rr]
        m[max(0,r0-rr):r0+rr, max(0,c0-rr):c0+rr] &= ~(((xx-c0)*PX)**2+((yy-r0)*PX)**2 <= r_mm**2)
    return m

def circle(cx,cy,r,n=48):
    t=np.linspace(0,2*np.pi,n,endpoint=False)
    return [(cx+r*np.cos(a),cy+r*np.sin(a)) for a in t]

def text_piece(contours,anchors,fname,thick=6.0,hole_depth=3.5):
    mask,org=rasterize(contours)
    studs=stud_spots(mask,org,anchors)
    back=punch(mask,org,studs,2.1)
    tris=np.concatenate([mesh_mask(back,org,0.0,hole_depth),
                         mesh_mask(mask,org,hole_depth,thick)])
    write_stl(fname,tris)
    return studs,len(tris),check_manifold(mesh_mask(back,org,0.0,hole_depth))+check_manifold(mesh_mask(mask,org,hole_depth,thick))
