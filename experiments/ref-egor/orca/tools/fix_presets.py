# Rewrite preset names in a 3MF's project_settings to Bambu system names (values untouched).
import json, zipfile, sys, shutil
src,dst=sys.argv[1],sys.argv[2]
zin=zipfile.ZipFile(src); d=json.loads(zin.read('Metadata/project_settings.config'))
ig=d['inherits_group']; proc=ig[0]; fils=ig[1:-1]; mach=ig[-1]
ids={'Bambu ABS-GF @BBL X2D 0.4 nozzle':'GFB50','Bambu Support for ABS @BBL X2D 0.4 nozzle':'GFS06'}
before={k:d.get(k) for k in ['print_settings_id','printer_settings_id','filament_settings_id','filament_ids']}
d['print_settings_id']=proc; d['printer_settings_id']=mach; d['filament_settings_id']=fils; d['filament_ids']=[ids[f] for f in fils]
zout=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data=zin.read(it.filename)
    if it.filename=='Metadata/project_settings.config': data=json.dumps(d,indent=4).encode()
    if it.filename=='Metadata/model_settings.config' and len(sys.argv)>3:   # e.g. "1 2": manual filament->nozzle map on every plate
        t=data.decode(); import re
        t=t.replace('<metadata key="filament_map_mode" value="Auto For Flush"/>','<metadata key="filament_map_mode" value="Manual"/>')
        t=re.sub(r'<metadata key="filament_maps" value="[^"]*"/>','',t)
        t=t.replace('<metadata key="filament_map_mode" value="Manual"/>','<metadata key="filament_map_mode" value="Manual"/>\n    <metadata key="filament_maps" value="%s"/>'%sys.argv[3])
        data=t.encode()
    zout.writestr(it,data)
zout.close()
print(src,'->',dst); print(' before',before); print(' after ',{k:d.get(k) for k in before}); print(' inherits_group',ig); print(' diffs',d.get('different_settings_to_system'))
