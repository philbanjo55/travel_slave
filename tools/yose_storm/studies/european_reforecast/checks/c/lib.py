import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/ecr_study')
import ecrlib as E, numpy as np, json, collections
from ecrlib import C,ab,AR,day,D,P
def nodump(*a): raise SystemExit('no writes')
E.dump=nodump
SC=json.load(open(E.S+'/results_scale.json'))['main']['odd'][0]
