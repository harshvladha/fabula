import numpy as np, pickle
S=0.17065; X0=254.0; Y1=1647.0
def to_mm(p):
    return np.stack([(p[:,0]-X0)*S,(Y1-p[:,1])*S],1)
def rdp(pts,tol):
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
        d=np.abs(AB[0]*(A[1]-seg[:,1])-AB[1]*(A[0]-seg[:,0]))/max(L,1e-12) if L>1e-12 else np.hypot(seg[:,0]-A[0],seg[:,1]-A[1])
        im=int(np.argmax(d))
        if d[im]>tol:
            m=int(idx[im]); keep[m]=True
            stack.append((a,m)); stack.append((m,b))
    return pts[keep]
def area(p):
    return 0.5*np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])
def clip_half(p,xc,keep_left=True):
    """Sutherland-Hodgman clip ring against x<=xc (or x>=xc)."""
    out=[]
    n=len(p)
    for i in range(n):
        A=p[i]; B=p[(i+1)%n]
        ina=(A[0]<=xc) if keep_left else (A[0]>=xc)
        inb=(B[0]<=xc) if keep_left else (B[0]>=xc)
        if ina: out.append(A)
        if ina!=inb:
            t=(xc-A[0])/(B[0]-A[0])
            out.append(A+(B-A)*t)
    return np.array(out) if len(out)>2 else None
def circle(cx,cy,r,n=48):
    t=np.linspace(0,2*np.pi,n,endpoint=False)
    return np.stack([cx+r*np.cos(t),cy+r*np.sin(t)],1)
