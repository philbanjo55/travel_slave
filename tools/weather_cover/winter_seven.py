import json, collections, datetime as dt, math, sys
W='/tmp/claude-0/-home-user-travel-slave/8a52edb1-f326-50db-9668-2666181de8d5/scratchpad/cover7/'
truth={}
for r in json.load(open(W+'truth.json')):
    t=dt.datetime.fromisoformat(r['hr'].replace(' ','T').replace('+00','+00:00'))
    truth[int(t.timestamp())]=(r['hidden'],r['cams'])
def season(ts): 
    d=dt.datetime.utcfromtimestamp(ts); return d.year if d.month>=7 else d.year-1
BINS=[10,30,50,70,101]
def b(c):
    for i,x in enumerate(BINS):
        if c<x: return i
def load(L):
    out={}
    for r in json.load(open(W+'fc%s.json'%L)):
        m=r['model'].split('@')[0]
        out[m]={t:c for t,c in r['d'] if c is not None}
    return out
SEVEN=['ecmwf_ifs025','gem_seamless','gfs_seamless','icon_seamless','meteofrance_seamless','ncep_hrrr_conus','ukmo_seamless']
def run(L, models, label):
    fc=load(L); models=[m for m in models if m in fc]
    # daylight hours local MST 8..16 => UTC 15..23
    hrs=[t for t in truth if 15<=dt.datetime.utcfromtimestamp(t).hour<=23 and truth[t][0] is not None]
    # leave-one-season-out p(hidden|bin) per model
    cnt=collections.defaultdict(lambda:[0,0])
    for t in hrs:
        for m in models:
            if t in fc[m]:
                k=(m,season(t),b(fc[m][t])); cnt[k][0]+=1; cnt[k][1]+=truth[t][0]
    def p(m,t):
        s=season(t); bb=b(fc[m][t]); n=h=0
        for s2 in (2024,2025):
            if s2!=s: n+=cnt[(m,s2,bb)][0]; h+=cnt[(m,s2,bb)][1]
        return (h+1)/(n+2)
    # day parts
    parts={'morning':(15,17),'midday':(18,20),'afternoon':(21,23)}
    rows=[]
    days=sorted(set(dt.datetime.utcfromtimestamp(t).date() for t in hrs))
    for d in days:
        for pn,(a,z) in parts.items():
            ts=[t for t in hrs if dt.datetime.utcfromtimestamp(t).date()==d and a<=dt.datetime.utcfromtimestamp(t).hour<=z]
            if len(ts)<2: continue
            tr=sum(1-truth[t][0] for t in ts)/len(ts)   # share of hours peaks out
            calls=[]
            for m in models:
                tt=[t for t in ts if t in fc[m]]
                if len(tt)<2: continue
                calls.append(sum(1-p(m,t) for t in tt)/len(tt))
            if len(calls)<max(4,len(models)-2): continue
            rows.append((d,pn,tr,calls))
    n=len(rows)
    out_truth=[r for r in rows if r[2]>=0.5]
    print('\n==',label,'models',len(models),'day-parts',n,'peaks out in',len(out_truth),'(%.0f%%)'%(100*len(out_truth)/n))
    # count of models calling "out" (p_out>=0.5) vs truth
    tab=collections.defaultdict(lambda:[0,0])
    for d,pn,tr,calls in rows:
        k=round(7*sum(c>=0.5 for c in calls)/len(calls))
        tab[k][0]+=1; tab[k][1]+= tr>=0.5
    print(' models saying OUT (of 7) -> times, share really out')
    for k in sorted(tab): print('  %d: %4d  %3.0f%%'%(k,tab[k][0],100*tab[k][1]/tab[k][0]))
    # surprises
    s_out=sum(1 for r in rows if r[2]>=0.5 and not any(c>=0.5 for c in r[3]))
    s_hid=sum(1 for r in rows if r[2]<0.5 and all(c>=0.5 for c in r[3]))
    print(' surprise: peaks OUT but no model called it: %d of %d out-parts (%.0f%%)'%(s_out,len(out_truth),100*s_out/max(1,len(out_truth))))
    print(' surprise: peaks HIDDEN but every model said out: %d of %d hidden-parts (%.0f%%)'%(s_hid,n-len(out_truth),100*s_hid/max(1,n-len(out_truth))))
    # truth inside range of the models' p_out (with tolerance): mean p vs truth brier
    br=sum((sum(c)/len(c)-(r2>=0.5))**2 for _,_,r2,c in rows)/n
    base=len(out_truth)/n; brc=base*(1-base)
    best=min(range(len(models)), key=lambda i: sum((c[i]-(r2>=0.5))**2 for _,_,r2,c in rows if len(c)==len(models)))
    full=[r for r in rows if len(r[3])==len(models)]
    for i,m in enumerate(models):
        print('   %-22s alone Brier %.3f'%(m, sum((c[i]-(r2>=0.5))**2 for _,_,r2,c in full)/len(full)))
    print(' Brier: all together %.3f | always-guess-average %.3f'%(br,brc))
    # spread: when models disagree (range of p >= .3) vs agree
    for nm,f in (('agree (spread<0.2)',lambda c: max(c)-min(c)<0.2),('split (spread>=0.4)',lambda c:max(c)-min(c)>=0.4)):
        rr=[r for r in rows if f(r[3])]
        if rr:
            e=sum(abs(sum(c)/len(c)-(t2>=0.5))>0.5 for _,_,t2,c in rr)
            print('  %-20s %4d parts, average call wrong %3.0f%%'%(nm,len(rr),100*e/len(rr)))
    return rows
r1=run('',SEVEN,'DAY AHEAD, T\'s 7')
r1b=run('',SEVEN+['jma_seamless'],'DAY AHEAD, 7 + Japan')
r2=run('@2',SEVEN,'2 DAYS AHEAD')
r3=run('@3',SEVEN,'3 DAYS AHEAD')
# leave-one-model-out at lead 1
for drop in SEVEN:
    pass
