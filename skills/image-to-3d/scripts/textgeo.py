"""Text -> outline contours (pure Python: fontTools). Reusable for preview + 3D."""
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen, DecomposingRecordingPen

def _ligmaps(font):
    out=[]
    if "GSUB" not in font: return out
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            t=getattr(st,'ExtSubTable',st)
            lig=getattr(t,'ligatures',None)
            if lig: out.append(lig)
    return out

def shape_shri(font):
    cmap=font.getBestCmap()
    seq=[cmap[c] for c in (0x0936,0x094D,0x0930,0x0940)]
    ligmaps=_ligmaps(font)
    # gather all ligature rules, longest components first
    rules=[]
    for lig in ligmaps:
        for first,Ls in lig.items():
            for L in Ls:
                rules.append((first,tuple(L.Component),L.LigGlyph))
    rules.sort(key=lambda r:-len(r[1]))
    changed=True
    while changed:
        changed=False
        for first,comp,ligg in rules:
            i=0
            while i<len(seq):
                if seq[i]==first and tuple(seq[i+1:i+1+len(comp)])==comp:
                    seq[i:i+1+len(comp)]=[ligg]; changed=True
                i+=1
    return seq

def shape_latin(font,text):
    cmap=font.getBestCmap()
    seq=[cmap[ord(c)] for c in text]
    # apply standard ligatures (liga) greedily — fine for script fonts
    rules=[]
    for lig in _ligmaps(font):
        for first,Ls in lig.items():
            for L in Ls: rules.append((first,tuple(L.Component),L.LigGlyph))
    rules.sort(key=lambda r:-len(r[1]))
    for first,comp,ligg in rules:
        i=0
        while i<len(seq):
            if seq[i]==first and tuple(seq[i+1:i+1+len(comp)])==comp:
                seq[i:i+1+len(comp)]=[ligg]
            i+=1
    return seq

def _flatten_segment(pts,kind,steps=24):
    """pts: list incl start point. kind: 'q' quadratic chain or 'c' cubic."""
    out=[]
    if kind=='c':
        p0,p1,p2,p3=pts
        for i in range(1,steps+1):
            t=i/steps; mt=1-t
            x=mt**3*p0[0]+3*mt*mt*t*p1[0]+3*mt*t*t*p2[0]+t**3*p3[0]
            y=mt**3*p0[1]+3*mt*mt*t*p1[1]+3*mt*t*t*p2[1]+t**3*p3[1]
            out.append((x,y))
    else:
        p0,p1,p2=pts
        for i in range(1,steps+1):
            t=i/steps; mt=1-t
            x=mt*mt*p0[0]+2*mt*t*p1[0]+t*t*p2[0]
            y=mt*mt*p0[1]+2*mt*t*p1[1]+t*t*p2[1]
            out.append((x,y))
    return out

def glyph_contours(font,glyphname,steps=24):
    """Return list of contours (each list of (x,y)) in font units."""
    gs=font.getGlyphSet()
    pen=DecomposingRecordingPen(gs)
    gs[glyphname].draw(pen)
    contours=[]; cur=None; last=None; start=None
    for op,args in pen.value:
        if op=="moveTo":
            cur=[args[0]]; last=args[0]; start=args[0]
        elif op=="lineTo":
            cur.append(args[0]); last=args[0]
        elif op=="curveTo":
            cur+=_flatten_segment([last,*args],'c',steps); last=args[-1]
        elif op=="qCurveTo":
            pts=list(args)
            if pts[-1] is None: pts[-1]=start  # TrueType implied closure
            # expand implied on-curve midpoints
            seg_start=last
            for i in range(len(pts)-1):
                c=pts[i]; nxt=pts[i+1]
                if i==len(pts)-2: on=nxt
                else: on=((c[0]+nxt[0])/2,(c[1]+nxt[1])/2)
                cur+=_flatten_segment([seg_start,c,on],'q',steps); seg_start=on
            last=pts[-1]
        elif op=="closePath":
            if cur and len(cur)>2: contours.append(cur)
            cur=None
    if cur and len(cur)>2: contours.append(cur)
    return contours

def layout(font,glyphnames,steps=24):
    """Place glyphs left-to-right by advance. Returns (contours, total_advance)."""
    hmtx=font["hmtx"]; x=0; out=[]
    for g in glyphnames:
        for c in glyph_contours(font,g,steps):
            out.append([(px+x,py) for px,py in c])
        x+=hmtx[g][0]
    return out,x

def upm(font): return font["head"].unitsPerEm
