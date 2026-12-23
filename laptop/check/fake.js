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
  return { trips, days, stops };
}

function answer(table, url, data) {
  let out = data[table] ?? [];
  for (const [k, v] of url.searchParams) {
    const m = /^eq\.(.*)$/.exec(v); if (m && k !== 'select') out = out.filter(r => String(r[k]) === m[1]);
    const inn = /^in\.\((.*)\)$/.exec(v); if (inn && k !== 'select') { const set = inn[1].split(',').map(x => x.replace(/"/g, '')); out = out.filter(r => set.includes(String(r[k]))); }
  }
  return out;
}

async function open(url, { width = 1440, height = 900, log = console.log } = {}) {
  const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined });
  const ctx = await browser.newContext({ viewport: { width, height } });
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
    if (/^\/rest\/v1\/rpc\//.test(u.pathname)) return json(null);
    if (table) return json([], method === 'POST' ? 201 : 200);   // a write: accepted, kept nowhere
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
