import gzip,re,numpy as np,sys
f=gzip.open(sys.argv[1],'rt')
x=y=z=0;tool=0;feat='';out=[]
num=re.compile(r'([XYZEF])(-?[\d.]+)')
for line in f:
    if line.startswith('; FEATURE:'): feat=line[10:].strip();continue
    if line.startswith('; Z_HEIGHT:'): z=float(line.split(':')[1]);continue
    if line[0]=='T' and line[1].isdigit():
        t=int(line[1:].split()[0]); 
        if t<10: tool=t
        continue
    if line.startswith(('G1 ','G0 ','G2 ','G3 ')):
        d=dict((k,float(v)) for k,v in num.findall(line.split(';')[0]))
        nx=d.get('X',x);ny=d.get('Y',y)
        if 'Z' in d and line.startswith(('G0','G1')) and 'E' not in d: pass
        e=d.get('E',0)
        if e>0 and feat and feat not in ('Prime tower','Custom'):
            L=np.hypot(nx-x,ny-y); n=max(1,int(L/0.25))
            for i in range(n):
                t=(i+0.5)/n; out.append((x+(nx-x)*t,y+(ny-y)*t,z,tool,{'Support':1,'Support interface':2}.get(feat,0)))
        x,y=nx,ny
a=np.array(out,np.float32); np.save('pts.npy',a)
print(a.shape, np.unique(a[:,3:5],axis=0,return_counts=True))
