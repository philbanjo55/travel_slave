import csv,os,datetime as dt
S=os.environ['S'];R={r['date']:r for r in csv.DictReader(open(S+'/camtruth/merged_all_r3.csv'))}
for l in open(S+'/lateall_b/tab.txt'):
    if l.startswith('====='):
        D=dt.date.fromisoformat(l.split()[1])
        if D.year<2007: continue
        print('##',D)
        for n in range(0,9):
            d=str(D+dt.timedelta(n));r=R.get(d)
            if r: print('  +%d %s sky %s/%s cliffs %s ground %s trees %s falling %s PRIZE %s [%s]'%(n,d,r['sky_am'],r['sky_noon'],r['cliffs_am'],r['ground'],r['trees_am'],r['falling_am'],r['prize'],r['prize_votes']))
