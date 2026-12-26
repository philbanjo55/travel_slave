from lib import *
print('CL used:',[(str(a),str(b)) for a,b in CL])
def show(t,A):
    i=t['i']; o=AR.grade(i,t['L'],A); print(f(t),'L',t['L'],'n',t['n'],'grade out/out2',o[0],o[1],'adry',o[4],'prevwet',o[5],'st',o[6],'| prize',t['pz'],'| inf',AR.in_first_floor(AR.Trip('h',i,t['L'],i+t['L']*day,A,A+1,'','',0,0,0,0,0,0,0,0,0)))
for g,ss in (('all old',['ecr','reforecast']),('BIG',['gefs11','gefs','ecmwf'])):
    T=cands(ss)
    for lab_,sel in (('STRONG LATE EVERY CALL',lambda t:t['late'] and st(t)),('LATE inb False / floor>=1',lambda t:t['late'] and (not t['inb'] or AR.fsnow(t['i'])>=1))):
        print('==',g,lab_)
        for t in T:
            if sel(t):
                i=t['i']; e=C.ERA.get(i)
                nx=C.snow1(C.VAL,i+day)
                show(t,0); print('      floor rep by morning -1..+9:',[ (C.snow1(C.VAL,i+k*day) if C.snow1(C.VAL,i+k*day) is None else round(C.snow1(C.VAL,i+k*day),1)) for k in range(-1,10)],'HET next',C.snow1(C.HET,i+day),'era pm mm',e and e[3], 'closed in stay',[str(i+k*day) for k in range(0,t['n']+1) if cl(i+k*day)])
