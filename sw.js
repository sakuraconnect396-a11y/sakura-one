const ROOT=new URL('./',self.location.href);
const PREFIX='sakura-one-'+encodeURIComponent(ROOT.pathname)+':';
const CACHE=PREFIX+'052-dev-offline2';
const SHELL=new URL('index.html',ROOT).href;
const STATIC=['manifest.webmanifest','icon-192.png','icon-512.png','icon-180.png',
  'sakura-one-logo.png','sakura-one-logo-transparent.png','team-notes-052.js']
  .map(path=>new URL(path,ROOT).href);
self.addEventListener('install',event=>{
  event.waitUntil(caches.open(CACHE)
    .then(cache=>cache.addAll([SHELL,...STATIC]))
    .then(()=>self.skipWaiting()));
});
self.addEventListener('activate',event=>{
  event.waitUntil((async()=>{
    for(const key of await caches.keys()){
      if(key.startsWith(PREFIX)&&key!==CACHE)await caches.delete(key);
    }
    await self.clients.claim();
  })());
});
self.addEventListener('fetch',event=>{
  const request=event.request;
  if(request.method!=='GET')return;
  const url=new URL(request.url);
  if(url.origin!==ROOT.origin)return;
  if(request.mode==='navigate'&&(url.pathname===ROOT.pathname||url.pathname===ROOT.pathname+'index.html')){
    event.respondWith(fetch(request).catch(async()=>{
      const page=await (await caches.open(CACHE)).match(SHELL);
      return page||Response.error();
    }));
  }else if(STATIC.includes(url.href)){
    // Prefer the current script online even if a deployment retains this worker.
    event.respondWith(fetch(request).catch(async()=>{
      const asset=await (await caches.open(CACHE)).match(request);
      return asset||Response.error();
    }));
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
