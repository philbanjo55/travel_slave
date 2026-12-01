// Run: npx tsx tools/sense_b/stop_page_test.ts   (pure helpers of the stop page, walk-through fixes 1 Dec 2026)
import { forecastLocalDate, middleOfModels, rainAmountText, bestInStay, skyHours } from '../../src/services/stopPagePure';
import { subjectName, capFirst, lightDetail } from '../../src/components/sun/sunStyle';
let bad = 0;
const eq = (name: string, got: any, want: any) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  if (!ok) bad++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : `\n     got  ${JSON.stringify(got)}\n     want ${JSON.stringify(want)}`}`);
};
// S7: North of Kelly, Mon 30 Nov 4:45 PM Jackson, matched to 5 PM = 00:00 UTC 1 Dec (real row, 1 Dec 2026)
const kelly = { forecast_valid_for: '2026-12-01 00:00:00+00', raw: { provenance: { forecast_date: '2026-11-30', matched_time_local: '2026-11-30T17:00' } } };
eq('kelly local date', forecastLocalDate(kelly), '2026-11-30');
eq('no provenance: UTC date as before', forecastLocalDate({ forecast_valid_for: '2026-11-30 21:00:00+00' }), '2026-11-30');
eq('matched time only', forecastLocalDate({ forecast_valid_for: '2026-12-01 01:00:00+00', raw: { provenance: { matched_time_local: '2026-11-30T18:00' } } } as any), '2026-11-30');
// S2: Shane Cabins 3:30 PM (real consensus): one model said cloud 44 / low 0 / rain 99%; the middle of the centres
const shane = { raw: { consensus: { by_variable: {
  cloud_cover: { median: 85, centres_reporting: 10 }, cloud_cover_low: { median: 93 }, precipitation_probability: { median: 94 },
  precipitation: { median: 0.13 }, wind_gusts_10m: { median: 28.6 } } } } };
eq('middle of models', middleOfModels(shane), { cloud: 85, low: 93, rainChance: 94, rainMm: 0.13, gustKmh: 28.6, centres: 10 });
eq('display contract wins', middleOfModels({ display: { consensus: { cloud_cover: { median: 78, centres_reporting: 10 } } } })?.cloud, 78);
eq('no consensus', middleOfModels({ raw: {} }), null);
eq('rain amount', rainAmountText(0.13, '3:30 PM'), 'about 0.1 mm at 3:30 PM');
eq('rain none', rainAmountText(0, '11:48 AM'), 'most say none at 11:48 AM');
eq('rain unknown', rainAmountText(null), null);
// S9: Moulton 6:25-10:30 AM; sky slots from 7:15 AM, best at 8:00
const min = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
const slots = [['07:15', 20], ['07:30', 25], ['07:45', 40], ['08:00', 55], ['08:15', 55], ['10:45', 70]].map(([t, p]) => ({ t: t as string, pct: p as number, good: 0, of: 6 }));
eq('best inside the stay', bestInStay(slots, min, 385, 630)?.min, 480);
eq('nothing before sunrise', bestInStay(slots, min, 385, 400), null);
eq('at a time (7:30)', bestInStay(slots, min, 450, 450)?.slot.pct, 25);
eq('sky by hour', [...skyHours([{ t: '07:15', out: 20 }, { t: '07:30', out: 40 }, { t: '08:00', out: 50 }], min)], [[7, 30], [8, 50]]);
// S13: the subject in words
eq('grand', subjectName({ subject_name: 'Grand Teton (summit)', shot_name: 'barn wide press' }), 'the Grand');
eq('moran', subjectName({ subject_name: 'Mount Moran (summit)', shot_name: 'cabin' }), 'Mount Moran');
eq('main', subjectName({ subject_name: 'main', shot_name: 'main' }), 'the subject');
eq('named like its shot', subjectName({ subject_name: 'barn to teton', shot_name: 'barn to teton' }), 'the subject');
eq('own subject kept', subjectName({ subject_name: 'Blacktail Butte', shot_name: 'barn from the north-east' }), 'Blacktail Butte');
eq('cap', capFirst('the Grand'), 'The Grand');
// S13 (run 8): the light chip's line names the subject too
eq('backlit named', lightDetail('backlit', subjectName({ subject_name: 'Mount Moran (summit)', shot_name: 'cabin' })), 'Sun beyond Mount Moran');
eq('shade named', lightDetail('in shadow', subjectName({ subject_name: 'main', shot_name: 'main' }, 'Shane Cabins + Gros Ventre River')), 'A ridge shades the Shane Cabins view');
eq('backlit, the Grand', lightDetail('backlit', 'the Grand'), 'Sun beyond the Grand');
eq('no name known', lightDetail('backlit', null), 'Sun beyond the subject');
eq('front unchanged', lightDetail('front', 'Mount Moran'), 'Sun behind you');
console.log(bad ? `${bad} FAILED` : 'all passed');
process.exit(bad ? 1 : 0);
