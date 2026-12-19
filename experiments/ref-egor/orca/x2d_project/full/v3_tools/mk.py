import re,numpy as np,shutil,os,zipfile,sys
from load import items
src='/home/claude/dactyl_printing_lab/experiments/ref-egor/orca/x2d_project/full/cygnus_top_X2D_ABS-GF_FULL_2up_v2_fixed.3mf'
def build(out,band_enforce):
    zin=zipfile.ZipFile(src); zout=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        data=zin.read(info.filename)
        for k,(p,_) in enumerate(items):
            if info.filename==p[2:]:
                sel=np.load(f'ledge{k}.npy'); s=data.decode(); i=[0]
                def rep(mo):
                    t=mo.group(0); j=i[0]; i[0]+=1
                    if sel[j] and 'paint_supports' not in t: t=t.replace('/>',' paint_supports="4"/>')
                    if band_enforce: t=t.replace('paint_supports="8"','paint_supports="4"')
                    return t
                s=re.sub(r'<triangle [^/]*/>',rep,s); assert i[0]==len(sel)
                data=s.encode()
        zout.writestr(info,data)
    zout.close()
build('/mnt/project-files/ref-egor/cygnus_top_X2D_ABS-GF_FULL_2up_v3_fixed.3mf',False)
build('/mnt/project-files/ref-egor/cygnus_top_X2D_ABS-GF_FULL_2up_v3_band_fixed.3mf',True)
