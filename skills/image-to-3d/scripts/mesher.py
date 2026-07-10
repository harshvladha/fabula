"""Raster -> vector -> triangulated extrusion -> binary STL. Pure numpy + contourpy."""
import numpy as np, struct

PX = 0.12  # mm per pixel

def rasterize(contours, px=PX, pad=2.0):
    """contours: list of [(x,y)mm]. Returns bool mask [row,col], origin (x0,y0) of pixel(0,0) center."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    xs=[p[0] for c in contours for p in c]; ys=[p[1] for c in contours for p in c]
    x0,x1,y0,y1=min(xs)-pad,max(xs)+pad,min(ys)-pad,max(ys)+pad
    W,H=x1-x0,y1-y0
    nx,ny=int(round(W/px)),int(round(H/px))
    fig=Figure(figsize=(nx/100,ny/100),dpi=100)
    canvas=FigureCanvasAgg(fig)
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(x0,x1); ax.set_ylim(y0,y1); ax.axis("off")
    verts=[];codes=[]
    for c in contours:
        verts+=list(c)+[c[0]]
        codes+=[Path.MOVETO]+[Path.LINETO]*(len(c)-1)+[Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts,codes),facecolor="black",edgecolor="none",antialiased=False))
    canvas.draw()
    buf=np.asarray(canvas.buffer_rgba())
    mask=buf[:,:,0]<128
    mask=mask[::-1,:]  # row 0 = y0 (flip image)
    return mask,(x0,y0)

def vectorize(mask,origin,px=PX,tol=0.10):
    """mask -> list of closed polylines (mm), simplified. Returns [(pts(N,2), area_signed)]"""
    from contourpy import contour_generator, LineType
    ny,nx=mask.shape
    x=origin[0]+np.arange(nx)*px
    y=origin[1]+np.arange(ny)*px
    cg=contour_generator(x=x,y=y,z=mask.astype(np.float32),line_type=LineType.Separate)
    lines=cg.lines(0.5)
    out=[]
    for ln in lines:
        pts=np.asarray(ln)
        if len(pts)<4: continue
        if not np.allclose(pts[0],pts[-1]): continue
        pts=pts[:-1]
        pts=rdp(pts,tol)
        if len(pts)<3: continue
        a=signed_area(pts)
        if abs(a)<1.0: continue   # drop specks <1mm^2
        out.append((pts,a))
    return out

def signed_area(p):
    x,y=p[:,0],p[:,1]
    return 0.5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)

def rdp(pts,tol):
    """iterative Ramer-Douglas-Peucker on closed ring (split at two extremes)."""
    n=len(pts)
    if n<5: return pts
    keep=np.zeros(n,bool)
    i0=int(np.argmin(pts[:,0])); i1=int(np.argmax(pts[:,0]))
    keep[i0]=keep[i1]=True
    stack=[(i0,i1),(i1,i0)]
    while stack:
        a,b=stack.pop()
        idx=np.arange(a+1,b) if b>a else np.concatenate([np.arange(a+1,n),np.arange(0,b)])
        if len(idx)==0: continue
        seg=pts[idx]; A=pts[a]; B=pts[b]
        AB=B-A; L=np.hypot(*AB)
        if L<1e-12:
            d=np.hypot(seg[:,0]-A[0],seg[:,1]-A[1])
        else:
            d=np.abs(AB[0]*(A[1]-seg[:,1])-AB[1]*(A[0]-seg[:,0]))/L
        im=int(np.argmax(d))
        if d[im]>tol:
            m=int(idx[im]); keep[m]=True
            stack.append((a,m)); stack.append((m,b))
    return pts[keep]

def build_hierarchy(polys):
    """polys: [(pts,area)] -> list of (outer_pts_CCW, [hole_pts_CW...])"""
    from matplotlib.path import Path
    order=sorted(range(len(polys)),key=lambda i:-abs(polys[i][1]))
    depth=[0]*len(polys); parent=[-1]*len(polys)
    paths=[Path(polys[i][0]) for i in range(len(polys))]
    for a in range(len(order)):
        i=order[a]
        for b in range(a-1,-1,-1):   # bigger ones, innermost containing = last found
            j=order[b]
            if paths[j].contains_point(polys[i][0][0]):
                parent[i]=j; depth[i]=depth[j]+1; break
    groups={}
    for i in range(len(polys)):
        pts,a=polys[i]
        if depth[i]%2==0:
            p=pts if a>0 else pts[::-1]      # CCW
            groups.setdefault(i,(p,[]))
    for i in range(len(polys)):
        if depth[i]%2==1:
            pts,a=polys[i]
            h=pts if a<0 else pts[::-1]      # CW
            if parent[i] in groups: groups[parent[i]][1].append(h)
    return list(groups.values())

def _seg_intersect(p1,p2,q1,q2,eps=1e-9):
    d1=p2-p1; d2=q2-q1
    den=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(den)<eps: return False
    t=((q1[0]-p1[0])*d2[1]-(q1[1]-p1[1])*d2[0])/den
    u=((q1[0]-p1[0])*d1[1]-(q1[1]-p1[1])*d1[0])/den
    return eps<t<1-eps and eps<u<1-eps

def _visible(a,b,rings):
    """segment a-b crosses no ring edge (strict interior crossings only)."""
    for r in rings:
        P=r; Q=np.roll(r,-1,axis=0)
        # quick bbox reject vectorized
        lo=np.minimum(P,Q); hi=np.maximum(P,Q)
        sel=~((np.maximum(a,b)[0]<lo[:,0])|(np.minimum(a,b)[0]>hi[:,0])|
              (np.maximum(a,b)[1]<lo[:,1])|(np.minimum(a,b)[1]>hi[:,1]))
        for i in np.nonzero(sel)[0]:
            if _seg_intersect(a,b,P[i],Q[i]): return False
    return True

def merge_holes(outer,holes):
    """splice holes into outer ring via visible bridges (unique anchors)."""
    ring=list(map(tuple,outer))
    used=set()
    for h in sorted(holes,key=lambda h:h[:,0].min()):
        hi=int(np.argmin(h[:,0])); M=h[hi]
        R=np.array(ring)
        d=np.hypot(R[:,0]-M[0],R[:,1]-M[1])
        cands=np.argsort(d)
        spliced=False
        for c in cands[:120]:
            B=R[c]
            key=(round(B[0],6),round(B[1],6))
            if key in used: continue
            if _visible(M,B,[np.array(ring)]+ [hh for hh in holes if hh is not h] + [h]):
                hole_seq=[tuple(p) for p in np.roll(h,-hi,axis=0)]
                ring=ring[:c+1]+hole_seq+[tuple(M),tuple(B)]+ring[c+1:]
                used.add(key); spliced=True; break
        if not spliced:
            for c in cands:
                B=R[c]
                key=(round(B[0],6),round(B[1],6))
                if key not in used:
                    hole_seq=[tuple(p) for p in np.roll(h,-hi,axis=0)]
                    ring=ring[:c+1]+hole_seq+[tuple(M),tuple(B)]+ring[c+1:]
                    used.add(key); break
    return np.array(ring)

def earclip(ring):
    """ring: (n,2) CCW possibly with duplicate bridge vertices. Returns (m,3) index triangles into ring."""
    n=len(ring); P=ring
    nxt=np.roll(np.arange(n),-1); prv=np.roll(np.arange(n),1)
    alive=np.ones(n,bool); tris=[]; cnt=n; i=0; guard=0; since_clip=0
    def cross(o,a,b):
        return (P[a,0]-P[o,0])*(P[b,1]-P[o,1])-(P[a,1]-P[o,1])*(P[b,0]-P[o,0])
    while cnt>3 and guard<4*n*n:
        guard+=1
        if not alive[i]: i=nxt[i]; continue
        a,b,c=prv[i],i,nxt[i]
        if since_clip>cnt+2:
            # stuck: force-clip to guarantee a closed surface
            tris.append((a,b,c)); alive[b]=False; cnt-=1
            nxt[a]=c; prv[c]=a; i=a; since_clip=0; continue
        since_clip+=1
        if cross(a,b,c)>1e-9:
            ids=np.nonzero(alive)[0]
            ids=ids[(ids!=a)&(ids!=b)&(ids!=c)]
            if len(ids):
                Q=P[ids]
                d1=(P[b,0]-P[a,0])*(Q[:,1]-P[a,1])-(P[b,1]-P[a,1])*(Q[:,0]-P[a,0])
                d2=(P[c,0]-P[b,0])*(Q[:,1]-P[b,1])-(P[c,1]-P[b,1])*(Q[:,0]-P[b,0])
                d3=(P[a,0]-P[c,0])*(Q[:,1]-P[c,1])-(P[a,1]-P[c,1])*(Q[:,0]-P[c,0])
                inside=np.any((d1>1e-9)&(d2>1e-9)&(d3>1e-9))
            else: inside=False
            if not inside:
                tris.append((a,b,c))
                alive[b]=False; cnt-=1
                nxt[a]=c; prv[c]=a
                i=a; since_clip=0; continue
        i=nxt[i]
    if cnt==3:
        ids=np.nonzero(alive)[0]
        tris.append(tuple(ids))
    return np.array(tris)

def extrude_group(outer,holes,z0,z1):
    """returns (n,3,3) float32 triangles, outward normals implied by winding (right-hand rule)."""
    rng=np.random.RandomState(7)
    outer=np.asarray(outer,float)+rng.uniform(-2e-3,2e-3,(len(outer),2))
    holes=[np.asarray(h,float)+rng.uniform(-2e-3,2e-3,(len(h),2)) for h in holes]
    ring=merge_holes(outer,holes) if holes else np.array(outer)
    T=earclip(ring)
    P=ring
    tris=[]
    for (a,b,c) in T:
        tris.append([[P[a,0],P[a,1],z1],[P[b,0],P[b,1],z1],[P[c,0],P[c,1],z1]])           # top CCW -> +z
        tris.append([[P[a,0],P[a,1],z0],[P[c,0],P[c,1],z0],[P[b,0],P[b,1],z0]])           # bottom reversed
    for cont in [outer]+holes:
        Q=np.roll(cont,-1,axis=0)
        for (p,q) in zip(cont,Q):
            tris.append([[p[0],p[1],z0],[q[0],q[1],z0],[q[0],q[1],z1]])
            tris.append([[p[0],p[1],z0],[q[0],q[1],z1],[p[0],p[1],z1]])
    return np.array(tris,dtype=np.float32)

def mesh_mask(mask,origin,z0,z1,px=PX,tol=0.10):
    polys=vectorize(mask,origin,px,tol)
    groups=build_hierarchy(polys)
    parts=[extrude_group(o,h,z0,z1) for o,h in groups]
    return np.concatenate(parts) if parts else np.zeros((0,3,3),np.float32)

def write_stl(path,tris):
    n=len(tris)
    v1=tris[:,1]-tris[:,0]; v2=tris[:,2]-tris[:,0]
    nor=np.cross(v1,v2)
    L=np.linalg.norm(nor,axis=1,keepdims=True); L[L==0]=1
    nor=(nor/L).astype(np.float32)
    rec=np.zeros(n,dtype=[('n',np.float32,3),('v',np.float32,(3,3)),('attr',np.uint16)])
    rec['n']=nor; rec['v']=tris
    with open(path,"wb") as f:
        f.write(b"\0"*80); f.write(struct.pack("<I",n)); f.write(rec.tobytes())

def check_manifold(tris):
    """all directed edges must pair with reverse."""
    e={}
    q=np.round(tris.astype(np.float64),4)
    for t in q:
        for i in range(3):
            a=tuple(t[i]); b=tuple(t[(i+1)%3])
            e[(a,b)]=e.get((a,b),0)+1
    bad=0
    for (a,b),c in e.items():
        if e.get((b,a),0)!=c: bad+=1
    return bad
