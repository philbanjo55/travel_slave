// Score check (TEST app; Phil OK'd the mockup "Score check: did T's number hold up?", 7 Dec 2026): for every ended
// daylight hour, the peaks-out chance T showed BEFORE the hour began next to what the cameras saw (RPC t_score_check,
// table t_hour_checks). The rules of the marks and the words, with no React and no network, so they run in node:
// tools/day_number/score_check_test.ts.
//   - an hour's mark: ✓ peaks out, ✕ peaks hidden, amber when the cameras on Phil's side ("the valley") split;
//   - a weather-grid cell's mark from the hours in it;
//   - the hour lines of the cell's sheet ("8 AM · T said 62% · ✕ hidden from the valley") and its foot;
//   - T's record this round in three bands ("Said 80% or more · out 9 of 9 hours");
//   - the day review's line per stop ("T said 63% · peaks hidden from the valley").
// Display only: nothing here changes a plan.

export type CheckHour = {
  hr: string;            // the hour's start (ISO)
  date: string;          // its date where the trip is
  hour: number;          // its hour where the trip is (0-23)
  said: number | null;   // T's peaks-out % shown before the hour (null = no number from before it)
  kind?: string | null;
  out: boolean;          // T's truth rule: Phil's own report first, else the cameras' majority
  cams: number; cams_out: number;
  near_n: number; near_out: number;   // the cameras on the trip's own side (the valley)
  far_n: number; far_out: number;     // the cameras looking from the other side of the range
  phil: 'out' | 'hidden' | null;      // Phil's own sky report that hour
};
export type Band = { lo: number; hi: number; n: number; out: number };
export type ScoreRecord = { since: string | null; n: number; bands: Band[] };
export type ScoreReply = { tz: string | null; far_name: string; hours: CheckHour[]; record: ScoreRecord };
export type Mark = 'ok' | 'x' | 'part';

export const MARK_COLOR: Record<Mark, string> = { ok: '#5aaa7a', x: '#e07b5f', part: '#c9a24a' };
export const MARK_GLYPH: Record<Mark, string> = { ok: '✓', x: '✕', part: '~' };
// what a mark means, for screen readers and the emulator
export const MARK_WORD: Record<Mark, string> = { ok: 'peaks out', x: 'peaks hidden', part: 'cameras split' };

const num = (v: any): number => { const n = Number(v); return Number.isFinite(n) ? n : 0; };
const numOrNull = (v: any): number | null => (v == null || v === '' || !Number.isFinite(Number(v)) ? null : Math.round(Number(v)));

// The server's reply, made safe (an old or broken reply gives an empty one, never a crash).
export function cleanReply(r: any): ScoreReply | null {
  if (!r || typeof r !== 'object' || !Array.isArray(r.hours)) return null;
  const hours: CheckHour[] = r.hours
    .filter((h: any) => h && typeof h.date === 'string' && Number.isFinite(Number(h.hour)) && typeof h.out === 'boolean')
    .map((h: any) => ({
      hr: String(h.hr ?? ''), date: String(h.date).slice(0, 10), hour: num(h.hour), said: numOrNull(h.said), kind: h.kind ?? null,
      out: !!h.out, cams: num(h.cams), cams_out: num(h.cams_out), near_n: num(h.near_n), near_out: num(h.near_out),
      far_n: num(h.far_n), far_out: num(h.far_out), phil: h.phil === 'out' || h.phil === 'hidden' ? h.phil : null,
    }));
  const rec = r.record && typeof r.record === 'object' ? r.record : {};
  const bands: Band[] = Array.isArray(rec.bands)
    ? rec.bands.filter((b: any) => b && Number.isFinite(Number(b.lo)) && Number.isFinite(Number(b.hi)))
        .map((b: any) => ({ lo: num(b.lo), hi: num(b.hi), n: num(b.n), out: num(b.out) }))
    : [];
  return {
    tz: typeof r.tz === 'string' ? r.tz : null,
    far_name: typeof r.far_name === 'string' && r.far_name ? r.far_name : 'far side',
    hours,
    record: { since: typeof rec.since === 'string' ? rec.since.slice(0, 10) : null, n: num(rec.n), bands },
  };
}

// The cameras on Phil's side disagree among themselves: at least a third each way (2 cameras: one each way).
export function nearSplit(h: CheckHour): boolean {
  return h.near_n >= 2 && 3 * h.near_out >= h.near_n && 3 * h.near_out <= 2 * h.near_n;
}
// The far side's cameras saw it the other way round (most of them), e.g. clear peaks above the valley's cloud.
export function farOther(h: CheckHour): boolean {
  if (h.far_n < 1) return false;
  return h.out ? h.far_out * 2 < h.far_n : h.far_out * 2 > h.far_n;
}

// One hour's mark: Phil's own report wins; else amber when the valley's cameras split; else out / hidden.
export function hourMark(h: CheckHour): Mark {
  if (h.phil) return h.phil === 'out' ? 'ok' : 'x';
  if (nearSplit(h)) return 'part';
  return h.out ? 'ok' : 'x';
}
// A weather-grid cell (a third of the day) from its hours: ✓ when every hour was out, ✕ when every hour was hidden,
// amber when they differ or any hour was split. null = no graded hour in it.
export function cellMark(hours: CheckHour[]): Mark | null {
  if (!hours.length) return null;
  const m = hours.map(hourMark);
  if (m.every(x => x === 'ok')) return 'ok';
  if (m.every(x => x === 'x')) return 'x';
  return 'part';
}

// The words for what was seen in an hour (after the mark's sign).
export function seenText(h: CheckHour): string {
  if (h.phil) return h.phil === 'out' ? 'peaks out · your report' : 'hidden · your report';
  if (nearSplit(h)) return h.out ? 'peaks out, valley split' : 'hidden, valley split';
  if (h.out) return 'peaks out';
  return farOther(h) ? 'hidden from the valley' : 'peaks hidden';
}
export const saidText = (h: Pick<CheckHour, 'said'>) => (h.said == null ? 'T had no number' : `T said ${h.said}%`);
export const hourText = (hour: number) => `${((hour + 11) % 12) + 1} ${hour < 12 ? 'AM' : 'PM'}`;

// The rows of a cell's sheet: "8 AM" | "T said 62%" | "✕ hidden from the valley" (colour by the mark).
export type SheetLine = { time: string; said: string; seen: string; mark: Mark; label: string };
export function sheetLines(hours: CheckHour[]): SheetLine[] {
  return [...hours].sort((a, b) => a.hr.localeCompare(b.hr) || a.hour - b.hour).map(h => {
    const mark = hourMark(h);
    const time = hourText(h.hour), said = saidText(h), seen = `${MARK_GLYPH[mark]} ${seenText(h)}`;
    return { time, said, seen, mark, label: `${time}: ${said}, ${seenText(h)}` };
  });
}
// The sheet's foot, one short line each, only when it explains something on the sheet.
export function sheetFoot(hours: CheckHour[], farName: string): string[] {
  const out: string[] = [];
  const valley = hours.find(h => !h.phil && !h.out && !nearSplit(h) && farOther(h));
  if (valley) out.push(`Valley = your side's ${valley.near_n} cameras. The ${farName} saw the peaks clear.`);
  if (hours.some(h => !h.phil && nearSplit(h))) out.push("Split = your side's cameras disagreed.");
  if (hours.some(h => h.phil)) out.push('Your own sky report counts over the cameras.');
  return out;
}

// The hours of one trip date that fall on the given local hours (a cell's hours).
export function hoursOf(reply: ScoreReply | null | undefined, date: string, localHours: number[]): CheckHour[] {
  if (!reply) return [];
  const want = new Set(localHours);
  return reply.hours.filter(h => h.date === date && want.has(h.hour));
}

// ----- T's record this round -----------------------------------------------------------------------------------------
export function bandText(b: Band): string {
  if (b.hi >= 100) return `Said ${b.lo}% or more`;
  if (b.lo <= 0) return `Said under ${b.hi + 1}%`;
  return `Said ${b.lo}–${b.hi}%`;
}
export const bandResult = (b: Band) => (b.n ? `out ${b.out} of ${b.n} hour${b.n === 1 ? '' : 's'}` : 'no hours yet');
// The box shows once at least one hour with a number has been graded this round.
export const showRecord = (r: ScoreReply | null | undefined) => !!r && r.record.n > 0 && r.record.bands.length > 0;

const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
// "2026-12-04" -> "Fri 4 Dec" (a trip date: no time zone)
export function shortDate(date: string | null | undefined): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(date ?? ''));
  if (!m) return '';
  const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
  return `${WD[d.getUTCDay()]} ${+m[3]} ${MON[+m[2] - 1]}`;
}
export function recordFoot(r: ScoreReply): string {
  const s = shortDate(r.record.since);
  return s ? `Daylight hours since ${s}, graded by the cameras` : 'Daylight hours this round, graded by the cameras';
}

// ----- The day review --------------------------------------------------------------------------------------------------
// One line per stop: T's number for the hour the visit starts (shown before that hour) and what was seen then.
// A visit that starts before the first graded hour of the day uses the next hour. null = nothing graded (or no number).
export function reviewLine(reply: ScoreReply | null | undefined, date: string, startMin: number | null | undefined):
  { mark: Mark; text: string; label: string } | null {
  if (!reply || startMin == null || !Number.isFinite(startMin)) return null;
  const hr = Math.floor(startMin / 60);
  const h = reply.hours.find(x => x.date === date && x.hour === hr) ?? reply.hours.find(x => x.date === date && x.hour === hr + 1);
  if (!h || h.said == null) return null;
  const mark = hourMark(h);
  const seen = h.phil ? seenText(h) : nearSplit(h) ? seenText(h) : h.out ? 'peaks out' : farOther(h) ? 'peaks hidden from the valley' : 'peaks hidden';
  const text = `T said ${h.said}% · ${seen}`;
  return { mark, text, label: text };
}
