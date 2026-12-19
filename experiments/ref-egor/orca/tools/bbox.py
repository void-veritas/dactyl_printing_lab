import re,sys
# outer-wall and all-extrusion XY bbox of a G-code (absolute XY assumed)
ow=[1e9,1e9,-1e9,-1e9]; al=[1e9,1e9,-1e9,-1e9]; t=""; x=y=None
def up(b,x,y): b[0]=min(b[0],x);b[1]=min(b[1],y);b[2]=max(b[2],x);b[3]=max(b[3],y)
for l in open(sys.argv[1]):
    if l.startswith("; FEATURE:"): t=l[10:].strip(); continue
    if l.startswith(("G1 ","G0 ","G2 ","G3 ")):
        m=re.search(r"X(-?[\d.]+)",l); n=re.search(r"Y(-?[\d.]+)",l)
        if m: x=float(m.group(1))
        if n: y=float(n.group(1))
        if " E" in l and x is not None and y is not None and not l.split(";")[0].rstrip().endswith("E-") :
            e=re.search(r" E(-?[\d.]+)",l)
            if e and float(e.group(1))>0:
                up(al,x,y)
                if t=="Outer wall": up(ow,x,y)
f=lambda b:f"X {b[0]:.2f}..{b[2]:.2f} Y {b[1]:.2f}..{b[3]:.2f}"
print("outer wall:",f(ow)," all extrusions:",f(al))
