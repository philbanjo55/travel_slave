from mylib import *
tr=Truth(True)
trips=[('gefs11','2017-01-16',8),('gefs11','2017-03-02',4),('gefs11','2018-02-26',5),('gefs11','2018-03-11',6),('gefs11','2019-11-24',4),('gefs11','2020-01-13',3),('gefs','2021-01-22',8),('gefs','2021-12-10',5),('gefs','2022-12-06',6),('gefs','2023-02-19',6),('gefs','2023-03-02',4),('gefs','2023-03-26',4),('gefs','2024-02-27',5),('gefs','2025-03-09',5),('gefs','2026-02-13',6)]
SC={'gefs':0.725,'gefs11':1.348}
FC={s:forecasts(s) for s in SC}
print('decided | clear day | forecast storm snow, median of versions (reports day 3..L), in | 75th pct | share of versions 24 in+ | max 3-day total any window, median | station: storm total day+2..clear, max 3-day')
for s,ds,L in trips:
    i=D.fromisoformat(ds); tot=[]; m3=[]
    for P,T in FC[s][i].values():
        x=[daysnow(P,T,n) for n in range(3,L+1)]
        if None in x: continue
        x=[v*SC[s] for v in x]; tot.append(sum(x)); m3.append(max(sum(x[k:k+3]) for k in range(max(1,len(x)-2))))
    tot.sort(); m3.sort()
    obs=[tr.snow(i+n*day) or 0 for n in range(3,L+2)]
    o3=max(sum(obs[k:k+3]) for k in range(max(1,len(obs)-2)))
    print(f'  {ds} | +{L} | {tot[len(tot)//2]:5.1f} | {tot[int(.75*len(tot))]:5.1f} | {sum(t>=24 for t in tot)/len(tot):.2f} | {m3[len(m3)//2]:5.1f} | {sum(obs):5.1f}, {o3:5.1f}')
