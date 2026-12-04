// Sweep 2 #17 camera words (services/cameraAge): a dark / broken picture is never "Peaks hidden"; a stopped camera's time
// carries its day; the daylight cut is the horizon.
// npx esbuild tools/sense_sweep2/camera_words_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { DAYLIGHT_ALT, STOPPED_ALT, camShow, camerasNow, pictureClock, pictureWords, minSinceSunBelow } from '../../src/services/cameraAge';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const tz = 'America/Denver';
// GT-MORAN 1 Dec 2026 19:00 UTC: label 'dark', hills_visible false
eq('dark picture', pictureWords('dark', false, null), 'Too dark to read');
eq('camera problem', pictureWords('camera_problem', false, 'covering_hills'), "Camera problem, can't read");
eq('a read picture keeps its words', pictureWords('low_cloud', false, 'covering_hills'), 'Peaks hidden, cloud covering the peaks');
eq('no reading', pictureWords(null, null, null), null);
const now = Date.parse('2026-12-04T00:00:00Z');   // Thu 3 Dec 5 PM MST
const fr = (hv: boolean, label: string | null) => ({ frame: { hills_visible: hv, label, taken_at: '2026-12-03T23:35:00Z' } });
eq('dark pictures leave the camera vote', camerasNow([fr(false, 'dark'), fr(true, 'clear'), fr(true, 'clear')], now), { peaks: 'clear', count: 2, of: 2 });
eq('only one readable: no line', camerasNow([fr(false, 'dark'), fr(true, 'clear')], now), null);
// Kelly stopped: its last picture Wed 2 Dec 3:46 PM MST, read Thu 5 PM
eq('picture of another day names it', pictureClock('2026-12-02T22:46:00Z', tz, now), 'Wed 3:46 PM');
eq('picture of today: time only', pictureClock('2026-12-03T22:35:00Z', tz, now), '3:35 PM');
const s = camShow({ loaded: true, failed: false, liveMin: null, night: true, stuck: false, savedMin: 25 * 60 + 14, lowSunMin: 15, savedClock: pictureClock('2026-12-02T22:46:00Z', tz, now) });
eq('stopped line carries the day', s.line, 'Camera stopped at Wed 3:46 PM: last new picture, 25 h 14 min old');
eq('daylight cut is the horizon', DAYLIGHT_ALT, 0);
// Kelly 43.66, -110.72 at 23:37 UTC 3 Dec: sun ~0.6 deg up, still daylight by the new cut
eq('4:37 PM picture counts as daylight', minSinceSunBelow(43.66, -110.72, Date.parse('2026-12-03T23:37:00Z')), 0);
process.exit(fail ? 1 : 0);
// N1: the server still cutting at 3 deg: last picture 3:32 PM, now 9:24 PM: not stopped
{
  const now2 = Date.parse('2026-12-04T04:24:00Z');
  const low = minSinceSunBelow(43.66, -110.72, now2, STOPPED_ALT);
  const s2 = camShow({ loaded: true, failed: false, liveMin: null, night: true, stuck: false, savedMin: (now2 - Date.parse('2026-12-03T22:32:00Z')) / 60000, lowSunMin: low, savedClock: '3:32 PM' });
  eq('3:32 PM last picture is not a stopped camera', s2.badge === 'stuck', false);
  const s3 = camShow({ loaded: true, failed: false, liveMin: null, night: true, stuck: false, savedMin: (now2 - Date.parse('2026-12-03T19:05:00Z')) / 60000, lowSunMin: low, savedClock: '12:05 PM' });
  eq('12:05 PM last picture is a stopped camera', s3.badge, 'stuck');
}
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
