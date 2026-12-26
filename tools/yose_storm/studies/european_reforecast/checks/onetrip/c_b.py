import json,collections
from datetime import date as D
o=json.load(open('o.json'))
def f(s):return D.fromisoformat(s)
for g in('EU','R5','BIG'):
    print('==',g)
    for t in sorted(o[g]['M'],key=lambda t:t['i']):
        if t['share']>=.6-1e-9: print(' ',t['w'],t['i'],t['share'],t['out'],'reach' if t['reach'] else 'noreach',t['cam'],t['n'],t['src'])
def pol(g,cut,end,ev='paper',fb=None,start=(11,1)):
    """cut=(m,d) from which possible is accepted; end=(m,d) last decision morning"""
    res={}
    for w in sorted(map(int,o[g]['ws'])):
        if o[g]['ws'][str(w)]<60: continue
        def dt(md): return D(w-1 if md[0]>=9 else w,*md)
        r=None
        for t in sorted((t for t in o[g]['M'] if t['w']==w),key=lambda t:t['i']):
            i=f(t['i'])
            if i>dt(end): break
            if t['share']+1e-9>=.9 or (t['share']+1e-9>=.6 and i>=dt(cut)): r=t;break
        res[w]=r
    return res
def win(t,ev): return t is not None and t['out']=='prize' and (ev=='paper' or t['reach'])
print()
for end in((4,15),(2,28)):
  for g in('EU','R5','BIG'):
    for ev in('paper','open'):
        A=pol(g,(2,15),end); line=[]
        for cut in((11,1),(12,1),(12,15),(1,1),(1,15),(2,1),(2,15),(4,30)):
            B=pol(g,cut,end); n=len(B)
            w=sum(win(t,ev) for t in B.values()); tr=sum(t is not None for t in B.values())
            up=[y for y in B if win(B[y],ev) and not win(A[y],ev)]; dn=[y for y in B if win(A[y],ev) and not win(B[y],ev)]
            mm=o['mar']
            fb=w+sum(.16 for y in B if B[y] is None); act=w+sum(mm[str(y)]=='prize' for y in B if B[y] is None)
            line.append(f"{cut[0]}/{cut[1]}: {w}/{tr} trips of {n} (+{len(up)} -{len(dn)}) +16%fb {fb:.1f} actualMar {act}")
        print(g,ev,'end',end); [print('    ',l) for l in line]
print('mar prizes',[y for y,v in o['mar'].items() if v=='prize'],'none',[y for y,v in o['mar'].items() if v is None])
