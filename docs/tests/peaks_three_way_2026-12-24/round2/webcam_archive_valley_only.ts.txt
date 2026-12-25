import { createClient } from 'jsr:@supabase/supabase-js@2';
import { encodeBase64 } from 'jsr:@std/encoding@1/base64';
import Anthropic from 'npm:@anthropic-ai/sdk';
import jpeg from 'npm:jpeg-js@0.4.4';
import { HEAL, healCamera, healReason, shouldTry, type Frame, type Reason } from './heal.ts';

// WEBCAM FOG ARCHIVE
// Every hour each active row of webcam_cameras (any trip: image_url, region,
// source and permission per camera; first set is Landsverk in the Faroes,
// approved by Landsverk) is stored and given cheap haze metrics (fog flattens
// contrast and edges). Night frames (sun below -6 deg) are skipped.
// Labels come from Claude (ANTHROPIC_API_KEY secret; CLAUDE_LABELS=false turns
// it off, CLAUDE_LABEL_MODEL overrides the model, CLAUDE_DAILY_CAP caps calls
// per UTC day, CLAUDE_MONTHLY_CAP_USD caps spend per UTC month, logged in
// claude_usage). Phil's own taps go to phil_label, never over Claude's label,
// so the two can be compared. These are the place-specific fog truth the
// solver's forecasts get scored against; METAR covers only airports.
//
// Storage: v17 (Phil, 5 Nov 2026: "keep more than the morning") keeps every
// daylight picture for good (~23 MB a day for 12 cameras; night frames are never
// captured). Only a frozen camera's repeat of the same picture is pruned after
// KEEP_DAYS, unless it is the capture nearest the camera's solar noon (until v16
// the only frame per camera per day kept past 7 days).
//
// POST {} archives this hour; {force: true} re-captures it; {backfill: n}
// labels up to n stored daylight frames that have no label yet.
//
// v24 (Phil, 14 Nov 2026, offload step 2: "Yes"): a camera with label_by = 'session' is read
// by the nightly Claude sessions (webcam_session_queue / webcam_session_label), not here, except
// for the hours the planner needs within minutes: webcam_paid_slots() (the camera look after
// sunrise of each live T run, and this hour + the hour before while a Re-plan now / note about
// today is running). Those hours are read here at once, also when the picture was already taken.
// The hourly run's small backfill leaves session cameras alone; an explicit {backfill: n} (the
// 06:00 UTC backup cron) reads whatever is still unread. Paused cameras are never read and no
// longer stop the backfill. Setting label_by back to 'api' restores the old behaviour.
//
// Stale frames: a camera can freeze and keep serving an old picture. Each
// image's SHA-256 is stored; a repeat of an earlier frame is not sent to
// Claude. Claude also reads the time printed on the image (camera_time_text);
// the webcam_frame_stale trigger marks a frame stale when it repeats or its
// printed time is over 45 min from fetched_at. Stale frames are no truth.
//
// image_url may be a template for archives that name files by time (TetonCam:
// .../{YYYY}/{MM}/{DD}/{HHmm}.jpg): filled in the camera's tz on 15-min steps,
// newest first, stepping back up to an hour; the file's time becomes
// camera_time_text. Every image fetch times out after FETCH_TIMEOUT_MS so one
// dead camera can't stall the run. A plain image_url that answers with an
// empty body and a Location header (Roundshot panoramas) is followed, and a
// time in that file name becomes camera_time_text too.
// v16 (3 Nov 2026): source_time (Last-Modified, or the time in the image address after fetch's own
// redirects, which Roundshot uses) and source_etag kept per frame; the stale trigger also flags a
// source time over 45 min old (cameras that print no clock).
//
// v25 (Phil, 16 Dec 2026: "i want it to jus self heal", no alarm): after each save, a camera whose last 3
// daylight pictures are all stale, or near-black with the sun above 5 deg, or that failed 3 daylight fetches
// in a row, is switched by itself to a working address (heal.ts): the address its owner page names now
// (webcam_cameras.discover_url), then each fallback (alt_urls). A candidate must be a real picture, not one
// this camera saved before, and not over 45 min old by its Last-Modified. A switch writes app_logs 'camera
// healed'; when nothing works heal_state.status = 'down', one warning a day, a retry every 3 h. Healing never
// stops the other cameras being saved (its own try/catch, 15 s per fetch, 90 s per shard run).
// POST {heal: code, reason?, dry?} runs one camera's healing now (dry = report only, writes nothing; a forced
// reason skips the stuck test and is refused on a voting camera unless dry);
// {only: code} captures just that camera (tests), with no backfill or prune.

const BUCKET = 'webcams';
const KEEP_DAYS = 7;
const NIGHT_ALT = -6;
const SHARDS = 8;
const FETCH_TIMEOUT_MS = 20_000;
const TEMPLATE_STEP_MIN = 15;
const MODEL = Deno.env.get('CLAUDE_LABEL_MODEL') ?? 'claude-opus-5-5';
const DAILY_CAP = Number(Deno.env.get('CLAUDE_DAILY_CAP') ?? 400);
const MONTHLY_CAP_USD = Number(Deno.env.get('CLAUDE_MONTHLY_CAP_USD') ?? 40);
// USD per million tokens [input, output]; unknown models are priced as Opus.
const PRICES: Record<string, [number, number]> = {
  'claude-opus': [4, 20], 'claude-sonnet': [2, 10], 'claude-haiku': [0.1, 0.5],
};
// Prompt caching (v23, Phil 8 Nov 2026, worksheet C7): cache writes cost 1.25x input, reads 0.05x
// on Opus 5.5 (0.1x on the others).
const costUsd = (model: string, inTok: number, outTok: number, cacheWrite = 0, cacheRead = 0) => {
  const p = Object.entries(PRICES).find(([k]) => model.startsWith(k))?.[1] ?? PRICES['claude-opus'];
  const readX = model.startsWith('claude-opus-5-5') ? 0.05 : 0.1;
  return (inTok * p[0] + outTok * p[1] + cacheWrite * p[0] * 1.25 + cacheRead * p[0] * readX) / 1e6;
};
// CLAUDE_LABEL_CACHE=true: the fixed instructions go first as a cached system block and the
// picture + camera line after, so every label after the first in an hourly batch re-reads the
// instructions from cache. Off by default until {compare: n} has shown the labels match.
const LABEL_CACHE = Deno.env.get('CLAUDE_LABEL_CACHE') === 'true';

const LABELS = ['clear', 'haze', 'low_cloud', 'fog', 'dark', 'camera_problem'];
const CLOUD = ['none', 'above_hills', 'touching_tops', 'covering_hills', 'unknown'];

// UTC hour of the capture kept forever: nearest the camera's solar noon.
const keepHourUtc = (lng: number | null) => lng == null ? 12 : ((Math.round(12 - lng / 15) % 24) + 24) % 24;

const CAMERA_LINE = (name: string, place: string, hint: string) => `Camera: ${name}${place ? ` (${place})` : ''}. ${hint}`;
const RULES = `Foreground (road, verges, buildings, trees, snow, rock) filling much of the frame is normal. Judge the weather from whatever part shows sky, mountains, hills or distance, even a thin strip.
label:
- clear: hills or mountains and distance clearly visible, no fog or cloud on them
- haze: visibility reduced by haze or mist but hills still discernible
- low_cloud: cloud sitting on or hiding the hilltops, lower ground visible
- fog: fog at camera level, distant terrain hidden
- dark: too dark to judge
- camera_problem: frozen, blank, or lens so covered by water or snow that no sky, hills or distance can be judged
hills_visible: the hills in view can be seen to their tops.
cloud_on_hills: where the lowest cloud sits relative to the hills.
sun_on_land: direct sunlight is falling on the land or sea in view (shadows, sunlit patches), not just a bright overcast sky.
band_below_tops: a band, streak or layer of cloud lies across the mountain slopes below the summits while the tops above it show. False when the tops are hidden, when no cloud touches the slopes, or when the mountains cannot be judged.
camera_time: the date and time printed on the image (caption bar or overlay), written YYYY-MM-DD HH:MM in 24-hour time (do not convert time zones). A date printed like 12/04/2026 is month first (US style: 4 December). A time with AM or PM is a 12-hour clock: write 1:32 PM as 13:32. An empty string if none is printed.
confidence: 0 to 1. note: one short sentence on what decided it.`;
const PROMPT = (region: string, name: string, place: string, hint: string) => `You are labelling a ${region ? region + ' ' : ''}webcam frame for a landscape photographer's weather archive. The labels are scored against forecasts, so judge only what the image shows.
${CAMERA_LINE(name, place, hint)}
${RULES}`;
// Cached layout: the same words, with the camera line (and region) moved after the picture.
const SYSTEM_CACHED = `You are labelling webcam frames for a landscape photographer's weather archive. The labels are scored against forecasts, so judge only what the image shows. Each message has one frame and a line naming the camera and its region.
${RULES}`;

const SCHEMA = {
  type: 'object',
  additionalProperties: false,
  required: ['label', 'hills_visible', 'cloud_on_hills', 'sea_visible', 'rain_or_wet_lens', 'sun_on_land', 'band_below_tops', 'camera_time', 'confidence', 'note'],
  properties: {
    label: { type: 'string', enum: LABELS },
    hills_visible: { type: 'boolean' },
    cloud_on_hills: { type: 'string', enum: CLOUD },
    sea_visible: { type: 'boolean' },
    rain_or_wet_lens: { type: 'boolean' },
    sun_on_land: { type: 'boolean' },
    band_below_tops: { type: 'boolean' },
    camera_time: { type: 'string' },
    confidence: { type: 'number' },
    note: { type: 'string' },
  },
};

// Three-way peaks reading (#62, Phil 24 Dec 2026: "the peaks hidden is too strict"; a range with only its tips in cloud
// "seem fine to me but not perfect"): asked of the Teton cameras only, the ones it was tested on.
// hills_visible stays the yes/no every reader uses: true only for 'out'.
const PEAKS = ['out', 'tips_in_cloud', 'hidden', 'cannot_judge'];
const VALLEY = ['GT-DORNANS', 'GT-EGVB', 'GT-GOLF', 'GT-KELLY', 'GT-LOSTCREEK', 'GT-MOOSE', 'GT-BERINGIA'];
const asksPeaks = (cam: any) => VALLEY.includes(cam.code);
const PEAKS_RULE = `peaks: how the mountains in view look to a photographer. Decide in this order:
- cannot_judge: too dark, blank, frozen, or the lens so covered that no sky or mountains can be judged; or the camera is turned away and the high Teton peaks could not be in view even in clear weather (only a ski slope, a nearby ridge, the valley, far ranges or sky). Never call such a picture hidden or out.
- out: the high summits show, against sky or a higher cloud deck. This includes summits standing out above or between clouds, with cloud lying across the slopes below them, clinging to one side, or streaming off them, as long as most of the highest summits in view can be seen to their tips. Small bits of summit showing through gaps in a cloud layer are not enough.
- tips_in_cloud: the range is plainly there (most of its height, its faces and ridges can be read), but the cloud sits on the highest summits so that the tips of most of them, or of the highest one, are cut off, veiled or only glimpsed.
- hidden: the range cannot be seen, or only its foot or lower slopes show under the cloud. From the west (Idaho) side the high peaks stand behind a lower front ridge: when that ridge is clear but the high peaks behind it are in cloud, the answer is hidden.
hills_visible: true when peaks is out, false otherwise.`;
const HILLS_RULE = 'hills_visible: the hills in view can be seen to their tops.';
if (!RULES.includes(HILLS_RULE)) throw new Error('peaks rule: anchor missing');
const withPeaks = (t: string) => t.replace(HILLS_RULE, PEAKS_RULE);
const SCHEMA_PEAKS = { ...SCHEMA, required: ['peaks', ...SCHEMA.required], properties: { peaks: { type: 'string', enum: PEAKS }, ...SCHEMA.properties } };

// Solar altitude in degrees (low-precision almanac formula, ~0.5 deg).
function sunAltitude(lat: number, lng: number, d: Date) {
  const rad = Math.PI / 180;
  const n = d.getTime() / 86400000 - 10957.5; // days since J2000.0
  const L = (280.46 + 0.9856474 * n) % 360, g = ((357.528 + 0.9856003 * n) % 360) * rad;
  const lam = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * rad;
  const eps = (23.439 - 0.0000004 * n) * rad;
  const dec = Math.asin(Math.sin(eps) * Math.sin(lam));
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam));
  const ha = ((280.46061837 + 360.98564736629 * n + lng) % 360) * rad - ra;
  return Math.asin(Math.sin(lat * rad) * Math.sin(dec) + Math.cos(lat * rad) * Math.cos(dec) * Math.cos(ha)) / rad;
}

// Luminance statistics on a 4-pixel grid. RMS contrast and mean horizontal
// gradient drop sharply in fog; the top third is where hills and sky meet.
function hazeMetrics(buf: Uint8Array) {
  const img = jpeg.decode(buf, { useTArray: true, formatAsRGBA: true });
  const { width: w, height: h, data } = img;
  const stats = (y0: number, y1: number) => {
    let n = 0, sum = 0, sum2 = 0, edge = 0;
    for (let y = y0; y < y1; y += 4) {
      let prev = -1;
      for (let x = 0; x < w; x += 4) {
        const i = (y * w + x) * 4;
        const l = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
        n++; sum += l; sum2 += l * l;
        if (prev >= 0) edge += Math.abs(l - prev);
        prev = l;
      }
    }
    const mean = sum / n;
    return { mean, contrast: Math.sqrt(Math.max(0, sum2 / n - mean * mean)), edge: edge / n };
  };
  const full = stats(0, h), top = stats(0, Math.floor(h / 3));
  const r = (x: number) => Math.round(x * 100) / 100;
  return { width: w, height: h, luma_mean: r(full.mean), contrast_full: r(full.contrast),
           contrast_top: r(top.contrast), edge_full: r(full.edge), edge_top: r(top.edge) };
}

async function label(client: Anthropic, cam: any, buf: Uint8Array, cached = LABEL_CACHE) {
  const pk = asksPeaks(cam), words = pk ? withPeaks : (t: string) => t;
  const image = { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: encodeBase64(buf) } };
  const msg: any = await client.beta.messages.create({
    model: MODEL,
    max_tokens: 4000,
    betas: ['server-side-fallback-2026-07-01'],
    fallbacks: 'default',
    output_config: { effort: 'low', format: { type: 'json_schema', schema: pk ? SCHEMA_PEAKS : SCHEMA } },
    ...(cached ? { system: [{ type: 'text', text: words(SYSTEM_CACHED), cache_control: { type: 'ephemeral' } }] } : {}),
    messages: [{
      role: 'user',
      content: cached
        ? [image, { type: 'text', text: `${CAMERA_LINE(cam.name, cam.island ?? '', cam.hint ?? '')} Region: ${cam.region ?? 'unknown'}.` }]
        : [image, { type: 'text', text: words(PROMPT(cam.region ?? '', cam.name, cam.island ?? '', cam.hint ?? '')) }],
    }],
  } as any);
  if (msg.stop_reason === 'refusal') throw new Error(`refused: ${msg.stop_details?.category ?? ''}`);
  const text = msg.content.find((b: any) => b.type === 'text')?.text;
  if (!text) throw new Error(`no text (${msg.stop_reason})`);
  return { lab: JSON.parse(text), model: msg.model as string, usage: msg.usage };
}

// Candidate URLs for a templated image_url, newest first, with the local
// time each one names (YYYY-MM-DD HH:MM).
function templateCandidates(url: string, tz: string, now: Date): { url: string; time: string }[] {
  const fmt = new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  const step = TEMPLATE_STEP_MIN * 60_000;
  const out: { url: string; time: string }[] = [];
  for (let k = 0; k <= 60 / TEMPLATE_STEP_MIN; k++) {
    const t = new Date(Math.floor(now.getTime() / step) * step - k * step);
    const p: Record<string, string> = {};
    for (const x of fmt.formatToParts(t)) p[x.type] = x.value;
    out.push({
      url: url.replace('{YYYY}', p.year).replace('{MM}', p.month).replace('{DD}', p.day).replace('{HHmm}', p.hour + p.minute),
      time: `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`,
    });
  }
  return out;
}

// The camera's own time from the source (v16, Phil 3 Nov 2026: "make sure live is actually live"):
// the server's Last-Modified, and the version tag (ETag), kept with each frame.
type Src = { sourceTime: string | null; etag: string | null };
const srcOf = (r: Response): Src => {
  const lm = r.headers.get('last-modified'), t = lm ? Date.parse(lm) : NaN;
  return { sourceTime: Number.isFinite(t) ? new Date(t).toISOString() : null, etag: r.headers.get('etag') };
};
// A capture time in an image address (Roundshot: .../2026-10-23-11-50-00_quarter.jpg, camera-local).
const timeInUrl = (u: string | null) => {
  const m = u?.match(/(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-\d{2}_[a-z]+\.jpg/);
  return m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]}` : null;
};

async function fetchImage(cam: any, now: Date): Promise<{ buf: Uint8Array; time: string | null } & Src> {
  const headers = { 'User-Agent': 'travel_slave webcam archive (permission: see webcam_cameras.permission_note)' };
  if (!cam.image_url.includes('{')) {
    const sep = cam.image_url.includes('?') ? '&' : '?';
    const r = await fetch(`${cam.image_url}${sep}t=${Date.now()}`, { headers, signal: AbortSignal.timeout(FETCH_TIMEOUT_MS) });
    if (!r.ok) throw new Error(`image ${r.status}`);
    let buf = new Uint8Array(await r.arrayBuffer());
    let src = srcOf(r);
    // fetch follows a real redirect itself: its target's name carries the time (Roundshot).
    let time: string | null = timeInUrl(r.url);
    // Roundshot's .../cams/<id>/<size> answers 200 with an empty body and the
    // newest picture in Location (no redirect status), so follow it by hand.
    // Its file name carries the camera-local time (..._2026-10-23-11-50-00_quarter.jpg).
    const loc = r.headers.get('location');
    if (buf.length === 0 && loc) {
      const r2 = await fetch(new URL(loc, cam.image_url).toString(), { headers, signal: AbortSignal.timeout(FETCH_TIMEOUT_MS) });
      if (!r2.ok) throw new Error(`image ${r2.status} (location)`);
      buf = new Uint8Array(await r2.arrayBuffer());
      src = srcOf(r2);
      time = timeInUrl(loc) ?? timeInUrl(r2.url) ?? time;
    }
    if (buf.length === 0) throw new Error('empty image');
    return { buf, time, ...src };
  }
  let last = 'no candidate';
  for (const c of templateCandidates(cam.image_url, cam.tz ?? 'UTC', now)) {
    const r = await fetch(c.url, { headers, signal: AbortSignal.timeout(FETCH_TIMEOUT_MS) });
    if (r.ok) return { buf: new Uint8Array(await r.arrayBuffer()), time: c.time, ...srcOf(r) };
    await r.body?.cancel();
    last = `image ${r.status}`;
  }
  throw new Error(last);
}

const labelColumns = (lab: any, model: string | null, err: string | null) => ({
  label: LABELS.includes(lab?.label) ? lab.label : null,
  ...(PEAKS.includes(lab?.peaks) ? { peaks: lab.peaks } : {}),
  hills_visible: PEAKS.includes(lab?.peaks) ? (lab.peaks === 'cannot_judge' ? null : lab.peaks === 'out')
    : typeof lab?.hills_visible === 'boolean' ? lab.hills_visible : null,
  cloud_on_hills: CLOUD.includes(lab?.cloud_on_hills) ? lab.cloud_on_hills : null,
  sea_visible: typeof lab?.sea_visible === 'boolean' ? lab.sea_visible : null,
  rain_or_wet_lens: typeof lab?.rain_or_wet_lens === 'boolean' ? lab.rain_or_wet_lens : null,
  sun_on_land: typeof lab?.sun_on_land === 'boolean' ? lab.sun_on_land : null,
  band_below_tops: typeof lab?.band_below_tops === 'boolean' ? lab.band_below_tops : null,
  label_confidence: typeof lab?.confidence === 'number' ? lab.confidence : null,
  label_note: typeof lab?.note === 'string' ? lab.note.slice(0, 500) : null,
  camera_time_text: typeof lab?.camera_time === 'string' && lab.camera_time.trim() ? lab.camera_time.trim().slice(0, 40) : null,
  label_model: lab ? model : null,
  label_error: err,
});

const sha256Hex = async (b: Uint8Array) => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b as BufferSource)))
  .map(x => x.toString(16).padStart(2, '0')).join('');
const lumaOf = (b: Uint8Array) => { try { return hazeMetrics(b).luma_mean; } catch { return null; } };

// v25: one camera's healing step after its capture (or its failed fetch). Returns what happened, or null
// when the camera is fine and nothing was written.
async function healStep(sb: any, cam: any, fetchFailed: boolean, alt: number | null, deadline: number, force?: Reason | null, dry = false) {
  const now = new Date();
  let st = { ...(cam.heal_state ?? {}) };
  const daylight = alt != null && alt > HEAL.DAY_SUN;
  if (fetchFailed && !daylight && !force) return null;
  if (fetchFailed) st.fails = (st.fails ?? 0) + 1;
  const { data: frames } = await sb.from('webcam_frames')
    .select('captured_at,sun_altitude,stale,label,luma_mean,image_sha256').eq('camera_code', cam.code)
    .gte('captured_at', new Date(now.getTime() - 4 * 86400_000).toISOString())
    .order('captured_at', { ascending: false }).limit(24);
  const recent = (frames ?? []) as Frame[];
  if (!fetchFailed && st.fails) st.fails = 0;
  const reason = force ?? healReason(recent, st);
  const save = async (patch: any) => {
    if (dry) return;
    const { error } = await sb.from('webcam_cameras').update(patch).eq('code', cam.code);
    if (error) throw error;
    cam.heal_state = patch.heal_state ?? cam.heal_state;
    if (patch.image_url) cam.image_url = patch.image_url;
    if (patch.alt_urls) cam.alt_urls = patch.alt_urls;
  };
  if (!reason) {
    // fine: tidy a leftover 'down' / fail count, else write nothing
    const changed = (cam.heal_state?.status && cam.heal_state.status !== 'ok') || (cam.heal_state?.fails ?? 0) !== (st.fails ?? 0);
    if (changed) { await save({ heal_state: { ...st, status: 'ok', fails: st.fails ?? 0 } }); return { status: 'ok', recovered: true }; }
    return null;
  }
  if (!force && !shouldTry(st, now)) {
    if ((cam.heal_state?.fails ?? 0) !== (st.fails ?? 0)) await save({ heal_state: st });
    return { reason, waiting: st.status ?? 'healing' };
  }
  const day = recent.filter(f => (f.sun_altitude ?? -90) > HEAL.DAY_SUN).slice(0, HEAL.N);
  const since = new Date(now.getTime() - 90 * 86400_000).toISOString();
  const r = await healCamera({ ...cam, heal_state: st }, day.length ? day : recent.slice(0, HEAL.N), reason, {
    fetch, now: () => new Date(), sha256: sha256Hex, luma: lumaOf, deadline,
    seenBefore: async (sha: string) => {
      const { data } = await sb.from('webcam_frames').select('id').eq('camera_code', cam.code).eq('image_sha256', sha)
        .gte('captured_at', since).limit(1);
      return (data?.length ?? 0) > 0;
    },
  });
  if (r.switched) await save({ image_url: r.image_url, alt_urls: r.alt_urls, heal_state: r.state });
  else await save({ heal_state: r.state });
  if (r.log && !dry) await sb.from('app_logs').insert({ level: r.log.level, message: r.log.message, data: r.log.data });
  return { reason, switched: r.switched, to: r.switched ? r.image_url : null, status: r.state.status, tried: r.tried, dry };
}

async function healOne(code: string, reason: Reason | null, dry: boolean) {
  const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const { data: cam } = await sb.from('webcam_cameras').select('*').eq('code', code).maybeSingle();
  if (!cam) return { ok: false, error: 'no such camera' };
  // A forced reason skips the stuck test, so it may switch only a non-voting camera (tests); a voting one gets dry.
  if (reason && !dry && cam.votes !== false) return { ok: false, error: 'forced healing only on non-voting cameras (or dry)' };
  const alt = cam.lat != null ? sunAltitude(cam.lat, cam.lng, new Date()) : null;
  const before = cam.image_url;
  const r = await healStep(sb, cam, false, alt, Date.now() + 90_000, reason, dry);
  return { ok: true, code, before, after: cam.image_url, result: r ?? { status: 'fine, nothing to do' } };
}

Deno.serve(async (req) => {
  const json = (b: any, status = 200) =>
    new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
  try {
    const body = await req.json().catch(() => ({}));
    // Shards (v21, 7 Nov 2026): 44 cameras in one request ran past the edge CPU limit (each picture
    // is decoded for the haze metrics), so the hourly run died partway and the cameras added on
    // 6 Nov were almost never saved. A plain call (cron, planner_t_now) now sends the cameras out
    // in SHARDS requests of its own (camera i of the list sorted by code goes to shard i % SHARDS)
    // and returns their results; the backfill and the prune run in shard 0 only.
    // {compare: n, offset?} (v23): re-read the n newest labelled daylight pictures twice, the old way
    // and the cached way, and report how often each matches the stored label (the old-way rerun is
    // the baseline: the same model asked twice does not always answer the same). Writes no labels.
    if (body.compare) {
      const sb = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
      const key = Deno.env.get('ANTHROPIC_API_KEY');
      if (!key) return json({ ok: false, error: 'no ANTHROPIC_API_KEY' });
      const cl = new Anthropic({ apiKey: key });
      const { data: frames } = await sb.from('webcam_frames')
        .select('id,camera_code,storage_path,captured_at,label,hills_visible,cloud_on_hills')
        .like('label_model', 'claude%').not('hills_visible', 'is', null).not('storage_path', 'is', null).eq('stale', false)
        .order('captured_at', { ascending: false }).range(Number(body.offset ?? 0), Number(body.offset ?? 0) + Math.min(Number(body.compare), 12) - 1);
      const { data: camsAll } = await sb.from('webcam_cameras').select('*');
      const out: any[] = [];
      for (const f of frames ?? []) {
        const cam = (camsAll ?? []).find((c: any) => c.code === f.camera_code);
        const { data: blob } = await sb.storage.from(BUCKET).download(f.storage_path);
        if (!cam || !blob) continue;
        const buf = new Uint8Array(await blob.arrayBuffer());
        const row: any = { camera: f.camera_code, at: f.captured_at, stored: [f.label, f.hills_visible] };
        for (const [k, c] of [['old', false], ['cached', true]] as const) {
          try {
            const r = await label(cl, cam, buf, c);
            const u = r.usage ?? {};
            const cost = costUsd(r.model ?? MODEL, u.input_tokens ?? 0, u.output_tokens ?? 0, u.cache_creation_input_tokens ?? 0, u.cache_read_input_tokens ?? 0);
            await sb.from('claude_usage').insert({ fn: 'webcam-archive', purpose: 'label_compare_cache_' + k, model: r.model,
              input_tokens: u.input_tokens ?? 0, output_tokens: u.output_tokens ?? 0,
              cache_write_tokens: u.cache_creation_input_tokens ?? 0, cache_read_tokens: u.cache_read_input_tokens ?? 0,
              cost_usd: Math.round(cost * 1e5) / 1e5 });
            row[k] = [r.lab?.label, r.lab?.hills_visible, u.input_tokens, u.cache_creation_input_tokens ?? 0, u.cache_read_input_tokens ?? 0];
          } catch (e) { row[k] = String(e).slice(0, 200); }
        }
        out.push(row);
      }
      const agree = (k: string) => out.filter(r => Array.isArray(r[k]) && r[k][1] === r.stored[1]).length;
      return json({ ok: true, n: out.length, hills_agree_old: agree('old'), hills_agree_cached: agree('cached'), rows: out });
    }
    if (body.heal) return json(await healOne(String(body.heal), body.reason ?? null, body.dry === true));
    if (body.shard == null && !body.backfill && !body.only) {
      const url = `${Deno.env.get('SUPABASE_URL')}/functions/v1/webcam-archive`;
      // One after another (v22): run at once, the shards shared one worker's memory and the Teton
      // ones (the 4K Kelly picture, Claude labels) died with WORKER_RESOURCE_LIMIT on 7 Nov.
      const parts: any[] = [];
      for (let i = 0; i < SHARDS; i++) {
        parts.push(await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' },
                                      body: JSON.stringify({ ...body, shard: i, shards: SHARDS }) })
          .then(r => r.json()).catch(e => ({ ok: false, shard: i, error: String(e) })));
      }
      return json({ ok: parts.every((x: any) => x.ok), shards: parts });
    }
    const shards = Number(body.shards ?? 1), shard = Number(body.shard ?? 0), lead = shard === 0 && !body.only;
    const supabase = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
    const apiKey = Deno.env.get('CLAUDE_LABELS') === 'false' ? undefined : Deno.env.get('ANTHROPIC_API_KEY');
    const claude = apiKey ? new Anthropic({ apiKey }) : null;

    // Calls left today under the cap.
    const dayStart = new Date(); dayStart.setUTCHours(0, 0, 0, 0);
    const { count: usedToday } = await supabase.from('webcam_frames').select('id', { count: 'exact', head: true })
      .like('label_model', 'claude%').gte('captured_at', dayStart.toISOString());
    let budget = Math.max(0, DAILY_CAP - (usedToday ?? 0));
    const { data: spentMonth } = await supabase.rpc('claude_spend_month');
    let spent = Number(spentMonth ?? 0);
    const tokens = { input: 0, output: 0 };
    const tryLabel = async (cam: any, buf: Uint8Array) => {
      // v18 (Phil, 6 Nov 2026): a camera can be saved without being read (webcam_cameras.label_paused;
      // the Faroes cameras Nov-Mar, when only the off-season practice trip uses them).
      if (cam.label_paused) return { lab: null, model: null, err: 'labels paused for this camera' };
      if (!claude || budget <= 0) return { lab: null, model: null, err: claude ? 'daily cap reached' : null };
      if (spent >= MONTHLY_CAP_USD) return { lab: null, model: null, err: 'monthly spend cap reached' };
      budget--;
      try {
        const r = await label(claude, cam, buf);
        const inTok = r.usage?.input_tokens ?? 0, outTok = r.usage?.output_tokens ?? 0;
        const cw = r.usage?.cache_creation_input_tokens ?? 0, cr = r.usage?.cache_read_input_tokens ?? 0;
        tokens.input += inTok; tokens.output += outTok;
        const cost = costUsd(r.model ?? MODEL, inTok, outTok, cw, cr);
        spent += cost;
        await supabase.from('claude_usage').insert({ fn: 'webcam-archive', purpose: 'webcam_label', model: r.model,
          input_tokens: inTok, output_tokens: outTok, cache_write_tokens: cw, cache_read_tokens: cr,
          cost_usd: Math.round(cost * 1e5) / 1e5 });
        return { lab: r.lab, model: r.model, err: null };
      } catch (e) { return { lab: null, model: null, err: String(e).slice(0, 300) }; }
    };

    const { data: buckets } = await supabase.storage.listBuckets();
    if (!buckets?.some(b => b.name === BUCKET)) await supabase.storage.createBucket(BUCKET, { public: false });

    // Captures are stamped to the hour so re-runs in the same hour are no-ops.
    const now = new Date();
    const slot = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate(), now.getUTCHours()));
    const { data: cams, error: cErr } = await supabase.from('webcam_cameras').select('*').eq('active', true);
    if (cErr) throw cErr;

    const { data: paidRaw } = await supabase.rpc('webcam_paid_slots');
    const paid = new Set<string>(((paidRaw as any[]) ?? []).map((t: any) => new Date(t).toISOString()));
    const readHere = (cam: any, at: Date) => cam.label_by !== 'session' || paid.has(at.toISOString());
    const keepFileTime = (cols: any) => { if (cols.camera_time_text == null) delete cols.camera_time_text; return cols; };

    const results: any[] = [];
    const mine = [...(cams ?? [])].sort((a: any, b: any) => String(a.code).localeCompare(String(b.code)))
      .filter((_: any, i: number) => i % shards === shard).filter((c: any) => !body.only || c.code === body.only);
    let healMs = 0;
    // v25: heal a stuck camera; never throws, never runs past the shard's 90 s healing budget.
    const healCheck = async (cam: any, fetchFailed: boolean, alt: number | null) => {
      if (healMs > 90_000) return null;
      const t0 = Date.now();
      try { return await healStep(supabase, cam, fetchFailed, alt, t0 + 60_000); }
      catch (e) { return { heal_error: String((e as any)?.message ?? e).slice(0, 200) }; }
      finally { healMs += Date.now() - t0; }
    };
    for (const cam of body.backfill ? [] : mine) {
      const res: any = { camera: cam.code };
      try {
        // Night is judged at the moment of the fetch, not the hour's start (29 Nov 2026: the 7:37 AM Jackson run counted
        // as 7:00, sun below -6, so every Teton camera was skipped and the first reading of the day came at 8:37).
        const alt = cam.lat != null ? sunAltitude(cam.lat, cam.lng, now) : null;
        if (alt != null && alt < NIGHT_ALT && body.force !== true) { res.skipped = 'night'; results.push(res); continue; }
        const { data: existing } = await supabase.from('webcam_frames').select('id')
          .eq('camera_code', cam.code).eq('captured_at', slot.toISOString()).maybeSingle();
        if (existing && body.force !== true) { res.skipped = 'already captured this hour'; results.push(res); continue; }

        const { buf, time: fileTime, sourceTime, etag } = await fetchImage(cam, now);
        const fetchedAt = new Date().toISOString();
        const sha = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', buf)))
          .map(b => b.toString(16).padStart(2, '0')).join('');
        // A frozen camera serves the same picture again: keep it, but don't pay to label it.
        const { data: same } = await supabase.from('webcam_frames').select('id')
          .eq('camera_code', cam.code).eq('image_sha256', sha).lt('captured_at', slot.toISOString())
          .gt('captured_at', new Date(slot.getTime() - 12 * 3600_000).toISOString()).limit(1);
        // 8 Dec 2026 (backlog #44): also the camera's previous saved picture, whatever its age. Night slots are skipped,
        // so a camera frozen overnight was paid for and read again on its first morning picture (same rule in the
        // webcam_frame_stale trigger).
        const { data: prev } = await supabase.from('webcam_frames').select('image_sha256')
          .eq('camera_code', cam.code).lt('captured_at', slot.toISOString()).order('captured_at', { ascending: false }).limit(1);
        const repeat = (same?.length ?? 0) > 0 || prev?.[0]?.image_sha256 === sha;

        const path = `${cam.code}/${slot.toISOString().slice(0, 13)}.jpg`;
        const { error: upErr } = await supabase.storage.from(BUCKET)
          .upload(path, buf, { contentType: 'image/jpeg', upsert: true });
        if (upErr) throw upErr;

        let metrics: any = {};
        try { metrics = hazeMetrics(buf); } catch (e) { res.metrics_error = String(e).slice(0, 200); }
        const l = repeat ? { lab: null, model: null, err: 'repeat image, not labelled' }
          : !readHere(cam, slot) ? { lab: null, model: null, err: 'read tonight' } : await tryLabel(cam, buf);

        const row = {
          camera_code: cam.code, captured_at: slot.toISOString(), storage_path: path, bytes: buf.length,
          keep: !repeat || slot.getUTCHours() === keepHourUtc(cam.lng), sun_altitude: alt, ...metrics,
          image_sha256: sha, fetched_at: fetchedAt, source_time: sourceTime, source_etag: etag ? etag.slice(0, 200) : null,
          ...labelColumns(l.lab, l.model, l.err),
          // A file named by its time is a better clock than reading the image.
          ...(fileTime ? { camera_time_text: fileTime } : {}),
        };
        const { error: insErr } = await supabase.from('webcam_frames')
          .upsert(row, { onConflict: 'camera_code,captured_at' });
        if (insErr) throw insErr;
        Object.assign(res, { bytes: buf.length, label: row.label, cloud_on_hills: row.cloud_on_hills,
                             sun_on_land: row.sun_on_land, camera_time: row.camera_time_text, source_time: sourceTime, repeat, label_error: l.err });
        const h = await healCheck(cam, false, alt);
        if (h) res.heal = h;
      } catch (e: any) {
        res.error = String(e?.message ?? e).slice(0, 300);
        const alt = cam.lat != null ? sunAltitude(cam.lat, cam.lng, now) : null;
        if (!res.skipped) { const h = await healCheck(cam, true, alt); if (h) res.heal = h; }
      }
      results.push(res);
    }

    // v24: the hours the planner needs now (paid slots), for this shard's session cameras whose
    // picture was taken before the need came up (Re-plan now after :37).
    const mySession = mine.filter((c: any) => c.label_by === 'session' && !c.label_paused).map((c: any) => c.code);
    if (claude && !body.backfill && paid.size && mySession.length) {
      const { data: due } = await supabase.from('webcam_frames')
        .select('id,camera_code,storage_path,captured_at').in('camera_code', mySession)
        .in('captured_at', [...paid]).is('label', null).is('label_model', null)
        .not('storage_path', 'is', null).eq('stale', false);
      for (const f of due ?? []) {
        const cam = mine.find((c: any) => c.code === f.camera_code);
        const { data: blob } = await supabase.storage.from(BUCKET).download(f.storage_path);
        if (!cam || !blob) continue;
        const l = await tryLabel(cam, new Uint8Array(await blob.arrayBuffer()));
        await supabase.from('webcam_frames').update(keepFileTime(labelColumns(l.lab, l.model, l.err))).eq('id', f.id);
        results.push({ camera: f.camera_code, captured_at: f.captured_at, read_now: !l.err, label_error: l.err });
      }
    }

    // Label stored daylight frames that have none yet (key added late, cap,
    // errors), newest first, while their image is still in storage. v24: never paused cameras;
    // session cameras only on an explicit backfill (the 06:00 UTC backup).
    let backfilled = 0;
    if (claude && lead) {
      const codes = (cams ?? []).filter((c: any) => !c.label_paused && (body.backfill || c.label_by !== 'session')).map((c: any) => c.code);
      const { data: pending, error: pErr } = await supabase.from('webcam_frames')
        .select('id,camera_code,storage_path,captured_at').is('label', null).not('storage_path', 'is', null)
        .in('camera_code', codes.length ? codes : ['-'])
        .eq('stale', false).gte('sun_altitude', NIGHT_ALT).neq('captured_at', slot.toISOString())
        .order('captured_at', { ascending: false }).limit(Math.min(Number(body.backfill ?? 4), 40));
      if (pErr) results.push({ backfill_error: pErr.message });
      results.push({ backfill_candidates: pending?.length ?? null });
      for (const f of pending ?? []) {
        const cam = (cams ?? []).find((c: any) => c.code === f.camera_code);
        const { data: blob, error: dErr } = await supabase.storage.from(BUCKET).download(f.storage_path);
        if (!cam || !blob) { results.push({ camera: f.camera_code, skipped: dErr?.message ?? 'camera not active' }); continue; }
        const l = await tryLabel(cam, new Uint8Array(await blob.arrayBuffer()));
        await supabase.from('webcam_frames').update(keepFileTime(labelColumns(l.lab, l.model, l.err))).eq('id', f.id);
        if (l.err) break; // the same failure would repeat for the rest
        backfilled++;
        results.push({ camera: f.camera_code, captured_at: f.captured_at, ...l.lab });
      }
    }

    // Prune full images past KEEP_DAYS unless kept; labels and metrics stay.
    const cutoff = new Date(Date.now() - KEEP_DAYS * 86400000).toISOString();
    const { data: old } = !lead ? { data: [] as any[] } : await supabase.from('webcam_frames').select('id,storage_path')
      .eq('keep', false).lt('captured_at', cutoff).not('storage_path', 'is', null).limit(500);
    let pruned = 0;
    if (old?.length) {
      const { error: rmErr } = await supabase.storage.from(BUCKET).remove(old.map(o => o.storage_path));
      if (!rmErr) {
        await supabase.from('webcam_frames').update({ storage_path: null }).in('id', old.map(o => o.id));
        pruned = old.length;
      }
    }

    return json({ ok: true, slot: slot.toISOString(), model: claude ? MODEL : null, tokens,
                  spent_month_usd: Math.round(spent * 100) / 100, backfilled, pruned, results });
  } catch (e: any) {
    return json({ ok: false, error: String(e?.message ?? e) }, 500);
  }
});
