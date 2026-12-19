# repaint object model file: keep original paint only on `keep` faces, full enforcer "4" on `add` faces, remove all other paint
import re, numpy as np, sys
def repaint(path_in, path_out, keep, add, obj_id_from=None, obj_id_to=None):
    s=open(path_in).read(); i=[0]; st=[0,0,0]
    def f(m):
        t=m.group(0); k=i[0]; i[0]+=1
        base=re.sub(r' paint_supports="[^"]*"','',t)
        if add[k]: st[0]+=1; return base.replace('/>',' paint_supports="4"/>')
        if keep[k] and 'paint_supports=' in t: st[1]+=1; return t
        if 'paint_supports=' in t: st[2]+=1
        return base
    s=re.sub(r'<triangle [^>]*/>',f,s); assert i[0]==len(add),(i[0],len(add))
    if obj_id_from is not None: s=s.replace(f'<object id="{obj_id_from}"',f'<object id="{obj_id_to}"',1)
    open(path_out,'w').write(s); return dict(added=st[0],kept=st[1],removed=st[2])
