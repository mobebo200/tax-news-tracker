// Service Worker — يحفظ الصفحة لتعمل بدون إنترنت (شبكة أولًا، ثم نسخة محفوظة)
const CACHE = "tax-ref-v1";

self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); })
      );
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (event) {
  if (event.request.method !== "GET") return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith(
    fetch(event.request).then(function (resp) {
      if (resp && resp.ok) {
        const copy = resp.clone();
        caches.open(CACHE).then(function (c) { c.put(event.request, copy); });
      }
      return resp;
    }).catch(function () {
      return caches.match(event.request).then(function (hit) {
        return hit || caches.match("./");
      });
    })
  );
});
