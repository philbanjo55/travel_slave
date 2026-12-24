// Which of one Turo host's cars are free for given dates, with the totals her page shows.
// Usage: node turo_host.js <hostId> <start YYYY-MM-DDTHH:MM> <end YYYY-MM-DDTHH:MM>
// Needs the pre-installed Playwright Chromium and the hosts turo.com + resources.turo.com allowed.
// The host id is private: it is NOT in this repo (see CLAUDE.md, Y64). Reads a public page; books nothing.
const { chromium } = require('playwright');
(async () => {
  const [host, start, end] = process.argv.slice(2);
  if (!host || !start || !end) { console.error('usage: node turo_host.js <hostId> <start> <end>'); process.exit(2); }
  const d = s => { const [y, m, dd] = s.slice(0, 10).split('-'); return `${m}%2F${dd}%2F${y}`; };
  const t = s => s.slice(11, 16).replace(':', '%3A');
  const url = `https://turo.com/us/en/drivers/${host}?startDate=${d(start)}&endDate=${d(end)}&startTime=${t(start)}&endTime=${t(end)}`;
  const b = await chromium.launch();
  const p = await (await b.newContext({ viewport: { width: 1280, height: 3000 } })).newPage();
  let found = null;
  p.on('response', async r => { if (/api\/v2\/search/.test(r.url()) && r.status() === 200) { try { found = await r.json(); } catch (e) {} } });
  const r = await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await p.waitForTimeout(15000);
  const more = p.getByText(/See \d+ more cars/);
  if (await more.count()) { await more.first().click(); await p.waitForTimeout(8000); }
  const txt = (await p.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ');
  const i = txt.indexOf('Vehicles ('), j = txt.indexOf('Reviews ');
  const out = { status: r.status(), page_text: i >= 0 ? txt.slice(i, j > i ? j : i + 3000) : txt.slice(0, 400), vehicles: [] };
  for (const v of ((found && (found.vehicles || found.list)) || [])) {
    out.vehicles.push({ id: v.id, make: v.make, model: v.model, year: v.year, type: v.type, rating: v.rating, trips: v.completedTrips, daily: v.avgDailyPrice && v.avgDailyPrice.amount, instant: v.isInstantBook !== undefined ? v.isInstantBook : undefined });
  }
  console.log(JSON.stringify(out, null, 1));
  await b.close();
})();
