const CACHE='sakura-one-052-dev-notices1';
const LOGOS=['./sakura-one-logo.png','./sakura-one-logo-transparent.png']
  .map(path=>new URL(path,self.location.href).href);
self.addEventListener('install',e=>{
  e.waitUntil(caches.open(CACHE)
    .then(c=>c.addAll(['./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./icon-180.png',...LOGOS]))
    .then(()=>self.skipWaiting()));
});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('sakura-one-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET'||new URL(e.request.url).origin!==self.location.origin)return;
  if(e.request.mode==='navigate'){
    e.respondWith(fetch(e.request).catch(()=>caches.open(CACHE).then(c=>c.match('./index.html'))));
  }else if(LOGOS.includes(e.request.url)){
    e.respondWith(caches.open(CACHE).then(c=>c.match(e.request)).then(logo=>logo||fetch(e.request)));
  }
});

// Never display provider-supplied content or follow a URL from a notification.
self.addEventListener('push',event=>{
  event.waitUntil(self.registration.showNotification('SAKURA ONE',{
    body:'新しいお知らせがあります。',
    icon:new URL('./icon-192.png',self.location.href).href,
  }));
});
self.addEventListener('notificationclick',event=>{
  event.notification.close();
  const destination=new URL('./index.html#notices',self.location.href);
  event.waitUntil(self.clients.openWindow(destination.href));
});
