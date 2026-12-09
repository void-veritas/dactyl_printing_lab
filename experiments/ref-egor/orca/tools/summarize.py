import json,glob,os,re,subprocess
rows=[]
for d in sorted(glob.glob('out/*/')):
    n=d.split('/')[-2]; g=glob.glob(d+'plate_*.gcode'); 
    if not g: continue
    g=g[0]; s=json.load(open(g.replace('.gcode','.statistics.json')))
    S=s['summary']; f=S['filaments'][0]; L=s['layers']
    hdr={}
    for l in open(g):
        m=re.match(r'; (\w+) = (.*)',l)
        if m: hdr[m.group(1)]=m.group(2)
    l0=L[0]['features']
    bb=subprocess.run(['python3','bbox.py',g],capture_output=True,text=True).stdout.strip()
    rows.append(dict(name=n,time_h=round(S['time']/3600,2),layers=S['layer_count'],total_g=round(f['weight'],1),model_g=round(f['model']['weight'],1),support_g=round(f['support']['weight'],1),
        first_layer_model_mm3=round(sum(v['volume'] for k,v in l0.items() if not k.startswith('Support') and k not in('Brim','Skirt','Custom')),1),
        printer=hdr.get('printer_settings_id'),process=hdr.get('print_settings_id'),filament=hdr.get('filament_settings_id'),
        **{k:hdr.get(k) for k in ['layer_height','wall_loops','wall_generator','detect_thin_wall','support_type','support_style','support_threshold_angle','support_top_z_distance','support_on_build_plate_only','raft_layers','enable_arc_fitting','brim_type']},bbox=bb))
json.dump(rows,open('summary.json','w'),indent=1)
for r in rows: print(r)
