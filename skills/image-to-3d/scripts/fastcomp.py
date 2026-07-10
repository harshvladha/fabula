import numpy as np
def blurq(x,r):
    k=2*r+1
    def b1(v,axis):
        vv=np.pad(v,[(r,r) if i==axis else (0,0) for i in range(2)],mode='edge')
        c=np.cumsum(vv,axis)
        if axis==0: return (c[k-1:,:]-np.vstack([np.zeros((1,c.shape[1])),c[:-k,:]]))/k
        return (c[:,k-1:]-np.hstack([np.zeros((c.shape[0],1)),c[:,:-k]]))/k
    return b1(b1(x.astype(np.float32),0),1)
def comps_fast(mask,minpx=0,cap=60):
    m=mask.copy(); out=[]
    while m.any() and len(out)<cap:
        seed=np.zeros_like(m); r,c=np.nonzero(m); seed[r[0],c[0]]=True
        while True:
            g=(blurq(seed,3)>1e-6)&m
            if (g==seed).all(): break
            seed=g
        if seed.sum()>=minpx: out.append(seed)
        m&=~seed
    return out
