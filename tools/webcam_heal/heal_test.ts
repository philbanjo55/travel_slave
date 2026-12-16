// Unit tests for webcam-archive's self-healing (heal.ts), with fake fetches. Nothing touches the network.
// Run: deno test -A --no-lock tools/webcam_heal/heal_test.ts
import { assert, assertEquals } from 'jsr:@std/assert@1';
import {
  discoverFrom, type Deps, type Frame, HEAL, healCamera, healReason, type HealState, shouldTry,
} from '../../supabase/functions/webcam-archive/heal.ts';

const NOW = new Date('2026-12-15T20:30:00Z');
const hex = async (b: Uint8Array) =>
  Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b as BufferSource))).map(x => x.toString(16).padStart(2, '0')).join('');
const jpeg = (fill: number, n = 8000) => { const b = new Uint8Array(n).fill(fill); b[0] = 0xff; b[1] = 0xd8; return b; };

const FROZEN = jpeg(1), NEW_YT = jpeg(2), ALT = jpeg(3), BLACK = jpeg(4);
const FROZEN_SHA = await hex(FROZEN);

type Page = { body: Uint8Array | string; status?: number; type?: string; lastModified?: Date };
function fakeFetch(pages: Record<string, Page | 'timeout'>, log: string[]): typeof fetch {
  return (async (input: string | URL | Request) => {
    const url = String(input).replace(/[?&]t=\d+$/, '');
    log.push(url);
    const p = pages[url];
    if (p === 'timeout') throw new DOMException('The signal has been aborted', 'TimeoutError');
    if (!p) return new Response('not found', { status: 404 });
    const h = new Headers({ 'content-type': p.type ?? (typeof p.body === 'string' ? 'text/html' : 'image/jpeg') });
    if (p.lastModified) h.set('last-modified', p.lastModified.toUTCString());
    return new Response(p.body as BodyInit, { status: p.status ?? 200, headers: h });
  }) as typeof fetch;
}
const deps = (f: typeof fetch, seen: string[] = [], luma?: (b: Uint8Array) => number | null): Deps => ({
  fetch: f, now: () => NOW, sha256: hex, seenBefore: async s => seen.includes(s), luma,
});

// Newest first, one an hour back from NOW.
function frames(spec: { sun: number; stale?: boolean; luma?: number; label?: string; sha?: string }[]): Frame[] {
  return spec.map((s, i) => ({
    captured_at: new Date(NOW.getTime() - (i + 1) * 3600_000).toISOString(), sun_altitude: s.sun, stale: s.stale ?? false,
    label: s.label ?? null, luma_mean: s.luma ?? 120, image_sha256: s.sha ?? `sha${i}`,
  }));
}
const STUCK = frames([{ sun: 20, stale: true, sha: FROZEN_SHA }, { sun: 22, stale: true, sha: FROZEN_SHA },
                     { sun: 21, stale: true, sha: FROZEN_SHA }, { sun: 15, stale: false }]);

const OLD_YT = 'https://i.ytimg.com/vi/OLDOLDOLD00/maxresdefault_live.jpg';
const NEW_ID = 'NEWNEWNEW11';
const NEW_URL = `https://i.ytimg.com/vi/${NEW_ID}/maxresdefault_live.jpg`;
const PAGE = 'https://seejh.ai/live/test-cam/';
const ALT_URL = 'https://cams.seejh.ai/still/test.jpg';
const pageHtml = (id: string) =>
  `<meta property="og:image" content="https://i.ytimg.com/vi/${id}/maxresdefault_live.jpg" />` +
  `<iframe src="https://www.youtube.com/embed/${id}?autoplay=1"></iframe><a href="https://youtu.be/${id}">x</a>` +
  // the side list: other cameras, named twice each
  `<img src="https://i.ytimg.com/vi/pUQf75fPvzE/hq.jpg"><a href="https://www.youtube.com/embed/pUQf75fPvzE">y</a>`;

Deno.test('stuck -> the owner page names a new YouTube id -> switch to its thumbnail', async () => {
  const log: string[] = [];
  const f = fakeFetch({ [PAGE]: { body: pageHtml(NEW_ID) }, [NEW_URL]: { body: NEW_YT }, [OLD_YT]: { body: FROZEN } }, log);
  const cam = { code: 'T1', image_url: OLD_YT, alt_urls: [ALT_URL], discover_url: PAGE, heal_state: null };
  assertEquals(healReason(STUCK, null), 'stuck');
  const r = await healCamera(cam, STUCK.slice(0, 3), 'stuck', deps(f));
  assert(r.switched);
  assertEquals(r.image_url, NEW_URL);
  assertEquals(r.alt_urls, [OLD_YT, ALT_URL]);
  assertEquals(r.state.status, 'ok');
  assertEquals(r.state.last_switch, NOW.toISOString());
  assertEquals(r.log?.level, 'info');
  assertEquals(r.log?.message, 'camera healed');
  assert(!log.includes(ALT_URL), 'stops at the first good candidate');
});

Deno.test('stuck -> the page has nothing new, the fallback works -> switch to the fallback', async () => {
  const log: string[] = [];
  const f = fakeFetch({ [PAGE]: { body: pageHtml('OLDOLDOLD00') }, [OLD_YT]: { body: FROZEN },
                        [ALT_URL]: { body: ALT, lastModified: new Date(NOW.getTime() - 60_000) } }, log);
  const cam = { code: 'T2', image_url: OLD_YT, alt_urls: [ALT_URL], discover_url: PAGE };
  const r = await healCamera(cam, STUCK.slice(0, 3), 'stuck', deps(f));
  assert(r.switched);
  assertEquals(r.image_url, ALT_URL);
  assertEquals(r.alt_urls, [OLD_YT]);
  assert(!log.includes(OLD_YT), 'the address in use is never a candidate');
});

Deno.test('candidates: the same old picture, a picture seen before, too old, not an image, too small -> all rejected', async () => {
  const urls = ['https://a/same.jpg', 'https://a/seen.jpg', 'https://a/old.jpg', 'https://a/html.jpg', 'https://a/tiny.jpg', 'https://a/dead.jpg'];
  const SEEN = jpeg(9);
  const f = fakeFetch({
    [urls[0]]: { body: FROZEN }, [urls[1]]: { body: SEEN },
    [urls[2]]: { body: ALT, lastModified: new Date(NOW.getTime() - 2 * 3600_000) },
    [urls[3]]: { body: '<html>sorry</html>', type: 'text/html' }, [urls[4]]: { body: jpeg(5, 1000) },
    [urls[5]]: 'timeout',
  }, []);
  const cam = { code: 'T3', image_url: OLD_YT, alt_urls: urls };
  const r = await healCamera(cam, STUCK.slice(0, 3), 'stuck', deps(f, [await hex(SEEN)]));
  assert(!r.switched);
  assertEquals(r.tried.map(t => t.why),
    ['same picture as before', 'same picture as before', 'picture too old', 'not an image', 'not an image', 'fetch TimeoutError']);
});

Deno.test('all fail -> down, no switch, one warning a day, no retry before 3 h', async () => {
  const f = fakeFetch({ [PAGE]: { body: 'no stream here' }, [ALT_URL]: { body: 'gone', status: 404 } }, []);
  const cam = { code: 'T4', image_url: OLD_YT, alt_urls: [ALT_URL], discover_url: PAGE, heal_state: null as HealState | null };
  const r = await healCamera(cam, STUCK.slice(0, 3), 'stuck', deps(f));
  assert(!r.switched);
  assertEquals(r.image_url, OLD_YT);
  assertEquals(r.alt_urls, [ALT_URL]);
  assertEquals(r.state.status, 'down');
  assertEquals(r.log?.level, 'warning');
  assertEquals(r.tried.map(t => t.why), ['page names no stream', 'http 404']);
  // retry timing
  assert(!shouldTry(r.state, new Date(NOW.getTime() + 60 * 60_000)));
  assert(!shouldTry(r.state, new Date(NOW.getTime() + 179 * 60_000)));
  assert(shouldTry(r.state, new Date(NOW.getTime() + 180 * 60_000)));
  // a second failed try the same day writes no second warning
  const r2 = await healCamera({ ...cam, heal_state: r.state }, STUCK.slice(0, 3), 'stuck', deps(f));
  assertEquals(r2.state.status, 'down');
  assertEquals(r2.log, null);
  assertEquals(r2.state.tries, 2);
});

Deno.test('a first try waits at least 50 min after the last one; a fresh camera may try at once', () => {
  assert(shouldTry(null, NOW));
  const st: HealState = { status: 'ok', last_try: new Date(NOW.getTime() - 30 * 60_000).toISOString() };
  assert(!shouldTry(st, NOW));
  assert(shouldTry({ ...st, last_try: new Date(NOW.getTime() - 50 * 60_000).toISOString() }, NOW));
});

Deno.test('a healthy camera is never touched', () => {
  const ok = frames([{ sun: 20 }, { sun: 22 }, { sun: 21 }, { sun: 15 }]);
  assertEquals(healReason(ok, null), null);
  // two stale in a row is not enough
  const two = frames([{ sun: 20, stale: true }, { sun: 22, stale: true }, { sun: 21 }]);
  assertEquals(healReason(two, null), null);
  // a dim but not black picture with the sun up
  assertEquals(healReason(frames([{ sun: 8, luma: 40 }, { sun: 9, luma: 35 }, { sun: 10, luma: 30 }]), null), null);
});

Deno.test('night frames are ignored', () => {
  // stale through the night (sun at or below 0) never counts
  const night = frames([{ sun: -1, stale: true }, { sun: -3, stale: true }, { sun: -5, stale: true }, { sun: 0, stale: true }]);
  assertEquals(healReason(night, null), null);
  // 2 stale daylight frames with stale twilight between them: still only 2 daylight frames
  const mix = frames([{ sun: 2, stale: true }, { sun: -2, stale: true }, { sun: -4, stale: true }, { sun: 4, stale: true }, { sun: 6 }]);
  assertEquals(healReason(mix, null), null);
  // black pictures with the sun under 5 deg (dawn / dusk) are not broken
  assertEquals(healReason(frames([{ sun: 4, luma: 5 }, { sun: 3, luma: 5 }, { sun: 2, luma: 5 }, { sun: 1, luma: 5 }]), null), null);
});

Deno.test('near-black or labelled dark with the sun above 5 deg -> dark; a black candidate is refused', async () => {
  const dark = frames([{ sun: 10, luma: 10 }, { sun: 12, label: 'dark' }, { sun: 14, luma: 8 }]);
  assertEquals(healReason(dark, null), 'dark');
  const f = fakeFetch({ [ALT_URL]: { body: BLACK }, ['https://a/bright.jpg']: { body: ALT } }, []);
  const lumaOf = (b: Uint8Array) => b[100] === 4 ? 3 : 120;
  const r = await healCamera({ code: 'T5', image_url: OLD_YT, alt_urls: [ALT_URL, 'https://a/bright.jpg'] }, dark, 'dark',
    deps(f, [], lumaOf));
  assertEquals(r.tried.map(t => t.why), ['still near-black', 'ok']);
  assertEquals(r.image_url, 'https://a/bright.jpg');
});

Deno.test('after a switch only the new address counts', () => {
  const st: HealState = { status: 'ok', last_switch: new Date(NOW.getTime() - 90 * 60_000).toISOString() };
  // the 3 stale frames are from before the switch; the one after is fine
  assertEquals(healReason(STUCK, st), null);
});

Deno.test('3 daylight fetch errors in a row -> error', () => {
  assertEquals(healReason(frames([{ sun: 20 }, { sun: 20 }, { sun: 20 }]), { fails: 3 }), 'error');
  assertEquals(healReason(frames([{ sun: 20 }]), { fails: 2 }), null);
});

Deno.test('fallback list: unique, the old address first, at most 5', async () => {
  const alts = ['https://a/1.jpg', 'https://a/2.jpg', 'https://a/3.jpg', 'https://a/4.jpg', 'https://a/5.jpg', OLD_YT];
  const f = fakeFetch({ ['https://a/3.jpg']: { body: ALT } }, []);
  const r = await healCamera({ code: 'T6', image_url: OLD_YT, alt_urls: alts }, STUCK.slice(0, 3), 'stuck', deps(f));
  assertEquals(r.image_url, 'https://a/3.jpg');
  assertEquals(r.alt_urls, [OLD_YT, 'https://a/1.jpg', 'https://a/2.jpg', 'https://a/4.jpg', 'https://a/5.jpg']);
  assertEquals(r.alt_urls!.length, HEAL.MAX_ALTS);
});

Deno.test('discoverFrom: og:image first, then the id repeated 3+ times; side-list ids never', () => {
  assertEquals(discoverFrom(pageHtml(NEW_ID)), [NEW_URL]);
  // SeeJH page whose stream is SeeJH's own: the thumb's timed still
  const sj = '<meta property="og:image" content="https://cams.seejh.ai/thumb/egvb.jpg?width=1280&#038;height=720" />' +
    '<a href="https://www.youtube.com/embed/pUQf75fPvzE">a</a><a href="https://youtu.be/pUQf75fPvzE">b</a>';
  assertEquals(discoverFrom(sj), ['https://cams.seejh.ai/still/egvb.jpg']);
  // no og:image, an id 3 times
  const three = '<iframe src="https://www.youtube.com/embed/AAAAAAAAAAA"></iframe>'.repeat(3);
  assertEquals(discoverFrom(three), ['https://i.ytimg.com/vi/AAAAAAAAAAA/maxresdefault_live.jpg']);
  assertEquals(discoverFrom('<iframe src="https://www.youtube.com/embed/AAAAAAAAAAA"></iframe>'.repeat(2)), []);
});

// The real SeeJH pages, if copies were saved (HEAL_PAGES=<dir of *.html>, curl of each seejh.ai/live/<slug>/; not committed).
Deno.test('discoverFrom on saved real SeeJH pages', async () => {
  const env = Deno.env.get('HEAL_PAGES');
  if (!env) return;
  const dir = new URL(`file://${env.replace(/\/?$/, '/')}`);
  let n = 0;
  try {
    for await (const e of Deno.readDir(dir)) {
      if (!e.name.endsWith('.html')) continue;
      const got = discoverFrom(await Deno.readTextFile(new URL(e.name, dir)));
      assert(got.length >= 1, `${e.name}: nothing found`);
      assert(!got.some(u => u.includes('pUQf75fPvzE')) || e.name.startsWith('hatchet'), `${e.name}: side-list id picked`);
      n++;
    }
  } catch (e) { if (!(e instanceof Deno.errors.NotFound)) throw e; }
  console.log(`  real pages checked: ${n}`);
});
