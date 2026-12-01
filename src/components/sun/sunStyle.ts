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
export function shotName(p: { shot_name?: string | null; subject_name?: string | null }): string {
  return shortName(p.shot_name || p.subject_name);
}
export function shotTitle(p: { code?: string | null; shot_name?: string | null; subject_name?: string | null }): string {
  return p.code ? `${p.code} ${shotName(p)}` : shotName(p);
}

// What the shot looks at, in words (walk-through S13, 1 Dec 2026): the sun lines read "main: in shadow" and
// "Last sun on main" because several subjects were saved under the shot's own name ("main", "barn to teton", "upper").
// "Grand Teton (summit)" is "the Grand"; "(summit)" goes. A subject named like its shot, or "main", is named after the
// stop's place (round 5, 1 Dec 2026: "The subject: in the sun" at Snake River, Teton Point, Shane Cabins, Willow Flats):
// "the Snake River Overlook view"; "the subject" only when no place name is known.
export function placeView(place: string | null | undefined): string | null {
  const n = String(place ?? '').split(/\s+[—–-]\s+|\s+\+\s+|,\s+/)[0].replace(/\s*\(.*\)\s*$/, '').trim();
  return n ? `the ${n} view` : null;
}
export function subjectName(p: { subject_name?: string | null; shot_name?: string | null }, place?: string | null): string {
  const s = String(p.subject_name ?? '').replace(/\s*\((summit|peak|top)\)\s*$/i, '').trim();
  if (!s || /^main$/i.test(s) || (p.shot_name && s.toLowerCase() === String(p.shot_name).trim().toLowerCase())) return placeView(place) ?? 'the subject';
  if (/^grand teton$/i.test(s)) return 'the Grand';
  return s;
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
