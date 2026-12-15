const ROOT=new URL('./',self.location.href);
const PREFIX='sakura-one-'+encodeURIComponent(ROOT.pathname)+':';
const CACHE=PREFIX+'052-dev-offline3';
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
// Only the public shell and its allowlisted assets can fall back on 5xx.
async function loadPublicFile(request,key){
  const response=await fetch(request).catch(()=>null);
  if(response && response.status<500)return response;
  const cached=await (await caches.open(CACHE)).match(key);
  return cached||response||Response.error();
}
self.addEventListener('fetch',event=>{
  const request=event.request;
  if(request.method!=='GET')return;
  const url=new URL(request.url);
  if(url.origin!==ROOT.origin)return;
  if(request.mode==='navigate'&&(url.pathname===ROOT.pathname||url.pathname===ROOT.pathname+'index.html')){
    event.respondWith(loadPublicFile(request,SHELL));
  }else if(STATIC.includes(url.href)){
    event.respondWith(loadPublicFile(request,url.href));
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
