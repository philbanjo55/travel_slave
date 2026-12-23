"""Does the 25-minute deadline end the run as ERROR? (watch.DEADLINE_S; lines 142-144 are run by no existing test)"""
import time, signal, concurrent.futures as cf
import hx, watch
from hx import run, rows, check
calls = []
def slow(d, cyc=0):                      # a hanging host: each call takes 6 s
    calls.append(str(d)); time.sleep(6); return []
watch.DEADLINE_S = 2
t0 = time.time(); o, v, c = run(None, slow, None); el = time.time() - t0; signal.alarm(0)
print('   plain hang:', round(el, 1), 's |', v[:230], '| exit', c, '| fetch calls', calls)
check('D1 a hanging host past the deadline: the run stops at the deadline (about 2 s) with ERROR', el < 4 and o['verdict'] == 'ERROR' and c == 2, f'took {el:.1f} s, {len(calls)} fetch calls, verdict {o["verdict"]}')
check('D1b the message says the run took too long', 'took over' in v or any('took over' in n for n in o.get('notes', [])), v[:200])
# the same with the real fetch's shape: a thread pool of slow downloads
calls.clear()
def pool(d, cyc=0):
    calls.append(str(d))
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda k: time.sleep(1.5), range(16)))      # 16 files, 1.5 s each, 4 at a time = 6 s
    return []
t0 = time.time(); o, v, c = run(None, pool, None); el = time.time() - t0; signal.alarm(0)
print('   thread pool:', round(el, 1), 's |', v[:160], '| fetch calls', calls)
check('D2 thread-pool download past the deadline: stops at the deadline', el < 4, f'took {el:.1f} s for a 2 s deadline, {len(calls)} fetch calls')
# deadline hit while the SECOND forecast is being read, the first having given a FLY TOMORROW
calls.clear()
D = '2027-01-12'
def today_str():
    import datetime as dt
    return str((dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date())
T = today_str()
good = lambda d, cyc=0: rows('ecmwf', [(46, dict(snow_days=(2, 3))), (4, {})], first=1) if str(d) == T else []
t0 = time.time(); o, v, c = run(None, slow, good); el = time.time() - t0; signal.alarm(0)
print('   European read, American hangs:', round(el, 1), 's |', v[:260], '| exit', c)
check('D3 European read fine, American host hangs past the deadline: what comes out?', True, f"verdict {o['verdict']}, status {o['status']}, took {el:.1f} s; notes {[n[:90] for n in o['notes']]}")
