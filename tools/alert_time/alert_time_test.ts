// Daily plan alert time (services/alertTime): npx esbuild tools/alert_time/alert_time_test.ts --bundle --platform=node --outfile=/tmp/t.js && node /tmp/t.js
import { readyInstant, readyTimeLocal, alertWords, clock12 } from '../../src/services/alertTime';
let fail = 0;
const eq = (name: string, got: any, want: any) => { const ok = JSON.stringify(got) === JSON.stringify(want); if (!ok) fail++; console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), 'want', JSON.stringify(want)); };
const now = new Date('2026-11-30T20:00:00Z'); // 1 PM Jackson, 3 PM New York
eq('Jackson 9:15 PM = 04:15 UTC next day', readyInstant('America/Denver', now)?.toISOString(), '2026-12-01T04:15:00.000Z');
eq('phone in New York', readyTimeLocal('America/Denver', now, 'America/New_York'), { hour: 23, minute: 15 });
eq('phone in Jackson', readyTimeLocal('America/Denver', now, 'America/Denver'), { hour: 21, minute: 15 });
eq('words, phone in New York', alertWords('America/Denver', now, 'America/New_York'), "Every day at 11:15 PM your time (9:15 PM there), after T's evening plan.");
eq('words, phone there', alertWords('America/Denver', now, 'America/Denver'), "Every day at 9:15 PM your time, after T's evening plan.");
eq('Faroes in winter (UTC+0)', readyInstant('Atlantic/Faroe', now)?.toISOString(), '2026-11-30T21:15:00.000Z');
eq('Faroes in May (UTC+1)', readyInstant('Atlantic/Faroe', new Date('2027-05-20T10:00:00Z'))?.toISOString(), '2027-05-20T20:15:00.000Z');
eq('10 PM Jackson: today there is still 30 Nov', readyInstant('America/Denver', new Date('2026-12-01T05:00:00Z'))?.toISOString(), '2026-12-01T04:15:00.000Z');
eq('DST day Jackson (8 Mar 2026)', readyInstant('America/Denver', new Date('2026-03-08T18:00:00Z'))?.toISOString(), '2026-03-09T03:15:00.000Z');
eq('no zone', readyTimeLocal(null, now), { hour: 21, minute: 15 });
eq('12-hour', [clock12(0, 5), clock12(12, 0), clock12(23, 15)], ['12:05 AM', '12:00 PM', '11:15 PM']);
eq('no 24-hour clock in the words', /\b(1[3-9]|2[0-3]):\d\d\b/.test(alertWords('America/Denver', now, 'Europe/Berlin')), false);
console.log(fail ? `${fail} FAILED` : 'ALL PASS');
