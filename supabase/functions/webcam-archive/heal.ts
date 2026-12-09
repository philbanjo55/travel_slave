// Self-healing camera addresses (v25, Phil 16 Dec 2026: "i want it to jus self heal").
// Pure logic, no database: index.ts reads the frames, calls these, and writes the result.
// Tests: tools/webcam_heal/heal_test.ts (fake fetches), tools/webcam_heal/replay.ts (real history).

export const HEAL = {
  N: 3,                       // last N daylight pictures
  DAY_SUN: 0,                 // daylight = sun above this (deg)
  DARK_SUN: 5,                // a near-black picture only counts as broken with the sun above this
  DARK_LUMA: 25,              // mean brightness (0-255) under this = near-black
  FAILS: 3,                   // daylight fetch errors in a row
  RETRY_MS: 3 * 3600_000,     // after a try where nothing worked, wait this long
  MIN_GAP_MS: 50 * 60_000,    // never try twice in the same hour
  FETCH_MS: 15_000,
  FRESH_MS: 45 * 60_000,      // a candidate with a Last-Modified older than this is rejected
  MIN_BYTES: 5_000,           // YouTube's grey 'no picture' placeholder is ~1 KB
  MAX_ALTS: 5,
};

export type Frame = {
  captured_at: string; sun_altitude: number | null; stale: boolean | null;
  label: string | null; luma_mean: number | null; image_sha256: string | null;
};
export type HealState = {
  status?: 'ok' | 'healing' | 'down'; last_try?: string; tries?: number; last_switch?: string;
  from?: string; to?: string; reason?: string; fails?: number; last_warn?: string; tried?: any[];
};
export type Reason = 'stuck' | 'dark' | 'error';

const isDark = (f: Frame) => f.label === 'dark' || (f.luma_mean != null && f.luma_mean < HEAL.DARK_LUMA);

// Why a camera needs healing, from its newest frames (newest first), or null when it is fine.
// Only frames taken after the last switch count: a camera just moved to a new address is judged on the new one.
export function healReason(frames: Frame[], state?: HealState | null): Reason | null {
  const since = state?.last_switch ? Date.parse(state.last_switch) : NaN;
  const fresh = Number.isFinite(since) ? frames.filter(f => Date.parse(f.captured_at) > since) : frames;
  const day = fresh.filter(f => (f.sun_altitude ?? -90) > HEAL.DAY_SUN).slice(0, HEAL.N);
  if (day.length === HEAL.N && day.every(f => f.stale === true)) return 'stuck';
  const bright = fresh.filter(f => (f.sun_altitude ?? -90) > HEAL.DARK_SUN).slice(0, HEAL.N);
  if (bright.length === HEAL.N && bright.every(isDark)) return 'dark';
  if ((state?.fails ?? 0) >= HEAL.FAILS) return 'error';
  return null;
}

// Whether to try now: never twice within the hour, and only every 3 h once a try found nothing.
export function shouldTry(state: HealState | null | undefined, now: Date): boolean {
  const last = state?.last_try ? Date.parse(state.last_try) : NaN;
  if (!Number.isFinite(last)) return true;
  const gap = now.getTime() - last;
  return gap >= (state?.status === 'down' ? HEAL.RETRY_MS : HEAL.MIN_GAP_MS);
}

const ytThumb = (id: string) => `https://i.ytimg.com/vi/${id}/maxresdefault_live.jpg`;

// The still addresses an owner page names now, best first: its og:image (a YouTube live thumbnail, or a SeeJH
// thumb, which has a timed still of the same name), then the YouTube id the page repeats 3+ times (SeeJH pages
// repeat their own stream's id; ids named once or twice are other cameras in the page's side list).
export function discoverFrom(html: string): string[] {
  const out: string[] = [];
  const og = html.match(/property=["']og:image["']\s+content=["']([^"']+)/i)?.[1]
    ?? html.match(/content=["']([^"']+)["']\s+property=["']og:image["']/i)?.[1];
  if (og) {
    const yt = og.match(/ytimg\.com\/vi(?:_webp)?\/([A-Za-z0-9_-]{11})\//);
    const sj = og.match(/cams\.seejh\.ai\/(?:thumb|still)\/([A-Za-z0-9_-]+)\.jpg/);
    if (yt) out.push(ytThumb(yt[1]));
    else if (sj) out.push(`https://cams.seejh.ai/still/${sj[1]}.jpg`);
  }
  const counts = new Map<string, number>();
  for (const m of html.matchAll(/(?:youtube(?:-nocookie)?\.com\/(?:embed|live)\/|ytimg\.com\/vi\/|[?&]v=|youtu\.be\/)([A-Za-z0-9_-]{11})/g)) {
    counts.set(m[1], (counts.get(m[1]) ?? 0) + 1);
  }
  const best = [...counts.entries()].sort((a, b) => b[1] - a[1])[0];
  if (best && best[1] >= 3 && !out.includes(ytThumb(best[0]))) out.push(ytThumb(best[0]));
  return out;
}

const bare = (u: string) => u.replace(/[?&]t=\d+$/, '');
const isImage = (b: Uint8Array) =>
  (b[0] === 0xff && b[1] === 0xd8) || (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47);

export type Deps = {
  fetch: typeof fetch;
  now: () => Date;
  sha256: (b: Uint8Array) => Promise<string>;
  seenBefore: (sha: string) => Promise<boolean>; // the camera saved this exact picture before (90 days: an old frozen
                                                 // YouTube still sends no Last-Modified, so its picture is the only tell)
  luma?: (b: Uint8Array) => number | null;       // mean brightness, for the 'dark' case
  deadline?: number;                              // ms epoch: stop trying candidates after this
};

const UA = { 'User-Agent': 'travel_slave webcam archive (permission: see webcam_cameras.permission_note)' };

export async function checkCandidate(url: string, d: Deps, avoid: Set<string>, needLight: boolean) {
  const sep = url.includes('?') ? '&' : '?';
  let r: Response;
  try {
    r = await d.fetch(`${url}${sep}t=${d.now().getTime()}`, { headers: UA, signal: AbortSignal.timeout(HEAL.FETCH_MS) });
  } catch (e) { return { ok: false, why: `fetch ${String((e as any)?.name ?? e).slice(0, 60)}` }; }
  if (!r.ok) { await r.body?.cancel().catch(() => {}); return { ok: false, why: `http ${r.status}` }; }
  const ct = r.headers.get('content-type') ?? '';
  const buf = new Uint8Array(await r.arrayBuffer());
  if ((ct && !ct.startsWith('image/')) || buf.length < HEAL.MIN_BYTES || !isImage(buf)) return { ok: false, why: 'not an image' };
  const sha = await d.sha256(buf);
  if (avoid.has(sha) || await d.seenBefore(sha)) return { ok: false, why: 'same picture as before' };
  const lm = Date.parse(r.headers.get('last-modified') ?? '');
  if (Number.isFinite(lm) && d.now().getTime() - lm > HEAL.FRESH_MS) return { ok: false, why: 'picture too old' };
  if (needLight && d.luma) {
    const l = d.luma(buf);
    if (l != null && l < HEAL.DARK_LUMA) return { ok: false, why: 'still near-black' };
  }
  return { ok: true, why: 'ok', sha };
}

export type HealResult = {
  switched: boolean; image_url: string; alt_urls: string[] | null; state: HealState;
  tried: { url: string; why: string }[]; log: { level: 'info' | 'warning'; message: string; data: any } | null;
};

// One healing try for a stuck camera: the owner page's current address first, then each fallback.
export async function healCamera(cam: { code: string; image_url: string; alt_urls?: string[] | null; discover_url?: string | null;
                                        heal_state?: HealState | null },
                                 recent: Frame[], reason: Reason, d: Deps): Promise<HealResult> {
  const now = d.now(), iso = now.toISOString();
  const st: HealState = { ...(cam.heal_state ?? {}) };
  const avoid = new Set(recent.map(f => f.image_sha256).filter(Boolean) as string[]);
  // A camera that went black in daylight must not be 'healed' onto another black picture.
  const needLight = reason === 'dark' || recent.some(f => (f.sun_altitude ?? -90) > HEAL.DARK_SUN && isDark(f));
  const tried: { url: string; why: string }[] = [];
  const cands: string[] = [];
  if (cam.discover_url) {
    try {
      const r = await d.fetch(cam.discover_url, { headers: UA, signal: AbortSignal.timeout(HEAL.FETCH_MS) });
      const html = r.ok ? (await r.text()).slice(0, 600_000) : '';
      if (!r.ok) { await r.body?.cancel().catch(() => {}); tried.push({ url: cam.discover_url, why: `page http ${r.status}` }); }
      const found = html ? discoverFrom(html) : [];
      if (found.length) cands.push(...found); else if (r.ok) tried.push({ url: cam.discover_url, why: 'page names no stream' });
    } catch (e) { tried.push({ url: cam.discover_url, why: `page ${String((e as any)?.name ?? e).slice(0, 60)}` }); }
  }
  for (const a of cam.alt_urls ?? []) cands.push(a);
  const seen = new Set<string>([bare(cam.image_url)]);
  for (const c of cands) {
    if (seen.has(bare(c))) continue;
    seen.add(bare(c));
    if (d.deadline && Date.now() > d.deadline) { tried.push({ url: c, why: 'out of time this run' }); continue; }
    const res = await checkCandidate(c, d, avoid, needLight);
    tried.push({ url: c, why: res.why });
    if (res.ok) {
      const alts = [cam.image_url, ...(cam.alt_urls ?? []).filter(u => bare(u) !== bare(c) && bare(u) !== bare(cam.image_url))]
        .slice(0, HEAL.MAX_ALTS);
      const state: HealState = { status: 'ok', last_try: iso, tries: 0, last_switch: iso, from: cam.image_url, to: c,
                                 reason, fails: 0, last_warn: st.last_warn, tried };
      return { switched: true, image_url: c, alt_urls: alts, state, tried,
               log: { level: 'info', message: 'camera healed', data: { code: cam.code, old: cam.image_url, new: c, reason, tried } } };
    }
  }
  const today = iso.slice(0, 10);
  const warn = (st.last_warn ?? '').slice(0, 10) !== today;
  const state: HealState = { ...st, status: 'down', last_try: iso, tries: (st.tries ?? 0) + 1, reason, tried,
                             last_warn: warn ? iso : st.last_warn };
  return { switched: false, image_url: cam.image_url, alt_urls: cam.alt_urls ?? null, state, tried,
           log: warn ? { level: 'warning', message: 'camera stuck, no working address',
                         data: { code: cam.code, url: cam.image_url, reason, tried } } : null };
}
