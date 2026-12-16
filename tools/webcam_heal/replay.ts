// Read-only replay of the self-heal decision (heal.ts healReason) over real webcam_frames.
// Input: a JSON array of frames {camera_code, captured_at, sun_altitude, stale, stale_reason, label, luma_mean,
// image_sha256}, ordered by camera then time (see replay.sh). After each saved frame it asks healReason what the
// saver would have decided right then (last 24 frames of the last 4 days, newest first, no switch ever made),
// and prints each camera's flagged episodes with the stuck start (first stale daylight frame of the run).
// Run: deno run -A --no-lock --no-config tools/webcam_heal/replay.ts frames.json [from ISO] [to ISO]
import { type Frame, HEAL, healReason } from '../../supabase/functions/webcam-archive/heal.ts';

type Row = Frame & { camera_code: string; stale_reason: string | null };
const rows: Row[] = JSON.parse(await Deno.readTextFile(Deno.args[0]));
const from = Deno.args[1] ?? '2026-12-12T00:00:00Z', to = Deno.args[2] ?? '2026-12-16T00:00:00Z';
const byCam = new Map<string, Row[]>();
for (const r of rows) (byCam.get(r.camera_code) ?? byCam.set(r.camera_code, []).get(r.camera_code)!).push(r);

const hrs = (a: string, b: string) => Math.round((Date.parse(b) - Date.parse(a)) / 360_000) / 10;
const out: any[] = [];
for (const [code, list] of [...byCam.entries()].sort()) {
  list.sort((a, b) => Date.parse(a.captured_at) - Date.parse(b.captured_at));
  let open: any = null;
  for (let i = 0; i < list.length; i++) {
    const at = list[i].captured_at;
    if (Date.parse(at) < Date.parse(from) || Date.parse(at) >= Date.parse(to)) continue;
    const recent = list.slice(0, i + 1).filter(f => Date.parse(at) - Date.parse(f.captured_at) <= 4 * 86400_000)
      .reverse().slice(0, 24);
    const reason = healReason(recent, null);
    if (reason && !open) {
      // the stuck run's start: walk back over daylight frames while they are stale (or dark for 'dark')
      // (over all earlier frames, not just the last 4 days); daylight_frames_to_flag = daylight pictures saved
      // after the first bad one up to the flag (pictures are hourly, so about the daylight hours it took)
      let start = at, n = -1;
      for (const f of list.slice(0, i + 1).reverse()) {
        if ((f.sun_altitude ?? -90) <= (reason === 'dark' ? HEAL.DARK_SUN : HEAL.DAY_SUN)) continue;
        const bad = reason === 'dark' ? (f.label === 'dark' || (f.luma_mean ?? 255) < HEAL.DARK_LUMA) : f.stale === true;
        if (!bad) break;
        start = f.captured_at; n++;
      }
      const day = recent.filter(f => (f.sun_altitude ?? -90) > HEAL.DAY_SUN).slice(0, HEAL.N);
      open = { code, reason, stuck_from: start, flagged_at: at, daylight_frames_to_flag: n, clock_hours: hrs(start, at),
               why: [...new Set(day.map(f => f.stale_reason ?? (f.label === 'dark' ? 'label dark' : `luma ${f.luma_mean}`)))] };
    } else if (!reason && open) {
      open.cleared_at = at; out.push(open); open = null;
    }
  }
  if (open) { open.cleared_at = null; out.push(open); }
}
const flagged = [...new Set(out.map(o => o.code))];
console.log(JSON.stringify({ cameras: byCam.size, from, to, episodes: out.length, flagged }, null, 1));
for (const o of out) console.log(JSON.stringify(o));
