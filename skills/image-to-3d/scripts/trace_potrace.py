"""Binary mask -> smooth mm polygons via potrace beziers.
Requires the pure-python potrace port (module name `potrace`):
  pip install potracer
or, if pip is unavailable:
  git clone --depth 1 https://github.com/tatarize/potrace <dir>  and set POTRACE_DIR=<dir>"""
import os, sys
if os.environ.get("POTRACE_DIR"):
    sys.path.insert(0, os.environ["POTRACE_DIR"])
import numpy as np
try:
    import potrace
except ImportError as e:
    raise ImportError("potrace port not found — `pip install potracer`, or clone "
                      "https://github.com/tatarize/potrace and set POTRACE_DIR") from e

def pt(p):
    return np.array([p.x, p.y], float) if hasattr(p, 'x') else np.asarray(p, float)

def trace_mask(mask, turdsize=20, alphamax=1.0, opttolerance=0.25, step=0.6):
    """mask: bool array, True = subject. Returns list of (N,2) px polygons."""
    path = potrace.Bitmap(~mask).trace(turdsize=turdsize, alphamax=alphamax,
                                       opttolerance=opttolerance,
                                       turnpolicy=potrace.POTRACE_TURNPOLICY_MINORITY)
    polys = []
    for curve in path:
        pts = []; prev = pt(curve.start_point)
        for seg in curve:
            if seg.is_corner:
                pts.append(prev.copy()); pts.append(pt(seg.c)); prev = pt(seg.end_point)
            else:
                c1, c2, e = pt(seg.c1), pt(seg.c2), pt(seg.end_point)
                L = (np.linalg.norm(c1-prev) + np.linalg.norm(c2-c1) + np.linalg.norm(e-c2))
                n = max(6, int(L/step))
                t = np.linspace(0, 1, n, endpoint=False)[1:, None]
                B = (1-t)**3*prev + 3*(1-t)**2*t*c1 + 3*(1-t)*t*t*c2 + t**3*e
                pts.append(prev.copy()); pts += list(B); prev = e
        polys.append(np.array(pts))
    return polys

def to_mm(polys, target_width_mm):
    """scale px polygons to mm, y up, origin at bbox bottom-left."""
    allp = np.vstack(polys)
    x0, x1 = allp[:,0].min(), allp[:,0].max()
    y1 = allp[:,1].max()
    S = target_width_mm/(x1-x0)
    return [np.stack([(p[:,0]-x0)*S, (y1-p[:,1])*S], 1) for p in polys], S
