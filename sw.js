const CACHE='sakura-one-031';
const LOGO=new URL('./sakura-one-logo.png',self.location.href).href;
self.addEventListener('install',e=>{
  e.waitUntil(caches.open(CACHE)
    .then(c=>c.addAll(['./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./icon-180.png',LOGO]))
    .then(()=>self.skipWaiting()));
});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('sakura-one-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET'||new URL(e.request.url).origin!==self.location.origin)return;
  if(e.request.mode==='navigate'){
    e.respondWith(fetch(e.request).catch(()=>caches.open(CACHE).then(c=>c.match('./index.html'))));
  }else if(e.request.url===LOGO){
    e.respondWith(caches.open(CACHE).then(c=>c.match(LOGO)).then(logo=>logo||fetch(e.request)));
  }
});
