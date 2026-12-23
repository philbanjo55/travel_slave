import sys, io, contextlib
buf=io.StringIO()
with contextlib.redirect_stdout(buf):
    import grid as g
for sc in ({'D':0.572,'M4':0.768,'BD':0.723},{'D':0.639,'M4':0.814,'BD':0.816}):
    for p,s in sc.items():
        ch=[ds for ds in g.calls if g.level(g.DATA[g.D.fromisoformat(ds)][p],s)[0]!=g.level(g.DATA[g.D.fromisoformat(ds)]['A'],0.725)[0]]
        print(p,'scale',s,': differs on',len(ch),'of 10 distinct mornings; study count of 13:',sum(c in ch for c in g.B9)+sum(c in ch for c in g.strong),ch)
