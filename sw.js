const ROOT=new URL('./',self.location.href);
const PREFIX='sakura-one-'+encodeURIComponent(ROOT.pathname)+':';
const CACHE=PREFIX+'052-dev-offline100';
const SHELL=new URL('index.html',ROOT).href;
const STATIC=['manifest.webmanifest','icon-192.png','icon-512.png','icon-180.png',
  'sakura-one-logo.png','sakura-one-logo-transparent.png','team-notes-052.js']
  .map(path=>new URL(path,ROOT).href);
// Ver.1.0 defers device Push to Ver.1.1. Keep handlers for a later opt-in release,
// but do not display incoming Push events in this release.
const PUSH_ENABLED=false;
// WebKit can lose a script subrequest when the network drops during navigation.
// Bundle only the same-origin static notes script into the offline copy.
async function cacheShell(cache){
  await cache.addAll([SHELL,...STATIC]);
  const [page,script]=await Promise.all([
    cache.match(SHELL),cache.match(new URL('team-notes-052.js',ROOT).href)
  ]);
  if(script.redirected || !/^(text|application)\\/javascript\\b/i.test(script.headers.get('content-type')))
    throw new Error('Unexpected notes script response');
  const tag='<script src="./team-notes-052.js"></script>';
  const [html,js]=await Promise.all([page.text(),script.text()]);
  if(!html.includes(tag)||/<\\/script/i.test(js))throw new Error('Invalid offline shell');
  const headers=new Headers(page.headers);
  for(const name of ['content-length','content-encoding','etag','last-modified'])headers.delete(name);
  const body=html.replace(tag,()=>'<script>'+js+'</script>');
  await cache.put(SHELL,new Response(body,{headers}));
}
self.addEventListener('install',event=>{
  event.waitUntil(caches.open(CACHE)
    .then(cacheShell)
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
  if(!PUSH_ENABLED)return;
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
