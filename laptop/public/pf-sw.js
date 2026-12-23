// Laptop version: serves the app's "saved files" (photos, camera pictures, 3D terrain, trip copies).
// The phone keeps these on its disk; here they live in the browser's Cache storage under /__fs/.
const CACHE = 'pf-fs-v1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (u.origin !== self.location.origin || !u.pathname.startsWith('/__fs/')) return;
  e.respondWith((async () => {
    const c = await caches.open(CACHE);
    const hit = await c.match(u.origin + u.pathname);
    return hit || new Response('', { status: 404 });
  })());
});
