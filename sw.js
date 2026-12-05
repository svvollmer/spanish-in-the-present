/* Offline support for the study site.
 *
 * Network-first, cache as fallback — deliberately, not cache-first. Cache-first is faster by a
 * few milliseconds and is how PWAs get stuck serving a version from weeks ago to someone who
 * cannot work out why. With three testers and three small files, being always-fresh-when-online
 * is worth far more than the milliseconds, and it means nobody has to remember to bump a
 * version string when they deploy.
 *
 * Offline still works: every successful response is cached on the way past, and a failed fetch
 * falls back to that copy. Which matters here — the whole point is studying Spanish somewhere
 * with no signal.
 *
 * To remove it: Safari → Settings → Advanced → Website Data, or in Chrome DevTools →
 * Application → Service Workers → Unregister. Deleting sw.js alone does NOT uninstall it.
 */
const CACHE = "esp-offline";
const CORE = ["./", "./index.html", "./verbs.json", "./words.json",
              "./manifest.webmanifest", "./icon-180.png", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", e => {
  // Individually, so one 404 cannot fail the whole install.
  e.waitUntil(caches.open(CACHE)
    .then(c => Promise.all(CORE.map(u => c.add(u).catch(() => {}))))
    .then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  // Google Fonts are cross-origin; let them go straight to the network and fall back to the
  // stack's own serif rather than caching opaque responses we cannot inspect.
  if (new URL(req.url).origin !== self.location.origin) return;

  e.respondWith(
    fetch(req).then(res => {
      if (res && res.ok) {
        const copy = res.clone();
        caches.open(CACHE).then(c => c.put(req, copy)).catch(() => {});
      }
      return res;
    }).catch(() => caches.match(req).then(hit =>
      hit || (req.mode === "navigate" ? caches.match("./index.html") : undefined)))
  );
});
