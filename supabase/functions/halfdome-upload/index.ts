// halfdome-upload (10 Dec 2026): the door for the Yosemite past-winter frames extracted on GitHub Actions
// (.github/workflows/yose-halfdome-frames.yml) from the halfdome.net Yosemite Conservancy timelapse archive
// (Phil has the archive owner's permission). The repo is public, so the workflow holds no secrets: it proves who
// it is with the run's own OIDC token (audience 'halfdome-upload', this repo, that workflow).
//   POST {action: 'have', cam: 'YO-FALLS', month: '2025-01'} -> {local: ['2025-01-03 09:00', ...]} rows already queued
//   POST {action: 'sign', cam, files: ['2025-01-03/09-00', ...]} -> {urls: {...}}: signed upload URLs for
//        webcams/history/<cam>/<file>.jpg (PUT the JPEG)
//   POST {action: 'queue', cam, rows: [{local, utc, bytes, src}]} -> webcam_history_labels rows (status 'queued',
//        image_path set) for webcam-history to label from Storage; an existing row is left alone.
//   POST {action: 'metric', cam: 'tb'|'gp'|'falls'|'ahw', rows: [{utc, value, extra}]} -> upserts yose_truth_hist rows
//        (source 'halfdome_<cam>', value = edge strength of the top half, extra = the other metric fields).
// Writes only the 4 Yosemite cameras' history/ paths and their webcam_history_labels rows.
import { createClient } from 'jsr:@supabase/supabase-js@2';
import { createRemoteJWKSet, jwtVerify } from 'npm:jose@5';

const REPO = 'philbanjo55/travel_slave';
const WORKFLOW = 'yose-halfdome-frames.yml';
const CAMS = ['YO-ELCAP', 'YO-SENTINEL', 'YO-HALFDOME', 'YO-FALLS'];
const FILE = /^20[0-9]{2}-[01][0-9]-[0-3][0-9]\/[0-2][0-9]-[0-5][0-9]$/;
const LOCAL = /^20[0-9]{2}-[01][0-9]-[0-3][0-9] [0-2][0-9]:[0-5][0-9]$/;
const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
const JWKS = createRemoteJWKSet(new URL('https://token.actions.githubusercontent.com/.well-known/jwks'));
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });

async function auth(req: Request): Promise<string | null> {
  const tok = (req.headers.get('authorization') ?? '').replace(/^Bearer\s+/i, '');
  if (!tok) return 'no token';
  try {
    const { payload } = await jwtVerify(tok, JWKS, { issuer: 'https://token.actions.githubusercontent.com', audience: 'halfdome-upload' });
    const p: any = payload;
    if (p.repository !== REPO) return 'wrong repository';
    if (!String(p.workflow_ref ?? '').startsWith(`${REPO}/.github/workflows/${WORKFLOW}@`)) return 'wrong workflow';
    return null;
  } catch (e) { return 'bad token: ' + String((e as Error)?.message ?? e).slice(0, 80); }
}

Deno.serve(async (req) => {
  if (req.method !== 'POST') return json({ error: 'POST only' }, 405);
  const bad = await auth(req);
  if (bad) return json({ error: bad }, 401);
  const body = await req.json().catch(() => ({}));
  if (body.action === 'metric') {
    const short = String(body.cam ?? '');
    if (!['tb', 'gp', 'falls', 'ahw'].includes(short)) return json({ error: 'bad camera' }, 400);
    const rows: any[] = Array.isArray(body.rows) ? body.rows : [];
    if (!rows.length || rows.length > 40) return json({ error: 'bad rows' }, 400);
    const out = [];
    for (const r of rows) {
      const at = new Date(String(r.utc ?? ''));
      const v = Number(r.value);
      if (isNaN(at.getTime()) || !isFinite(v) || typeof r.extra !== 'object') return json({ error: 'bad row' }, 400);
      out.push({ source: `halfdome_${short}`, at: at.toISOString(), value: v, extra: r.extra });
    }
    const { error } = await db.from('yose_truth_hist').upsert(out, { onConflict: 'source,at' });
    if (error) return json({ error: error.message }, 500);
    return json({ saved: out.length });
  }
  const cam = String(body.cam ?? '');
  if (!CAMS.includes(cam)) return json({ error: 'bad camera' }, 400);
  if (body.action === 'have') {
    const m = String(body.month ?? '');
    if (!/^20[0-9]{2}-[01][0-9]$/.test(m)) return json({ error: 'bad month' }, 400);
    const { data, error } = await db.from('webcam_history_labels').select('local_time')
      .eq('camera_code', cam).like('local_time', `${m}-%`).not('image_path', 'is', null).limit(2000);
    if (error) return json({ error: error.message }, 500);
    return json({ local: (data ?? []).map((r: any) => r.local_time) });
  }
  if (body.action === 'sign') {
    const files: string[] = Array.isArray(body.files) ? body.files.map(String) : [];
    if (!files.length || files.length > 40 || files.some((f) => !FILE.test(f))) return json({ error: 'bad files' }, 400);
    const urls: Record<string, string> = {};
    for (const f of files) {
      const { data, error } = await db.storage.from('webcams').createSignedUploadUrl(`history/${cam}/${f}.jpg`, { upsert: true });
      if (error) return json({ error: error.message }, 500);
      urls[f] = data.signedUrl;
    }
    return json({ urls });
  }
  if (body.action === 'queue') {
    const rows: any[] = Array.isArray(body.rows) ? body.rows : [];
    if (!rows.length || rows.length > 40) return json({ error: 'bad rows' }, 400);
    const now = new Date().toISOString();
    const out = [];
    for (const r of rows) {
      const local = String(r.local ?? ''), utc = new Date(String(r.utc ?? ''));
      if (!LOCAL.test(local) || isNaN(utc.getTime())) return json({ error: 'bad row' }, 400);
      out.push({
        camera_code: cam, taken_at: utc.toISOString(), local_time: local, status: 'queued', updated_at: now,
        image_path: `history/${cam}/${local.slice(0, 10)}/${local.slice(11, 13)}-${local.slice(14, 16)}.jpg`,
        image_bytes: Number(r.bytes) || null, image_url: String(r.src ?? '').slice(0, 300) || null,
      });
    }
    const { error } = await db.from('webcam_history_labels').upsert(out, { onConflict: 'camera_code,taken_at', ignoreDuplicates: true });
    if (error) return json({ error: error.message }, 500);
    return json({ queued: out.length });
  }
  return json({ error: 'unknown action' }, 400);
});
