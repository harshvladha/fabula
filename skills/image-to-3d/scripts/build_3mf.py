"""Build a Bambu-Studio-ready 3MF from an STL, with per-object print settings
(the only settings mechanism Bambu Studio reliably honors in hand-made 3MFs)."""
import numpy as np, struct, zipfile, sys
from xml.sax.saxutils import quoteattr

DEFAULT_SETTINGS = {
    "ironing_type": "top", "ironing_flow": "10%", "ironing_speed": "20",
    "ironing_spacing": "0.15", "wall_loops": "4", "top_shell_layers": "5",
    "bottom_shell_layers": "4", "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid", "brim_type": "no_brim",
    "seam_position": "aligned", "elefant_foot_compensation": "0.15",
    "detect_thin_wall": "1", "only_one_wall_top": "1",
}

def read_stl(p):
    d = open(p, "rb").read(); n = struct.unpack("<I", d[80:84])[0]
    return np.frombuffer(d[84:], dtype=[('n', np.float32, 3), ('v', np.float32, (3, 3)),
                                        ('attr', np.uint16)], count=n)['v']

def stl_to_3mf(stl_path, out_path, name="part", bed=256.0, settings=None):
    tris = read_stl(stl_path).astype(np.float64)
    V = tris.reshape(-1, 3)
    uniq, inv = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    b0, b1 = uniq.min(0), uniq.max(0)
    tx = bed/2 - (b0[0]+b1[0])/2; ty = bed/2 - (b0[1]+b1[1])/2; tz = -b0[2]
    mdl = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<model unit="millimeter" xml:lang="en-US" '
           'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
           ' <metadata name="Application">BambuStudio</metadata>', ' <resources>',
           '  <object id="1" type="model"><mesh><vertices>',
           "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v) for v in uniq),
           '</vertices><triangles>',
           "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in F),
           '</triangles></mesh></object>', ' </resources>',
           ' <build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 %.3f %.3f %.3f" '
           'printable="1"/></build>' % (tx, ty, tz), '</model>']
    s = settings or DEFAULT_SETTINGS
    meta = "".join('    <metadata key=%s value=%s/>\n' % (quoteattr(str(k)), quoteattr(str(v)))
                   for k, v in s.items())
    model_settings = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
                      '  <object id="1">\n    <metadata key="name" value=%s/>\n'
                      '    <metadata key="extruder" value="1"/>\n%s'
                      '    <part id="1" subtype="normal_part"/>\n  </object>\n'
                      '  <plate>\n    <metadata key="plater_id" value="1"/>\n'
                      '    <model_instance>\n      <metadata key="object_id" value="1"/>\n'
                      '      <metadata key="instance_id" value="0"/>\n'
                      '    </model_instance>\n  </plate>\n</config>' % (quoteattr(str(name)), meta))
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxml'
          'formats.org/package/2006/content-types">\n <Default Extension="rels" Content'
          'Type="application/vnd.openxmlformats-package.relationships+xml"/>\n <Default '
          'Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3d'
          'model+xml"/>\n <Default Extension="config" ContentType="text/xml"/>\n</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schema'
            's.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3'
            'D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufactur'
            'ing/2013/01/3dmodel"/>\n</Relationships>')
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", "\n".join(mdl))
        z.writestr("Metadata/model_settings.config", model_settings)
    return out_path

if __name__ == "__main__":
    stl_to_3mf(sys.argv[1], sys.argv[2], name=sys.argv[3] if len(sys.argv) > 3 else "part")
