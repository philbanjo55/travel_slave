// Weather grid page (TEST app, open-list item 3, read only): every rated place's peaks-out chance for today + the next
// days, from T's own sources (RPC t_weather_grid). Pure logic, no React Native: tools/weather_grid/grid_test.ts.
//
// Numbers, one rule with the rest of the app:
//   - the "All" number of a 15-min slot is the server's `out` (exactly the stop cards' number), never recomputed;
//   - a story's number is the mean of its sources' `m` values, rounded;
//   - an hour = the best of its daylight quarter-hours, a third of the day (morning / midday / afternoon) = the best of
//     its hours (a photographer's best moment);
//   - words come from plannerWords.verdictOf (Good bet >= 70, Toss-up 40-69, Long shot 10-39, Skip < 10).
// Every place shares one sky (one forecast cell), so rows differ only by light: light is used for the best-slot pick and
// the sheet's light words only.
import { verdictOf, VERDICT_TEXT, GOOD_AT, EVEN_AT } from './plannerWords';
import { dayEvents, dayStartMs } from '../utils/sunEngine';

// ---- the RPC's reply ---------------------------------------------------------------------------------------------
export type GridSlotRaw = { t: string; out: number; m: (number | null)[] | null };
export type GridDayRaw = { date: string; build?: string | null; kind?: string | null; made?: string | null; of?: number | null;
                           models?: string[] | null; slots: GridSlotRaw[] };
export type GridStopRaw = { id: string; name: string; tier: string | null; cloud_ok?: boolean | null;
                            light?: Record<string, { t0: string; s: string } | null> | null };
export type GridReply = { trip?: string; tz: string; at?: { lat: number; lng: number } | null; from: string; to: string; first?: string | null; last?: string | null;
                          days: GridDayRaw[]; stops: GridStopRaw[] };

// ---- names and words ---------------------------------------------------------------------------------------------
const MODEL_NAMES: Record<string, string> = {
  ecmwf_ifs025: 'ECMWF', gem_seamless: 'Canada', gfs_seamless: 'US GFS', icon_seamless: 'Germany',
  meteofrance_seamless: 'France', ncep_hrrr_conus: 'US HRRR', ukmo_seamless: 'UK', jma_seamless: 'Japan',
  dmi_seamless: 'Denmark', metno_seamless: 'Norway', knmi_seamless: 'Netherlands',
};
export const modelName = (m: string): string => MODEL_NAMES[m] ?? m;

export const PART_NAMES = ['morning', 'midday', 'afternoon'] as const;
export const PART_SHORT = ['AM', 'MID', 'PM'] as const;
export type Part = 0 | 1 | 2;

const DOW = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
// A trip date ('YYYY-MM-DD', already the trip's own calendar day) as "Wed" and "Wed 2 Dec".
export function dayNames(date: string): { dow: string; full: string } {
  const [y, mo, d] = date.split('-').map(Number);
  const wd = new Date(Date.UTC(y, (mo || 1) - 1, d || 1)).getUTCDay();
  return { dow: DOW[wd] ?? date, full: `${DOW[wd] ?? ''} ${d} ${MON[(mo || 1) - 1] ?? ''}`.trim() };
}
export const hourText = (h: number): string => `${((h + 11) % 12) + 1} ${h < 12 ? 'AM' : 'PM'}`;
const hourShort = (h: number): string => `${((h + 11) % 12) + 1}${h < 12 ? 'a' : 'p'}`;

// The local calendar date / hour / minute of a moment where the trip is.
export function tzParts(iso: string | number, tz?: string | null): { date: string; hour: number; minute: number } {
  const d = new Date(iso);
  try {
    const p = new Intl.DateTimeFormat('en-US', { timeZone: tz || undefined, year: 'numeric', month: '2-digit', day: '2-digit',
      hour: 'numeric', minute: '2-digit', hourCycle: 'h23' }).formatToParts(d);
    const g = (k: string) => p.find(x => x.type === k)?.value ?? '';
    const hour = Number(g('hour')) % 24;
    return { date: `${g('year')}-${g('month')}-${g('day')}`, hour, minute: Number(g('minute')) };
  } catch {
    return { date: d.toISOString().slice(0, 10), hour: d.getHours(), minute: d.getMinutes() };
  }
}
// Minutes the trip's clock is ahead of UTC on a date (at local noon; DST changes happen at night).
export function tzOffsetMin(date: string, tz?: string | null): number {
  const [y, mo, d] = date.split('-').map(Number);
  const noon = Date.UTC(y, (mo || 1) - 1, d || 1, 12);
  const p = tzParts(noon, tz);
  const [py, pm, pd] = p.date.split('-').map(Number);
  return Math.round((Date.UTC(py, pm - 1, pd, p.hour, p.minute) - noon) / 60000);
}
// Sunrise / sunset (ms) where the trip is, with the same sun maths as Sun & Moon (finding R1-5: the 15-min light slots put
// sunset up to ~15 min late). null without a place.
export function sunRiseSet(at: { lat: number; lng: number } | null | undefined, date: string, tz?: string | null): { rise: number; set: number } | null {
  if (!at || !Number.isFinite(at.lat) || !Number.isFinite(at.lng)) return null;
  try {
    const day0 = dayStartMs(date, tzOffsetMin(date, tz));
    const ev = dayEvents(at, day0);
    return ev.rise != null && ev.set != null ? { rise: day0 + ev.rise * 60000, set: day0 + ev.set * 60000 } : null;
  } catch { return null; }
}

// "Wed 4:31 PM" in the trip's time (plain spaces: Android's Intl writes a narrow no-break space before AM / PM).
export function tripClockText(iso: string | null | undefined, tz?: string | null, withDay = true): string {
  const d = new Date(iso ?? '');
  if (!Number.isFinite(d.getTime())) return '';
  try {
    const t = new Intl.DateTimeFormat('en-US', { timeZone: tz || undefined, hour: 'numeric', minute: '2-digit', hour12: true }).format(d)
      .replace(/[   ]/g, ' ');
    if (!withDay) return t;
    const wd = new Intl.DateTimeFormat('en-US', { timeZone: tz || undefined, weekday: 'short' }).format(d);
    return `${wd} ${t}`;
  } catch { return d.toISOString().slice(11, 16); }
}

export const LIGHT_WORDS: Record<string, string> = {
  f: 'front light', s: 'side light', b: 'backlit', h: 'in shade', t: 'sun high', d: 'flat light', n: '',
};
// The small light bonus of the best-slot pick (mockup best()): front / side best, backlit a little less, shade least.
const LIGHT_SCORE: Record<string, number> = { f: 1, s: 1, b: 0.8, t: 0.7, h: 0.6, d: 0.6, n: 0 };
const LIGHT_BONUS = 4;
export const lightScore = (c: string | null | undefined) => LIGHT_SCORE[c ?? 'n'] ?? 0.5;

export const chanceWord = (pct: number | null | undefined): string => (pct == null ? '' : VERDICT_TEXT[verdictOf(pct / 100)]);
export const chanceVerdict = (pct: number | null | undefined) => (pct == null ? null : verdictOf(pct / 100));
// The cell's green, stronger with the chance (mockup shade()).
export const shade = (p: number | null | undefined): string =>
  p == null ? '#141414' : `rgba(90,170,122,${(0.06 + 0.94 * Math.pow(Math.max(0, Math.min(100, p)) / 100, 1.25)).toFixed(2)})`;

// ---- the model -------------------------------------------------------------------------------------------------------
const Q = 15 * 60_000;
export type GridHour = { h: number; label: string; short: string; rise: boolean; idx: number[]; start: number; end: number; part: Part };
export type GridDay = {
  date: string; dow: string; full: string; forecast: boolean; made: string | null; of: number; models: string[] | null;
  slots: { t: string; ms: number; out: number; m: (number | null)[] }[];
  hours: GridHour[]; parts: number[][];          // hour indices per third
  rise: number | null; set: number | null;       // first daylight quarter start, last daylight quarter end (ms)
  sun: { rise: number; set: number } | null;      // real sunrise / sunset (ms), when the reply gives a place
  have: number[];                                 // sources (indices into m) with a number in this day's daylight
};
export type GridRow = { id: string; name: string; tier: string | null; cloudOk: boolean; light: Record<string, { t0: number; s: string }> };
export type GridStory = { key: string; n: number; name: string; models: string[]; sig: string; mean: (number | null)[];
                          src: Record<string, number[]> };   // per date: indices into that day's m
export type GridModel = { tz: string; N: number; days: GridDay[]; rows: GridRow[]; stories: GridStory[]; forecastAt: string | null;
  last: string | null };   // the trip's last day (review 2, N2-3: 'days are over' only after it)
export type SetKey = 'all' | string;

const TIER_ORDER: Record<string, number> = { GOD: 0, S: 1, A: 2, B: 3, C: 4 };

export function buildGrid(r: GridReply | null | undefined): GridModel | null {
  if (!r || !Array.isArray(r.days)) return null;
  const tz = r.tz || 'UTC';
  const rows: GridRow[] = (r.stops ?? []).map(s => {
    const light: GridRow['light'] = {};
    for (const [date, v] of Object.entries(s.light ?? {})) if (v && v.t0 && typeof v.s === 'string') light[date] = { t0: Date.parse(v.t0), s: v.s };
    return { id: s.id, name: s.name, tier: s.tier ?? null, cloudOk: !!s.cloud_ok, light };
  }).sort((a, b) => (TIER_ORDER[a.tier ?? ''] ?? 9) - (TIER_ORDER[b.tier ?? ''] ?? 9) || a.name.localeCompare(b.name));

  const days: GridDay[] = r.days.map(d => {
    const nm = dayNames(d.date);
    const slots = (d.slots ?? []).map(s => ({ t: s.t, ms: Date.parse(s.t), out: Number(s.out), m: Array.isArray(s.m) ? s.m : [] }))
      .filter(s => Number.isFinite(s.ms)).sort((a, b) => a.ms - b.ms);
    const forecast = slots.length > 0;
    // daylight = the quarter-hours any place has light in (not 'n'); all of them share the sky
    const lit = new Set<number>();
    for (const row of rows) {
      const L = row.light[d.date];
      if (!L) continue;
      for (let i = 0; i < L.s.length; i++) if (L.s[i] !== 'n') lit.add(L.t0 + i * Q);
    }
    const daySlots = forecast ? slots.map((s, i) => ({ s, i })).filter(x => !lit.size || lit.has(x.s.ms)) : [];
    const rise = daySlots.length ? daySlots[0].s.ms : null;
    const set = daySlots.length ? daySlots[daySlots.length - 1].s.ms + Q : null;
    const byHour = new Map<string, GridHour>();
    for (const { s, i } of daySlots) {
      const p = tzParts(s.ms, tz);
      const key = `${p.date} ${p.hour}`;
      let h = byHour.get(key);
      if (!h) { h = { h: p.hour, label: hourText(p.hour), short: hourShort(p.hour), rise: false, idx: [], start: s.ms, end: s.ms + Q, part: 0 }; byHour.set(key, h); }
      h.idx.push(i); h.end = s.ms + Q;
    }
    const hours = [...byHour.values()].sort((a, b) => a.start - b.start);
    if (hours.length) hours[0].rise = true;
    const parts: number[][] = [[], [], []];
    if (hours.length && rise != null && set != null) {
      // thirds of the daylight (sunrise to sunset, not clock times): an hour goes to the third its daylight middle is in
      const third = (set - rise) / 3;
      hours.forEach((h, k) => {
        const mid = (h.start + h.end) / 2;
        h.part = (mid < rise + third ? 0 : mid < rise + 2 * third ? 1 : 2) as Part;
        parts[h.part].push(k);
      });
      // a very short day can leave a third empty: then split the hours by count
      if (hours.length >= 3 && parts.some(p => !p.length)) {
        const a = Math.round(hours.length / 3), c = Math.round(hours.length / 3);
        parts[0] = []; parts[1] = []; parts[2] = [];
        hours.forEach((h, k) => { h.part = (k < a ? 0 : k < hours.length - c ? 1 : 2) as Part; parts[h.part].push(k); });
      }
    }
    const width = Number(d.of ?? 0) || Math.max(0, ...slots.map(s => s.m.length));
    // a source counts on a day only when it gives a number there (finding R1-2 / R1-3: a source the build lists can have
    // no number on a later day; the stop cards count the day's own sources)
    const have: number[] = [];
    for (let j = 0; j < width; j++) if (daySlots.some(({ s }) => s.m[j] != null && Number.isFinite(Number(s.m[j])))) have.push(j);
    const of = forecast ? (have.length || width) : 0;
    const models = Array.isArray(d.models) && d.models.length ? d.models : null;
    return { date: d.date, dow: nm.dow, full: nm.full, forecast, made: d.made ?? null, of, models, slots, hours, parts, rise, set,
             sun: sunRiseSet(r.at ?? null, d.date, tz), have };
  });

  const fdays = days.filter(d => d.forecast);
  const made = fdays.map(d => d.made).filter((x): x is string => !!x && Number.isFinite(Date.parse(x)));
  const forecastAt = made.length ? made.reduce((a, b) => (Date.parse(b) > Date.parse(a) ? b : a)) : null;
  const named = fdays.every(d => d.models);
  const N = named && fdays.length ? new Set(fdays.flatMap(d => d.have.map(j => d.models![j]).filter(Boolean))).size
                                  : Math.max(0, ...fdays.map(d => d.of));
  const model: GridModel = { tz, N, days, rows, stories: [], forecastAt, last: r.last ?? null };
  model.stories = makeStories(model);
  // one story holding every source is the All row again (emulator 3 Dec: "6 of 6, Grey all Thu" beside "All 6"): drop it
  if (model.stories.length === 1 && model.stories[0].n >= model.N) model.stories = [];
  return model;
}

// ---- numbers ---------------------------------------------------------------------------------------------------------
const storyOf = (g: GridModel, key: SetKey): GridStory | null => (key === 'all' ? null : g.stories.find(s => s.key === key) ?? null);
const mean = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);

// One slot's number: the server's all-sources chance, or the mean of the story's sources (rounded).
export function slotValue(day: GridDay, i: number, src: number[] | null): number | null {
  const s = day.slots[i];
  if (!s) return null;
  if (!src) return Number.isFinite(s.out) ? s.out : null;
  const v = mean(src.map(j => s.m[j]).filter((x): x is number => x != null && Number.isFinite(Number(x))).map(Number));
  return v == null ? null : Math.round(v);
}
const srcFor = (g: GridModel, day: GridDay, key: SetKey): number[] | null | undefined => {
  if (key === 'all') return null;
  const st = storyOf(g, key);
  const s = st?.src[day.date];
  return s && s.length ? s : undefined;   // undefined = the story has no source that day
};
// An hour's number = its best quarter-hour; also which quarter (for the light at that moment).
function hourBest(day: GridDay, h: GridHour, src: number[] | null): { v: number | null; at: number | null } {
  let v: number | null = null, at: number | null = null;
  for (const i of h.idx) { const x = slotValue(day, i, src); if (x != null && (v == null || x > v)) { v = x; at = day.slots[i].ms; } }
  return { v, at };
}
export function hourValue(g: GridModel, day: GridDay, hi: number, key: SetKey = 'all'): number | null {
  const src = srcFor(g, day, key);
  if (src === undefined || !day.hours[hi]) return null;
  return hourBest(day, day.hours[hi], src).v;
}
// A third's number = its best hour. Review 2, N2-4: once a third has begun (today), only the hours still ahead count, so
// the cell never shows an hour that is gone; a third that is wholly over keeps its whole-day number (faded on screen).
// nowMs 0 = every hour counts.
export function partValue(g: GridModel, day: GridDay, p: Part, key: SetKey = 'all', nowMs = 0): number | null {
  const ks = day.parts[p] ?? [];
  const ahead = ks.filter(k => !hourPast(day.hours[k], nowMs));
  let v: number | null = null;
  for (const k of ahead.length ? ahead : ks) { const x = hourValue(g, day, k, key); if (x != null && (v == null || x > v)) v = x; }
  return v;
}
// The light letter on a place's starred shot at a moment ('n' when not known).
export function lightAt(row: GridRow, date: string, ms: number | null): string {
  const L = row.light[date];
  if (!L || ms == null) return 'n';
  const i = Math.round((ms - L.t0) / Q);
  return L.s[i] ?? 'n';
}
// The light at an hour's best quarter (the moment its number comes from).
export function hourLight(g: GridModel, row: GridRow, day: GridDay, hi: number, key: SetKey = 'all'): string {
  const src = srcFor(g, day, key);
  const h = day.hours[hi];
  if (src === undefined || !h) return 'n';
  const b = hourBest(day, h, src);
  return lightAt(row, day.date, b.at ?? h.start);
}
const hourScore = (g: GridModel, row: GridRow, day: GridDay, hi: number, key: SetKey) => {
  const v = hourValue(g, day, hi, key);
  return v == null ? null : v + LIGHT_BONUS * lightScore(hourLight(g, row, day, hi, key));
};
// A place's best hour of one day still ahead (finding R1-1: never an hour that is over): chance + a small light bonus;
// the earliest wins a tie. nowMs 0 = every hour counts.
export function bestHour(g: GridModel, row: GridRow, day: GridDay, key: SetKey = 'all', nowMs = 0): number | null {
  let best: number | null = null, bv = -Infinity;
  day.hours.forEach((h, k) => {
    if (hourPast(h, nowMs)) return;
    const s = hourScore(g, row, day, k, key);
    if (s != null && s > bv) { bv = s; best = k; }
  });
  return best;
}
// A place's best third over every day shown (the white-bordered cell of its row).
export function bestPart(g: GridModel, row: GridRow, key: SetKey = 'all', nowMs = 0, days?: GridDay[]): { date: string; part: Part } | null {
  let best: { date: string; part: Part } | null = null, bv = -Infinity;
  for (const day of days ?? g.days) {
    if (!day.forecast) continue;
    for (const p of [0, 1, 2] as Part[]) for (const k of day.parts[p]) {
      if (hourPast(day.hours[k], nowMs)) continue;
      const s = hourScore(g, row, day, k, key);
      if (s != null && s > bv) { bv = s; best = { date: day.date, part: p }; }
    }
  }
  return best;
}

// ---- stories: the sources grouped by how they see the days ---------------------------------------------------------
// grey / mixed / clear on the same cut-offs as the chance words (finding R1-4): Long shot or Skip under 40 = grey,
// Toss-up 40-69 = mixed, Good bet 70+ = clear
const GREY_BELOW = Math.round(EVEN_AT * 100), CLEAR_FROM = Math.round(GOOD_AT * 100);
const cls = (v: number | null): string => (v == null ? '-' : v < GREY_BELOW ? 'g' : v < CLEAR_FROM ? 'm' : 'c');
const MAX_STORIES = 3;

export function makeStories(g: GridModel): GridStory[] {
  const fdays = g.days.filter(d => d.forecast);
  // only when every shown day with a forecast names its sources (an older build does not: never guess)
  if (!fdays.length || fdays.some(d => !d.models || d.models.length !== Math.max(...d.slots.map(s => s.m.length)))) return [];
  const names: string[] = [];
  for (const d of fdays) for (const m of d.models!) if (!names.includes(m)) names.push(m);
  const vec = (src: Record<string, number[]>) => fdays.flatMap(d => {
    const s = src[d.date];
    return ([0, 1, 2] as Part[]).map(p => {
      if (!s || !s.length) return null;
      let v: number | null = null;
      for (const k of d.parts[p]) { const x = hourBest(d, d.hours[k], s).v; if (x != null && (v == null || x > v)) v = x; }
      return v;
    });
  });
  type G = { models: string[]; vecs: (number | null)[][] };
  const groups = new Map<string, G>();
  for (const name of names) {
    const src: Record<string, number[]> = {};
    for (const d of fdays) { const j = d.models!.indexOf(name); if (j >= 0 && d.have.includes(j)) src[d.date] = [j]; }
    const v = vec(src);
    const sig = v.map(cls).join('');
    const x = groups.get(sig) ?? { models: [], vecs: [] };
    x.models.push(name); x.vecs.push(v);
    groups.set(sig, x);
  }
  const meanVec = (vs: (number | null)[][]) => vs[0].map((_, i) => {
    const xs = vs.map(v => v[i]).filter((x): x is number => x != null);
    return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null;
  });
  let list = [...groups.values()].map(x => ({ ...x, mean: meanVec(x.vecs) }));
  // more than three: the smallest joins the nearest (L1 on the mean values where both have one)
  const dist = (a: (number | null)[], b: (number | null)[]) => {
    let dsum = 0, n = 0;
    a.forEach((v, k) => { const w = b[k]; if (v != null && w != null) { dsum += Math.abs(v - w); n++; } });
    return n ? dsum / n : Infinity;
  };
  while (list.length > MAX_STORIES) {
    // the smallest group (of those, the one closest to another) joins its nearest
    const small = Math.min(...list.map(x => x.models.length));
    let si = -1, ni = -1, nd = Infinity;
    list.forEach((s, i) => {
      if (s.models.length !== small) return;
      list.forEach((x, j) => { if (j === i) return; const dd = dist(x.mean, s.mean); if (si < 0 || dd < nd) { si = i; ni = j; nd = dd; } });
    });
    const s = list[si], t = list[ni];
    const merged = { models: [...t.models, ...s.models].sort((a, b) => names.indexOf(a) - names.indexOf(b)), vecs: [...t.vecs, ...s.vecs], mean: [] as (number | null)[] };
    merged.mean = meanVec(merged.vecs);
    list = list.filter((_, i) => i !== si && i !== ni);
    list.splice(Math.min(si, ni), 0, merged);
  }
  list.sort((a, b) => b.models.length - a.models.length || names.indexOf(a.models[0]) - names.indexOf(b.models[0]));
  return list.map((x, k) => {
    const src: Record<string, number[]> = {};
    for (const d of fdays) src[d.date] = x.models.map(m => d.models!.indexOf(m)).filter(j => j >= 0 && d.have.includes(j));
    // the name reads the story's own cell numbers (best of the story's average per third, as the grid shows it; R1-4),
    // and only on days where at least half of the story's sources give a number (R1-3: not one source's view)
    const enough = (d: GridDay) => (src[d.date]?.length ?? 0) * 2 >= x.models.length;
    const cells = fdays.map(d => ([0, 1, 2] as Part[]).map(p => {
      const s = src[d.date];
      if (!s || !s.length) return null;
      let v: number | null = null;
      for (const kk of d.parts[p]) { const y = hourBest(d, d.hours[kk], s).v; if (y != null && (v == null || y > v)) v = y; }
      return v;
    }));
    const mean = cells.flat();
    // a day none of the story's sources reaches says so (review 2, R1-3: the 4 sources with no Fri forecast)
    const none = fdays.filter(d => !(src[d.date]?.length)).map(d => d.dow);
    const base = storyName(fdays.map((d, i) => ({ dow: d.dow, cls: enough(d) ? cells[i].map(cls) : ['-', '-', '-'] })));
    const name = none.length ? `${base === 'No numbers' ? '' : `${base}, `}no ${none.join(' or ')} forecast` : base;
    return { key: String(k), n: x.models.length, models: x.models, sig: mean.map(cls).join(''), mean, src, name: cap(name) };
  });
}

// A story in plain words from its mean per third: "Grey Wed and Thu, clears Fri afternoon".
const WORD: Record<string, string> = { g: 'grey', m: 'mixed', c: 'clear' };
const verb = (a: string, b: string) => (b === 'c' ? 'clears' : b === 'g' ? 'clouds over' : a === 'g' ? 'brightens' : 'clouds build');
const cap = (s: string) => (s ? s[0].toUpperCase() + s.slice(1) : s);
export function storyName(days: { dow: string; cls: string[] }[]): string {
  // a third with no number takes the one before it; a day with none is left out
  const ds = days.map(d => {
    const c: string[] = [];
    for (const x of d.cls) c.push(x === '-' ? (c[c.length - 1] ?? '-') : x);
    const first = c.find(x => x !== '-');
    return { dow: d.dow, cls: c.map(x => (x === '-' ? first ?? '-' : x)) };
  }).filter(d => d.cls.every(x => x !== '-'));
  if (!ds.length) return 'No numbers';
  const uni = (d: { cls: string[] }) => d.cls.every(x => x === d.cls[0]);
  if (ds.every(d => uni(d) && d.cls[0] === ds[0].cls[0])) {
    const w = cap(WORD[ds[0].cls[0]]);
    return ds.length === 1 ? `${w} all ${ds[0].dow}` : ds.length === 2 ? `${w} both days` : `${w} all ${ds.length === 3 ? 'three' : ds.length} days`;
  }
  const out: string[] = [];
  for (let i = 0; i < ds.length;) {
    const d = ds[i];
    if (uni(d)) {
      let j = i;
      while (j + 1 < ds.length && uni(ds[j + 1]) && ds[j + 1].cls[0] === d.cls[0]) j++;
      const names = i === j ? d.dow : j === i + 1 ? `${d.dow} and ${ds[j].dow}` : `${d.dow} to ${ds[j].dow}`;
      const c = d.cls[0];
      out.push(c === 'c' && i === j ? `clear all ${names}` : `${WORD[c]} ${names}`);
      i = j + 1;
      continue;
    }
    const ch: string[] = [];
    for (let p = 1; p < 3; p++) if (d.cls[p] !== d.cls[p - 1]) ch.push(`${verb(d.cls[p - 1], d.cls[p])}${ch.length ? '' : ` ${d.dow}`} ${PART_NAMES[p]}`);
    // a changing day that opens the story, or starts the other way round from how the day before ended (clear after grey,
    // grey after clear): say how it starts ("Grey Thu morning, clears midday")
    const RANK: Record<string, number> = { g: 0, m: 1, c: 2 };
    if (i === 0 || Math.abs(RANK[ds[i - 1].cls[2]] - RANK[d.cls[0]]) > 1) {
      out.push(`${WORD[d.cls[0]]} ${d.dow} morning`, ...ch.map(x => x.replace(` ${d.dow} `, ' ')));
    } else out.push(...ch);
    i++;
  }
  return cap(out.join(', '));
}

// ---- small helpers for the screen ---------------------------------------------------------------------------------
export const storyLabel = (g: GridModel, s: GridStory) => `${s.n} of ${g.N} · ${s.name}`;
// How many sources give a number: on one day (the day view, the hour sheet) or over the days shown (the grid).
export const sourcesOn = (g: GridModel, day?: GridDay | null) => (day ? day.of : g.N);
// A story's sources with a number on a day.
export const storyOn = (g: GridModel, key: SetKey, day: GridDay) => (storyOf(g, key)?.src[day.date]?.length ?? 0);
export const sourcesText = (g: GridModel, key: SetKey, day?: GridDay | null) => {
  const st = storyOf(g, key);
  const N = sourcesOn(g, day);
  if (st) return `${day ? storyOn(g, key, day) : st.n} of ${N} sources`;
  return `${N} source${N === 1 ? '' : 's'}`;
};
// The days shown that have fewer sources than the most (R1-2): "Thu: 6 of 7 (no US HRRR)".
export function fewerSources(g: GridModel, days: GridDay[]): string[] {
  const f = days.filter(d => d.forecast);
  if (f.length < 2) return [];
  const all = f.every(d => d.models) ? [...new Set(f.flatMap(d => d.have.map(j => d.models![j])))] : null;
  return f.filter(d => d.of < g.N).map(d => {
    const miss = all ? all.filter(m => !d.have.some(j => d.models![j] === m)).map(modelName) : [];
    return `${d.dow}: ${d.of} of ${g.N} sources${miss.length && miss.length <= 4 ? ` (no ${miss.join(', ')})` : ''}`;
  });
}
// "Wed 2 Dec" / "Wed 2 Dec to Fri 4 Dec" (R1-11: what is shown, not "Next 3 days").
export function rangeText(days: GridDay[]): string {
  if (!days.length) return '';
  return days.length === 1 ? days[0].full : `${days[0].full} to ${days[days.length - 1].full}`;
}
// When the numbers were made (R1-12): one time when every day shown is from one forecast, else oldest to newest.
export function forecastText(days: GridDay[], tz?: string | null): string {
  const ms = days.filter(d => d.forecast && d.made && Number.isFinite(Date.parse(d.made))).map(d => Date.parse(d.made!));
  if (!ms.length) return '';
  const lo = Math.min(...ms), hi = Math.max(...ms);
  const t = (x: number) => tripClockText(new Date(x).toISOString(), tz);
  return hi - lo < 60_000 ? `forecast ${t(hi)}` : `forecasts ${t(lo)} to ${t(hi)}`;
}
// Review 2, N2-3: what to say when no day of the reply is today or later (an old saved copy). "Days are over" only
// once the trip itself is (today after its last day); mid-trip the copy is just old.
export function noDaysText(g: GridModel, today: string | null): string {
  if (!g.days.length || (g.last && today && today > g.last)) return "This trip's days are over.";
  const newest = g.days.reduce((a, b) => (b.date > a.date ? b : a));
  return `Saved weather is from ${newest.full} · nothing saved for today`;
}
// Is the hour over (trip time)? nowMs = Date.now(); the hour has ended when its last quarter has.
export const hourPast = (h: GridHour, nowMs: number) => h.end <= nowMs;
export const partPast = (day: GridDay, p: Part, nowMs: number) => day.parts[p].length > 0 && day.parts[p].every(k => hourPast(day.hours[k], nowMs));
