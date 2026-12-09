# Seed 3MF for "S+supABS": one plate, the S object (per-object outer wall 25 / overhangs 15,10),
# Egor's paint kept + enforcer paint added on boss 1 and lip faces with overhang >=45 deg (never on zoneBand).
import re, os, shutil, sys, numpy as np, trimesh
src='xproj'; dst=sys.argv[1]
w=trimesh.load('../repo/experiments/ref-egor/stl/ref_print.stl',process=False)
C=np.load('zoneC.npy'); lip=np.load('zoneLip.npy'); band=np.load('zoneBand.npy')
nz=w.face_normals[:,2]; oh45=nz<-np.sin(np.radians(45)); z=w.triangles_center[:,2]
boss1=C&~lip&oh45&(z>=134)&(z<=145); lipoh=lip&oh45
add=(boss1|lipoh)&~band
np.save(dst+'_addmask.npy',add); np.save(dst+'_boss1.npy',boss1); np.save(dst+'_lipoh.npy',lipoh)
print('boss1 faces',boss1.sum(),'%.0f mm2'%w.area_faces[boss1].sum(),'| lip>=45 faces',lipoh.sum(),'%.0f mm2'%w.area_faces[lipoh].sum(),'| band overlap',(add&band).sum())
shutil.rmtree(dst,ignore_errors=True); shutil.copytree(src,dst)
os.remove(f'{dst}/3D/Objects/object_20.model')
p=f'{dst}/3D/Objects/object_99.model'; s=open(p).read(); i=[0]; n=[0,0]
def f(m):
    t=m.group(0); k=i[0]; i[0]+=1
    if not add[k]: return t
    if 'paint_supports=' in t: n[1]+=1; return re.sub(r'paint_supports="[^"]*"','paint_supports="4"',t)
    n[0]+=1; return t.replace('/>',' paint_supports="4"/>')
s=re.sub(r'<triangle [^>]*/>',f,s); assert i[0]==len(add); open(p,'w').write(s); print('newly painted',n[0],'upgraded to full',n[1])
r=open(f'{dst}/3D/_rels/3dmodel.model.rels').read(); r=re.sub(r' <Relationship Target="/3D/Objects/object_20.model"[^>]*/>\n','',r); open(f'{dst}/3D/_rels/3dmodel.model.rels','w').write(r)
m=open(f'{dst}/3D/3dmodel.model').read()
m=re.sub(r'  <object id="4".*?</object>\n','',m,flags=re.S); m=re.sub(r'  <item objectid="4"[^>]*/>\n','',m)
# move object 5 to plate 1 (same local position as plate 1 had)
it=re.search(r'<item objectid="5"[^>]*transform="([^"]+)"',m); v=it.group(1).split(); v[9]='%.6f'%(float(v[9])-256*1.2)
m=m.replace(it.group(1),' '.join(v)); open(f'{dst}/3D/3dmodel.model','w').write(m)
ms=open(f'{dst}/Metadata/model_settings.config').read()
ms=re.sub(r'  <object id="4">.*?</object>\n','',ms,flags=re.S)
ms=re.sub(r'  <plate>\s*<metadata key="plater_id" value="1"/>.*?</plate>\n','',ms,flags=re.S)
ms=ms.replace('<metadata key="plater_id" value="2"/>','<metadata key="plater_id" value="1"/>').replace('value="S"/>','value="S+supABS"/>')
ms=ms.replace('cygnus_3x5_top S (outer wall 25, overhangs 15 and 10)','cygnus_3x5_top S+supABS (outer wall 25, overhangs 15 and 10)')
open(f'{dst}/Metadata/model_settings.config','w').write(ms)
