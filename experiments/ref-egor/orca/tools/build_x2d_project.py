# Build a minimal 2-plate Bambu/Orca 3MF from plate 19 of Egor's project (geometry + his support paint).
# Plate 1 "R" = object 4 as is; plate 2 "S" = copy of the same mesh with per-object overrides.
import re, os, shutil, sys
src='x'; dst=sys.argv[1]; S_OVR=dict(outer_wall_speed='25',overhang_2_4_speed='15',overhang_3_4_speed='10')
STRIDE=256*1.2; BED_C=(128.0,128.0)
shutil.rmtree(dst,ignore_errors=True); os.makedirs(dst+'/3D/Objects'); os.makedirs(dst+'/3D/_rels'); os.makedirs(dst+'/Metadata'); os.makedirs(dst+'/_rels')
shutil.copy(f'{src}/[Content_Types].xml',dst)
open(f'{dst}/_rels/.rels','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
mesh=open(f'{src}/3D/Objects/object_20.model').read()
open(f'{dst}/3D/Objects/object_20.model','w').write(mesh)
m2=mesh.replace('<object id="3" p:UUID="00140000-81cb','<object id="99" p:UUID="00990000-81cb',1); assert m2!=mesh
open(f'{dst}/3D/Objects/object_99.model','w').write(m2)
open(f'{dst}/3D/_rels/3dmodel.model.rels','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n <Relationship Target="/3D/Objects/object_20.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n <Relationship Target="/3D/Objects/object_99.model" Id="rel-2" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
top=open(f'{src}/3D/3dmodel.model').read()
head=top[:top.index('<resources>')]
head=re.sub(r' <metadata name="(Description|Thumbnail_Middle|Thumbnail_Small|DesignerCover|ProfileCover)">.*?</metadata>\n','',head,flags=re.S)
item=re.search(r'<item objectid="4"[^>]*transform="([^"]+)"',top).group(1).split()
R=item[:9]; tx,ty,tz=map(float,item[9:])
# plate-19 world bbox centre of this part (from Orca --export-stls): 729.8,-548.4 -> offset from item translation
cx,cy=729.81,-548.43; ox,oy=cx-tx,cy-ty
def tr(k): return ' '.join(R)+' %.6f %.6f %.6f'%(k*STRIDE+BED_C[0]-ox, BED_C[1]-oy, tz)
body=f''' <resources>
  <object id="4" p:UUID="00000004-61cb-4c03-9d28-80fed5dfa1dc" type="model">
   <components>
    <component p:path="/3D/Objects/object_20.model" objectid="3" p:UUID="00040000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
  <object id="5" p:UUID="00000005-61cb-4c03-9d28-80fed5dfa1dc" type="model">
   <components>
    <component p:path="/3D/Objects/object_99.model" objectid="99" p:UUID="00050000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>
   </components>
  </object>
 </resources>
 <build p:UUID="2c7c17d8-22b5-4d84-8835-1976022ea370">
  <item objectid="4" p:UUID="00000004-b1ec-4553-aec9-835e5b724bb5" transform="{tr(0)}" printable="1"/>
  <item objectid="5" p:UUID="00000005-b1ec-4553-aec9-835e5b724bb5" transform="{tr(1)}" printable="1"/>
 </build>
</model>
'''
open(f'{dst}/3D/3dmodel.model','w').write(head+body)
ms=open(f'{src}/Metadata/model_settings.config').read()
o4=re.search(r'  <object id="4">.*?</object>\n',ms,re.S).group(0)
o4=re.sub(r'\s*<mesh_stat[^>]*/>','',o4)
o5=o4.replace('<object id="4">','<object id="5">').replace('<part id="3"','<part id="99"')
o5=o5.replace('    <metadata face_count','    '+'\n    '.join(f'<metadata key="{k}" value="{v}"/>' for k,v in S_OVR.items())+'\n    <metadata face_count',1)
o4=o4.replace('value="cygnus_3x5_top (1).stl"/>\n    <metadata key="extruder"','value="cygnus_3x5_top R"/>\n    <metadata key="extruder"',1)
o5=o5.replace('value="cygnus_3x5_top (1).stl"/>\n    <metadata key="extruder"','value="cygnus_3x5_top S (outer wall 25, overhangs 15 and 10)"/>\n    <metadata key="extruder"',1)
def plate(i,name,oid):
    return f'''  <plate>
    <metadata key="plater_id" value="{i}"/>
    <metadata key="plater_name" value="{name}"/>
    <metadata key="locked" value="false"/>
    <model_instance>
      <metadata key="object_id" value="{oid}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="{800+i}"/>
    </model_instance>
  </plate>
'''
open(f'{dst}/Metadata/model_settings.config','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'+o4+o5+plate(1,'R',4)+plate(2,'S',5)+'</config>\n')
shutil.copy(f'{src}/Metadata/project_settings.config',f'{dst}/Metadata/project_settings.config')
print(open(f'{dst}/Metadata/model_settings.config').read()[:1800])
