// Run: npx tsx tools/sense_b/stop_note_test.ts
import { cleanNote, previousByClock, clockOrder } from '../../src/services/stopNote';
let bad = 0;
const eq = (name: string, got: any, want: any) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  if (!ok) bad++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : `\n     got  ${JSON.stringify(got)}\n     want ${JSON.stringify(want)}`}`);
};
eq('shane tag line', cleanNote('[B] · MOVABLE · OVERCAST-PROOF · 28 min from inn · Parking (road shoulder, confirm): https://x\nVANTAGE A — roadside'),
  'Parking (road shoulder, confirm): https://x\nSpot A — roadside');
eq('only a link left', cleanNote('[A] · MOVABLE · https://www.google.com/maps?q=1,2\nWindow view'), 'https://www.google.com/maps?q=1,2\nWindow view');
eq('whole line is tags', cleanNote('[A] · MOVABLE\nSastrugi'), 'Sastrugi');
eq('scout line kept', cleanNote('[S] · SCOUT for tomorrow sunrise\nWalk the rail'), 'SCOUT for tomorrow sunrise\nWalk the rail');
eq('ski line, trailing tag', cleanNote('SKI / SNOWSHOE · easy, flat · free · MOVABLE\nParking'), 'SKI / SNOWSHOE · easy, flat · free\nParking');
eq('gap words', cleanNote('Broad flat.\nGAP: under 3 sources — NPS, Teets.'), 'Broad flat.\nFew sources: under 3 sources — NPS, Teets.');
eq('no tags untouched', cleanNote('Party of 3. (307) 201-1818.'), 'Party of 3. (307) 201-1818.');
eq('bracket not first', cleanNote('Notes [B] · MOVABLE'), 'Notes [B]');
eq('empty', cleanNote(null), '');
const day = [
  { id: 'dep', time_label: '6:00 AM' }, { id: 'moul', time_label: '6:25 AM' }, { id: 'shane', time_label: '3:30 PM' },
  { id: 'kelly', time_label: '4:45 PM' }, { id: 'oxbow', time_label: '10:59 AM' }, { id: 'willow', time_label: '11:48 AM' },
  { id: 'note', time_label: null },
];
eq('oxbow from moulton, not kelly', previousByClock(day, 'oxbow')?.id, 'moul');
eq('shane from willow', previousByClock(day, 'shane')?.id, 'willow');
eq('first has none', previousByClock(day, 'dep'), null);
eq('no time: after the rows stored before it', previousByClock(day, 'note')?.id, 'kelly');
eq('clock order', clockOrder(day).map(s => s.id), ['dep', 'moul', 'oxbow', 'willow', 'shane', 'kelly', 'note']);
eq('same time keeps list order', previousByClock([{ id: 'a', time_label: '9:00 AM' }, { id: 'b', time_label: '9:00 AM' }], 'b')?.id, 'a');
console.log(bad ? `${bad} FAILED` : 'all passed');
process.exit(bad ? 1 : 0);
