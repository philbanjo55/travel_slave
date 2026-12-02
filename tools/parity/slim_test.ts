// Parity Q-01 offline (2 Dec 2026): the saved weather copy gives the same middle of T's models as the full row.
// npx esbuild tools/parity/slim_test.ts --bundle --platform=node --outfile=/tmp/st.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage-mem.js && node /tmp/st.js <rows.json>
import { slimCachedWeather } from '../../src/services/database';
import { middleOfModels } from '../../src/services/stopPagePure';
import * as fs from 'fs';
const rows: any[] = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
let fail = 0;
for (const r of rows) {
  const a = middleOfModels(r), s = slimCachedWeather(r), b = middleOfModels(s);
  const same = JSON.stringify(a) === JSON.stringify(b);
  if (!same || !a?.fromT) { fail++; console.log('FAIL', r.stop_id, JSON.stringify(a), JSON.stringify(b)); }
  else console.log('ok', r.stop_id, 'full', JSON.stringify(r).length, 'saved', JSON.stringify(s).length, 'temp', a.tempC, 'cloud', a.cloud);
}
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
