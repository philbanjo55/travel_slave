// What a camera picture may say (services/cameraAge camShow): npx esbuild tools/camera_age/camera_age_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { camShow, minSinceSunDown, nightAt, oldText, peaksWords, cloudWords } from '../../src/services/cameraAge';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = got === want; if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const base = { loaded: true, failed: false, liveMin: null as number | null, night: false, stuck: false, savedMin: 535 as number | null };
// 30 Nov 2026, ~8 PM Jackson (03:00 UTC 1 Dec): night at Moran; noon: day
const moran = { lat: 43.82, lng: -110.45 };
eq('night at Moran 8 PM', nightAt(moran.lat, moran.lng, Date.parse('2026-12-01T03:00:00Z')), true);
eq('day at Moran noon', nightAt(moran.lat, moran.lng, Date.parse('2026-11-30T19:00:00Z')), false);
eq('no position', nightAt(null, null, 0), null);
// The Moran case: YouTube still, no time of its own, at night: the saved daylight picture with its age, never "live"
let s = camShow({ ...base, night: true });
eq('moran night uses saved', s.useSaved, true); eq('moran night not live', s.live, false);
eq('moran night line', s.line, 'Night there: last daylight picture, 8 h 55 min old'); eq('moran night badge', s.badge, 'night');
eq('moran night chip', s.chip, 'night there · 8 h 55 min old');
// No time, daytime: "time unknown", never live, never "pulled"
s = camShow({ ...base });
eq('no clock day chip', s.chip, 'time unknown'); eq('no clock day live', s.live, false); eq('no clock day badge', s.badge, 'unknown');
eq('no "pulled" anywhere', /pulled|no clock/.test(JSON.stringify(s)), false);
// No time, archive says stuck: the last new picture
s = camShow({ ...base, stuck: true, savedMin: 254 });
eq('stuck line', s.line, 'Camera looks stuck: last new picture, 4 h 14 min old'); eq('stuck uses saved', s.useSaved, true);
// No time, night, nothing saved
s = camShow({ ...base, night: true, savedMin: null });
eq('night nothing saved', s.line, 'Night there · picture time unknown'); eq('night nothing saved shows live', s.useSaved, false);
// A clocked picture 4 min old: live; 19 min: live; 21: behind; 50: stuck badge
eq('4 min live', camShow({ ...base, liveMin: 4 }).chip, '● live · 4 min old');
eq('4 min line', camShow({ ...base, liveMin: 4 }).line, 'Live · picture 4 min old');
eq('20 min live', camShow({ ...base, liveMin: 20 }).live, true);
eq('21 min not live', camShow({ ...base, liveMin: 21 }).live, false);
eq('21 min line', camShow({ ...base, liveMin: 21 }).line, 'Picture 21 min old: the camera is behind');
eq('50 min badge', camShow({ ...base, liveMin: 50 }).badge, 'stuck');
// Clocked and fresh at night: still live (a real current picture), badged night
s = camShow({ ...base, liveMin: 3, night: true });
eq('clocked night live', s.live, true); eq('clocked night badge', s.badge, 'night'); eq('clocked night line', s.line, 'Night there · live picture 3 min old');
// Clocked but hours old at night: the saved daylight picture
eq('clocked old night', camShow({ ...base, liveMin: 300, night: true }).line, 'Night there: last daylight picture, 8 h 55 min old');
// Loading / not answering
eq('loading', camShow({ ...base, loaded: false }).line, 'Saved picture 8 h 55 min old · loading the camera');
eq('failed', camShow({ ...base, failed: true }).line, 'Camera not answering · saved picture 8 h 55 min old');
// Ages
eq('0.5 min', oldText(0.5), 'just taken'); eq('59.6 min', oldText(59.6), '1 h old'); eq('119.8 min', oldText(119.8), '2 h old');
eq('3 days', oldText(3 * 1440), '3 days old');
// Plain words for the labeller's codes
eq('covering', peaksWords(false, 'covering_hills'), 'Peaks hidden, cloud covering the peaks');
eq('touching', peaksWords(false, 'touching_tops'), 'Peaks hidden, cloud touching the tops');
eq('none', peaksWords(true, 'none'), 'Peaks clear'); eq('unknown code', cloudWords('unknown'), null);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');

// Round 8 (S11 / X6): a camera that prints its own clock. The live still has no time the app can read: its words say
// the time is on the picture, never "time unknown"; the reading line names its own picture in words.
import { readingLine } from '../../src/services/cameraAge';
{
  const p = camShow({ loaded: true, failed: false, liveMin: null, night: false, stuck: false, savedMin: 15, printsClock: true });
  eq('prints its clock: badge', p.badge, 'printed');
  eq('prints its clock: chip', p.chip, 'time on the picture');
  eq('prints its clock: no "unknown" anywhere', /unknown/.test(p.chip + p.short + p.line), false);
  const q = camShow({ loaded: true, failed: false, liveMin: null, night: false, stuck: false, savedMin: 15 });
  eq('no clock printed: still time unknown', q.chip, 'time unknown');
  const r = camShow({ loaded: true, failed: false, liveMin: 4, night: false, stuck: false, savedMin: 15, printsClock: true });
  eq('own time known wins: live', r.badge, 'live');
  eq('reading line under the live picture', readingLine('Peaks clear, cloud touching the tops', '11:33 AM', true), 'Read on the 11:33 AM picture: peaks clear, cloud touching the tops');
  eq('reading line under the saved picture', readingLine('Peaks clear', '11:33 AM', false), 'Peaks clear');
}

// Round 12 (fourth review): one status per camera, and a camera that stopped in daylight is not "night"
{
  // R3-6 Kelly at night, live picture 9 min old: the picture says night too (Feeds: "Night · live picture")
  const k = camShow({ loaded: true, failed: false, liveMin: 9, night: true, stuck: false, savedMin: 200, sunDownMin: 150 });
  eq('kelly night chip', k.chip, 'night there · live, 9 min old'); eq('kelly night badge', k.badge, 'night');
  eq('kelly never "● live" at night', k.chip.includes('● live'), false);
  // R4-6 Moran: saved picture 7 h 15 min old, dark for 2 h 10 min: stopped at its saved time
  const m = camShow({ loaded: true, failed: false, liveMin: null, night: true, stuck: false, savedMin: 435, sunDownMin: 130, savedClock: '12:05 PM' });
  eq('moran stopped chip', m.chip, 'stopped at 12:05 PM · 7 h 15 min old'); eq('moran stopped badge', m.badge, 'stuck');
  eq('moran stopped line', m.line, 'Camera stopped at 12:05 PM: last new picture, 7 h 15 min old'); eq('moran stopped saved', m.useSaved, true);
  // a camera whose last daylight picture was taken shortly before sunset is night, not stopped
  const n = camShow({ loaded: true, failed: false, liveMin: null, night: true, stuck: false, savedMin: 160, sunDownMin: 130, savedClock: '4:37 PM' });
  eq('night just after its last picture', n.badge, 'night');
  // minutes since the sun went down at Moran, 7 PM Jackson on 1 Dec (sunset ~4:50 PM): about 2 h 10 min
  const sd = minSinceSunDown(43.84, -110.51, Date.parse('2026-12-02T02:00:00Z'))!;
  eq('dark about 130 min', sd > 115 && sd < 145, true);
  eq('day: 0', minSinceSunDown(43.84, -110.51, Date.parse('2026-12-01T19:00:00Z')), 0);
}
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
