import type { LightLabel } from '../../utils/sunEngine';

// Colours and wording shared by the planner's map, horizon and readout.
// Same as the approved mockups.
export const LABELS: Record<LightLabel, { text: string; bg: string; fg: string; detail: string }> = {
  'front':        { text: 'FRONT',     bg: '#F0B04A', fg: '#000000', detail: 'Sun behind you' },
  'side':         { text: 'SIDE',      bg: '#86632A', fg: '#FFFFFF', detail: 'Sun to the side' },
  'backlit':      { text: 'BACKLIT',   bg: '#4468C4', fg: '#FFFFFF', detail: 'Sun beyond the subject' },
  'top':          { text: 'TOP LIGHT', bg: '#E6E6E6', fg: '#000000', detail: 'Sun high overhead' },
  'in shadow':    { text: 'SHADE',     bg: '#3B3B3B', fg: '#FFFFFF', detail: 'A ridge shades the subject' },
  'no sun':       { text: 'NO SUN',    bg: '#1A1A1A', fg: '#888888', detail: 'Sun below the horizon' },
  'no direction': { text: 'SUN',       bg: '#3B3B3B', fg: '#FFFFFF', detail: 'Vantage and subject pins are too close' },
};

export const PHASE_COLORS = {
  night: '#050505',
  blue: '#1B2B4D',
  golden: '#6B4A12',
  day: '#2A2A2A',
} as const;

export const SUN = '#F0B04A';
export const SUNSET = '#E0662B';
export const MOON = '#7FA7F5';
export const SHADED_SUN = '#bbbbbb';

export function compassPoint(d: number): string {
  return ['N', 'NNE', 'NE', 'ENE', 'E', 'ESE', 'SE', 'SSE', 'S', 'SSW', 'SW', 'WSW', 'W', 'WNW', 'NW', 'NNW'][
    Math.floor((((d % 360) + 360 + 11.25) % 360) / 22.5)
  ];
}

// "Drangarnir (Stóri Drangur + Lítli Drangur)" -> "Drangarnir"
export function shortName(name: string | null | undefined): string {
  return String(name ?? '').replace(/\s*\(.*$/, '').trim() || '—';
}

// A shot is one vantage -> subject pair. Its name (older shots fall back to
// the subject's name) and its title with the automatic label: "T4 spikes".
// The shot every rated stop got automatically is named "main" (its stand spot = the stop's pin): on screen it reads "from
// the stop", never a bare code-like "main" (round 8, S21: the settings row showed "★ main" on Teton Point).
export const shotLabel = (n: string | null | undefined) => (/^main$/i.test(String(n ?? '').trim()) ? 'from the stop' : String(n ?? ''));
export function shotName(p: { shot_name?: string | null; subject_name?: string | null }): string {
  return shotLabel(shortName(p.shot_name || p.subject_name));
}
export function shotTitle(p: { code?: string | null; shot_name?: string | null; subject_name?: string | null }): string {
  return p.code ? `${p.code} ${shotName(p)}` : shotName(p);
}

// What the shot looks at, in words (walk-through S13, 1 Dec 2026): the sun lines read "main: in shadow" and
// "Last sun on main" because several subjects were saved under the shot's own name ("main", "barn to teton", "upper").
// "Grand Teton (summit)" is "the Grand"; "(summit)" goes.
// A subject with no name of its own (named "main" or like its shot) is named after what it is near (round 8, S13: "the
// Teton Point Turnout view" and "the Shane Cabins view" could not be placed, and "Last sun on the Teton Point Turnout view
// 9:00 AM" did not say which part of a view lit all morning; Teton Point's pin is in the Grand's glacier bowl, 600 m below
// and east of the summit):
//   1. a pin near the stand spot (under 1.5 km): "the foreground";
//   2. a named subject of the trip within 250 m of the pin: its name ("the Grand"); within 2.5 km: "the slopes below the
//      Grand" (summits first: a pin under the Grand is named after the Grand, not after another shot's subject there);
//   3. a named subject straight along the aim (within 3 degrees, farther than the pin): "the view toward Mount Moran";
//   4. else "the view from Teton Pines" (the stop's place); "the subject" only when nothing is known.
// The trip's named subjects come from the Sun & Moon plan (rememberSubjects, called when the plan is read).
type LL = { lat: number; lng: number };
type NamedSubject = LL & { name: string; summit: boolean };
let NAMED: NamedSubject[] = [];
const genericName = (subject: string | null | undefined, shot: string | null | undefined) => {
  const s = String(subject ?? '').replace(/\s*\((summit|peak|top)\)\s*$/i, '').trim();
  return !s || /^main$/i.test(s) || (!!shot && s.toLowerCase() === String(shot).trim().toLowerCase());
};
const realName = (subject: string) => {
  const s = subject.replace(/\s*\((summit|peak|top)\)\s*$/i, '').trim();
  return /^grand teton$/i.test(s) ? 'the Grand' : s;
};
export function rememberSubjects(pairs: { subject_name?: string | null; shot_name?: string | null; s?: LL | null }[] | null | undefined): void {
  const out = new Map<string, NamedSubject>();
  for (const p of pairs ?? []) {
    if (!p?.s || !Number.isFinite(p.s.lat) || !Number.isFinite(p.s.lng) || genericName(p.subject_name, p.shot_name)) continue;
    const name = String(p.subject_name);
    if (!out.has(name)) out.set(name, { name, lat: p.s.lat, lng: p.s.lng, summit: /\((summit|peak|top)\)\s*$/i.test(name) });
  }
  if (out.size) NAMED = [...out.values()];
}
const metres = (a: LL, b: LL) => {
  const k = Math.PI / 180, x = (b.lng - a.lng) * k * Math.cos(((a.lat + b.lat) / 2) * k), y = (b.lat - a.lat) * k;
  return Math.sqrt(x * x + y * y) * 6371000;
};
const bearingOf = (a: LL, b: LL) => {
  const k = Math.PI / 180, y = Math.sin((b.lng - a.lng) * k) * Math.cos(b.lat * k);
  const x = Math.cos(a.lat * k) * Math.sin(b.lat * k) - Math.sin(a.lat * k) * Math.cos(b.lat * k) * Math.cos((b.lng - a.lng) * k);
  return ((Math.atan2(y, x) / k) + 360) % 360;
};
export function placeView(place: string | null | undefined): string | null {
  const n = String(place ?? '').split(/\s+[—–-]\s+|\s+\+\s+|,\s+/)[0].replace(/\s*\(.*\)\s*$/, '').trim();
  return n ? `the view from ${n}` : null;
}
export function subjectName(p: { subject_name?: string | null; shot_name?: string | null; s?: LL | null; v?: LL | null; dist_m?: number | null },
                            place?: string | null, named: NamedSubject[] = NAMED): string {
  if (!genericName(p.subject_name, p.shot_name)) return realName(String(p.subject_name));
  const s = p.s, v = p.v;
  if (s && v && Number.isFinite(s.lat) && Number.isFinite(v.lat)) {
    const dist = p.dist_m ?? metres(v, s);
    if (dist < 1500) return 'the foreground';
    const near = named.map(n => ({ n, d: metres(n, s) })).filter(x => x.d <= 2500)
      .sort((a, b) => (a.n.summit === b.n.summit ? a.d - b.d : a.n.summit ? -1 : 1))[0];
    if (near) return near.d <= 250 ? realName(near.n.name) : `the slopes below ${realName(near.n.name)}`;
    const aim = bearingOf(v, s);
    const along = named.map(n => ({ n, d: metres(v, n), off: Math.abs(((bearingOf(v, n) - aim + 540) % 360) - 180) }))
      .filter(x => x.off <= 3 && x.d > dist).sort((a, b) => a.off - b.off)[0];
    if (along) return `the view toward ${realName(along.n.name)}`;
  }
  return placeView(place) ?? 'the subject';
}
export const capFirst = (s: string) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
// The light chip's line in words with the subject's own name (emulator run 8, 1 Dec 2026: "Sun beyond the subject · 11°"
// under "Mount Moran WNW · 18.6 km away"): "Sun beyond Mount Moran", "A ridge shades the Shane Cabins view". The other
// labels do not name the subject. subj = subjectName(pair, place).
export function lightDetail(label: LightLabel, subj: string | null | undefined): string {
  const d = LABELS[label]?.detail ?? '';
  const n = String(subj ?? '').trim();
  return n ? d.replace(/\bthe subject\b/, n) : d;
}
