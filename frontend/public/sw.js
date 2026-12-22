// Makes MARGIN installable, and shows a friendly page when there is no connection or the server is still waking up.
// On purpose it stores nothing but those two pages: essays, reviews and API answers must never be left in a browser cache.
const CACHE = "margin-pages-v2", PAGES = ["/offline.html", "/waking.html"];
const asleep = (r) => r.status === 503 && (r.headers.get("x-render-routing") || "").startsWith("hibernate"); // said by the host (see components/waking.ts)
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll(PAGES)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", (e) => {
  if (e.request.mode === "navigate") e.respondWith(fetch(e.request).then(async (r) => (asleep(r) && (await caches.match("/waking.html"))) || r, () => caches.match("/offline.html")));
});
