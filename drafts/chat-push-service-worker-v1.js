// Candidate fragment applied only to the beta origin after worker/RPC gates.
self.addEventListener('push',event=>{
 let payload;
 try{payload=event.data?.json();}catch{return;}
 if(!payload||Object.keys(payload).length!==1||payload.kind!=='sakura-chat-new')return;
 event.waitUntil(self.registration.showNotification('SAKURA ONE',{
  body:'新しいチャットが届きました。',
  icon:new URL('./icon-192.png',self.location.href).href,
  tag:'sakura-chat',data:{kind:'sakura-chat'}
 }));
});
self.addEventListener('notificationclick',event=>{
 event.notification.close();
 if(event.notification.data?.kind!=='sakura-chat')return;
 // Ignore external destinations and IDs. Focus an existing same-origin app
 // rather than creating a second logged-out tab, otherwise go via login.
 const url=new URL('./index.html#notices',self.location.href),base=new URL('./',self.location.href);
 event.waitUntil((async()=>{
  const clients=await self.clients.matchAll({type:'window',includeUncontrolled:false});
  for(const client of clients){
   const current=new URL(client.url);
   if(current.origin!==base.origin||![base.pathname,new URL('index.html',base).pathname].includes(current.pathname))continue;
   try{const focused=await client.focus();if(focused){focused.postMessage({kind:'sakura-chat-open'});return;}}catch{}
  }
  await self.clients.openWindow(url.href);
 })());
});
