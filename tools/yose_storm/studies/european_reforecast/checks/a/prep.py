# raw csv -> arrays, all cells. newest set per start day wins (main); keeps all versions too
import pandas as pd, numpy as np, glob, pickle
D='/tmp/claude-0/s/812067163339/scratchpad/ecr_data/tools/yose_storm/ecrefc/out/'
out={}; info={}
for f in sorted(glob.glob(D+'set20*.csv.gz')):
    x=pd.read_csv(f)
    info[f[-14:]]=(len(x),x.init.nunique(),x.set.nunique(),int(x.value.isna().sum()),int(x.duplicated(['set','init','cell','member','kind','hour']).sum()))
    for c in 'abc':
        y=x[x.cell==c]
        p=y[y.kind=='p'].pivot(index=['set','init','member'],columns='hour',values='value')
        t=y[y.kind=='t'].pivot(index=['set','init','member'],columns='hour',values='value')
        assert list(p.columns)==list(range(6,241,6)) and list(t.columns)==list(range(0,241,24)) and p.index.equals(t.index)
        assert not p.isna().any().any() and not t.isna().any().any()
        n=len(p)//10; k=p.index.to_frame(index=False).values.reshape(n,10,3)
        assert (k[:,:,2]==np.arange(1,11)).all() and (k[:,0,:2]==k[:,9,:2]).all()
        for a in range(n): out[(c,int(k[a,0,0]),int(k[a,0,1]))]=(p.values[a*10:a*10+10].astype(np.float32),t.values[a*10:a*10+10].astype(np.float32))
print(info); pickle.dump(out,open('raw.pkl','wb'),4); print(len(out))
