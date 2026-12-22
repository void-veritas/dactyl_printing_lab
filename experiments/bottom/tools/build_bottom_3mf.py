"""Build X2D project: 2x Cygnus 3x5 wireless bottom (normal + mirror) + 2x supermini holder (normal + mirror).
Settings = v3_fixed (top) project_settings with supports off. Meshes: bottom from Egor's source 3mf (object_23, watertight),
holder from Egor's STL laid flat as in source plate 21.
usage: build_bottom_3mf.py v3_unzipped_dir bottom_npz holder_print.stl layout.pkl out.3mf"""
import sys, os, re, json, shutil, zipfile, pickle, numpy as np, trimesh
src, bnpz, hstl, lay, out = sys.argv[1:6]
mask = np.load(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] else None   # support-enforcer faces of the bottom mesh
over = json.load(open(sys.argv[7])) if len(sys.argv) > 7 else {'enable_support': '0'}
L = pickle.load(open(lay, 'rb'))
d = np.load(bnpz); BV = d['V'] - (d['ref_min'] if 'ref_min' in d.files else d['V'].min(0)); BF = d['F']
holders = os.environ.get('NO_HOLDERS') is None
H = trimesh.load(hstl); HV = H.vertices - H.vertices.min(0); HF = H.faces
def mirror(V, F, xmax=None):
    V = V.copy(); V[:, 0] = (V[:, 0].max() if xmax is None else xmax) - V[:, 0]; return V, F[:, [0, 2, 1]]
def rotz(V, deg):
    t = np.radians(deg); R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]); return V @ R.T
parts = []
# A: bottom as is, shifted
parts.append(('cygnus_3x5_bottom_wireless L', BV + [L['sx'], L['sy'], 0], BF, True, mask))
XMAX = float(d['ref_max'][0] - d['ref_min'][0]) if 'ref_max' in d.files else None
MV, MF = mirror(BV, BF, XMAX)
# footprint B in nest was the mirrored mesh (obj10 = source mirror item); recompute same: obj10 min-shifted == mirror of obj6 min-shifted (checked by bounds)
parts.append(('cygnus_3x5_bottom_wireless R (mirror)', rotz(MV, 15) + [L['tx'], L['ty'], 0], MF, True, mask))
for i, (x0, y0, x1, y1) in enumerate(L['spots'] if holders else []):
    V, F = (HV, HF) if i == 0 else mirror(HV, HF)
    parts.append(('controller_holder_supermini_wireless' + (' (mirror)' if i else ''), V + [x0, y0, 0], F, False, None))
w = 'build_tmp'; shutil.rmtree(w, ignore_errors=True); shutil.copytree(src, w)
for f in os.listdir(f'{w}/3D/Objects'): os.remove(f'{w}/3D/Objects/{f}')
for f in os.listdir(f'{w}/Metadata'):
    if f.endswith('.png'): os.remove(f'{w}/Metadata/{f}')
res, items, rels, mset, inst = [], [], [], [], []
for k, (name, V, F, slow, pm) in enumerate(parts):
    oid, cid = 2 * k + 2, 2 * k + 1
    c = (V.min(0) + V.max(0)) / 2; c[2] = V[:, 2].min() + (V[:, 2].max() - V[:, 2].min()) / 2
    Vl = V - c
    fn = f'/3D/Objects/object_{k+1}.model'
    with open(w + fn, 'w') as fo:
        fo.write('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n')
        fo.write(f'  <object id="{cid}" p:UUID="{cid:08x}-81cb-4c03-9d28-80fed5dfa1dc" type="model">\n   <mesh>\n    <vertices>\n')
        fo.write(''.join(f'     <vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>\n' for x, y, z in Vl))
        fo.write('    </vertices>\n    <triangles>\n')
        fo.write(''.join(f'     <triangle v1="{a}" v2="{b}" v3="{cc}"' + (' paint_supports="4"' if pm is not None and pm[i] else '') + '/>\n' for i, (a, b, cc) in enumerate(F)))
        fo.write('    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n')
    res.append(f'  <object id="{oid}" p:UUID="{oid:08x}-61cb-4c03-9d28-80fed5dfa1dc" type="model">\n   <components>\n    <component p:path="{fn}" objectid="{cid}" p:UUID="{oid:04x}0000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n')
    items.append(f'  <item objectid="{oid}" p:UUID="{oid:08x}-b1ec-4553-aec9-835e5b724bb4" transform="1 0 0 0 1 0 0 0 1 {c[0]:.6f} {c[1]:.6f} {c[2]:.6f}" printable="1"/>\n')
    rels.append(f' <Relationship Target="{fn}" Id="rel-{k+1}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n')
    extra = ('    <metadata key="outer_wall_speed" value="25"/>\n    <metadata key="overhang_2_4_speed" value="15"/>\n    <metadata key="overhang_3_4_speed" value="10"/>\n') if slow else ''
    mset.append(f'  <object id="{oid}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>\n{extra}    <part id="{cid}" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n    </part>\n  </object>\n')
    inst.append(f'    <model_instance>\n      <metadata key="object_id" value="{oid}"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{100+k}"/>\n    </model_instance>\n')
m = open(f'{w}/3D/3dmodel.model').read()
m = re.sub(r' <resources>.*</resources>', ' <resources>\n' + ''.join(res) + ' </resources>', m, flags=re.S)
m = re.sub(r'(<build[^>]*>).*</build>', r'\1\n' + ''.join(items).replace('\\', '\\\\') + ' </build>', m, flags=re.S)
m = re.sub(r'<metadata name="Title">[^<]*</metadata>', '<metadata name="Title">Cygnus 3x5 wireless bottom 2up + holders, X2D ABS-GF</metadata>', m)
open(f'{w}/3D/3dmodel.model', 'w').write(m)
open(f'{w}/3D/_rels/3dmodel.model.rels', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n' + ''.join(rels) + '</Relationships>\n')
ms = open(f'{w}/Metadata/model_settings.config').read()
ms = re.sub(r'  <object id=.*?(?=  <plate>)', ''.join(mset), ms, flags=re.S)
ms = re.sub(r'    <model_instance>.*</model_instance>\n', ''.join(inst), ms, flags=re.S)
ms = re.sub(r'(plater_name" value=")[^"]*"', r'\1Bottom 2up + holders"', ms)
ms = re.sub(r'\s*<metadata key="(thumbnail_file|thumbnail_no_light_file|top_file|pick_file)" value="[^"]*"/>', '', ms)
open(f'{w}/Metadata/model_settings.config', 'w').write(ms)
ps = json.load(open(f'{w}/Metadata/project_settings.config'))
ps.update(over)
# Orca/BS reload only keys listed in different_settings_to_system[0]; others fall back to the system preset
lst = ps['different_settings_to_system'][0].split(';')
fl = ps['different_settings_to_system'][1].split(';') if ps['different_settings_to_system'][1] else []
for k in over:
    if k.startswith(('textured_plate', 'nozzle_temperature', 'close_fan', 'hot_plate', 'eng_plate', 'fan_', 'filament_')):
        if k not in fl: fl.append(k)
    elif k not in lst: lst.append(k)
ps['different_settings_to_system'][1] = ';'.join(sorted(fl))
ps['different_settings_to_system'][0] = ';'.join(sorted(lst))
open(f'{w}/Metadata/project_settings.config', 'w').write(json.dumps(ps, indent=4))
if os.path.exists(out): os.remove(out)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, fs in os.walk(w):
        for f in fs:
            p = os.path.join(root, f); z.write(p, os.path.relpath(p, w))
shutil.rmtree(w)
for name, V, F, _, _ in parts: print(name, V.min(0).round(1), V.max(0).round(1))
