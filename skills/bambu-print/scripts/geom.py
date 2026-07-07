"""
geom.py — tiny pure-NumPy solid-geometry kit for 3D-print part generation.

No CAD libs needed (works in sandboxes where pip/apt are blocked). Build parts by
UNIONING watertight primitives — the slicer treats overlapping positive solids as one
solid, so you never need real boolean CSG. For holes/vents, COMPOSE the wall out of
positive pieces that leave the gap (e.g. a diamond lattice), rather than subtracting.

Primitives: box, cyl_x/cyl_y (solid cylinders), tube_x/tube_y (hollow), tri_prism_x/_y
(triangular prisms), diamond_window (self-supporting vent lattice). Mesh accumulates
parts; write_stl exports. Each returns (V, F): V = list/array of (x,y,z), F = triangles.

Axes convention used across 3D Library projects: X = width, Y = depth (0 = front), Z = up.
"""
import numpy as np, struct

SEG = 28  # cylinder facets

class Mesh:
    def __init__(self): self.V=[]; self.F=[]
    def add(self, V, F):
        o=len(self.V); self.V+=[np.asarray(v,float) for v in V]
        self.F+=[(a+o,b+o,c+o) for a,b,c in F]
    def arrays(self): return np.asarray(self.V,float), np.asarray(self.F,int)

def box(x0,y0,z0,x1,y1,z1):
    V=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
       (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    F=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
       (3,7,6),(3,6,2),(0,4,7),(0,7,3),(1,2,6),(1,6,5)]
    return V,F

def _ring(r,seg):
    a=np.linspace(0,2*np.pi,seg,endpoint=False); return np.cos(a)*r, np.sin(a)*r

def cyl_x(x0,x1,yc,zc,r,seg=SEG):
    cy,cz=_ring(r,seg); V=[(x0,yc+cy[i],zc+cz[i]) for i in range(seg)]+[(x1,yc+cy[i],zc+cz[i]) for i in range(seg)]
    F=[]
    for i in range(seg):
        j=(i+1)%seg; F+=[(i,seg+i,seg+j),(i,seg+j,j)]
    c0=len(V); V.append((x0,yc,zc)); c1=len(V); V.append((x1,yc,zc))
    for i in range(seg):
        j=(i+1)%seg; F+=[(c0,j,i),(c1,seg+i,seg+j)]
    return V,F

def cyl_y(y0,y1,xc,zc,r,seg=SEG):
    cx,cz=_ring(r,seg); V=[(xc+cx[i],y0,zc+cz[i]) for i in range(seg)]+[(xc+cx[i],y1,zc+cz[i]) for i in range(seg)]
    F=[]
    for i in range(seg):
        j=(i+1)%seg; F+=[(i,seg+j,seg+i),(i,j,seg+j)]
    c0=len(V); V.append((xc,y0,zc)); c1=len(V); V.append((xc,y1,zc))
    for i in range(seg):
        j=(i+1)%seg; F+=[(c0,i,j),(c1,seg+j,seg+i)]
    return V,F

def tube_x(x0,x1,yc,zc,ro,ri,seg=SEG):
    co,so=_ring(ro,seg); ci,si=_ring(ri,seg)
    V=([(x0,yc+co[i],zc+so[i]) for i in range(seg)]+[(x1,yc+co[i],zc+so[i]) for i in range(seg)]
      +[(x0,yc+ci[i],zc+si[i]) for i in range(seg)]+[(x1,yc+ci[i],zc+si[i]) for i in range(seg)])
    O0,O1,I0,I1=0,seg,2*seg,3*seg; F=[]
    for i in range(seg):
        j=(i+1)%seg
        F+=[(O0+i,O1+i,O1+j),(O0+i,O1+j,O0+j),(I0+i,I1+j,I1+i),(I0+i,I0+j,I1+j),
            (O0+i,O0+j,I0+j),(O0+i,I0+j,I0+i),(O1+i,I1+j,O1+j),(O1+i,I1+i,I1+j)]
    return V,F

def tube_y(y0,y1,xc,zc,ro,ri,seg=SEG):
    co,so=_ring(ro,seg); ci,si=_ring(ri,seg)
    V=([(xc+co[i],y0,zc+so[i]) for i in range(seg)]+[(xc+co[i],y1,zc+so[i]) for i in range(seg)]
      +[(xc+ci[i],y0,zc+si[i]) for i in range(seg)]+[(xc+ci[i],y1,zc+si[i]) for i in range(seg)])
    O0,O1,I0,I1=0,seg,2*seg,3*seg; F=[]
    for i in range(seg):
        j=(i+1)%seg
        F+=[(O0+i,O1+j,O1+i),(O0+i,O0+j,O1+j),(I0+i,I1+i,I1+j),(I0+i,I1+j,I0+j),
            (O0+i,I0+j,O0+j),(O0+i,I0+i,I0+j),(O1+i,O1+j,I1+j),(O1+i,I1+j,I1+i)]
    return V,F

def tri_prism_x(x0,x1,p0,p1,p2):     # p = (y,z), extruded along X
    a,b,c=p0,p1,p2
    V=[(x0,a[0],a[1]),(x0,b[0],b[1]),(x0,c[0],c[1]),(x1,a[0],a[1]),(x1,b[0],b[1]),(x1,c[0],c[1])]
    F=[(0,2,1),(3,4,5),(0,1,4),(0,4,3),(1,2,5),(1,5,4),(2,0,3),(2,3,5)]
    return V,F

def tri_prism_y(y0,y1,p0,p1,p2):     # p = (x,z), extruded along Y
    a,b,c=p0,p1,p2
    V=[(a[0],y0,a[1]),(b[0],y0,b[1]),(c[0],y0,c[1]),(a[0],y1,a[1]),(b[0],y1,b[1]),(c[0],y1,c[1])]
    F=[(0,2,1),(3,4,5),(0,1,4),(0,4,3),(1,2,5),(1,5,4),(2,0,3),(2,3,5)]
    return V,F

def diamond_window(m, plane, t0,t1, u0,u1, v0,v1, cell=24.0):
    """Fill a rectangular window with a SELF-SUPPORTING diamond lattice (each hole tops out
    in a 45deg point -> no bridging, no thin tall bars). Frame it with solid borders so the
    lattice edges fuse to the walls.
    plane 'y': window in X-Z, thickness in Y (front/back walls); u=x, v=z.
    plane 'x': window in Y-Z, thickness in X (side walls);      u=y, v=z."""
    nu=max(1,int(round((u1-u0)/cell))); nv=max(1,int(round((v1-v0)/cell)))
    du=(u1-u0)/nu; dv=(v1-v0)/nv
    def tri(P):
        if plane=='y': m.add(*tri_prism_y(t0,t1,P[0],P[1],P[2]))
        else:          m.add(*tri_prism_x(t0,t1,P[0],P[1],P[2]))
    for i in range(nu):
        for j in range(nv):
            cu=u0+i*du; cv=v0+j*dv; hu=du/2; hv=dv/2
            tri([(cu,cv),(cu+hu,cv),(cu,cv+hv)])                 # BL corner
            tri([(cu+du,cv),(cu+du,cv+hv),(cu+hu,cv)])           # BR
            tri([(cu,cv+dv),(cu,cv+hv),(cu+hu,cv+dv)])           # TL
            tri([(cu+du,cv+dv),(cu+hu,cv+dv),(cu+du,cv+hv)])     # TR

def write_stl(path,V,F):
    with open(path,'wb') as f:
        f.write(b'\0'*80); f.write(struct.pack('<I',len(F)))
        for a,b,c in F:
            p0,p1,p2=V[a],V[b],V[c]; n=np.cross(p1-p0,p2-p0); l=np.linalg.norm(n)
            n=n/l if l>1e-12 else np.zeros(3)
            f.write(struct.pack('<3f',*n))
            for p in (p0,p1,p2): f.write(struct.pack('<3f',*p))
            f.write(struct.pack('<H',0))
