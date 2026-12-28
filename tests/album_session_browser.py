"""Candidate-only album UI; no real account or storage. Route every request to fixture."""
from pathlib import Path
import os
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
HTML='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><div id="root"></div><script type="module">
import {mountAlbumSession} from './drafts/album-session-v1.mjs';
const team='11111111-1111-4111-8111-111111111111',album='22222222-2222-4222-8222-222222222222',id='33333333-3333-4333-8333-333333333333',newID='44444444-4444-4444-8444-444444444444';
const canvas=document.createElement('canvas');canvas.width=32;canvas.height=24;canvas.getContext('2d').fillRect(0,0,32,24);const bytes=Uint8Array.from(atob(canvas.toDataURL('image/png').split(',')[1]),c=>c.charCodeAt(0));
let rows=[{id,team_id:team,album_id:album,file_name:'架空画像.jpg',file_size:bytes.length}],calls=[],token='fixture',write=false,fail=false,dropAck=false,revoked=0;
const original=URL.revokeObjectURL.bind(URL);URL.revokeObjectURL=u=>{revoked++;original(u)};
const client={from(){let item;const q={select(){return q},eq(k,v){if(k==='id')item=v;return q},order(){return q},limit(){calls.push('list');return Promise.resolve({data:fail?null:rows,error:fail?Error('denied'):null})},single(){calls.push('metadata');return Promise.resolve({data:{storage_path:team+'/'+album+'/'+item,file_size:bytes.length},error:null})}};return q},storage:{from(){return {async download(){calls.push('download');return {data:new Blob([bytes],{type:'image/png'}),error:null}}}}}};
const transport={async reserve(){calls.push('reserve');return{id:newID,path:[team,album,newID].join('/')}},async transfer(){calls.push('transfer')},async finalize(){calls.push('finalize');rows.push({id:newID,team_id:team,album_id:album,file_name:'追加画像.jpg',file_size:bytes.length});return true},async abort(){calls.push('abort')},async remove({id}){calls.push('remove');rows=rows.filter(x=>x.id!==id);if(dropAck)throw Error('lost ACK');return true}};
let dispose;
window.start=(mode)=>{write=mode==='coach';dispose=mountAlbumSession(document.getElementById('root'),{client,team,album,identity:token,getIdentity:()=>token,...(mode==='readonly'?{}:{transport,canUpload:()=>write,canDelete:()=>write})})};
window.inspect=()=>({calls,revoked});window.changePermission=()=>write=false;window.restorePermission=()=>write=true;window.loseAck=()=>dropAck=true;window.deny=()=>fail=true;window.allow=()=>fail=false;
window.signOut=()=>{token='signed-out';dispose()};window.start(new URL(location.href).searchParams.get('role'));window.ready=true;
</script>'''
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 def route(r):
  url=urlsplit(r.request.url)
  assert url.hostname=='example.invalid'
  if url.path=='/':return r.fulfill(body=HTML,content_type='text/html; charset=utf-8')
  f=(ROOT/url.path.lstrip('/')).resolve();assert f.parent==ROOT/'drafts' and f.suffix=='.mjs';return r.fulfill(path=f,content_type='text/javascript; charset=utf-8')
 p.route('**/*',route);p.goto('https://example.invalid/?role='+role)
 pic=p.get_by_role('button',name='架空画像.jpg');expect(pic).to_be_visible();picker=p.locator('input[type=file]');delete=p.get_by_role('button',name='削除',exact=True)
 if role!='coach':
  expect(picker).to_be_hidden();expect(delete).to_have_count(0)
  pic.click();expect(p.get_by_alt_text('アルバム写真')).to_be_visible();assert p.get_by_alt_text('アルバム写真').evaluate('(i)=>i.complete&&i.naturalWidth>0')
  before=p.evaluate('inspect().revoked');p.evaluate('signOut()');expect(p.locator('#root')).to_be_empty();assert p.evaluate('inspect().revoked')>before
  assert not any(x in p.evaluate('inspect().calls') for x in ('reserve','transfer','finalize','remove'))
 else:
  expect(picker).to_be_enabled();expect(delete).to_be_visible()
  p.evaluate('changePermission()');p.locator('input[type=file]').set_input_files({'name':'fixture.jpg','mimeType':'image/jpeg','buffer':b'abc'})
  assert 'reserve' not in p.evaluate('inspect().calls')
  delete.click();assert 'remove' not in p.evaluate('inspect().calls')
  p.get_by_role('button',name='更新').click();expect(picker).to_be_hidden();expect(delete).to_have_count(0)
  p.evaluate('restorePermission()');p.get_by_role('button',name='更新').click();expect(picker).to_be_enabled()
  p.once('dialog',lambda d:d.accept());picker.set_input_files({'name':'fixture.jpg','mimeType':'image/jpeg','buffer':b'abc'})
  expect(p.get_by_role('button',name='追加画像.jpg')).to_be_visible()
  calls=p.evaluate('inspect().calls');assert calls.count('reserve')==calls.count('transfer')==calls.count('finalize')==1
  p.evaluate('loseAck()');p.once('dialog',lambda d:d.accept());delete.first.click()
  expect(p.get_by_text('操作結果を確認できません。',exact=False)).to_be_visible();expect(delete).to_have_count(0);expect(picker).to_be_disabled()
  assert p.evaluate("inspect().calls.filter(x=>x==='remove').length")==1
  p.get_by_role('button',name='更新').click();expect(p.get_by_role('button',name='追加画像.jpg')).to_be_visible();expect(pic).to_have_count(0)
  p.evaluate('deny()');p.get_by_role('button',name='更新').click();expect(picker).to_be_disabled();expect(delete).to_have_count(0);expect(p.get_by_role('button',name='追加画像.jpg')).to_have_count(0)
  p.evaluate('signOut()');expect(p.locator('#root')).to_be_empty()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.close();print('PASS candidate session',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('readonly','athlete','parent','coach'):run(b,role)
