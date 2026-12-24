// "Before sunrise" / "After sunset" on a row of the day by its own time (24 Dec 2026: a finished day's 6:30 AM - 1:10 PM
// Taggart Lake read "After sunset"). Near Moose, Wyoming, 22 Dec 2026: sunrise about 7:54 AM, sunset about 4:47 PM.
// npx esbuild tools/day_number/dark_row_test.ts --bundle --platform=node --outfile=/tmp/dr.js \
//   --alias:react-native=./tools/day_number/stubs/react-native.js \
//   --alias:@react-native-async-storage/async-storage=./tools/day_number/stubs/async-storage.js && node /tmp/dr.js
import { darkRowText } from '../../src/services/plannerWords';
import { tripMs } from '../../src/services/cardWeather';
let fail = 0;
const row = (name: string, date: string, h: number, m: number, dur: number | null, want: string | null, place: any = { lat: 43.7, lng: -110.73 }) => {
  const got = darkRowText(tripMs(date, h * 60 + m, 'America/Denver'), { ...place, duration_minutes: dur });
  const ok = got === want; if (!ok) fail++;
  console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want));
};
const D = '2026-12-22';
row('Taggart 6:30 AM for 400 min: into daylight, says nothing', D, 6, 30, 400, null);
row('7:30 AM for 60 min: over the sunrise, says nothing', D, 7, 30, 60, null);
row('6:00-6:45 AM: over before sunrise', D, 6, 0, 45, 'Before sunrise');
row('6:30 AM, no length', D, 6, 30, null, 'Before sunrise');
row('Oxbow 5:27 PM for 70 min', D, 17, 27, 70, 'After sunset');
row('5:27 PM, no length', D, 17, 27, null, 'After sunset');
row('noon', D, 12, 0, 45, null);
row('4:30-5:15 PM: starts in daylight', D, 16, 30, 45, null);
row('no position', D, 17, 27, 70, null, { lat: null, lng: null });
if (darkRowText(null, { lat: 43.7, lng: -110.73 }) !== null) { fail++; console.log('FAIL no time'); } else console.log('PASS no time');
console.log(fail ? `${fail} FAILED` : 'all pass'); process.exit(fail ? 1 : 0);
