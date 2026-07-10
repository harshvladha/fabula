"""True single-shell manifold solids: text pieces with blind stud holes,
terraced plate with counterbores + raised relief."""
import numpy as np
from mesher import merge_holes, earclip

RNG = np.random.RandomState(11)

def jit(p):
    p = np.asarray(p, float)
    return p + RNG.uniform(-2e-3, 2e-3, p.shape)

def _area(p):
    return 0.5*np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])

def orient(p, ccw=True):
    p = np.asarray(p, float)
    return p if (_area(p) > 0) == ccw else p[::-1]

def cap(outer, holes, z, up=True):
    """triangulated cap; outer CCW, holes CW. up=True -> +z normal."""
    ring = merge_holes(outer, list(holes)) if holes else np.asarray(outer)
    T = earclip(ring)
    tris = []
    for (a, b, c) in T:
        if up:
            tris.append([[ring[a,0],ring[a,1],z],[ring[b,0],ring[b,1],z],[ring[c,0],ring[c,1],z]])
        else:
            tris.append([[ring[a,0],ring[a,1],z],[ring[c,0],ring[c,1],z],[ring[b,0],ring[b,1],z]])
    return tris

def walls(cont, z0, z1):
    """side walls for a contour between z0<z1; winding consistent with
    outer-CCW / hole-CW convention (outward normals)."""
    tris = []
    Q = np.roll(cont, -1, axis=0)
    for (p, q) in zip(cont, Q):
        tris.append([[p[0],p[1],z0],[q[0],q[1],z0],[q[0],q[1],z1]])
        tris.append([[p[0],p[1],z0],[q[0],q[1],z1],[p[0],p[1],z1]])
    return tris

def text_solid(outer, letter_holes, stud_circles, z1=6.0, zh=3.5):
    """One manifold shell: letters extruded 0..z1, blind stud holes depth zh."""
    outer = orient(jit(outer), True)
    lh = [orient(jit(h), False) for h in letter_holes]
    sc = [orient(jit(s), False) for s in stud_circles]
    tris = []
    tris += cap(outer, lh + sc, 0.0, up=False)        # bottom (with stud openings)
    tris += cap(outer, lh, z1, up=True)               # top
    tris += walls(outer, 0.0, z1)
    for h in lh: tris += walls(h, 0.0, z1)
    for s in sc:
        tris += walls(s, 0.0, zh)                     # stud bore
        tris += cap(s[::-1], [], zh, up=False)        # bore ceiling (normal -z)
    return np.array(tris, np.float32)

def plate_solid(rect, screws, digit_groups, dot_groups,
                z_plate=4.0, z_digit=7.0, z_dot=10.0,
                r_shaft=2.25, r_bore=4.5, z_shoulder=2.5):
    """Terraced manifold plate: counterbored screw holes, raised digits & dot.
    digit_groups/dot_groups: list of (outer, [counters]) in plate-face coords."""
    from mesher import PX
    def circle(c, r, n=48):
        t = np.linspace(0, 2*np.pi, n, endpoint=False)
        return np.stack([c[0]+r*np.cos(t), c[1]+r*np.sin(t)], 1)
    rect = orient(jit(rect), True)
    tris = []
    shafts = [orient(jit(circle(s, r_shaft)), False) for s in screws]
    bores  = [orient(jit(circle(s, r_bore )), False) for s in screws]
    # pre-jitter relief groups ONCE; reuse the same arrays everywhere
    pg = []
    for outer, counters in digit_groups + dot_groups:
        o = orient(jit(outer), True)
        cs = [orient(jit(c), False) for c in counters]
        ztop = z_dot if any(outer is g[0] for g in dot_groups) else z_digit
        pg.append((o, cs, ztop))
    relief_outers = [o[::-1] for (o, cs, zt) in pg]        # CW holes in plate top
    # bottom: rect + shaft holes
    tris += cap(rect, shafts, 0.0, up=False)
    # plate top: rect + bore holes + relief outers as holes
    tris += cap(rect, bores + relief_outers, z_plate, up=True)
    tris += walls(rect, 0.0, z_plate)
    for sh, bo in zip(shafts, bores):
        tris += walls(sh, 0.0, z_shoulder)
        tris += walls(bo, z_shoulder, z_plate)
        tris += cap(bo[::-1], [sh], z_shoulder, up=True)   # shoulder annulus (+z)
    for o, cs, ztop in pg:
        tris += walls(o, z_plate, ztop)                    # relief side walls
        tris += cap(o, cs, ztop, up=True)
        for c in cs:
            tris += walls(c, z_plate, ztop)
            tris += cap(c[::-1], [], z_plate, up=True)     # plate surface inside counter
    return np.array(tris, np.float32)

def strict_manifold(tris, digits=4):
    """every undirected edge must belong to exactly 2 triangles."""
    e = {}
    q = np.round(tris.astype(np.float64), digits)
    for t in q:
        for i in range(3):
            a = tuple(t[i]); b = tuple(t[(i+1) % 3])
            k = (a, b) if a < b else (b, a)
            e[k] = e.get(k, 0) + 1
    bad = sum(1 for v in e.values() if v != 2)
    return bad
