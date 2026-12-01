// Daily "walk like Phil" on the Android emulator (Phil, 28 Nov 2026: "How can u check these things for me all the
// little things", "Build both"). Called by pg_cron once a day; starts the emulator workflow on its branch with only the
// robot_walk section (Re-plan, nail a place, Re-plan, Use T's plan, all checked against the server). It never starts
// more than one run in 20 hours (table e2e_nightly_runs), whoever calls it, so the public address costs nothing extra.
// Secret: GITHUB_DISPATCH_TOKEN (the same fine-grained token photo-spot uses: this repo, Actions write).
import { createClient } from 'jsr:@supabase/supabase-js@2';

const REPO = 'philbanjo55/travel_slave';
const WORKFLOW = 'app-emulator-test.yml';
const REF = 'claude/planner-option3-emu2';
const ONLY = 'robot_walk';

Deno.serve(async () => {
  const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const since = new Date(Date.now() - 20 * 3600_000).toISOString();
  const { data: last } = await db.from('e2e_nightly_runs').select('at').gte('at', since).limit(1);
  if (last && last.length) return json({ ok: true, skipped: 'a walk already started in the last 20 hours' });
  const tok = Deno.env.get('GITHUB_DISPATCH_TOKEN');
  if (!tok) return json({ ok: false, error: 'no GITHUB_DISPATCH_TOKEN' }, 500);
  const gh = { Authorization: `Bearer ${tok}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'e2e-nightly' };
  // A full run on the branch already walks (robot_walk runs in its robot shard). Both on the robot trip at once reset
  // it under each other (29 Nov 2026), so skip today's walk while one is queued or running.
  for (const st of ['in_progress', 'queued']) {
    const q = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/runs?branch=${encodeURIComponent(REF)}&status=${st}&per_page=5`, { headers: gh });
    const n = q.ok ? ((await q.json()).total_count ?? 0) : 0;
    if (n > 0) {
      await db.from('e2e_nightly_runs').insert({ ok: true, status: 0, note: `skipped: a run on the branch is ${st}` });
      return json({ ok: true, skipped: `a run on the branch is ${st}` });
    }
  }
  const r = await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: 'POST',
    headers: gh,
    body: JSON.stringify({ ref: REF, inputs: { only: ONLY } }),
  });
  const ok = r.status === 204;
  await db.from('e2e_nightly_runs').insert({ ok, status: r.status, note: ok ? null : (await r.text()).slice(0, 300) });
  return json({ ok, status: r.status });
});
