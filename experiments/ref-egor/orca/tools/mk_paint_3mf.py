# copy of an unpacked 3mf dir: add whole-face support-enforcer paint ("4") on mask faces of object_20 (plate 19 part)
import re, numpy as np, sys
d, mask = sys.argv[1], np.load(sys.argv[2])
p=f'{d}/3D/Objects/object_20.model'; s=open(p).read()
i=[0]; added=[0]; over=[0]
def f(m):
    t=m.group(0); k=i[0]; i[0]+=1
    if not mask[k]: return t
    if 'paint_supports=' in t:
        over[0]+=1; return re.sub(r'paint_supports="[^"]*"','paint_supports="4"',t)
    added[0]+=1; return t.replace('/>',' paint_supports="4"/>')
s2=re.sub(r'<triangle [^>]*/>',f,s); assert i[0]==len(mask)
open(p,'w').write(s2); print('faces',i[0],'newly painted',added[0],'already partly painted -> full',over[0])
