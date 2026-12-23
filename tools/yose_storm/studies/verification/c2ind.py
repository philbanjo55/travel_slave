import os, sys, datetime as dt
import c6
from c6 import *
END=Truth().end()
for sc in (0.725,0.695,0.663):
    c6.SC=sc; calls=[]
    for i in sorted(AM):
        if i.month not in (11,12,1,2,3) or i+9*ONE>END: continue
        M=c6.members(AM[i],0)
        b,anyb=c6.read(M)
        if b: calls.append('%s %s %d/%d'%(i,'FLY' if b[0]/b[2]+1e-9>=0.9 else 'POSS',b[0],b[2]))
    print('scale',sc,len(calls),'call mornings:',' | '.join(calls))
