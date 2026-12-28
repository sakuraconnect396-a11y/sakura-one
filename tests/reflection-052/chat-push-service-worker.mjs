import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFile} from 'node:fs/promises';
const content=await readFile(new URL('../../drafts/chat-push-service-worker-v1.js',import.meta.url),'utf8');
const origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site',handlers=new Map(),shown=[],opens=[],messages=[],focused=[];
let windows=[];
const self={location:{href:origin+'/sw.js'},addEventListener:(name,fn)=>handlers.set(name,fn),
 registration:{showNotification:async(title,options)=>shown.push({title,options})},
 clients:{matchAll:async()=>windows,openWindow:async url=>opens.push(url)}};
vm.runInNewContext(content,{self,URL});
async function event(name,props){let wait;handlers.get(name)({...props,waitUntil:p=>wait=p});await wait;}
await event('push',{data:{json:()=>({kind:'sakura-chat-new',text:'fake private text'})}});
await event('push',{data:{json:()=>({kind:'other'})}});
assert.equal(shown.length,0);
await event('push',{data:{json:()=>({kind:'sakura-chat-new'})}});
assert.equal(shown.length,1);assert.equal(shown[0].title,'SAKURA ONE');assert.equal(shown[0].options.body,'新しいチャットが届きました。');
const make=url=>({url,async focus(){focused.push(url);return this;},postMessage(data){messages.push(data.kind);}});
const click=async(kind='sakura-chat')=>event('notificationclick',{notification:{data:{kind,url:'https://evil.invalid'},close(){}}});
windows=[make('https://evil.invalid/'),make(origin+'/not-the-app')];
await click();assert.deepEqual(opens,[origin+'/index.html#notices']);assert.deepEqual(focused,[]);
windows=[make(origin+'/index.html?v=125')];
await click();assert.deepEqual(focused,[origin+'/index.html?v=125']);assert.deepEqual(messages,['sakura-chat-open']);assert.equal(opens.length,1);
await click('other');assert.equal(messages.length,1);
console.log('PASS service worker generic payload, untrusted payload rejected, same-origin focus or login route, no external destination');
