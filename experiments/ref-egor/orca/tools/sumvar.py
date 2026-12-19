import json,glob,re,sys
def hm(t): m=int(round(t/60)); return f"{m//60} ч {m%60:02d} мин"
for n in sys.argv[1:]:
    s=json.load(open(glob.glob(f'out/{n}/plate_*.statistics.json')[0])); S=s['summary']; fs=S['filaments']
    g=glob.glob(f'out/{n}/plate_*.gcode')[0]; z=0.0; zs=[]; rz=re.compile(r'Z(-?[\d.]+)')
    for l in open(g):
        if l.startswith(('G1 ','G0 ')):
            m=rz.search(l.split(';')[0]); z=float(m.group(1)) if m else z
        elif re.match(r'^T[01]\b',l): zs.append(z)
    zs=[x for x in zs if x>0.5]
    f=S['features']; feat={k:round(f[k]['time']/3600,2) for k in ['Support','Prime tower','Outer wall','Support interface'] if k in f}
    objs=[(o['name'][:30],round(o['weight'],1)) for o in s.get('objects',[])]
    print(n,hm(S['time']),'total %.1f'%sum(x['weight'] for x in fs),'part %.1f'%sum(x['model']['weight'] for x in fs),'supGF %.1f'%fs[0]['support']['weight'],'supABS %.1f'%(fs[1]['support']['weight'] if len(fs)>1 else 0),'tower %.1f'%sum(x['prime_tower']['weight'] for x in fs),'flush %.1f'%sum(x['flush']['weight'] for x in fs),'| changes',len(zs),('z %.1f..%.1f, <=55: %d'%(min(zs),max(zs),sum(1 for x in zs if x<=55)) if zs else ''),'|',feat,objs)
