// Makes MARGIN installable and shows a friendly page when offline.
// On purpose it stores nothing but that one page: essays, reviews and API answers must never be left in a browser cache.
const CACHE = "margin-offline-v1";
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.add("/offline.html")).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", (e) => {
  if (e.request.mode === "navigate") e.respondWith(fetch(e.request).catch(() => caches.match("/offline.html")));
});
