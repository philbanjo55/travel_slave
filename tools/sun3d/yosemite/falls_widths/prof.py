# usage: prof.py img x0 x1 ybrink ybase [steps]
# width (px) of the bright column per row, full width at half max above the row's background (median of the window edges)
import sys, numpy as np
from PIL import Image
f=sys.argv[1]; x0,x1,yb,ye=map(int,sys.argv[2:6]); n=int(sys.argv[6]) if len(sys.argv)>6 else 10
a=np.asarray(Image.open(f).convert('L'),float)
H=ye-yb
for i in range(n+1):
    y=int(round(yb+H*i/n)); 
    rows=a[max(y-1,0):y+2, x0:x1].mean(0)
    bg=np.median(np.r_[rows[:max(3,len(rows)//6)], rows[-max(3,len(rows)//6):]])
    pk=rows.max(); j=rows.argmax()
    half=bg+(pk-bg)/2
    if pk-bg<12: print(f"{i/n:4.2f} y{y} weak"); continue
    l=j
    while l>0 and rows[l-1]>=half: l-=1
    r=j
    while r<len(rows)-1 and rows[r+1]>=half: r+=1
    # sub-pixel edges
    def edge(k,k2):
        v1,v2=rows[k],rows[k2]
        return k+(half-v1)/(v2-v1)*(k2-k) if v2!=v1 else k
    L=edge(l,l-1) if l>0 else l; R=edge(r,r+1) if r<len(rows)-1 else r
    print(f"{i/n:4.2f} y{y} w {R-L:5.1f}px  contrast {pk-bg:5.1f}")
print('height px',H)
