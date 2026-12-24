// storm-backup-dispatch (audit of 24 Dec 2026; deployed 24 Dec 2026).
//
// GitHub starts this repository's scheduled workflows a median 8 hours late, so the Yosemite storm watch's backup
// runner (yose-storm-backup.yml, cron 13:37 UTC) is not a backup in time. A manual start begins within seconds.
// pg_cron calls this function (12:40 and 13:10 UTC); it checks whether today's morning storm-watch row exists and,
// when it is missing, starts the backup workflow on master by workflow_dispatch: the same pattern as e2e-nightly.
//
//   POST {}                                   the storm backup (default)
//   POST {"workflow": "yose-storm-backup.yml"}
//   POST {"workflow": "tigge-fetch.yml"}      the TIGGE fetch job: started on every call unless one is queued,
//                                             running, or began in the last 100 minutes
//   POST {..., "dry": true}                   decide and answer, start nothing, write nothing (for a check after deploy)
//   POST {"selftest": true}                   the storm backup's weekly self-test: start the workflow although the row
//                                             is there (it then finds the main watch ran and stays quiet)
// Answers JSON: {ok, action: out_of_season | too_early | row_present | skipped | would_dispatch | dispatched | failed, ...}
//   200 = did what it should (including "nothing to do"); 400 = workflow not on the allow-list;
//   500 / 502 / 503 = it should have started the workflow and could not (also a 'failed' row in workflow_dispatch_log
//   and an 'error' row in app_logs: "workflow_dispatch_failed: <workflow>").
//
// Safe to call any number of times, by anyone (deployed without JWT check, like e2e-nightly): the storm backup starts at
// most once per day and only when the row is missing; other workflows at most once per time window; never out of season.
// Secrets (already on the project, nothing new): GITHUB_DISPATCH_TOKEN (the fine-grained token e2e-nightly and
// photo-spot use: this repo, Actions write), SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY.
// Needs migration 20261225010000_storm_backup_dispatch.sql. All decisions are in logic.ts.
import { createClient } from 'jsr:@supabase/supabase-js@2';
import { type Deps, handle, REPO, type Run } from './logic.ts';

// GITHUB_API_URL is a test hook (the local end-to-end test points it at a fake); never set it on the project.
const GH = Deno.env.get('GITHUB_API_URL') ?? 'https://api.github.com';

Deno.serve(async (req) => {
  const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
  let body: unknown = {};
  try {
    const t = await req.text();
    body = t.trim() ? JSON.parse(t) : {};
  } catch {
    return json({ ok: false, error: 'the body is not JSON' }, 400);
  }
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const tok = Deno.env.get('GITHUB_DISPATCH_TOKEN') ?? '';
  const gh = { Authorization: `Bearer ${tok}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'storm-backup-dispatch' };
  const msg = (e: unknown) => (e instanceof Error ? e.message : String(e));

  const deps: Deps = {
    now: () => new Date(),
    hasToken: tok.length > 0,
    state: async () => {
      try {
        const { data, error } = await db.rpc('yose_storm_watch_state');
        return { data: error ? null : data, error: error ? error.message : null };
      } catch (e) {
        return { data: null, error: msg(e) };
      }
    },
    claim: async (workflow, slot, reason, detail) => {
      try {
        const { data, error } = await db.rpc('workflow_dispatch_claim', { p_workflow: workflow, p_slot: slot, p_reason: reason, p_detail: detail });
        if (error) return { claimed: false, error: error.message };
        return { claimed: data?.claimed === true, id: data?.id, existing: data?.existing };
      } catch (e) {
        return { claimed: false, error: msg(e) };
      }
    },
    finish: async (id, ok, httpStatus, reason, detail) => {
      try {
        const { error } = await db.rpc('workflow_dispatch_finish', { p_id: id, p_ok: ok, p_http_status: httpStatus, p_reason: reason, p_detail: detail });
        return error ? error.message : null;
      } catch (e) {
        return msg(e);
      }
    },
    note: async (workflow, slot, action, reason, detail) => {
      try {
        const { error } = await db.rpc('workflow_dispatch_note', { p_workflow: workflow, p_slot: slot, p_action: action, p_reason: reason, p_detail: detail ?? null });
        return error ? error.message : null;
      } catch (e) {
        return msg(e);
      }
    },
    runs: async (workflow) => {
      try {
        const r = await fetch(`${GH}/repos/${REPO}/actions/workflows/${workflow}/runs?per_page=10`, { headers: gh, signal: AbortSignal.timeout(8000) });
        if (!r.ok) return { ok: false, status: r.status, runs: [], error: (await r.text()).slice(0, 200) };
        const j = await r.json();
        const runs: Run[] = (j.workflow_runs ?? []).map((x: Record<string, string>) => ({ status: x.status, created_at: x.created_at, event: x.event }));
        return { ok: true, status: r.status, runs };
      } catch (e) {
        return { ok: false, status: 0, runs: [], error: msg(e) };
      }
    },
    dispatch: async (workflow, ref, inputs) => {
      try {
        const r = await fetch(`${GH}/repos/${REPO}/actions/workflows/${workflow}/dispatches`, {
          method: 'POST',
          headers: gh,
          body: JSON.stringify(inputs ? { ref, inputs } : { ref }),
          signal: AbortSignal.timeout(8000),
        });
        return { status: r.status, body: r.status === 204 ? '' : (await r.text()).slice(0, 400) };
      } catch (e) {
        return { status: 0, body: msg(e) };
      }
    },
    sleep: (ms) => new Promise((res) => setTimeout(res, ms)),
    shout: (text, data) => {
      console.error(text, JSON.stringify(data ?? null));
      // best effort: an error row the other checks read (the SQL functions write their own when they can)
      db.from('app_logs').insert({ level: 'error', message: 'workflow_dispatch_failed: storm-backup-dispatch', data: { text, data: data ?? null } }).then(() => {}, () => {});
    },
  };

  try {
    const out = await handle(body, deps);
    return json(out.json, out.status);
  } catch (e) {
    deps.shout('storm-backup-dispatch crashed', { error: msg(e) });
    return json({ ok: false, action: 'failed', error: 'the function crashed: ' + msg(e) }, 500);
  }
});
