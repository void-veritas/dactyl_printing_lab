# parse G-code into extrusion segments: returns arrays x0,y0,x1,y1,z,feature_id
import re, numpy as np, sys, pickle
def parse(path):
    feats={}; rows=[]; x=y=z=0.0; f=-1; E_abs=False
    rx=re.compile(r'([XYZE])(-?[\d.]+)')
    for l in open(path):
        if l[0]==';':
            if l.startswith('; FEATURE:'):
                n=l[10:].strip(); f=feats.setdefault(n,len(feats))
            continue
        if l.startswith(('G1 ','G0 ')):
            d=dict(rx.findall(l.split(';')[0]))
            nx=float(d.get('X',x)); ny=float(d.get('Y',y)); nz=float(d.get('Z',z))
            e=float(d.get('E',0))
            if e>0 and (nx!=x or ny!=y) and l.startswith('G1'): rows.append((x,y,nx,ny,nz,f))
            x,y,z=nx,ny,nz
        elif l.startswith('M82'): E_abs=True
    a=np.array(rows,dtype=np.float64); return a,{v:k for k,v in feats.items()}
if __name__=='__main__':
    a,F=parse(sys.argv[1]); pickle.dump((a,F),open(sys.argv[2],'wb')); print(len(a),F)
