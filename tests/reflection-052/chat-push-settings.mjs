import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {targets,launchOptions} from './browser-targets.mjs';
import {devices} from 'playwright';
const origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site';
const moduleBody=await readFile(new URL('../../drafts/chat-push-settings-v1.mjs',import.meta.url));
for(const [label,engine,device] of targets){
 const browser=await engine.launch(launchOptions(engine));
 try{
  const page=await browser.newPage({...devices[device],viewport:{width:320,height:780},serviceWorkers:'block'});
  await page.route('**/*',route=>route.request().url()===origin+'/settings.js'?route.fulfill({body:moduleBody,contentType:'text/javascript'}):route.request().url()===origin+'/'?route.fulfill({body:'<main id="panel"></main>',contentType:'text/html'}):route.abort());
  await page.goto(origin+'/');
  await page.evaluate(async()=>{
   const {mountChatPushSettings}=await import('/settings.js');
   const publicKey=btoa(String.fromCharCode(4,...Array(64).fill(1))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
   const calls=[],permission=[],subscriptions=[];
   window.fx={calls,permission,subscriptions,enabled:false,loseAck:false,user:'fixture',sub:null};
   const fake={isSecureContext:true,location:location,Notification:{permission:'default',requestPermission(){
    permission.push('asked');this.permission='granted';return Promise.resolve('granted');
   }},PushManager:class{},navigator:{serviceWorker:{getRegistration:async()=>({
    scope:location.origin+'/',active:{scriptURL:location.origin+'/sw.js'},pushManager:{
     getSubscription:async()=>fx.sub,subscribe:async options=>{
      subscriptions.push(options.userVisibleOnly);
      fx.sub={options:{applicationServerKey:options.applicationServerKey},endpoint:'https://web.push.apple.com/fixture',toJSON:()=>({keys:{p256dh:'opaque',auth:'opaque'}}),
       unsubscribe:async()=>{fx.sub=null;return true;}};
      return fx.sub;
     }
    }
   })}}};
   const request=async(_,{body})=>{
    const p=JSON.parse(body);calls.push(p.action);
    if(p.action==='enable'){fx.enabled=true;if(fx.loseAck){fx.loseAck=false;throw Error('lost');}}
    if(p.action==='disable')fx.enabled=false;
    return {ready:true,public_key:publicKey,enabled:fx.enabled};
   };
   window.disposePush=mountChatPushSettings(document.querySelector('#panel'),{request,getSession:()=>fx.user,device:fake});
  });
  await page.getByText('通知OFF（この端末）',{exact:true}).waitFor();
  assert.deepEqual(await page.evaluate(()=>fx.permission),[]);
  await page.evaluate(()=>fx.loseAck=true);await page.getByRole('button',{name:'この端末の通知をONにする'}).click();
  await page.getByText(/通知が有効になったか確認できません/).waitFor();
  assert.deepEqual(await page.evaluate(()=>fx.permission),['asked']);
  assert.equal(await page.getByRole('button',{name:'この端末の通知をONにする'}).isDisabled(),true);
  await page.getByRole('button',{name:'通知設定を確認する'}).click();
  await page.getByText('通知ON（この端末）',{exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>fx.calls.filter(x=>x==='enable').length),1);
  await page.getByRole('button',{name:'この端末の通知をOFFにする'}).click();
  await page.getByText('通知OFF（この端末）',{exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>fx.sub),null);
  assert.equal(await page.evaluate(()=>fx.calls.filter(x=>x==='disable').length),1);
  await page.evaluate(()=>{fx.user=null;disposePush();});
  assert.equal(await page.getByRole('button',{name:'この端末の通知をONにする'}).count(),0);
  console.log('PASS '+label+' candidate settings: user gesture, lost ACK/status verification, explicit OFF, no auto-registration, session disposal');
 }finally{await browser.close();}
}
