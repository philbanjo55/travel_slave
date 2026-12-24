import csv,glob,collections,json,sys
key={r['code']:r['date'] for r in csv.DictReader(open('blind_key.csv'))}
days={r['date']:r for r in csv.DictReader(open('days.csv'))}
lab=collections.defaultdict(dict)
for f in sorted(glob.glob('labels/L*_c*.csv')):
    L=f.split('/')[-1][:2]
    for r in csv.DictReader(open(f)):
        c=(r.get('code') or '').strip()
        if c in key: lab[key[c]][L]={k:(v or '').strip().lower() for k,v in r.items() if k}
FIELDS=['usable','sky_am','cliffs_am','ground','trees_am','trees_noon','mist_am','falling_am','sky_noon','prize','best_hour']
def maj(vals):
    vals=[v for v in vals if v]
    if not vals: return '',0
    c=collections.Counter(vals).most_common()
    if len(c)>1 and c[0][1]==c[1][1]: return 'split',c[0][1]
    return c[0][0],c[0][1]
out=[];agree=collections.Counter();tot=collections.Counter()
for d in sorted(days):
    L=lab.get(d,{})
    row={'date':d,'n':len(L)}
    for f in FIELDS:
        vals=[L[k].get(f,'') for k in sorted(L)]
        if f=='ground': vals=[v.replace('+','') for v in vals]
        m,n=maj(vals); row[f]=m; row[f+'_votes']='/'.join(vals)
        if len(vals)==3:
            tot[f]+=1; agree[f]+= (len(set(vals))==1)
    row['fresh_votes']=sum('+' in L[k].get('ground','') for k in L)
    for k in ('reasons','prize_strict','dry_after_3in_loose','prize_floor','trips','control'): row[k]=days[d][k]
    out.append(row)
w=csv.DictWriter(open('merged.csv','w',newline=''),fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print('days',len(out),'with 3 labels',sum(r['n']==3 for r in out),'2:',sum(r['n']==2 for r in out))
for f in FIELDS: print(f'{f:11s} all three agree {agree[f]}/{tot[f]} = {100*agree[f]/max(1,tot[f]):.0f}%')
