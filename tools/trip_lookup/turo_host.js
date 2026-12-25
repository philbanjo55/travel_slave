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
  // host_url holds the private host id: it goes only into Phil's own email (lookup_block.py), never into the repo or a log
  const out = { host_url: url, status: r.status(), page_text: i >= 0 ? txt.slice(i, j > i ? j : i + 3000) : txt.slice(0, 400), vehicles: [] };
  // The host said (25 Dec 2026) her Toyota 4Runner has left the fleet and a booking of it will be cancelled: never list it.
  for (const v of ((found && (found.vehicles || found.list)) || [])) {
    if (/4\s?runner/i.test(String(v.model))) { (out.left_out = out.left_out || []).push('Toyota 4Runner: no longer in her fleet, a booking would be cancelled'); continue; }
    out.vehicles.push({ id: v.id, make: v.make, model: v.model, year: v.year, type: v.type, rating: v.rating, trips: v.completedTrips, daily: v.avgDailyPrice && v.avgDailyPrice.amount, instant: v.isInstantBook !== undefined ? v.isInstantBook : undefined });
  }
  // The host's own word, 25 Dec 2026: any pickup or return hour is fine (lockbox, car parked at the airport), every car
  // can be rented with chains, and the 4Runner is gone. The page below is stricter than she is.
  // Her page answers "No cars available" when the pickup or return HOUR is outside what she accepts (seen 25 Dec 2026:
  // return before 7:00 AM or after about 10 PM, pickup after about 10 PM), even when the cars are free that week. So when
  // nothing shows, ask again for the same dates at 10:00 AM both ends and say which it was.
  if (!out.vehicles.length && !process.env.NO_RETRY && !(t(start) === '10%3A00' && t(end) === '10%3A00')) {
    const { execFileSync } = require('child_process');
    try {
      const again = JSON.parse(execFileSync(process.execPath, [__filename, host, start.slice(0, 10) + 'T10:00', end.slice(0, 10) + 'T10:00'], { env: { ...process.env, NO_RETRY: '1' }, timeout: 120000 }).toString());
      out.daytime_check = { vehicles: again.vehicles, page_text: again.page_text.slice(0, 600) };
      out.note = again.vehicles.length ? 'No cars at the hours asked, but cars are free for these dates at 10 AM both ends: only the hours on her page are in the way. She said (25 Dec 2026) pickup and return work at any hour (car parked at the airport, lockbox). If Turo will not take the hour, book the nearest hour it accepts and tell her the real time.' : 'No cars for these dates at any hour tried.';
    } catch (e) { out.note = 'daytime re-check failed: ' + String(e).slice(0, 120); }
  }
  // Phil's order for the car list (25 Dec 2026): "Just sort 4dw, then awd, by price. Whoever works best in snow."
  // Turo has one badge for both; the split is by model: true 4WD (transfer case) first, then AWD crossovers. Her cars of
  // these models all carry Turo's all-wheel-drive badge (checked against the Turo search, 25 Dec 2026). Two-wheel-drive
  // cars are counted, not listed. Chains: a paid Extra on every car of hers, $25 when Phil last paid: add it at booking.
  const DRIVE = [[/wrangler|gladiator|ram\s?1500|tacoma|bronco(?! sport)/i, '4WD'], [/compass|cx-9|outback|cr-v|rav4|sorento|santa fe|passport/i, 'AWD']];
  const cls = v => { const m = `${v.make} ${v.model}`; for (const [re, k] of DRIVE) if (re.test(m)) return k; return null; };
  const src = out.vehicles.length ? out.vehicles : ((out.daytime_check && out.daytime_check.vehicles) || []);
  const rank = { '4WD': 0, 'AWD': 1 };
  out.snow_list = src.map(v => ({ ...v, drive: cls(v) })).filter(v => v.drive)
    .sort((x, y) => rank[x.drive] - rank[y.drive] || (x.daily || 1e9) - (y.daily || 1e9))
    .map(v => ({ drive: v.drive, car: `${v.year} ${v.make} ${v.model}`, daily: v.daily, trips: v.trips, id: v.id }));
  out.two_wheel_drive_left_out = src.length - out.snow_list.length;
  out.chains = 'Paid Extra on every car of hers, $25 when last paid. Add it when you book.';
  console.log(JSON.stringify(out, null, 1));
  await b.close();
})();
