// @ts-nocheck service-worker globals, not in deno.window lib
// Cache-first with background refresh. Bump VERSION on deploy to drop stale caches.
const VERSION = 'gd-v6';
// splash.png and the shot-*.png screenshots are deliberately absent: they are install-UI only, never needed offline.
const ASSETS = [
  './',
  './index.html',
  './play.html',
  './manifest.json',
  './sim/cfg.js',
  './sim/maps.js',
  './sim/game.js',
  './sim/rng.js',
  './apple-touch-icon.png',
  './icon-192.png',
  './icon-512.png',
  './icon-maskable-512.png',
];

self.addEventListener('install', (e) => {
  // cache: 'reload' — without it addAll may be served from the HTTP cache, quietly refilling the new
  // VERSION with the bytes the bump was meant to drop.
  const fresh = ASSETS.map((a) => new Request(a, { cache: 'reload' }));
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(fresh)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSION).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(
    caches.open(VERSION).then(async (c) => {
      // ignoreSearch: play.html?map=..&seed=.. all resolve to the one cached page
      const hit = await c.match(e.request, { ignoreSearch: true });
      const net = fetch(e.request).then((r) => {
        if (r.ok) c.put(new URL(e.request.url).pathname, r.clone());
        return r;
      }).catch(() => null);
      // On a hit the refresh runs in the background. On a miss the network is the only answer, and a
      // failed fetch must still resolve to a Response — respondWith(undefined) throws.
      return hit || (await net) || Response.error();
    }),
  );
});
