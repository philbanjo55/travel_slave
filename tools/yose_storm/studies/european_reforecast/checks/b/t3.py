import random,collections; from my import *
T=json.load(open('nocall.json'))
bad=0
def lab(d): return LAB[d]['prize'] if d in LAB else '-'
for t in T:
    a,b=D.fromisoformat(t['a']),D.fromisoformat(t['b']); ds=[a+i*day for i in range((b-a).days+1)]
    t['ds']=ds; t['mine']=[str(d) for d in ds if prize(d)]; bad+= t['mine']!=t['prize']; t['yes']=[str(d)[5:] for d in ds if lab(d)=='yes']; t['unl']=[d for d in ds if lab(d) in('-','na')]
print('all 170: prize-day lists differing from mine',bad)
random.seed(20261226)
for t in sorted(random.sample(T,20),key=lambda t:t['decided']):
    ds=t['ds']; print('\n#',t['decided'],round(t['share'],1),'fly',t['fly'],'stay',t['a'],t['b'],'study',t['out'],t['prize'],'cam',t['cam'],'| mine',t['mine'],'camyes',t['yes'])
    print('   ',' '.join(f"{str(d)[5:]}:{'V%.1f'%sn(V,d) if sn(V,d) is not None else 'V.'}/{'H%.1f'%sn(H,d) if sn(H,d) is not None else 'H.'}{'*' if clear(d) else ''}{'' if lab(d)=='-' else '='+lab(d)}" for d in ds))
print()
c=collections.Counter()
for t in T:
    if t['ds'][0]<D(2006,11,1): continue
    k='yes' if t['yes'] else 'no' if not t['unl'] else 'unk'; c[(t['out'],k)]+=1
    if t['out']!='prize' and t['yes']: print('non-prize with camera yes:',t['decided'],t['out'],t['yes'])
print(c)
