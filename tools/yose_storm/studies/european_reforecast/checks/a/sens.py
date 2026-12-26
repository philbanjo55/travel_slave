exec(open('cmp.py').read().split("for nm,sh,key")[0])
for nm,RR,s in(('x0.85',R,1.205*.85),('x1.15',R,1.205*1.15),('even',R,1.411),('cell c',runs('c'),None),('T+1',runs(tshift=1),None),('T-1',runs(tshift=-1),None)):
    s=s or fit(RR)[0]; A=analyse(RR,s); a=sim2(.9); b=[t for t in sim2(.6) if t['cnt']<9]
    print(nm,round(s,3),'strong',sum(t['prize'] or 0 for t in a),len(a),'possible',sum(t['prize'] or 0 for t in b),len(b))
