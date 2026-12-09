// lidar-upload (9 Dec 2026): the door for the Yosemite laser download running on GitHub Actions
// (.github/workflows/lidar-yose.yml). The repo is public, so the workflow holds no secrets: it proves who it is
// with the run's own OIDC token (audience 'lidar-upload', this repo, that workflow).
//   POST {action: 'list'}               -> {done: [tile names already in uploads/lidar_yose/]}
//   POST {action: 'sign', tile: '11SKB5977'} -> {url}: a signed upload URL for uploads/lidar_yose/<tile>_grid.npz (PUT the file)
// Writes only under uploads/lidar_yose/, only *_grid.npz names.
import { createClient } from 'jsr:@supabase/supabase-js@2';
import { createRemoteJWKSet, jwtVerify } from 'npm:jose@5';

const REPO = 'philbanjo55/travel_slave';
const WORKFLOW = 'lidar-yose.yml';
const BUCKET = 'uploads';
const DIR = 'lidar_yose';
const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
const JWKS = createRemoteJWKSet(new URL('https://token.actions.githubusercontent.com/.well-known/jwks'));
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });

async function auth(req: Request): Promise<string | null> {
  const tok = (req.headers.get('authorization') ?? '').replace(/^Bearer\s+/i, '');
  if (!tok) return 'no token';
  try {
    const { payload } = await jwtVerify(tok, JWKS, { issuer: 'https://token.actions.githubusercontent.com', audience: 'lidar-upload' });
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
  if (body.action === 'list') {
    const { data, error } = await db.storage.from(BUCKET).list(DIR, { limit: 1000 });
    if (error) return json({ error: error.message }, 500);
    return json({ done: (data ?? []).map((f) => f.name).filter((n) => n.endsWith('_grid.npz')).map((n) => n.replace('_grid.npz', '')) });
  }
  if (body.action === 'sign') {
    const tile = String(body.tile ?? '');
    if (!/^[0-9]{2}[A-Z]{3}[0-9]{4}$/.test(tile)) return json({ error: 'bad tile name' }, 400);
    const { data, error } = await db.storage.from(BUCKET).createSignedUploadUrl(`${DIR}/${tile}_grid.npz`, { upsert: true });
    if (error) return json({ error: error.message }, 500);
    return json({ url: data.signedUrl });
  }
  return json({ error: 'unknown action' }, 400);
});
