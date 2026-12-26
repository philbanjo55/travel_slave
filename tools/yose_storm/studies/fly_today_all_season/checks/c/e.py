from v import *
old,big=head()
for pc in ((1,4),(1,3),(1,1)): marks(f'possible on-time from {pc}',old,big,pc=pc)
print([f(t) for t in old if t['i'] in (D(2005,1,3),D(2005,1,4),D(2005,1,5))],[t['win'] for t in old if t['i']==D(2005,1,4)])
setscale(1.411,1); marks('even scale, possible from 4 Jan',*head(),pc=(1,4)); setscale(1.205,1)
for k,n in ((6,7),(3,7),(24,29),(23,29),(33,46),(7,11),(13,17)): print(k,n,E.wilson(k,n))
H=old+[t for t in big if t['w']>=2017]; L=lst(H,SL)
# camera overrides
for nm,X in (('strong late',L),('poss on',lst(H,PO)),('strong on',lst(H,lambda t:not t['late'] and st(t)))):
    print(nm,'cam upgrades',[str(t['i']) for t in X if camwin(t) and not t['win']],'downgrades',[str(t['i']) for t in X if t['win'] and not camwin(t)])
print('evicted-but-win',[str(t['i']) for t in H if t['win'] and any(cl(t['i']+k*day) for k in range((D.fromisoformat(t['pz'][-1])-t['i']).days+1))])
print('first with HET nonzero on fly day',[ (str(t['i']),C.snow1(C.VAL,t['i']+day),C.snow1(C.HET,t['i']+day),round(C.ERA[t['i']][3],1)) for t in L if not t['inb']])
