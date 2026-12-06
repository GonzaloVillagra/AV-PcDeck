// Network-first app shell cache. Never touches /ws or /api.
const CACHE = 'avpcdeck-v29';
const SHELL = ['/', '/app.css', '/manifest.webmanifest', '/icons/icon-192.png',
  '/js/i18n.js', '/js/core.js', '/js/shell.js', '/js/net.js', '/js/deck.js', '/js/widgets.js', '/js/library.js', '/js/deck-editors.js', '/js/apps.js', '/js/mixer.js', '/js/telemetry.js', '/js/device.js', '/js/boot.js'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.pathname.startsWith('/api') || url.pathname.startsWith('/ws')) return;
  e.respondWith(
    fetch(e.request)
      .then((r) => { const copy = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); return r; })
      .catch(() => caches.match(e.request))
  );
});
