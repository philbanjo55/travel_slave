// The Re-plan bar's failure words (emulator run 4, 1 Dec 2026): the first Re-plan got no answer in 20 s while the
// server planned (the request reached it 18 s after the tap), the bar said so, and those words stayed 15 min, hiding
// "T planned ..." even through a second Re-plan that worked. A new tap starts clean; a plan T finishes after the
// failure clears it; a plan finished before it does not.
// npx esbuild tools/day_number/replan_error_test.ts --bundle --platform=node --outfile=/tmp/re.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/re.js
import { failReplanNow, clearReplanNow, clearReplanErrorBefore, replanNowView } from '../../src/services/replanNowStore';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, got, 'want', want); };
const phase = (trip: string) => replanNowView(trip).phase;
const T = 'trip-1';
failReplanNow(T, 'No answer from T in 20 s');
eq('error shown', phase(T), 'error');
clearReplanErrorBefore(T, Date.now() - 60_000);
eq('a plan finished before the failure keeps it', phase(T), 'error');
clearReplanErrorBefore(T, Date.now() + 1_000);
eq('a plan finished after the failure clears it', phase(T), 'idle');
failReplanNow(T, 'No answer from T in 20 s');
clearReplanNow(T);
eq('a new tap starts clean', phase(T), 'idle');
clearReplanNow(T);
eq('a new tap with nothing shown changes nothing', phase(T), 'idle');
if (fail) { console.log(`${fail} failed`); process.exit(1); } else console.log('all passed');
