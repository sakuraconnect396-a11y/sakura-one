import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const handlers=new Map();
const root='https://fixture.invalid/sakura-one/';
let shown,opened,closed=false;
const self={
  location:new URL(root+'sw.js?v=fixture'),
  addEventListener:(name,fn)=>handlers.set(name,fn),
  registration:{showNotification:async(title,options)=>{shown={title,...options}}},
  clients:{openWindow:async url=>{opened=url}},
};
vm.runInNewContext(readFileSync(new URL('../../sw.js',import.meta.url),'utf8'),{self,URL});
async function dispatch(name,event){
  let work;
  handlers.get(name)({...event,waitUntil:promise=>{work=promise}});
  assert.ok(work);
  await work;
}
const untrusted={title:'private',body:'private',url:'https://outside.invalid/'};
await dispatch('push',{data:{json:()=>untrusted}});
assert.deepEqual(shown,{title:'SAKURA ONE',body:'新しいお知らせがあります。',icon:root+'icon-192.png'});
await dispatch('notificationclick',{notification:{data:untrusted,close(){closed=true}}});
assert.ok(closed);
assert.equal(opened,root+'index.html#notices');

export async function checkNoticeEntry(context,origin){
  for(const role of ['athlete','invitee']){
    const page=await context.newPage();
    page.setDefaultTimeout(8000);
    const reads=[];
    page.on('request',request=>{
      const url=new URL(request.url());
      if(url.pathname==='/rest/v1/notifications')reads.push(url.searchParams.get('user_id'));
    });
    try{
      await page.goto(origin+'/index.html#notices');
      await page.locator('#email20').fill(role+'@example.invalid');
      assert.deepEqual(reads,[]);
      await page.locator('#password20').fill('local-fixture-only');
      await page.locator('#login20 button[type=submit]').click();
      await page.waitForFunction(()=>location.hash==='');
      if(role==='athlete'){
        const notices=page.locator('#tabContent49 #notices48[open]');
        await notices.waitFor();
        // Opening the panel precedes the asynchronous module import and REST
        // request. Wait for the rendered response, not just the open attribute.
        await notices.getByText('あなた宛ての通知はまだありません。チーム全体のお知らせは「チームからのお知らせ」で確認できます。',{exact:true}).waitFor();
        assert.ok(reads.length);
        assert.ok(reads.every(id=>id==='eq.user-athlete'));
      }else{
        await page.locator('#manage45').waitFor();
        assert.deepEqual(reads,[]);
      }
    }finally{await page.close()}
  }
}
