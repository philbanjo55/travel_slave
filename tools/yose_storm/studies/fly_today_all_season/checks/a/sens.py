from sim import *
import json
# check reading against the library
for n in ('reforecast','gefs11','gefs','ecmwf','ecr'):
    if n=='ecr': E.make(E.fc(),1.205)
    else: 
        if n not in AR.RUNS: AR.RUNS[n],AR.PM0[n]=AR.load(n)
    hit,wet=E.table(n); bad=tot=0
    for i in AR.RUNS[n].inits:
        if i not in A[n]: bad+=1; continue
        mine={L:(k,t,sf) for L,k,t,sf in A[n][i][0]}
        for L in range(2,9):
            c=hit[i][L]; tot+=1
            if c is None or c[1]<.8*AR.RUNS[n].nver: bad+= L in mine; continue
            if L not in mine or mine[L][:2]!=c or mine[L][2]!=E.fstart_t(wet[i],L): bad+=1
    print('check',n,'cells',tot,'different',bad)
V={'main':{}, 'late clear day 3-8 ahead':dict(lw=(3,8)),'late 2-7 ahead':dict(lw=(2,7)),'all 2-7 ahead':dict(lw=(2,7),ow=(2,7)),
 'late from 6 Jan':dict(ls=(1,6)),'late from 1 Jan':dict(ls=(1,1)),'late from 15 Dec':dict(ls=(12,15)),'late from 1 Nov':dict(ls=(11,1)),
 'end 15 Feb':dict(end=(2,15)),'end 15 Mar':dict(end=(3,15)),'end 15 Apr':dict(end=(4,15)),'end 15 Apr no March':dict(end=(4,15),fb=False),'no March fallback':dict(fb=False),'March 4-7':dict(mar=(4,7)),'March 3-8':dict(mar=(3,8)),
 'near-closures count shut':dict(cl=near),'full-day closures file':dict(cl=OFFDAY),'on paper':dict(paper=True),'stay only clear day+1':dict(cap=0),
 'tie on-time first':dict(tie='on'),'tie late first':dict(tie='late'),'ungraded = trip used, loss':dict(ung='loss')}
for v,k in V.items():
    o=[]
    for n in ('ecr','r5','big','head'):
        r={p:total(n,p,**k) for p in('P0','P1','P2')}; u=cmp(r['P0'],r['P1']); w=cmp(r['P0'],r['P2'])
        o.append(f"{n} {'/'.join(str(sum(x[0] for x in r[p].values())) for p in r)} P1+{u[0]}-{u[1]}"+(f" P2+{w[0]}-{w[1]}" if n=='head' else ''))
    print(f'{v:28}',' | '.join(o))
# head pieces: single sources
for nm,ss,ys in (('head ecr first yrs + gefs only',None,None),):
    pass
for s,ys in ((['gefs11','gefs'],range(2017,2027)),(['ecmwf'],range(2024,2027)),(['ecr'],range(2000,2017)),(['reforecast'],range(2000,2017))):
    r={p:{y:winter(s,y,p) for y in ys} for p in('P0','P1','P2')}; print(s,len(ys),{p:sum(v[0] for v in r[p].values()) for p in r},cmp(r['P0'],r['P1']),cmp(r['P0'],r['P2']))
# ecr scales
import build
for sc in (1.411,1.369):
    build.SC['ecr']=sc; A['ecr']=build.go('ecr')[1]
    for n in('ecr','head'):
        r={p:total(n,p) for p in('P0','P1','P2')}; print('ecr scale',sc,n,{p:sum(v[0] for v in r[p].values()) for p in r},cmp(r['P0'],r['P1']),cmp(r['P0'],r['P2']))
