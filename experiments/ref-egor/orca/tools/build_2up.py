# 2-up seed: base single-object seed dir (object 5 -> object_99.model) + mirrored half (plate 18 of the A1 project, object_25 mesh)
# usage: build_2up.py base_dir out_dir paintA.model maskAdd.npy [maskKeepFull.npy]
import re, os, shutil, sys, json, numpy as np
sys.path.insert(0,'.'); from repaint import repaint
base,dst,pa,addf=sys.argv[1:5]; keepf=sys.argv[5] if len(sys.argv)>5 else None
add=np.load(addf); keepfull=np.load(keepf) if keepf else np.zeros_like(add)
shutil.rmtree(dst,ignore_errors=True); shutil.copytree(base,dst)
shutil.copy(pa,f'{dst}/3D/Objects/object_99.model')
# mirrored half: no paint of its own -> full enforcers on the same face indices (face order matches, verified 3e-5 mm)
st=repaint('x/3D/Objects/object_25.model',f'{dst}/3D/Objects/object_98.model',np.zeros_like(add),add|keepfull,7,98)
r=open(f'{dst}/3D/_rels/3dmodel.model.rels').read()
r=r.replace('</Relationships>',' <Relationship Target="/3D/Objects/object_98.model" Id="rel-98" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>')
open(f'{dst}/3D/_rels/3dmodel.model.rels','w').write(r)
m=open(f'{dst}/3D/3dmodel.model').read()
# place: A (object 5) centre x=62, B centre x=134, both y=110
it=re.search(r'(<item objectid="5"[^>]*transform=")([^"]+)(")',m); v=it.group(2).split()
cA=(729.81-727.967371, -548.43+553.085142)   # bbox centre minus item translation, plate 19
v[9]='%.6f'%(62-cA[0]); v[10]='%.6f'%(110-cA[1]); m=m[:it.start(2)]+' '.join(v)+m[it.end(2):]
tB="0.0582666704 -0.514874223 0.855283303 0.990469362 -0.0772890298 -0.114003723 -0.124801595 -0.853774525 -0.505463769".split()
cB=(528.158-531.126366, -561.448+566.636243)
itemB=f'  <item objectid="6" p:UUID="00000006-b1ec-4553-aec9-835e5b724bb6" transform="{" ".join(tB)} {134-cB[0]:.6f} {110-cB[1]:.6f} 70.2276876" printable="1"/>\n'
objB='''  <object id="6" p:UUID="00000006-61cb-4c03-9d28-80fed5dfa1dc" type="model">
   <components>
    <component p:path="/3D/Objects/object_98.model" objectid="98" p:UUID="00060000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
'''
m=m.replace(' </resources>',objB+' </resources>').replace(' </build>',itemB+' </build>')
open(f'{dst}/3D/3dmodel.model','w').write(m)
ms=open(f'{dst}/Metadata/model_settings.config').read()
o5=re.search(r'  <object id="5">.*?</object>\n',ms,re.S).group(0)
o6=o5.replace('<object id="5">','<object id="6">').replace('<part id="99"','<part id="98"')
o6=re.sub(r'(<metadata key="name" value=")cygnus_3x5_top ([^"]*)"/>',r'\1cygnus_3x5_top MIRROR \2"/>',o6,count=1)
ms=ms.replace(o5,o5+o6)
ms=re.sub(r'(    </model_instance>\n)',r'\1    <model_instance>\n      <metadata key="object_id" value="6"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="903"/>\n    </model_instance>\n',ms,count=1)
ms=re.sub(r'(plater_name" value=")([^"]*)"',r'\1\2 2up"',ms)
open(f'{dst}/Metadata/model_settings.config','w').write(ms)
d=json.load(open(f'{dst}/Metadata/project_settings.config')); d['wipe_tower_x']=['205']; d['wipe_tower_y']=['200']; json.dump(d,open(f'{dst}/Metadata/project_settings.config','w'),indent=4)
print('mirror paint',st); print(re.findall(r'identify_id" value="\d+"',ms), re.findall(r'name" value="cygnus[^"]*"',ms))
