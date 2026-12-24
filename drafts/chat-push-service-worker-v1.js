// Candidate fragment, append to the exact beta service worker only once
// server and browser subscription gates are validated. Generic notification.
self.addEventListener('push',event=>{
 event.waitUntil(self.registration.showNotification('SAKURA ONE',{
  body:'新しいチャットが届きました。',
  icon:new URL('./icon-192.png',self.location.href).href,
  tag:'sakura-chat',data:{kind:'sakura-chat'}
 }));
});
self.addEventListener('notificationclick',event=>{
 event.notification.close();
 // Ignore external payload destination and IDs. Use exact same-origin path.
 const url=new URL('./index.html#notices',self.location.href);
 event.waitUntil(self.clients.openWindow(url.href));
});
