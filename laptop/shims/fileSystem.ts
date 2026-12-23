// Web stand-in for expo-file-system/legacy (laptop version).
// Files live in the browser's Cache storage under <site>/__fs/..., and the small
// service worker public/pf-sw.js serves them back, so a saved photo's path still
// works as a picture address, as a file path does on the phone.
const CACHE = 'pf-fs-v1';
const ORIGIN = typeof location !== 'undefined' ? location.origin : '';

// Paths start at the site's root ("/__fs/doc/..."), never with the site's address: the app
// writes its photo folder into the log table (app_logs), which the public key can read, and
// the laptop site's address must not end up there.
export const documentDirectory = '/__fs/doc/';
export const cacheDirectory = '/__fs/cache/';
export const EncodingType = { UTF8: 'utf8', Base64: 'base64' } as const;

const full = (uri: string) => { try { return new URL(uri, ORIGIN || undefined).href; } catch { return uri; } };
const isOurs = (uri: string) => full(uri).startsWith(`${ORIGIN}/__fs/`);
const key = (uri: string) => full(uri).split('?')[0];
const store = () => caches.open(CACHE);

let sw: Promise<void> | null = null;
function ready(): Promise<void> {
  if (!sw) {
    sw = (async () => {
      try {
        if (!('serviceWorker' in navigator)) return;
        await navigator.serviceWorker.register('/pf-sw.js', { scope: '/' });
        await navigator.serviceWorker.ready;
        if (!navigator.serviceWorker.controller) {
          await new Promise<void>(res => {
            const t = setTimeout(res, 3000);
            navigator.serviceWorker.addEventListener('controllerchange', () => { clearTimeout(t); res(); }, { once: true });
          });
        }
      } catch { /* files still save and read; only showing a saved picture needs the worker */ }
    })();
  }
  return sw;
}
if (typeof navigator !== 'undefined') ready();

function b64ToBytes(b64: string): Uint8Array {
  const bin = atob(b64); const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function bytesToB64(buf: ArrayBuffer): string {
  const u = new Uint8Array(buf); let s = '';
  for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000) as any);
  return btoa(s);
}
function guessType(uri: string): string {
  const m = /\.([a-z0-9]+)$/i.exec(key(uri)); const e = (m?.[1] ?? '').toLowerCase();
  return ({ jpg: 'image/jpeg', jpeg: 'image/jpeg', png: 'image/png', webp: 'image/webp', json: 'application/json' } as any)[e] ?? 'application/octet-stream';
}
async function put(uri: string, body: Blob, known?: number) {
  const size = known ?? body.size;
  await (await store()).put(key(uri), new Response(body, {
    headers: { 'content-type': body.type || guessType(uri), 'x-pf-size': String(size), 'x-pf-time': String(Date.now()) },
  }));
}

export async function getInfoAsync(uri: string, _opts?: any): Promise<any> {
  await ready();
  if (!isOurs(uri)) return { exists: false, isDirectory: false, uri };
  if (uri.endsWith('/')) return { exists: true, isDirectory: true, uri, size: 0, modificationTime: 0 };
  const hit = await (await store()).match(key(uri));
  if (!hit) return { exists: false, isDirectory: false, uri };
  return { exists: true, isDirectory: false, uri, size: Number(hit.headers.get('x-pf-size') ?? 1) || 1, modificationTime: Number(hit.headers.get('x-pf-time') ?? 0) / 1000 };
}

export async function makeDirectoryAsync(_uri: string, _opts?: any): Promise<void> { /* folders need no making here */ }

export async function readAsStringAsync(uri: string, opts?: { encoding?: string }): Promise<string> {
  const res = isOurs(uri) ? await (await store()).match(key(uri)) : await fetch(uri);
  if (!res || (!isOurs(uri) && !res.ok)) throw new Error(`File not found: ${uri}`);
  if (opts?.encoding === 'base64') return bytesToB64(await res.arrayBuffer());
  return res.text();
}

export async function writeAsStringAsync(uri: string, text: string, opts?: { encoding?: string }): Promise<void> {
  const body = opts?.encoding === 'base64' ? new Blob([b64ToBytes(text) as any], { type: guessType(uri) }) : new Blob([text], { type: guessType(uri) });
  await put(uri, body);
}

export async function deleteAsync(uri: string, _opts?: { idempotent?: boolean }): Promise<void> {
  if (!isOurs(uri)) return;
  const c = await store();
  if (uri.endsWith('/')) { const dir = full(uri); for (const r of await c.keys()) if (r.url.startsWith(dir)) await c.delete(r.url); return; }
  await c.delete(key(uri));
}

export async function moveAsync({ from, to }: { from: string; to: string }): Promise<void> {
  const c = await store(); const hit = await c.match(key(from));
  if (!hit) throw new Error(`File not found: ${from}`);
  await c.put(key(to), hit); await c.delete(key(from));
}

export async function copyAsync({ from, to }: { from: string; to: string }): Promise<void> {
  const c = await store(); const hit = isOurs(from) ? await c.match(key(from)) : await fetch(from);
  if (!hit) throw new Error(`File not found: ${from}`);
  await c.put(key(to), hit);
}

export async function readDirectoryAsync(uri: string): Promise<string[]> {
  const dir = full(uri.endsWith('/') ? uri : `${uri}/`);
  const names = new Set<string>();
  for (const r of await (await store()).keys()) if (r.url.startsWith(dir)) names.add(decodeURIComponent(r.url.slice(dir.length).split('/')[0]));
  return [...names];
}

type Progress = { totalBytesWritten: number; totalBytesExpectedToWrite: number };
async function download(url: string, to: string, opts?: any, onProgress?: (p: Progress) => void) {
  await ready();
  let res: Response;
  try { res = await fetch(url, { headers: opts?.headers }); }
  catch {
    // a host that does not allow reading its pictures from a web page: keep the picture anyway (it can be shown, not read)
    res = await fetch(url, { mode: 'no-cors' });
    await (await store()).put(key(to), res);
    return { uri: to, status: 200, headers: {} as Record<string, string> };
  }
  if (!res.ok) return { uri: to, status: res.status, headers: {} as Record<string, string> };
  const total = Number(res.headers.get('content-length') ?? 0) || -1;
  const type = res.headers.get('content-type') ?? guessType(to);
  let blob: Blob;
  if (onProgress && res.body) {
    const reader = res.body.getReader(); const parts: any[] = []; let got = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value); got += value.length;
      onProgress({ totalBytesWritten: got, totalBytesExpectedToWrite: total });
    }
    blob = new Blob(parts, { type });
  } else blob = new Blob([await res.arrayBuffer()], { type });
  await put(to, blob);
  return { uri: to, status: 200, headers: {} as Record<string, string> };
}

export function downloadAsync(url: string, to: string, opts?: any) { return download(url, to, opts); }

export function createDownloadResumable(url: string, to: string, opts?: any, onProgress?: (p: Progress) => void) {
  return {
    downloadAsync: () => download(url, to, opts, onProgress),
    pauseAsync: async () => ({ url, fileUri: to, options: opts }),
    resumeAsync: () => download(url, to, opts, onProgress),
    savable: () => ({ url, fileUri: to, options: opts }),
  };
}

export async function getFreeDiskStorageAsync(): Promise<number> {
  try { const e = await navigator.storage.estimate(); return Math.max(0, (e.quota ?? 0) - (e.usage ?? 0)); } catch { return 0; }
}
