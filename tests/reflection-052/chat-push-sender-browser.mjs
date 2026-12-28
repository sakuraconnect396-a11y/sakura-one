import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {chromium} from 'playwright';
const root=new URL('../../',import.meta.url),origin='https://sender-wake-fixture.invalid';
const browser=await chromium.launch(process.env.SAKURA_TEST_CHROMIUM?{executablePath:process.env.SAKURA_TEST_CHROMIUM}:{});
try{
 const page=await browser.newPage({viewport:{width:320,height:800},serviceWorkers:'block'});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 const fixture=`<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><style>label,form,section,input,textarea,button{display:block;max-width:100%;box-sizing:border-box}body{font-size:20px}</style><div id="app"></div><script type="module">
 import {mountScopedChatLive} from '/chat-scoped-live-v1.mjs';
 import {createChatPushConfirmedWake} from '/chat-push-sender-trigger-v1.mjs';
 const team='00000000-0000-4000-8000-000000000001',records=new Set(),session={};let current=session;
 window.sends=[];window.wakes=[];window.mode='normal';
 const request=async(path,opts)=>{const a=JSON.parse(opts.body);if(path==='/functions/v1/chat-push-sender-v1'){window.wakes.push(a);throw Error('fixture offline');}
 if(path.endsWith('get_chat_dispatch_receipt_v1'))return records.has(a.p_id);
 if(path.endsWith('list_chat_dispatch_v1'))return [];
 if(path.endsWith('preview_chat_dispatch_v1'))return {count:2,stamp:'a'.repeat(64)};
 if(path.endsWith('send_chat_dispatch_v1')){window.sends.push(a);records.add(a.p_id);if(window.mode==='lost')throw Error('ACK lost');if(window.mode==='logout')current=null;return true;}
 throw Error('unexpected fixture '+path);};
 const getSession=()=>current,onConfirmed=createChatPushConfirmedWake({getSession,request,enabled:true});
 mountScopedChatLive(document.getElementById('app'),{request,getSession,getMemberships:()=>[{teams:{id:team,name:'架空チーム'},role:'coach'}],onConfirmed});
 </script>`;
 await page.route('**/*',async route=>{const url=new URL(route.request().url());assert.equal(url.origin,origin);if(url.pathname==='/')return route.fulfill({body:fixture,contentType:'text/html'});if(['/chat-scoped-live-v1.mjs','/chat-push-sender-trigger-v1.mjs'].includes(url.pathname))return route.fulfill({body:await readFile(new URL(url.pathname.slice(1),root)),contentType:'text/javascript'});return route.fulfill({status:404});});
 await page.goto(origin);await page.getByRole('combobox',{name:'送信先の種類'}).waitFor();
 const send=async(mode,body)=>{await page.evaluate(m=>window.mode=m,mode);await page.getByRole('combobox',{name:'送信先の種類'}).selectOption('athlete_all');await page.getByRole('button',{name:'宛先を確認する'}).click();await page.getByRole('textbox',{name:'連絡文'}).fill(body);await page.getByRole('button',{name:'確認した宛先へ送信'}).click();};
 await send('normal','架空の連絡');await page.getByText('送信しました。',{exact:true}).waitFor();
 let state=await page.evaluate(()=>({s:window.sends,w:window.wakes}));assert.equal(state.w.length,1);assert.deepEqual(state.w[0],{action:'wake',team:state.s[0].p_team,message:state.s[0].p_id});
 await send('lost','架空のACK喪失');await page.getByText(/送信結果を確認できません/).waitFor();assert.equal(await page.evaluate(()=>window.wakes.length),1);
 await page.getByRole('button',{name:'送信結果を確認する'}).click();await page.getByText('送信済みと確認できました。もう一度送る必要はありません。',{exact:true}).waitFor();
 state=await page.evaluate(()=>({s:window.sends,w:window.wakes}));assert.equal(state.s.length,2);assert.equal(state.w.length,2);assert.equal(state.w[1].message,state.s[1].p_id);
 await send('logout','架空のログアウト');await page.waitForFunction(()=>window.sends.length===3);assert.equal(await page.evaluate(()=>window.wakes.length),2,'logout must not wake');assert.deepEqual(errors,[]);
 console.log('PASS 320px browser: confirmed send and recovered receipt wake once, failed push does not affect chat, no wake after logout');
}finally{await browser.close();}
