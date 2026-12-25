// npx tsx tools/shot_order/stop_order_test.ts
import { stopOrder } from '../../src/components/sun/shotTour';
let fail = 0; const ok = (name: string, c: boolean) => { console.log((c ? 'PASS ' : 'FAIL ') + name); if (!c) fail++; };
const mk = (codes: string[]) => codes.map(c => ({ pair: { vantage_id: 'v' + c, code: c } }));
const ids = (a: { pair: { vantage_id: string } }[]) => a.map(x => x.pair.vantage_id.slice(1)).join(' ');
const list = ['T8', 'T4', 'T14', 'T12', 'T15', 'T11', 'T9', 'T13', 'T3', 'T10'].map(c => ({ vantage_id: 'v' + c }));
// the tour as buildTour gives it (starred first, then the plan's order) and as the old code sort gave it
ok('follows the stop list', ids(stopOrder(mk(['T8', 'T4', 'T14', 'T12', 'T15', 'T11', 'T9', 'T13', 'T3', 'T10']), list)) === 'T8 T4 T14 T12 T15 T11 T9 T13 T3 T10');
ok('whatever order comes in', ids(stopOrder(mk(['T3', 'T4', 'T8', 'T9', 'T10', 'T11', 'T12', 'T13', 'T14', 'T15']), list)) === 'T8 T4 T14 T12 T15 T11 T9 T13 T3 T10');
ok('a shot not in the list goes last, in its incoming order', ids(stopOrder(mk(['X2', 'T3', 'X1', 'T8']), list)) === 'T8 T3 X2 X1');
ok('empty list keeps the incoming order', ids(stopOrder(mk(['B', 'A']), [])) === 'B A');
ok('nothing in, nothing out', stopOrder([], list).length === 0);
const input = mk(['T3', 'T8']); stopOrder(input, list); ok('input not changed', ids(input) === 'T3 T8');
console.log(fail ? `${fail} FAILED` : 'ALL PASS'); process.exit(fail ? 1 : 0);
