// Used by the beta builder only. Never cache a logged-in page or an API response.
const SITE=__BETA_SITE__, CACHE=__BETA_CACHE__, PREFIX=__BETA_PREFIX__;
if(self.location.origin!==SITE)throw new Error('Beta site origin mismatch');
const root=new URL('./',self.location.href);
const offline=new URL('offline.html',root).href;
const entryPaths=new Set([root.pathname,new URL('index.html',root).pathname]);
self.addEventListener('install',event=>{
  event.waitUntil(caches.open(CACHE).then(cache=>
    cache.add(new Request(offline,{cache:'reload',credentials:'omit',redirect:'error'}))).then(()=>self.skipWaiting()));
});
self.addEventListener('activate',event=>{
  event.waitUntil(caches.keys().then(keys=>Promise.all(keys
    .filter(key=>key.startsWith(PREFIX)&&key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim()));
});
self.addEventListener('fetch',event=>{
  const request=event.request;
  if(request.method!=='GET'||request.mode!=='navigate')return;
  const url=new URL(request.url);
  if(url.origin!==SITE||!entryPaths.has(url.pathname))return;
  event.respondWith((async()=>{
    try{
      const response=await fetch(request,{cache:'no-store'});
      if(![502,503,504].includes(response.status))return response;
    }catch{
      // Network rejected the navigation.
    }
    const cached=await (await caches.open(CACHE)).match(offline);
    return cached?new Response(cached.body,{headers:{
      'Content-Type':'text/html; charset=UTF-8','Cache-Control':'no-store',
    }}):Response.error();
  })());
});
