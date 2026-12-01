import json, statistics as st
W='/tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/cover7/'
ens={r['t']:r for r in json.load(open(W+'ens.json'))}
tr={r['t']:r for r in json.load(open(W+'truth_fall.json'))}
fc={r['model']:dict((a,b) for a,b in r['d'] if b is not None) for r in json.load(open(W+'fc_fall.json'))}
SEVEN=['ecmwf_ifs025','gem_seamless','gfs_seamless','icon_seamless','meteofrance_seamless','ncep_hrrr_conus','ukmo_seamless']
def auc(xs,ys):  # xs score for "hidden", ys 1=hidden
    pos=[x for x,y in zip(xs,ys) if y]; neg=[x for x,y in zip(xs,ys) if not y]
    if not pos or not neg: return None
    s=sum((p>n)+0.5*(p==n) for p in pos for n in neg); return s/(len(pos)*len(neg))
rows=[]
for t,e in ens.items():
    # truth: the 3-hour block starting at t (hours t, t+1h, t+2h), need camera votes
    hs=[tr[t+3600*k] for k in range(3) if (t+3600*k) in tr and tr[t+3600*k]['cams']>=2 and tr[t+3600*k]['hidden'] is not None]
    if len(hs)<2: continue
    hid=sum(h['hidden'] for h in hs)/len(hs)
    m7=[]
    for m in SEVEN:
        v=[fc[m][t+3600*k] for k in range(3) if (t+3600*k) in fc[m]]
        if v: m7.append(sum(v)/len(v))
    if len(m7)<5 or not e['ct']: continue
    ct=e['ct']; lm=[max(a,b) for a,b in zip(e['cl'],e['cm'])]; cl=e['cl']
    rows.append(dict(t=t,y=int(hid>=0.5),m7=m7,ct=ct,lm=lm,cl=cl,ec=fc['ecmwf_ifs025'].get(t)))
n=len(rows); y=[r['y'] for r in rows]
print('3-hour blocks with camera truth:',n,' hidden in',sum(y),'(%.0f%%)'%(100*sum(y)/n))
S={
 'ECMWF single forecast (cloud)': [r['ec'] if r['ec'] is not None else 50 for r in rows],
 'ECMWF 51: average cloud': [st.mean(r['ct']) for r in rows],
 'ECMWF 51: share of versions cloudy (>50%)': [sum(c>50 for c in r['ct'])/51 for r in rows],
 'ECMWF 51: average low+mid cloud': [st.mean(r['lm']) for r in rows],
 'ECMWF 51: average low cloud': [st.mean(r['cl']) for r in rows],
 'ECMWF 51: share with low cloud >20%': [sum(c>20 for c in r['cl'])/51 for r in rows],
 "T's 7: average cloud": [st.mean(r['m7']) for r in rows],
 "T's 7: how many say cloudy (>50%)": [sum(c>50 for c in r['m7'])/len(r['m7']) for r in rows],
}
def rank(xs):
    o=sorted(range(len(xs)),key=lambda i:xs[i]); r=[0]*len(xs)
    for k,i in enumerate(o): r[i]=k
    return r
S["T's 7 + ECMWF 51 (total cloud) together"]=[a+b for a,b in zip(rank(S["T's 7: average cloud"]),rank(S['ECMWF 51: average cloud']))]
S["T's 7 + ECMWF 51 low cloud together"]=[a+b for a,b in zip(rank(S["T's 7: average cloud"]),rank(S['ECMWF 51: average low cloud']))]
print('\nHow well each one sorts hidden from clear (50 = coin flip, 100 = perfect):')
for k,v in S.items(): print('  %-45s %.0f'%(k,100*auc(v,y)))
# spread among 51 vs among 7
sp51=[st.pstdev(r['ct']) for r in rows]; sp7=[st.pstdev(r['m7']) for r in rows]
print('\naverage spread (cloud points): among the 51 = %.0f, among the 7 = %.0f'%(st.mean(sp51),st.mean(sp7)))
# range coverage
# does spread tell you when to trust? error of the mean call when spread low vs high
def err(score,thr=50): return [int((s>thr)!=yy) for s,yy in zip(score,y)]
for nm,mean,sp in (("51",S['ECMWF 51: average cloud'],sp51),("7",S["T's 7: average cloud"],sp7)):
    e=err(mean); med=st.median(sp)
    lo=[x for x,s in zip(e,sp) if s<=med]; hi=[x for x,s in zip(e,sp) if s>med]
    print('  the %s: wrong %.0f%% when they agree, %.0f%% when they are split'%(nm,100*st.mean(lo),100*st.mean(hi)))
# surprises of the 7 and what 51 said
print('\nSurprises of the 7 (all say cloudy but peaks out / all say clear but hidden):')
s1=[r for r in rows if all(c>50 for c in r['m7']) and r['y']==0]
s2=[r for r in rows if all(c<=50 for c in r['m7']) and r['y']==1]
allc=[r for r in rows if all(c>50 for c in r['m7'])]; allk=[r for r in rows if all(c<=50 for c in r['m7'])]
print('  all 7 cloudy: %d blocks, peaks out anyway in %d'%(len(allc),len(s1)))
for r in s1: print('     51 versions saying clear: %d of 51 (low cloud avg %.0f)'%(sum(c<=50 for c in r['ct']), st.mean(r['cl'])))
print('  all 7 clear: %d blocks, hidden anyway in %d'%(len(allk),len(s2)))
for r in s2: print('     51 versions saying cloudy: %d of 51 (low cloud avg %.0f)'%(sum(c>50 for c in r['ct']), st.mean(r['cl'])))
# surprises of 51
a=[r for r in rows if all(c>50 for c in r['ct'])]; b=[r for r in rows if all(c<=50 for c in r['ct'])]
print('  all 51 cloudy: %d blocks, out anyway %d | all 51 clear: %d blocks, hidden anyway %d'%(len(a),sum(1-r['y'] for r in a),len(b),sum(r['y'] for r in b)))
