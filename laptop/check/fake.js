// Look-through of the laptop build with MADE-UP trips (Claude sessions).
// Every call the page makes to the database host is answered here from the made-up
// rows below; nothing is sent to the real database, so nothing real is read or changed.
//   const { open } = require('./fake'); const { page } = await open('http://localhost:8377/');
const { chromium } = require('playwright');

const HOST = 'ohshrzlvvxyovcjmdajc.supabase.co';
const CORS = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*', 'access-control-expose-headers': '*' };
const pad = n => String(n).padStart(2, '0');
const uid = (a, b = 0) => `00000000-0000-4000-8000-${pad(a)}${String(b).padStart(10, '0')}`;

function rows() {
  const trips = [], days = [], stops = [];
  for (let t = 1; t <= 16; t++) {
    const id = uid(t);
    trips.push({ id, title: `Made-up trip ${t}`, subtitle: t % 2 ? 'Check data only' : null, start_date: `2027-${pad(1 + (t % 12))}-10`, end_date: `2027-${pad(1 + (t % 12))}-14`,
      archived: false, training_of: null, timezone: 'America/Denver', created_at: '2026-12-01T00:00:00Z' });
    if (t > 2) continue;
    for (let d = 1; d <= 5; d++) {
      const dayId = uid(t, d);
      days.push({ id: dayId, trip_id: id, day_number: d, date: `2027-${pad(1 + (t % 12))}-${pad(9 + d)}`, title: `Day ${d}`, subtitle: 'Made-up day', map_center_lat: 43.79, map_center_lng: -110.68 });
      for (let s = 1; s <= 12; s++) {
        stops.push({ id: uid(t, d * 100 + s), trip_id: id, day_id: dayId, position: s, name: `Made-up stop ${d}.${s}`, type: s % 4 === 0 ? 'logistics' : 'shoot',
          lat: 43.70 + d * 0.02 + s * 0.006, lng: -110.80 + s * 0.012, time_label: `${6 + s}:00 AM`, duration_minutes: 45, drive_override_minutes: 12,
          notes: 'Made-up note for the look-through. '.repeat(6), info: 'Made-up info.', completed: false, time_locked: false, photo_group: null, stop_photos: [] });
      }
    }
  }
  return { trips, days, stops, terrain_regions: [REGION] };
}

// A made-up mountain for the 3D view: one wide grid in the app's own file format
// (16-bit greyscale PNG of left + up - upleft residuals, tools/sun3d/build_dem.py).
const zlib = require('zlib');
const BOX = { north: 43.95, south: 43.60, west: -111.00, east: -110.50 }, N = 512, BASE = 1500, STEP = 0.05;
const PEAK = { lat: 43.74, lng: -110.80 }, STAND = { lat: 43.79, lng: -110.62 };
function terrainPng() {
  const h = new Uint16Array(N * N);
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const lat = BOX.north - (r / (N - 1)) * (BOX.north - BOX.south), lng = BOX.west + (c / (N - 1)) * (BOX.east - BOX.west);
    const km = (a, b) => Math.hypot((lat - a) * 111, (lng - b) * 80);
    const m = 2050 + 1950 * Math.exp(-((km(PEAK.lat, PEAK.lng) / 3.2) ** 2)) + 1100 * Math.exp(-((km(43.80, -110.82) / 4) ** 2)) + 900 * Math.exp(-((km(43.68, -110.84) / 5) ** 2))
      + 60 * Math.sin(lat * 900) * Math.cos(lng * 700);
    h[r * N + c] = Math.round((m - BASE) / STEP);
  }
  const raw = Buffer.alloc(N * (1 + 2 * N));
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const v = h[r * N + c], res = (v - (c ? h[r * N + c - 1] : 0) - (r ? h[(r - 1) * N + c] : 0) + (r && c ? h[(r - 1) * N + c - 1] : 0)) & 65535;
    raw.writeUInt16BE(res, r * (1 + 2 * N) + 1 + 2 * c);
  }
  const chunk = (type, body) => { const len = Buffer.alloc(4); len.writeUInt32BE(body.length); const td = Buffer.concat([Buffer.from(type), body]); const crc = Buffer.alloc(4); crc.writeUInt32BE(zlib.crc32(td) >>> 0); return Buffer.concat([len, td, crc]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(N, 0); ihdr.writeUInt32BE(N, 4); ihdr[8] = 16;
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 6 })), chunk('IEND', Buffer.alloc(0))]);
}
const PNG = terrainPng();
const REGION = { id: 'made_up', ...BOX, n: N, width_m: Math.round((BOX.east - BOX.west) * 80000), depth_m: Math.round((BOX.north - BOX.south) * 111000), base_m: BASE, step_m: STEP,
  path: 'made_up.png', bytes: PNG.length, ground: 'snow' };
const SHOT_STOP = uid(2, 103);   // 'Made-up stop 1.3' of 'Made-up trip 2'
const sunPlan = tripId => ({ trip_id: tripId, generated_at: new Date().toISOString(), stops: tripId !== uid(2) ? {} : { [SHOT_STOP]: { date: '2027-03-10', tz: 'America/Denver', utc_offset_min: -420, pairs: [
  { vantage_id: uid(90, 1), code: 'M1', vantage_name: 'Made-up stand spot', subject_id: uid(91, 1), subject_name: 'Made-up peak', shot_name: 'Made-up peak from the flats',
    v: STAND, s: PEAK, bearing: 249, dist_m: 15500, v_sky: null, s_sky: null, photo_id: null, photo_url: null, framing: null, framing_more: null, starred: true, ideal: null },
] } } });

function answer(table, url, data) {
  let out = data[table] ?? [];
  for (const [k, v] of url.searchParams) {
    const m = /^eq\.(.*)$/.exec(v); if (m && k !== 'select') out = out.filter(r => String(r[k]) === m[1]);
    const inn = /^in\.\((.*)\)$/.exec(v); if (inn && k !== 'select') { const set = inn[1].split(',').map(x => x.replace(/"/g, '')); out = out.filter(r => set.includes(String(r[k]))); }
  }
  return out;
}

async function open(url, { width = 1440, height = 900, scale = 1, log = console.log } = {}) {
  const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined });
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: scale });
  const data = rows(); const seen = {};
  await ctx.route(u => u.hostname === HOST, async route => {
    const req = route.request(); const u = new URL(req.url()); const method = req.method();
    const json = (body, status = 200) => route.fulfill({ status, headers: { ...CORS, 'content-type': 'application/json' }, body: JSON.stringify(body) });
    if (method === 'OPTIONS') return route.fulfill({ status: 204, headers: CORS });
    const key = `${method} ${u.pathname}`; seen[key] = (seen[key] || 0) + 1;
    const table = /^\/rest\/v1\/([a-z0-9_]+)$/i.exec(u.pathname)?.[1];
    if (table && method === 'GET') {
      const out = answer(table, u, data);
      if ((req.headers().accept ?? '').includes('vnd.pgrst.object')) return out[0] ? json(out[0]) : json({ code: 'PGRST116', message: 'no rows', details: '0 rows' }, 406);
      return json(out);
    }
    if (u.pathname === '/storage/v1/object/public/terrain/made_up.png') return route.fulfill({ status: 200, headers: { ...CORS, 'content-type': 'image/png', 'content-length': String(PNG.length) }, body: PNG });
    if (u.pathname === '/rest/v1/rpc/trip_sun_plan') { let b = {}; try { b = JSON.parse(req.postData() ?? '{}'); } catch { /* none */ } return json(sunPlan(b.p_trip_id)); }
    if (/^\/rest\/v1\/rpc\//.test(u.pathname)) return json(null);
    if (table) return json([], method === 'POST' ? 201 : 200);   // a write: accepted, kept nowhere
    // an edge function (feeds, camera pictures): empty lists, so those screens draw instead of failing on a bare {}
    if (/^\/functions\/v1\//.test(u.pathname)) return json({ cameras: [], stations: [], frames: [], silent: [] });
    return json({});
  });
  // map pictures are not reachable from a cloud session: fail them quietly
  await ctx.route(/arcgisonline\.com|cartocdn\.com|openstreetmap\.org/, r => r.abort());
  const page = await ctx.newPage();
  page.on('console', m => { const t = m.text(); if (/AJAXError|Failed to load resource|ERR_FAILED/.test(t)) return; if (m.type() === 'error' || /\[fatal\]|\[map\]|\[webview\]/.test(t)) log(`[${m.type()}] ${t.slice(0, 300)}`); });
  page.on('pageerror', e => log(`[pageerror] ${String(e).slice(0, 500)}`));
  await page.goto(url);
  return { browser, ctx, page, seen };
}
module.exports = { open };
