// What a camera picture is allowed to say about itself (walk-through S11 / X6, 1 Dec 2026).
// Seen on 30 Nov at 8 PM Jackson time: a YouTube still showing noon daylight under "● live ·
// no clock · pulled just now", a "Night" badge over a daylight picture, two different ages on
// one card. The rules here:
//   - ONE age per picture, the picture's own time (the camera's clock, its file name, its
//     server's Last-Modified). When the picture was fetched is never its age.
//   - "live" only when that own time is within LIVE_MAX_MIN.
//   - No own time (YouTube stills): since 4 Dec 2026 an estimated age, "about N min old" (YT_LAG_MIN below); at night there (sun below
//     the horizon at the camera) or when the archive says the camera is stuck, the last
//     daylight picture we saved is shown instead, with its own age.
// Pure: no React, so tools/camera_age/camera_age_test.ts can check every case.
import { sunPosition } from '../utils/sunEngine';

export const LIVE_MAX_MIN = 20;
// YouTube live stills carry no time (Phil, 4 Dec 2026: "I want to see the same s***" on every card): their age is
// estimated as the minutes since this phone downloaded the picture plus YT_LAG_MIN, the typical lag measured on 479
// YouTube pictures the archive read the printed clock of (27 Nov - 4 Dec 2026: median 3.1 min, 90% under 5.5), and is
// shown as "about N min old". Not at night or when the camera is stuck: those keep the last saved daylight picture.
export const YT_LAG_MIN = 3;
export const isYouTubeStill = (url: string | null | undefined) => !!url && /(^|\/\/)i\.ytimg\.com\//.test(url);
// A picture older than this while the camera answers: it is stuck on an old picture.
export const STUCK_MIN = 45;
// Round 13 (fifth review, N5-2): the Rendezvous panorama's 3:30 PM picture read "Stuck · Camera stopped at 3:30 PM" at
// ~10:00 PM and "Night · last daylight picture" at ~10:17 PM. The camera was fine: the archive saves about hourly (:37) and
// only pictures with the sun more than 3 deg up count as daylight (solver-actions frames), so on 1 Dec its 4:30 PM picture
// (sun 0.8 deg) was not daylight and 3:30 PM was its last one, 77 min before sunset. The old test measured against sunset
// in 5-minute steps with a 75-minute margin, so it flipped as the clock moved. Now ONE rule for Feeds, the stop page and
// the Planner overview, measured to the minute against the time the sun went below DAYLIGHT_ALT at the camera: a camera
// stopped in daylight only when its last daylight picture is more than STOPPED_MIN (one hourly save + 5 min) before that.
// Sweep 2 (C-12, 3 Dec 2026): 0, not 3: the last hour of daylight (Kelly's 4:35 PM picture, sun 0.6 deg) was never shown or
// counted as "last daylight picture". Matches solver-actions frames / feeds (sun_altitude > 0).
export const DAYLIGHT_ALT = 0;
// The stopped-camera test measures from the sun at 3 deg, not 0 (sweep 2 review, N1): while the server still sent daylight
// pictures only above 3 deg, every camera read "Stuck · stopped at 3:32 PM" at night (its 4:37 PM picture was never sent).
// Measuring from 3 deg is right with either server cut, so a camera is called stopped only when it truly stopped early.
export const STOPPED_ALT = 3;
export const STOPPED_MIN = 65;

export function oldText(min: number): string {
  if (min < 1) return 'just taken';
  const m = Math.round(min);
  if (m < 60) return `${m} min old`;
  if (m >= 48 * 60) return `${Math.round(m / 1440)} days old`;
  const h = Math.floor(m / 60), r = m % 60;
  return `${h} h${r ? ` ${r} min` : ''} old`;
}

// Minutes since an ISO time, never below 0 (a camera clock a minute ahead of the phone).
export function minSince(iso: string | null | undefined, now: number): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  return Number.isFinite(t) ? Math.max(0, (now - t) / 60000) : null;
}

// Minutes since the sun went down at the camera (0 while it is up; null with no position). Round 12, R4-6: a camera that
// stopped long before dusk is a stopped camera, not "night there".
export function minSinceSunDown(lat: number | null | undefined, lng: number | null | undefined, now: number): number | null {
  if (lat == null || lng == null || !Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  if (sunPosition(now, lat, lng).alt >= 0) return 0;
  let t = now;
  for (let i = 0; i < 24 * 12 && sunPosition(t, lat, lng).alt < 0; i++) t -= 5 * 60_000;
  return (now - t) / 60000;
}

// Minutes since the sun went below `deg` at the camera, to the half minute (0 while it is above; null with no position).
export function minSinceSunBelow(lat: number | null | undefined, lng: number | null | undefined, now: number, deg = DAYLIGHT_ALT): number | null {
  if (lat == null || lng == null || !Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  const up = (t: number) => sunPosition(t, lat, lng).alt >= deg;
  if (up(now)) return 0;
  let hi = now, lo = now;
  for (let i = 0; i < 24 * 12 && !up(lo); i++) { hi = lo; lo -= 5 * 60_000; }
  if (!up(lo)) return null;
  // up at lo, down at hi: the crossing to 30 s
  while (hi - lo > 30_000) { const m = (lo + hi) / 2; if (up(m)) lo = m; else hi = m; }
  return (now - hi) / 60000;
}

// Sun below the horizon at the camera. null when the camera has no position.
export function nightAt(lat: number | null | undefined, lng: number | null | undefined, now: number): boolean | null {
  if (lat == null || lng == null || !Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  return sunPosition(now, lat, lng).alt < 0;
}

// The labeller's cloud codes (webcam-archive CLOUD) in plain words.
const CLOUD: Record<string, string> = {
  above_hills: 'cloud above the peaks',
  touching_tops: 'cloud touching the tops',
  covering_hills: 'cloud covering the peaks',
};
export function cloudWords(code: string | null | undefined): string | null {
  return code ? CLOUD[code] ?? null : null;
}
// A picture the labeller could not read (sweep 2, C-9: Moran's black noon picture, labelled 'dark' with hills_visible false,
// read "Peaks hidden"): says so, never a peaks word. T's vote skips these labels too (t_truth).
export const UNREADABLE: Record<string, string> = { dark: 'Too dark to read', camera_problem: "Camera problem, can't read" };
export const unreadable = (label: string | null | undefined) => !!label && label in UNREADABLE;
export function pictureWords(label: string | null | undefined, hillsVisible: boolean | null | undefined, cloud: string | null | undefined, peaks?: string | null): string | null {
  return label && UNREADABLE[label] ? UNREADABLE[label] : peaksWords(hillsVisible, cloud, peaks);
}
// "Peaks hidden, cloud covering the peaks" from a picture's reading. peaks (#62, 24 Dec 2026: the seven valley cameras answer
// three ways, webcam_frames.peaks): 'tips_in_cloud' = the range shows and only its tips are in cloud; T counts it as half, so
// it is neither "clear" nor "hidden". Pictures without the answer (side cameras, older ones) read as before.
export const TIPS = 'tips_in_cloud';
export function peaksWords(hillsVisible: boolean | null | undefined, cloud: string | null | undefined, peaks?: string | null): string | null {
  if (hillsVisible == null) return null;
  if (!hillsVisible && peaks === TIPS) return 'Tips in cloud, the rest of the peaks showing';
  const c = cloudWords(cloud);
  return `Peaks ${hillsVisible ? 'clear' : 'hidden'}${c ? `, ${c}` : ''}`;
}

export type CamBadge = 'live' | 'old' | 'stuck' | 'unknown' | 'printed' | 'night' | 'off' | 'loading';
export type CamShow = {
  live: boolean;      // the picture on show is the camera's picture now, and recent
  useSaved: boolean;  // show the last saved daylight picture, not the live one
  badge: CamBadge;
  chip: string;       // on the picture
  short: string;      // after "3 cameras · "
  line: string;       // under the picture
};

// liveMin: age of the live picture by its own time (null = it has none); savedMin: age of the
// last saved daylight picture (null = none saved).
// printsClock (round 8, S11 / X6): the camera prints its own clock on its pictures (the labeller read one,
// webcam_frames.camera_time from camera_time_text). A live still with no time the app can read then says that its time is
// on the picture, never "time unknown" under a picture that shows "12:14:44 PM".
// Round 12 (fourth review): R3-6 Kelly read "● live · 9 min old" on a stop page over a black night picture while Feeds said
// "Night · live picture 7 min old": a live picture at night now says "night there · live, 9 min old" on the picture too (one
// status, Feeds' words). R4-6 Moran stopped near noon and was called "night there / last daylight picture, 7 h old":
// sunDownMin = minutes since the sun went down at the camera, savedClock = the saved picture's time there; when the saved
// picture is older than the dark by more than STOPPED_MIN (the archive saves about hourly, so its last daylight picture
// can be up to an hour before sunset), the camera stopped in daylight: "stopped at 12:05 PM".
export function camShow(p: {
  loaded: boolean; failed: boolean; liveMin: number | null; night: boolean; stuck: boolean; savedMin: number | null; printsClock?: boolean;
  sunDownMin?: number | null; savedClock?: string | null;
  // minutes since the sun went below DAYLIGHT_ALT at the camera (the end of daylight pictures); else sunDownMin is used
  lowSunMin?: number | null;
  // liveMin is an estimate (YouTube still: since download + YT_LAG_MIN): "about N min old"
  liveEst?: boolean;
}): CamShow {
  // stopped in daylight: the newest saved daylight picture is more than one hourly save older than the end of daylight
  const endMin = p.lowSunMin ?? p.sunDownMin ?? null;
  const stoppedDay = p.night && p.savedMin != null && endMin != null && p.savedMin > endMin + STOPPED_MIN;
  const stoppedAt = (lineTail: string): CamShow => {
    const saved = oldText(p.savedMin!), at = p.savedClock ? `stopped at ${p.savedClock}` : 'stopped before dark';
    return { live: false, useSaved: true, badge: 'stuck', chip: `${at} · ${saved}`, short: `${at}, ${saved}`, line: `Camera ${at}${lineTail}: last new picture, ${saved}` };
  };
  const saved = p.savedMin != null ? oldText(p.savedMin) : null;
  // The saved daylight picture with its own age; without one, the live picture as it is.
  const savedOr = (badge: CamBadge, chip: string, lineSaved: string, lineNone: string): CamShow => saved
    ? { live: false, useSaved: true, badge, chip: `${chip} · ${saved}`, short: `${chip}, ${saved}`, line: `${lineSaved}, ${saved}` }
    : { live: false, useSaved: false, badge, chip: `${chip} · time unknown`, short: `${chip}, time unknown`, line: lineNone };
  if (!p.loaded) {
    return saved
      ? { live: false, useSaved: true, badge: 'loading', chip: `saved · ${saved}`, short: saved, line: `Saved picture ${saved} · loading the camera` }
      : { live: false, useSaved: false, badge: 'loading', chip: 'loading', short: 'loading', line: 'Loading the camera…' };
  }
  if (p.failed) {
    return saved
      ? { live: false, useSaved: true, badge: 'off', chip: `saved · ${saved}`, short: saved, line: `Camera not answering · saved picture ${saved}` }
      : { live: false, useSaved: false, badge: 'off', chip: 'not answering', short: 'not answering', line: 'Camera not answering' };
  }
  if (p.liveMin != null) {
    const age = `${p.liveEst ? 'about ' : ''}${oldText(p.liveMin)}`;
    if (p.liveMin <= LIVE_MAX_MIN) {
      return p.night
        ? { live: true, useSaved: false, badge: 'night', chip: `night there · live, ${age}`, short: `night there, live, ${age}`, line: `Night there · live picture ${age}` }
        : { live: true, useSaved: false, badge: 'live', chip: `● live · ${age}`, short: `live, ${age}`, line: `Live · picture ${age}` };
    }
    if (stoppedDay) return stoppedAt('');
    if (p.night && saved) return savedOr('night', 'night there', 'Night there: last daylight picture', '');
    return { live: false, useSaved: false, badge: p.liveMin > STUCK_MIN ? 'stuck' : 'old', chip: `picture ${age}`, short: age,
             line: `Picture ${age}: the camera is behind` };
  }
  // No time of its own on the picture.
  if (stoppedDay) return stoppedAt('');
  if (p.night) return savedOr('night', 'night there', 'Night there: last daylight picture', 'Night there · picture time unknown');
  if (p.stuck) return savedOr('stuck', 'looks stuck', 'Camera looks stuck: last new picture', 'Camera looks stuck · picture time unknown');
  if (p.printsClock) {
    return { live: false, useSaved: false, badge: 'printed', chip: 'time on the picture', short: 'time on the picture',
             line: 'Live picture: the camera prints its time on it' };
  }
  return { live: false, useSaved: false, badge: 'unknown', chip: 'time unknown', short: 'time unknown',
           line: 'Picture time unknown: this camera gives none' };
}

// The reading line under a picture (round 8, X6: "Peaks clear, cloud touching the tops (11:33 AM picture)" under a live
// picture stamped 11:48 read as a third time for one picture). The reading is from a saved picture: say so in words.
// stuck (round 15, N7-6: Moran's camera, stuck 21 h on a black still, read a bare "Peaks hidden" on Feeds): a stuck
// camera's reading always names its picture's time, and with no time it says nothing.
export function readingLine(read: string | null, savedClock: string | null, liveOnShow: boolean, stuck = false): string | null {
  if (!read) return null;
  if (stuck && !liveOnShow) return savedClock ? `Read on the ${savedClock} picture: ${read.charAt(0).toLowerCase()}${read.slice(1)}` : null;
  return liveOnShow && savedClock ? `Read on the ${savedClock} picture: ${read.charAt(0).toLowerCase()}${read.slice(1)}` : read;
}
// A picture's time where the camera is: "12:37 PM" today there, "Tue 12:37 PM" on another day (a stuck camera's picture
// can be a day old).
export function pictureClock(iso: string | null | undefined, tz: string | null | undefined, now: number): string | null {
  const t = iso ? Date.parse(iso) : NaN;
  if (!Number.isFinite(t)) return null;
  try {
    const o = { timeZone: tz || undefined } as const;
    const hm = new Intl.DateTimeFormat('en-US', { ...o, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(t)).replace(/[\u00a0\u202f]/g, ' ');
    const day = (x: number) => new Intl.DateTimeFormat('en-CA', o).format(new Date(x));
    return day(t) === day(now) ? hm : `${new Intl.DateTimeFormat('en-US', { ...o, weekday: 'short' }).format(new Date(t))} ${hm}`;
  } catch { return null; }
}

// The reading under a small camera tile (round 14, N6-7: the Planner overview showed "Cloud on the hills", read on Kelly's
// 3:35 PM picture, under the camera's black live night picture, with no time). The reading belongs to the picture shown:
// under the saved picture it is that picture's reading; under a live picture it says which picture it was read on, and
// with no time for that picture it says nothing.
export function tileReading(read: string | null, savedClock: string | null, liveOnShow: boolean, stuck = false): string | null {
  if (!read) return null;
  if (!liveOnShow) return stuck ? readingLine(read, savedClock, false, true) : read;
  return savedClock ? readingLine(read, savedClock, true) : null;
}

// ---- What the cameras see now, beside the forecast (round 10, R3-2, 1 Dec 2026) -------------------------------------
// Tue 3:21 PM: Jenny Lake read "all 6 say peaks out · Good bet 77%" and the day weather "Afternoon: all 6 say peaks out"
// while every camera's 3:35 PM picture read the peaks hidden. T's chance stays T's (it plans on its sources, and the
// camera look re-plans); the screen says what the cameras see when their majority reads against it.
// frames: the trip's cameras' newest daylight readings (solver-actions frames {trip_id}); only readings of the last
// CAM_NOW_MIN minutes count, at least two cameras must read, and a tie says nothing.
export const CAM_NOW_MIN = 75;
// which (parity Q-11, 2 Dec 2026): the line says which cameras it counts ("Nearest 3 cameras now", "T's cameras + airport
// now"); the trip page and a stop page counted different sets under the same words.
// tips (#62): the peaks are not out, yet not fully hidden by half of those that read (t_truth 'tips').
export type CamNow = { peaks: 'hidden' | 'clear' | 'tips'; count: number; of: number; which?: string };
export function camerasNow(frames: { frame: { hills_visible: boolean | null; peaks?: string | null; taken_at?: string | null; captured_at?: string | null; label?: string | null } | null }[] | null | undefined,
  now: number, maxMin = CAM_NOW_MIN, which?: string): CamNow | null {
  let hid = 0, clear = 0, tips = 0;
  for (const c of frames ?? []) {
    const f = c?.frame;
    if (!f || f.hills_visible == null || unreadable(f.label)) continue;
    const m = minSince(f.taken_at ?? f.captured_at ?? null, now);
    if (m == null || m > maxMin) continue;
    if (f.hills_visible) clear++; else { hid++; if (f.peaks === TIPS) tips++; }
  }
  const of = hid + clear;
  if (of < 2 || hid === clear) return null;
  const w = which ? { which } : {};
  if (hid > clear && tips && (hid - tips) * 2 < of) return { peaks: 'tips', count: tips, of, ...w };
  return hid > clear ? { peaks: 'hidden', count: hid, of, ...w } : { peaks: 'clear', count: clear, of, ...w };
}
// "Cameras now: peaks hidden (3 of 3)", "Nearest 3 cameras now: peaks hidden (2 of 2)"
// "T's cameras + airport now: tips in cloud": no count, the answer is a mix (some see tips, some hidden, some clear)
export const camNowText = (c: CamNow) => c.peaks === 'tips' ? `${c.which ?? 'Cameras now'}: tips in cloud` : `${c.which ?? 'Cameras now'}: peaks ${c.peaks} (${c.count} of ${c.of})`;

// T's own camera vote now (RPC t_cameras_now = t_truth for this hour, else the hour before; parity Q-11): every voting
// camera that read that hour plus the airport, a tie = hidden, the rule T plans and re-plans on. null = fewer than 2
// cameras read, or the hour read is too old to be "now" (its pictures are taken at :37; CAM_NOW_MIN after that).
export type TVote = { hr: string; cam_a: number | null; cams: number; cams_hidden: number; airport: number | null; tips?: boolean | null; cams_tips?: number | null };
export function tVoteNow(r: TVote | null | undefined, now: number): CamNow | null {
  if (!r || r.cam_a == null || !(Number(r.cams) >= 2)) return null;
  const hr = Date.parse(r.hr);
  if (!Number.isFinite(hr) || now - hr > (37 + CAM_NOW_MIN) * 60_000 || hr - now > 60 * 60_000) return null;
  const air = r.airport == null ? 0 : 1;
  const of = Number(r.cams) + air;
  const hid = Number(r.cams_hidden) + (r.airport === 1 ? 1 : 0);
  const which = air ? "T's cameras + airport now" : "T's cameras now";
  if (r.cam_a === 1 && r.tips === true) return { peaks: 'tips', count: Number(r.cams_tips ?? 0), of, which };
  return r.cam_a === 1 ? { peaks: 'hidden', count: hid, of, which } : { peaks: 'clear', count: of - hid, of, which };
}
// The cameras read against a chance (0-100) when they say hidden beside a Toss-up or better, or clear beside a Long shot
// or Skip (the band edge of the sources' words, plannerWords countDisagrees). Tips count as half, so they read against a
// Good bet (70 and up) or a Skip (under 10) only.
export const camerasDisagree = (c: CamNow | null | undefined, pct: number | null | undefined) =>
  !!c && pct != null && Number.isFinite(pct) && ((c.peaks === 'hidden' && Math.round(pct) >= 40) || (c.peaks === 'clear' && Math.round(pct) < 40)
    || (c.peaks === 'tips' && (Math.round(pct) >= 70 || Math.round(pct) < 10)));
