#!/usr/bin/env python3
"""mutation runner: python3 run_mut.py [ids...]   -> mut_results.json (appends/updates)"""
import sys, os, json, shutil, subprocess, concurrent.futures as cf, time
RV = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(RV, 'yose_storm'); MUT = os.path.join(RV, 'mut')
sys.path.insert(0, RV)
from mutants import M
BASE = json.load(open(os.path.join(RV, 'base_replay.json')))
RES = os.path.join(RV, 'mut_results.json')

def make(mid, fname, old, new):
    d = os.path.join(MUT, mid)
    if os.path.exists(d): shutil.rmtree(d)
    os.makedirs(d)
    for e in os.listdir(SRC):
        p = os.path.join(SRC, e)
        if os.path.isdir(p): os.symlink(p, os.path.join(d, e))
        else: shutil.copy(p, os.path.join(d, e))
    if fname:
        t = open(os.path.join(SRC, fname)).read()
        n = t.count(old)
        if n != 1: raise SystemExit(f'{mid}: pattern found {n} times')
        open(os.path.join(d, fname), 'w').write(t.replace(old, new))
    return d

def strict_sig(o):
    return {s: (v['days'], v['day_old_fallback'], v['cells'], v['cells'] - v['same'], v['test_strong_trips'], v['strong_trip_mornings_called_FLY'], v['test_B_trips'], v['B_trip_mornings_called_FLY_or_POSSIBLE']) for s, v in o.items()}

def run_one(m):
    mid, fname, old, new = m[:4]
    d = make(mid, fname, old, new)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=os.path.join(RV, 'tmp'))
    # chase / fetch mutants: the harness cache must be rebuilt with the mutated helpers (as a clean run of the tests would)
    cache = os.path.join(RV, 'cache') if fname in ('watch.py', None) else os.path.join(d, '_cache')
    os.makedirs(cache, exist_ok=True); env['ARRIVE_CACHE'] = cache
    r = dict(id=mid, file=fname, group=m[4], exp=m[5])
    t0 = time.time()
    def go(args, to=420):
        try:
            p = subprocess.run([sys.executable] + args, cwd=d, env=env, capture_output=True, text=True, timeout=to)
            return p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired:
            return 'timeout', '', ''
    # replay
    jf = os.path.join(d, '_replay.json')
    code, out, err = go(['replay_fly.py', '--json', jf])
    if code != 0 or not os.path.exists(jf):
        r['replay'] = 'crash'; r['replay_info'] = (str(code) + ' ' + err.strip().split('\n')[-1][:160]) if err else str(code)
    else:
        o = json.load(open(jf))
        st = strict_sig(o) != strict_sig(BASE)
        loose = json.dumps(o, sort_keys=True) != json.dumps(BASE, sort_keys=True)
        r['replay'] = 'strict' if st else 'loose' if loose else 'pass'
        if loose:
            info = []
            for s in o:
                a, b = o[s], BASE[s]
                ch = {k: (b[k], a[k]) for k in a if k != 'differences' and a[k] != b[k]}
                if ch: info.append(f'{s}: {ch}')
            r['replay_info'] = ' | '.join(info)[:700]
    # faults
    code, out, err = go(['test_watch_faults.py'])
    fails = [l[5:95] for l in out.split('\n') if l.startswith('FAIL')]
    r['faults'] = 'pass' if code == 0 else ('crash' if not fails else 'fail')
    r['faults_info'] = fails[:6] if fails else (err.strip().split('\n')[-1][:160] if code != 0 else '')
    r['faults_n'] = len(fails)
    code, out, err = go(['test_watch_extras.py'])
    fails = [l[5:95] for l in out.split('\n') if l.startswith('FAIL')]
    r['extras'] = 'pass' if code == 0 else ('crash' if not fails else 'fail')
    r['extras_info'] = fails[:6] if fails else (err.strip().split('\n')[-1][:160] if code != 0 else '')
    r['extras_n'] = len(fails)
    r['secs'] = round(time.time() - t0)
    shutil.rmtree(d, ignore_errors=True)
    return r

if __name__ == '__main__':
    os.makedirs(os.path.join(RV, 'tmp'), exist_ok=True); os.makedirs(MUT, exist_ok=True)
    ids = set(sys.argv[1:])
    todo = [m for m in M if not ids or m[0] in ids]
    # check patterns first
    for m in todo:
        t = open(os.path.join(SRC, m[1])).read()
        if t.count(m[2]) != 1: print('BAD PATTERN', m[0], t.count(m[2])); sys.exit(1)
    res = json.load(open(RES)) if os.path.exists(RES) else {}
    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(run_one, todo):
            res[r['id']] = r
            json.dump(res, open(RES, 'w'), indent=1)
            print(r['id'], r['replay'], r['faults'], r['extras'], r['secs'], 's', flush=True)
