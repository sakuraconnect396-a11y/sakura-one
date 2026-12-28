import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const dir=process.argv[2]; assert(dir?.endsWith('/'),'Pass absolute dist/ path');
const handlers=new Map(),deleted=[],origin='https://sakura-one-beta.sproutingchicory65.chatgpt.site';
let skipped=false,claimed=false,network='reject',pushes=0;
const scope={location:new URL(origin+'/sw.js'),addEventListener:(n,f)=>handlers.set(n,f),skipWaiting:async()=>{skipped=true},clients:{claim:async()=>{claimed=true},matchAll:async()=>[]},registration:{showNotification:async(_,x)=>{assert.equal(x.body,'新しいチャットが届きました。');pushes++}}};
vm.runInNewContext(fs.readFileSync(dir+'sw.js','utf8'),{self:scope,URL,Response,caches:{keys:async()=>['sakura-beta-ueyiqauadzsghsvwchhj-previous','unrelated'],delete:async x=>{deleted.push(x)}},fetch:async()=>{if(network==='reject')throw Error('offline');return new Response(network==='ok'?'live':'bad',{status:network==='ok'?200:503})}});
async function dispatch(name,extra={}){let p;handlers.get(name)({...extra,waitUntil:r=>{p=r},respondWith:r=>{p=r}});return await p;}
await dispatch('install');assert(skipped);await dispatch('activate');assert(claimed);assert.deepEqual(deleted,['sakura-beta-ueyiqauadzsghsvwchhj-previous']);
for(network of ['reject','503']){const r=await dispatch('fetch',{request:{method:'GET',mode:'navigate',url:origin+'/?v=138'}});assert.equal(await r.text(),fs.readFileSync(dir+'offline.html','utf8'));assert.equal(r.headers.get('cache-control'),'no-store');}
network='ok';assert.equal(await(await dispatch('fetch',{request:{method:'GET',mode:'navigate',url:origin+'/'}})).text(),'live');
assert.equal(await dispatch('fetch',{request:{method:'POST',mode:'navigate',url:origin+'/'}}),undefined);
assert.equal(await dispatch('fetch',{request:{method:'GET',mode:'cors',url:origin+'/rest/v1/rpc'}}),undefined);
await dispatch('push',{data:{json:()=>({kind:'sakura-chat-new'})}});assert.equal(pushes,1);
await dispatch('push',{data:{json:()=>({kind:'sakura-chat-new',name:'fiction'})}});assert.equal(pushes,1);
const {mountChatPushSettings}=await import(dir+'chat-push-settings-v1.mjs');
function node(t){return {tag:t,textContent:'',children:[],disabled:false,setAttribute(){},append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},ownerDocument:{createElement:node},isConnected:true}}
const r=node('div'),b64=Buffer.concat([Buffer.from([4]),Buffer.alloc(64,1)]).toString('base64url');
let register=0,status=0,perm=0;
const sw={scope:origin+'/',active:{scriptURL:origin+'/sw.js'},pushManager:{getSubscription:async()=>null}};
const service={getRegistration:async()=>undefined,register:async(script,opts)=>{assert.equal(script,origin+'/sw.js');assert.equal(opts.scope,origin+'/');register++;return {scope:sw.scope,installing:{scriptURL:sw.active.scriptURL}}},ready:Promise.resolve(sw)};
const device={location:new URL(origin+'/?v=138'),isSecureContext:true,Notification:{permission:'default',requestPermission:async()=>{perm++;return 'denied'}},navigator:{serviceWorker:service},PushManager:function(){}};
mountChatPushSettings(r,{request:async(_,{body})=>{assert.equal(JSON.parse(body).action,'status');status++;return {ready:true,enabled:false,public_key:b64}},getSession:()=>1,device});
await new Promise(resolve=>setTimeout(resolve,0));
assert.equal(register,1);assert.equal(status,1);assert.equal(perm,0);assert.equal(r.children[1].textContent,'通知OFF（この端末）');assert.equal(r.children[2].children[0].disabled,false);
const r2=node('div');service.getRegistration=async()=>({...sw,scope:origin+'/other/'});mountChatPushSettings(r2,{request:async()=>{throw Error('must not call')},getSession:()=>1,device});await new Promise(resolve=>setTimeout(resolve,0));assert.match(r2.children[1].textContent,/起動できません/);assert.equal(register,1);assert.equal(r2.children[2].children[0].disabled,true);
console.log('PASS: redirect-free install, cache isolation, offline exact shell, navigation, push validation, missing worker recovery, wrong-scope refusal, explicit permission only');
