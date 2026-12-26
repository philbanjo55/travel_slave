// storm-backup-dispatch: the decisions, with everything outside (database, GitHub, clock) passed in, so the same code
// is run by the tests with fakes (alert_audit/tests/test_dispatch_logic.ts) and by index.ts with the real things.
// Plain TypeScript only (no Deno or npm imports here).

export const REPO = 'philbanjo55/travel_slave';

// The only workflows this function may start. Anything else is refused with 400.
//   storm:    started when today's morning storm-watch row is missing, or (phase 2) its email was not logged as sent,
//             or the morning level is a call (SECOND_CHANNEL); only in season, only once the run is due, at most
//             once per read day.
//   interval: started whenever called, unless a run is queued / running or one began in the last minGapMin minutes.
export type Rule = { ref: string; kind: 'storm' | 'interval'; minGapMin: number; inputs?: Record<string, string> };
export const WORKFLOWS: Record<string, Rule> = {
  // inputs: only the ones the file on master declares today (an unknown input makes GitHub answer 422)
  'yose-storm-backup.yml': { ref: 'master', kind: 'storm', minGapMin: 45, inputs: { drill: 'no' } },
  'tigge-fetch.yml': { ref: 'master', kind: 'interval', minGapMin: 100 },
};
export const DEFAULT_WORKFLOW = 'yose-storm-backup.yml';

// Call levels on which the backup is also started although the morning row is there: the workflow opens a
// second-channel alert when ITS OWN read says FLY TOMORROW or POSSIBLE. Left to GitHub's schedule that alert came 5 to
// 6 hours late (24, 25, 26 Dec 2026: 2:39, 2:26 and 1:20 PM Eastern instead of 8:37 AM). Started from here it arrives
// minutes after the main message. On since 26 Dec 2026 (the owner: "first fix why it fired late").
export const SECOND_CHANNEL: string[] = ['FLY TOMORROW', 'POSSIBLE'];

// Days the owner is on another trip: the same dates as --away in the morning task. A call whose trip would run into them
// does not start the second channel (the main message stays quiet then too). A missing morning watch still starts it.
export const AWAY: [string, string][] = [['2026-12-27', '2027-01-04']];
export const TRIP_DAYS = 5;                // fly the day after the read, home about five days later
/** Would a trip called on this read day run into an away period? (home on its first day is fine) */
export function callRunsIntoAway(day: string): boolean {
  const plus = (n: number) => new Date(Date.parse(day + 'T00:00:00Z') + n * 86400_000).toISOString().slice(0, 10);
  return AWAY.some(([from, to]) => plus(1) <= to && plus(1 + TRIP_DAYS) > from);
}

// The morning task fires at 12:10 UTC and logs by about 12:15. Before 12:30 UTC a missing row is normal.
export const DUE_MINUTES_UTC = 12 * 60 + 30;

/** The watcher's own day: UTC minus 8 hours, the whole year (tools/yose_storm/watch.py line 161). */
export function readDay(now: Date): string {
  return new Date(now.getTime() - 8 * 3600_000).toISOString().slice(0, 10);
}

/** 1 November to 15 April inclusive (tools/yose_storm/rule.json "season"). */
export function inSeason(day: string): boolean {
  const md = Number(day.slice(5, 7)) * 100 + Number(day.slice(8, 10));
  return md >= 1101 || md <= 415;
}

/** Has the morning run had time to finish? From 12:30 UTC of the read day until the read day ends (08:00 UTC next day). */
export function isDue(now: Date, day: string): boolean {
  return now.getTime() >= Date.parse(day + 'T00:00:00Z') + DUE_MINUTES_UTC * 60_000;
}

export function slotFor(rule: Rule, now: Date): string {
  if (rule.kind === 'storm') return readDay(now);
  const h = Math.floor(now.getUTCHours() / 2) * 2;                       // the two-hour window the call falls in
  return now.toISOString().slice(0, 11) + String(h).padStart(2, '0') + ':00Z';
}

export type State = {
  read_day: string; in_season: boolean; due: boolean; rows: number; good_rows: number; error_rows: number;
  last_verdict?: string | null; last_good_verdict?: string | null;
  email_expected?: boolean; mail?: string | null; mail_missing?: boolean;      // phase 2; absent before it
};
export type Run = { status: string; created_at: string; event?: string };
export type Deps = {
  now(): Date;
  hasToken: boolean;
  /** rpc yose_storm_watch_state */
  state(): Promise<{ data: State | null; error: string | null }>;
  /** rpc workflow_dispatch_claim */
  claim(workflow: string, slot: string, reason: string, detail: unknown): Promise<{ claimed: boolean; id?: number; existing?: unknown; error?: string }>;
  /** rpc workflow_dispatch_finish (a failure also writes an 'error' row to app_logs, in SQL) */
  finish(id: number, ok: boolean, httpStatus: number, reason: string, detail: unknown): Promise<string | null>;
  /** rpc workflow_dispatch_note */
  note(workflow: string, slot: string, action: 'row_present' | 'skipped' | 'too_early', reason: string, detail?: unknown): Promise<string | null>;
  /** the newest runs of the workflow on GitHub (any trigger) */
  runs(workflow: string): Promise<{ ok: boolean; status: number; runs: Run[]; error?: string }>;
  /** POST .../dispatches; status 204 = accepted; status 0 = the request itself failed */
  dispatch(workflow: string, ref: string, inputs: Record<string, string> | undefined): Promise<{ status: number; body: string }>;
  sleep(ms: number): Promise<void>;
  /** last resort when the database cannot take the error row */
  shout(text: string, data?: unknown): void;
};
export type Reply = { status: number; json: Record<string, unknown> };

const ACTIVE = new Set(['queued', 'in_progress', 'requested', 'waiting', 'pending']);
export const STUCK_AFTER_MIN = 180;        // both workflows end by their own time limit (50 minutes) long before this

export async function handle(body: unknown, deps: Deps): Promise<Reply> {
  const b = (body && typeof body === 'object' ? body : {}) as Record<string, unknown>;
  const workflow = typeof b.workflow === 'string' && b.workflow ? b.workflow : DEFAULT_WORKFLOW;
  const rule = Object.prototype.hasOwnProperty.call(WORKFLOWS, workflow) ? WORKFLOWS[workflow] : undefined;
  if (!rule) return { status: 400, json: { ok: false, error: 'workflow not on the allow-list', allowed: Object.keys(WORKFLOWS) } };
  const dry = b.dry === true;
  // selftest (storm backup only): start the workflow although the morning row is there, to prove the whole path
  // (token, GitHub, the workflow, the heartbeat) once a week. The run finds the main watch ran and stays quiet.
  // Its own slot, so it never uses up the day's real start; still season-bound, never before the run is due.
  const selftest = b.selftest === true && rule.kind === 'storm';
  const now = deps.now();
  const slot = slotFor(rule, now) + (selftest ? ':selftest' : '');
  const base = { workflow, slot, at: now.toISOString() };
  let reason = 'scheduled call';
  const detail: Record<string, unknown> = {};

  if (rule.kind === 'storm') {
    const day = readDay(now);
    if (!inSeason(day)) return { status: 200, json: { ok: true, action: 'out_of_season', ...base } };          // nothing written
    const st = await deps.state();
    if (st.error || !st.data) {
      // The database cannot say whether the watch ran. Not knowing is not "it ran": go on and start the backup,
      // which reads the forecast itself and asks the heartbeat again.
      if (!isDue(now, day)) return { status: 200, json: { ok: true, action: 'too_early', ...base, note: 'the watch state could not be read: ' + st.error } };
      reason = 'the watch state could not be read (' + String(st.error).slice(0, 120) + ')';
      detail.state_error = st.error;
    } else {
      const s = st.data;
      detail.state = s;
      if (!s.in_season) return { status: 200, json: { ok: true, action: 'out_of_season', ...base } };
      if (!s.due) return { status: 200, json: { ok: true, action: 'too_early', ...base, note: 'the morning run is not due before 12:30 UTC' } };
      const mailMissing = s.mail_missing === true;
      const callDay = s.good_rows > 0 && SECOND_CHANNEL.includes(String(s.last_good_verdict ?? '')) && !callRunsIntoAway(day);
      if (selftest) {
        reason = 'self-test of the backup path';
      } else if (s.good_rows > 0 && !mailMissing && !callDay) {
        if (!dry) await deps.note(workflow, slot, 'row_present', String(s.last_good_verdict ?? ''), { rows: s.rows });
        return { status: 200, json: { ok: true, action: 'row_present', ...base, verdict: s.last_good_verdict ?? null, rows: s.rows } };
      }
      if (!selftest) {
        reason = s.good_rows === 0 ? (s.error_rows > 0 ? 'the morning watch logged only ERROR rows' : 'the morning watch logged no row')
          : mailMissing ? 'the message asked for an email and no email was logged as sent'
          : `call day (${s.last_good_verdict}): second channel`;
      }
    }
  }

  if (!deps.hasToken) {
    // loud: a failed row (and through it an error row in app_logs)
    const msg = 'no GITHUB_DISPATCH_TOKEN secret on the function';
    if (!dry) {
      const c = await deps.claim(workflow, slot, reason, detail);
      if (c.claimed && c.id != null) await deps.finish(c.id, false, 0, msg, null);
      else deps.shout(msg, { workflow, slot, claim: c });
    }
    return { status: 500, json: { ok: false, action: 'failed', error: msg, ...base, reason } };
  }

  // GitHub's own view: never stack a start on a run that is queued, running, or only just began.
  const since = now.getTime() - rule.minGapMin * 60_000;
  const gh = await deps.runs(workflow);
  let ghChecked = false;
  if (gh.ok) {
    ghChecked = true;
    // "Queued or running" only counts for a run that began in the last STUCK_AFTER_MIN minutes. A run can hang in
    // "queued" for good: one from 7 Dec 2026 on the emulator branch has made e2e-nightly skip every day since.
    const active = gh.runs.filter((r) => ACTIVE.has(r.status) && Date.parse(r.created_at) >= now.getTime() - STUCK_AFTER_MIN * 60_000).length;
    const recent = gh.runs.filter((r) => Date.parse(r.created_at) >= since).length;
    if (active > 0 || recent > 0) {
      const why = active > 0 ? `a run of the workflow is queued or running (${active})` : `a run of the workflow began in the last ${rule.minGapMin} minutes`;
      if (!dry) await deps.note(workflow, slot, 'skipped', why, { reason });
      return { status: 200, json: { ok: true, action: 'skipped', ...base, why, reason } };
    }
  } else {
    detail.runs_check = `could not list runs: ${gh.status} ${String(gh.error ?? '').slice(0, 120)}`;
  }

  if (dry) return { status: 200, json: { ok: true, action: 'would_dispatch', ...base, reason, github_checked: ghChecked } };

  const c = await deps.claim(workflow, slot, reason, detail);
  let claimId: number | null = null;
  if (c.error) {
    // The log cannot be written. Start anyway only when GitHub itself confirmed nothing is running or recent;
    // with neither check there is no way to avoid a double start, so stop, loudly.
    if (!ghChecked) {
      deps.shout('storm-backup-dispatch: neither the dispatch log nor GitHub could be checked; nothing started', { workflow, slot, claim_error: c.error, runs_check: detail.runs_check });
      return { status: 503, json: { ok: false, action: 'failed', error: 'neither the dispatch log nor GitHub could be checked; nothing started', ...base, reason } };
    }
    deps.shout('storm-backup-dispatch: the dispatch log could not be written; starting anyway (GitHub shows no recent run)', { workflow, slot, claim_error: c.error });
  } else if (!c.claimed) {
    return { status: 200, json: { ok: true, action: 'skipped', ...base, why: 'already started for this slot', existing: c.existing ?? null, reason } };
  } else {
    claimId = c.id ?? null;
  }

  let d = await deps.dispatch(workflow, rule.ref, rule.inputs);
  if (d.status === 0 || d.status >= 500) {                 // GitHub's side or the network: one more try. A 4xx is a refusal: no retry.
    await deps.sleep(2000);
    const d2 = await deps.dispatch(workflow, rule.ref, rule.inputs);
    detail.first_try = { status: d.status, body: d.body.slice(0, 200) };
    d = d2;
  }
  const ok = d.status === 204;
  const text = ok ? reason : `GitHub answered ${d.status || 'nothing (request failed)'}: ${d.body.slice(0, 200)}`;
  if (claimId != null) {
    const e = await deps.finish(claimId, ok, d.status, text, ok ? null : { body: d.body.slice(0, 300), first_try: detail.first_try ?? null });
    if (e) deps.shout('storm-backup-dispatch: could not record the result', { workflow, slot, ok, status: d.status, error: e });
  } else if (!ok) {
    deps.shout('storm-backup-dispatch: GitHub refused and the log could not be written', { workflow, slot, status: d.status, body: d.body.slice(0, 300) });
  }
  if (ok) return { status: 200, json: { ok: true, action: 'dispatched', ...base, ref: rule.ref, reason, logged: claimId != null } };
  return { status: 502, json: { ok: false, action: 'failed', ...base, github_status: d.status, error: d.body.slice(0, 300), reason } };
}
