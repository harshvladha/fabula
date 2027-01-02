"""
Bambu Studio PROJECT 3MF writer — reverse-engineered against a real P2S reference file
(`3mf_to_print/reference.3mf`, saved by Bambu Studio 02.07.01.62). Verified conventions:

* Sub-object geometry lives in 3D/Objects/object_N.model and is resolved ONLY via
  3D/_rels/3dmodel.model.rels  (missing rels = meshes silently not loaded -> "Outside").
* Mesh vertices are CENTERED on the object's bbox centre; the build <item> transform
  places the CENTRE (so z translation = height/2).
* UUID conventions: container object = "%08d"+OBJ_SFX (file number),
  component & sub-object = "%04x%04x" (fileno, part idx) + suffix,
  build item = "%08d" (object id) + ITEM_SFX, build = fixed BUILD_UUID.
* Companion files: model_settings.config (per-part extruder = colours), cut_information.xml,
  slice_info.config, filament_sequence.json, project_settings.config.
* project_settings.config here is the USER'S real P2S profile dump
  (project_settings_template.json) with a few process overrides applied.

Filament slots in the bundled template: 1-2 = PLA, 3-4 = ASA. That is only what the template holds:
find out what is really loaded, and see UNIFORM_SLOT below when all slots hold one material.
"""
import zipfile, json, os
from xml.sax.saxutils import escape

BED = 256.0
HERE = os.path.dirname(os.path.abspath(__file__))

def _xml_attr(value):
    # Attribute whitespace must survive the XML reader's normalization too.
    return escape(str(value), {'"': '&quot;', '\t': '&#9;', '\n': '&#10;', '\r': '&#13;'})

OBJ_SFX    = "-61cb-4c03-9d28-80fed5dfa1dc"
SUBOBJ_SFX = "-81cb-4c03-9d28-80fed5dfa1dc"
COMP_SFX   = "-b206-40ff-9872-83e8017abed1"
BUILD_UUID = "2c7c17d8-22b5-4d84-8835-1976022ea369"
ITEM_SFX   = "-b1ec-4553-aec9-835e5b724bb4"

NS=('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
    'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
    'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
    'requiredextensions="p"')

# Set to a size in mm to paint the seam on the front-left corner of every part written (None: no paint).
# On a rounded corner use more than its radius, or nothing gets painted.
# A skirt ends at that corner, so the outline of a large part then starts next to it, not across the plate.
SEAM_CORNER=None
def _mesh_xml(V,F,end=None):
    vs=''.join('<vertex x="%.6f" y="%.6f" z="%.6f"/>'%(x,y,z) for x,y,z in V)
    seam=lambda t: False
    if SEAM_CORNER:
        x0=min(v[0] for v in V)+SEAM_CORNER; y0=min(v[1] for v in V)+SEAM_CORNER
        near=[v[0]<x0 and v[1]<y0 for v in V]
        seam=lambda t: near[t[0]] and near[t[1]] and near[t[2]]
    if end:
        ys=[v[1] for v in V]; lim=min(ys)+2 if end=='front' else max(ys)-2
        near=[y<lim if end=='front' else y>lim for y in ys]
        seam=lambda t: near[t[0]] and near[t[1]] and near[t[2]]
    ts=''.join('<triangle v1="%d" v2="%d" v3="%d"%s/>'%(*t,' paint_seam="4"' if seam(t) else '') for t in F)
    return '<mesh><vertices>%s</vertices><triangles>%s</triangles></mesh>'%(vs,ts)

# process keys re-applied on top of the user's profile template
OVERRIDES = {
    "wall_loops":"4","top_shell_layers":"5","bottom_shell_layers":"5",
    "sparse_infill_density":"25%","sparse_infill_pattern":"gyroid",
    "brim_type":"outer_only","brim_width":"8","brim_object_gap":"0",
    "draft_shield":"enabled",        # keeps warm air around the part -> big ASA anti-warp
    "seam_position":"back",
    # supports ALWAYS on, auto-tree, plate-only: adds nothing on support-free parts,
    # silently covers anything the slicer's detector flags. Zero user interference.
    "enable_support":"1","support_type":"tree(auto)",
    "support_on_build_plate_only":"1","support_threshold_angle":"35",
}

# per-filament overrides (arrays match AMS: 1 PLA, 2 PLA, 3 ASA, 4 ASA)
# ASA bed 100C + minimal fan = better first-layer grip and far less warping.
FILAMENT_OVERRIDES = {
    "textured_plate_temp":              ["55","55","100","100"],
    "textured_plate_temp_initial_layer":["55","55","100","100"],
    "hot_plate_temp":                   ["55","55","100","100"],
    "hot_plate_temp_initial_layer":     ["55","55","100","100"],
    "fan_min_speed":                    ["100","100","5","5"],
    "fan_max_speed":                    ["100","100","20","20"],
    "close_fan_the_first_x_layers":     ["1","1","5","5"],
    # 40 or more keeps the P2S holding heat; at 0 its start code turns on chamber autocooling (printability.md)
    "chamber_temperatures":             ["0","0","65","65"],
}

# The template's slots 3-4 are ASA: density, flow, cooling and speed limits, not only temperatures.
# Set to 1 (or 2) when every slot holds the same material, so all slots copy that slot's values
# (FILAMENT_OVERRIDES included, except PER_SLOT: colours and names you set there stay per slot).
PER_SLOT = {"filament_colour","filament_multi_colour","filament_settings_id","filament_ids","filament_vendor"}
UNIFORM_SLOT = None

def _same_material(j, slot):
    idx=j["filament_self_index"]; n=len(j["filament_colour"])
    mine=[i for i,x in enumerate(idx) if int(x)==slot]
    skip={"different_settings_to_system","inherits_group","printable_area","wrapping_exclude_area",
          "filament_map","filament_nozzle_map"}
    for k,v in j.items():
        if not isinstance(v,list) or k in skip: continue
        if len(v)==len(idx): j[k]=[v[i] for i in mine]*n        # one value per slot and nozzle variant
        elif len(v)==n: j[k]=[v[slot-1]]*n
    j["filament_self_index"]=[str(s+1) for s in range(n) for _ in mine]

def _project_settings(extra=None):
    tpl=os.path.join(HERE,"project_settings_template.json")
    j=json.load(open(tpl))
    if UNIFORM_SLOT: _same_material(j, UNIFORM_SLOT)
    ov=dict(OVERRIDES)
    if extra: ov.update(extra)
    j.update(ov)
    for k,v in FILAMENT_OVERRIDES.items(): j[k]=[v[UNIFORM_SLOT-1]]*len(v) if UNIFORM_SLOT and k not in PER_SLOT else list(v)
    # Bambu re-derives any key NOT registered in different_settings_to_system from the base
    # preset on load. Slot 0 = process; slots 1..N = per-filament. Register BOTH kinds.
    dss=j.get("different_settings_to_system")
    if not isinstance(dss,list) or not dss: dss=[""]
    nfil=len(j.get("filament_colour",["","","",""]))
    while len(dss) < nfil+2: dss.append("")
    # process overrides -> slot 0
    p=[s for s in dss[0].split(";") if s]
    for k in ov:
        if k not in p: p.append(k)
    dss[0]=";".join(p)
    # filament overrides -> each filament slot 1..nfil
    for fi in range(1,nfil+1):
        f=[s for s in dss[fi].split(";") if s]
        for k in FILAMENT_OVERRIDES:
            if k not in f: f.append(k)
        dss[fi]=";".join(f)
    j["different_settings_to_system"]=dss
    return json.dumps(j, indent=1)

def zigzag(containers):
    """Alternate the starting end, so each long part starts where the one before it finished and the
    nozzle never crosses the plate on layer 1. Bambu prints a row of objects from right to left."""
    for r,c in enumerate(reversed(containers)): c['end']='front' if r%2==0 else 'back'
    return containers

def write_bambu_3mf(path, containers, project_name="Fabula project", extra_overrides=None):
    """containers: [{'name':str, 'parts':[(part_name, V, F, extruder_1based)]}]
       Geometry is auto-centred; objects are arranged along X at plate centre.
       Optional 'end': 'front' or 'back' starts the outline and the floor lines at that end of the
       part. For rows of long parts use zigzag(): the floor always finishes at the other end.
       Optional 'pos': (x, y) of the part's centre on the plate, instead of the automatic row.
       Optional 'infill': floor line direction in degrees for this part."""
    import numpy as np

    # ---- centre each container's geometry; compute plate placements (centres) ----
    prepped=[]           # (name, [(pname, Vc, F, ext)], size)
    for c in containers:
        Vall=np.vstack([p[1] for p in c['parts']])
        mn,mx=Vall.min(0),Vall.max(0); ctr=(mn+mx)/2.0; size=mx-mn
        parts=[(_xml_attr(pn), V-ctr, F, ext) for (pn,V,F,ext) in c['parts']]
        prepped.append((_xml_attr(c['name']),parts,size))
    gap=15.0
    totw=sum(s[0] for _,_,s in prepped)+gap*(len(prepped)-1)
    curx=(BED-totw)/2.0
    centres=[]
    for _,_,s in prepped:
        centres.append((curx+s[0]/2.0, BED/2.0, s[2]/2.0)); curx+=s[0]+gap
    centres=[(*c['pos'],m[2]) if 'pos' in c else m for c,m in zip(containers,centres)]

    # ---- build all XML pieces ----
    subfiles={}; model_rels=[]; res_objs=[]; items=[]
    ms_objects=[]; ms_instances=[]; asm_items=[]; cut_objs=[]
    seq=1
    for k,(name,parts,size) in enumerate(prepped,1):
        pids=[]
        part_xml=[]; part_ms=[]; comp_list=[]
        fileno=None
        # part ids first, container id next (Bambu's global sequence)
        for idx,(pname,V,F,ext) in enumerate(parts):
            pids.append(seq); seq+=1
        cid=seq; seq+=1
        fileno=cid+1
        sub='3D/Objects/object_%d.model'%fileno
        for idx,(pname,V,F,ext) in enumerate(parts):
            pid=pids[idx]
            hexpfx='%04x%04x'%(fileno,idx)
            part_xml.append('<object id="%d" p:UUID="%s%s" type="model">%s</object>'%(pid,hexpfx,SUBOBJ_SFX,_mesh_xml(V,F,containers[k-1].get('end'))))
            comp_list.append('<component p:path="/%s" objectid="%d" p:UUID="%s%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>'%(sub,pid,hexpfx,COMP_SFX))
            part_ms.append('<part id="%d" subtype="normal_part">'
                           '<metadata key="name" value="%s"/>'
                           '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>'
                           '<metadata key="extruder" value="%d"/>'
                           '<mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>'
                           '</part>'%(pid,pname,ext,len(F)))
            cut_objs.append('<object id="%d"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object>'%pid)
        subfiles[sub]=('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n'
                       ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                       ' <resources>%s</resources>\n <build/>\n</model>'%(NS,''.join(part_xml)))
        model_rels.append('<Relationship Target="/%s" Id="rel-%d" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'%(sub,k))
        res_objs.append('<object id="%d" p:UUID="%08d%s" type="model"><components>%s</components></object>'%(cid,fileno,OBJ_SFX,''.join(comp_list)))
        cx,cy,cz=centres[k-1]
        items.append('<item objectid="%d" p:UUID="%08d%s" transform="1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f" printable="1"/>'%(cid,cid,ITEM_SFX,cx,cy,cz))
        total_faces=sum(len(F) for _,_,F,_ in parts)
        end=containers[k-1].get('end')
        ang=containers[k-1].get('infill', {'front':45,'back':225}.get(end))
        own='<metadata key="infill_direction" value="%s"/>'%ang if ang is not None else ''
        ms_objects.append('<object id="%d"><metadata key="name" value="%s"/><metadata key="extruder" value="%d"/>%s'
                          '<metadata face_count="%d"/>%s</object>'%(cid,name,parts[0][3],own,total_faces,''.join(part_ms)))
        ms_instances.append('<model_instance><metadata key="object_id" value="%d"/><metadata key="instance_id" value="0"/>'
                            '<metadata key="identify_id" value="%d"/></model_instance>'%(cid,60+cid*5))
        asm_items.append('<assemble_item object_id="%d" instance_id="0" transform="1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f" offset="0 0 0" />'%(cid,cx,cy,cz))
        cut_objs.append('<object id="%d"><cut_id id="0" check_sum="1" connectors_cnt="0"/></object>'%cid)

    root=('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<model unit="millimeter" xml:lang="en-US" %s>\n'
          ' <metadata name="Application">BambuStudio-02.07.01.62</metadata>\n'
          ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
          ' <metadata name="Copyright"></metadata>\n'
          ' <metadata name="CreationDate">2026-07-04</metadata>\n'
          ' <metadata name="Description"></metadata>\n'
          ' <metadata name="Designer"></metadata>\n'
          ' <metadata name="DesignerCover"></metadata>\n'
          ' <metadata name="DesignerUserId"></metadata>\n'
          ' <metadata name="License"></metadata>\n'
          ' <metadata name="ModificationDate">2026-07-04</metadata>\n'
          ' <metadata name="Origin"></metadata>\n'
          ' <metadata name="Title">%s</metadata>\n'
          ' <resources>\n%s\n </resources>\n'
          ' <build p:UUID="%s">\n%s\n </build>\n</model>'
          %(NS,escape(str(project_name)),'\n'.join('  '+o for o in res_objs),BUILD_UUID,'\n'.join('  '+i for i in items)))

    model_settings=('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n%s\n'
                    '  <plate>\n'
                    '    <metadata key="plater_id" value="1"/>\n'
                    '    <metadata key="plater_name" value=""/>\n'
                    '    <metadata key="locked" value="false"/>\n'
                    '    <metadata key="filament_map_mode" value="Auto For Flush"/>\n'
                    '%s\n  </plate>\n'
                    '  <assemble>\n%s\n  </assemble>\n</config>'
                    %('\n'.join('  '+o for o in ms_objects),
                      '\n'.join('    '+i for i in ms_instances),
                      '\n'.join('   '+a for a in asm_items)))

    cut_information=('<?xml version="1.0" encoding="utf-8"?>\n<objects>\n%s\n</objects>'
                     %('\n'.join(' '+o for o in cut_objs)))
    slice_info=('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n  <header>\n'
                '    <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
                '    <header_item key="X-BBL-Client-Version" value="02.07.01.62"/>\n'
                '  </header>\n</config>')
    filament_sequence='{"plate_1":{"nozzle_sequence":[],"optimal_assignment":[],"sequence":[]}}'

    ct=('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Default Extension="gcode" ContentType="text/x.gcode"/></Types>')
    rels=('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
          '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
          '</Relationships>')
    mrels=('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n %s\n</Relationships>'
           %('\n '.join(model_rels)))

    # Prepare settings before opening the output, so profile errors cannot truncate it.
    project_settings = _project_settings(extra_overrides)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',ct)
        z.writestr('_rels/.rels',rels)
        z.writestr('3D/3dmodel.model',root)
        z.writestr('3D/_rels/3dmodel.model.rels',mrels)
        for p,s in subfiles.items(): z.writestr(p,s)
        z.writestr('Metadata/model_settings.config',model_settings)
        z.writestr('Metadata/project_settings.config',project_settings)
        z.writestr('Metadata/cut_information.xml',cut_information)
        z.writestr('Metadata/slice_info.config',slice_info)
        z.writestr('Metadata/filament_sequence.json',filament_sequence)
