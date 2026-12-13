/* ══════════════════════════════════════════════════════════════
   sw.js — Service Worker (تشغيل أوفلاين كامل)
   الاستراتيجية: Cache-first لملفات التطبيق، مع تحديث في الخلفية.
   ملاحظة: عند فتح index.html مباشرة ببروتوكول file:// لا يعمل
   Service Worker، ولذلك يعتمد التطبيق على نسخ المرآة lib/data/*.js
   ══════════════════════════════════════════════════════════════ */
const VERSION = "rc-lab-v8";
const CORE = [
  "./",
  "./index.html",
  "./manifest.json",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./icons/icon-maskable-512.png",
  "./lib/fonts/Inter-Regular.woff2",
  "./lib/fonts/Inter-Bold.woff2",
  "./lib/fonts/IBMPlexSans-Regular.woff2",
  "./lib/fonts/IBMPlexSans-Bold.woff2",
  "./lib/fonts/IBMPlexSansArabic-Regular.woff2",
  "./lib/fonts/IBMPlexSansArabic-Bold.woff2"
];
const DATA = [
  "worlds", "lessons", "questions", "explanations", "symbols", "badges",
  "glossary", "materials", "codes", "placement", "cards"
].reduce((a, n) => a.concat(["lib/data/" + n + ".json", "lib/data/" + n + ".js"]), []);
const WORLDS = [0, 1, 2, 3, 4, 5, 6].reduce((a, i) =>
  a.concat(["lib/data/worlds/w" + i + ".json", "lib/data/questions/w" + i + ".json",
            "lib/data/questions/w" + i + ".js"]), []);
const ASSETS = CORE.concat(DATA).concat(WORLDS);

self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(caches.open(VERSION).then(c =>
    Promise.all(ASSETS.map(u => c.add(u).catch(() => null)))
  ));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys =>
    Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))
  ).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  e.respondWith(
    caches.match(req).then(hit => {
      const net = fetch(req).then(res => {
        if (res && res.status === 200 && res.type === "basic") {
          const copy = res.clone();
          caches.open(VERSION).then(c => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => hit || caches.match("./index.html"));
      return hit || net;
    })
  );
});

self.addEventListener("message", e => {
  if (e.data === "skipWaiting") self.skipWaiting();
});
