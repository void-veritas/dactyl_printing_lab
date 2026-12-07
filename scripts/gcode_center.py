import re,sys
xs=[];ys=[];t=""
for l in open(sys.argv[1]):
    if l.startswith("; FEATURE:"): t=l[10:].strip(); continue
    if t=="Outer wall" and l.startswith("G1 ") and " E" in l:
        m=re.search(r"X(-?[\d.]+)",l); n=re.search(r"Y(-?[\d.]+)",l)
        if m: xs.append(float(m.group(1)))
        if n: ys.append(float(n.group(1)))
print(f"{(min(xs)+max(xs))/2:.2f},{(min(ys)+max(ys))/2:.2f}  ext {max(xs)-min(xs):.1f}x{max(ys)-min(ys):.1f}")
