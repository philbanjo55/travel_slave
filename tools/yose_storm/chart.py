import json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
j=json.load(open('tools/yose_storm/reforecast/summary_both_all_2.99.json'))
L=list(range(1,8))
def caught(k): return [100*j[str(l)]['caught'][str(k)]/j[str(l)]['storms'] for l in L]
def right(k):
    out=[]
    for l in L:
        n,kn,hit,small,bust=j[str(l)]['warn'][str(k)]; out.append((100*hit/kn,100*small/kn,100*bust/kn,n))
    return out
bg='#000000'; card='#111111'; fg='#eeeeee'; mut='#888888'; green='#5aaa7a'; amber='#d9a441'; red='#c8605a'
fig,ax=plt.subplots(1,2,figsize=(11,5.2),facecolor=bg)
for a in ax:
    a.set_facecolor(card); a.tick_params(colors=mut,labelsize=10)
    for s in a.spines.values(): s.set_color('#333333')
    a.set_xticks(L); a.set_xlabel('days before the snow starts',color=mut,fontsize=11); a.set_ylim(0,100); a.grid(axis='y',color='#222222')
# left: how often right
r5=right(5); r4=right(4)
w=0.38
for i,(r,lab,off) in enumerate(((r5,'all 5 forecasts agree',-w/2),(r4,'4 of 5 agree',w/2))):
    x=[l+off for l in L]
    ax[0].bar(x,[v[0] for v in r],w,color=green if i==0 else '#3d7a57',label=f'{lab}: 3 in or more came')
    ax[0].bar(x,[v[1] for v in r],w,bottom=[v[0] for v in r],color=amber if i==0 else '#9a7630',label=f'{lab}: 1-3 in' if i==0 else None)
    ax[0].bar(x,[v[2] for v in r],w,bottom=[v[0]+v[1] for v in r],color=red if i==0 else '#8a4440',label=f'{lab}: bust (under 1 in)' if i==0 else None)
    for xx,v in zip(x,r): ax[0].text(xx,v[0]/2,f'{v[0]:.0f}',ha='center',va='center',color='#000',fontsize=9,fontweight='bold')
ax[0].set_title('When the forecasts agree, what came (within a day either side)',color=fg,fontsize=12,loc='left')
ax[0].text(0.01,-0.2,'left bar = all 5 agree, right bar = 4 of 5 agree · green = 3 in or more, amber = 1-3 in, red = bust',transform=ax[0].transAxes,color=mut,fontsize=8.5)
ax[0].set_ylabel('% of warnings',color=mut)
# right: share of storms flagged
ax[1].plot(L,caught(5),'-o',color=green,lw=2.5,label='all 5 agree')
ax[1].plot(L,caught(4),'-o',color=amber,lw=2.5,label='4 of 5 agree')
ax[1].plot(L,caught(3),'-o',color=mut,lw=1.5,label='3 of 5 agree')
for k,c,dy in ((5,green,-7),(4,amber,4),(3,mut,4)):
    for l,v in zip(L,caught(k)): ax[1].text(l,v+dy,f'{v:.0f}',ha='center',color=c,fontsize=9)
ax[1].set_title('Share of real storms flagged with that much notice',color=fg,fontsize=12,loc='left')
ax[1].set_ylabel('% of storms (3 in or more)',color=mut)
ax[1].legend(facecolor=card,edgecolor='#333',labelcolor=fg,fontsize=9,loc='upper right')
fig.suptitle('Yosemite storm watch on 20 past winters (2000-2019, 100 storms of 3 in or more)',color=fg,fontsize=14,x=0.02,ha='left',y=0.98)
fig.tight_layout(rect=(0,0.03,1,0.94))
fig.savefig('/tmp/claude-0/s/812067163339/scratchpad/stormbt/storm_watch_test.png',dpi=170,facecolor=bg)
